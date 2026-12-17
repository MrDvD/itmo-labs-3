import tempfile
from typing import Any, Dict, List, Optional
from pathlib import Path
import json
import urllib.request
import urllib.error
import math
import matplotlib.pyplot as plt

class ReportFiller:
    @staticmethod
    def get_api_url(cfg: Dict[str, Any], endpoint_key: str) -> str:
        return f"http://{cfg['api']['host']}:{cfg['api']['port']}{cfg['api']['prefix']}{cfg['api'][endpoint_key]}"

    @staticmethod
    def generate_images(url: str) -> None:
        with urllib.request.urlopen(urllib.request.Request(url)) as response:
            response.read()

    @staticmethod
    def _num(val: Any) -> Optional[float]:
        return float(val) if isinstance(val, (int, float)) else None
    
    @staticmethod
    def get_schemas_paths(
        context: Dict[str, Any],
        n_schemas: int,
        url: str,
        key: str,
    ) -> Dict[str, Any]:
        tmpdir = Path(tempfile.mkdtemp(prefix="schemas_")).resolve()
        paths = list()

        for n in range(1, n_schemas + 1):
            img_url = f"{url.rstrip('/')}/{n}"
            try:
                with urllib.request.urlopen(img_url) as resp:
                    path = tmpdir / f"schema{n}.png"
                    path.write_bytes(resp.read())
                    paths.append(str(path))
            except urllib.error.HTTPError:
                print(f"Failed to download schema {n} from {img_url}.")
                continue

        new_context = context.copy()
        new_context[key] = paths
        print(paths)
        return new_context

    @staticmethod
    def get_json_data(
        context: Dict[str, Any],
        url: str,
        key: str,
    ) -> Dict[str, Any]:
        with urllib.request.urlopen(url) as response:
            data = json.loads(response.read().decode("utf-8"))

        new_context = context.copy()
        new_context[key] = data
        return new_context

    @staticmethod
    def fill_transient_values(context: Dict[str, Any]) -> Dict[str, Any]:
        transient_values = dict()

        R1 = context.get('transient', {}).get('R_1')
        R2 = context.get('transient', {}).get('R_2')
        R3 = context.get('transient', {}).get('R_3')
        R4 = context.get('transient', {}).get('R_4')
        Um = context.get('transient', {}).get('U_m')
        C = context.get('transient', {}).get('C') * 1e-6
        L = context.get('transient', {}).get('L')

        transient_values['RC'] = {
            'I0': 2*Um/R1,
            'Iinf': 0,
            'U0': -Um,
            'Uinf': Um,
            't': R1*C,
        }

        transient_values['RL'] = {
            'I0': -Um/R2,
            'Iinf': Um/R2,
            'U0': 2*Um,
            'Uinf': 0,
            't': L/R2,
        }

        delta = R3/(2*L)
        w0 = 1/math.sqrt(L*C)
        transient_values['RLC1'] = {
            'I0': 0,
            'Iinf': 0,
            'UC0': -Um,
            'UCinf': Um,
            'UL0': 2*Um,
            'ULinf': 0,
            't': 1/(delta - math.sqrt(delta**2 - w0**2)),
        }

        delta = R4/(2*L)
        w0 = 1/math.sqrt(L*C)
        transient_values['RLC2'] = {
            'delta': delta,
            'wc': math.sqrt(w0**2 - delta**2),
        }
        
        new_context = context.copy()
        new_context['transient_values'] = transient_values
        return new_context

    @staticmethod
    def fill_voltage_resonance(context: Dict[str, Any]) -> Dict[str, Any]:
        params = context.get("resonance", {})

        L = params.get("L") * 1e-3
        C = params.get("C") * 1e-6
        Rk = params.get("R_k")
        R = params.get("R_11")
        U = params.get("U")
        rho = math.sqrt(L / C)

        f0 = 1 / (2 * math.pi * math.sqrt(L * C))

        ltspice_rows: List[Dict[str, Any]] = (
            context.get("ltspice_measurements", {}).get("voltage_resonance") or []
        )
        by_step: Dict[int, Dict[str, Any]] = {
            row["step"]: row for row in ltspice_rows if "step" in row
        }

        experiments = []
        for i in range(1, 21):
            f = f0 * i * 0.1
            w0 = 2 * math.pi * f
            XL = w0 * L
            XC = 1 / (w0 * C)
            zk = math.hypot(Rk, XL)
            z = math.hypot(R + Rk, XL - XC)
            I = U / z
            U_R1 = I * R
            Uc = I * XC
            Uk = I * zk
            phi = math.degrees(math.atan((XL - XC) / (R + Rk)))

            lt = by_step.get(i, {})
            exp_data = {
                "phi": ReportFiller._num(lt.get("phi_deg")),
                "I": ReportFiller._num(lt.get("i_rms")),
                "U_R1": ReportFiller._num(lt.get("ur1_rms")),
                "U_k": ReportFiller._num(lt.get("uk_rms")),
                "U_C": ReportFiller._num(lt.get("uc_rms")),
            }

            experiments.append({
                "f": f,
                "phi": phi,
                "I": I,
                "U_R1": U_R1,
                "U_C": Uc,
                "U_k": Uk,
                "exp": exp_data,
            })

        new_context = context.copy()
        new_context["voltage_resonance"] = {
            "f0": f0,
            "Q": rho / (R + Rk),
            'Qexp': experiments[9]['exp']['U_C'] / U,
            "experiments": experiments,
        }
        return new_context

    @staticmethod
    def fill_current_resonance(context: Dict[str, Any]) -> Dict[str, Any]:
        params = context.get("resonance", {})

        L = params.get("L") * 1e-3
        C = params.get("C") * 1e-6
        Rk = params.get("R_k")
        R = params.get("R_12")
        U = params.get("U")

        f0_ = 1 / (2 * math.pi * math.sqrt(L * C))
        rho = math.sqrt(L / C)
        f0 = f0_ * math.sqrt((rho ** 2 - Rk ** 2) / (rho ** 2 - R ** 2))

        ltspice_rows: List[Dict[str, Any]] = (
            context.get("ltspice_measurements", {}).get("current_resonance") or []
        )
        by_step: Dict[int, Dict[str, Any]] = {
            row["step"]: row for row in ltspice_rows if "step" in row
        }

        experiments = []
        for i in range(1, 21):
            f = f0 * i * 0.1
            w = 2.0 * math.pi * f
            XL = w * L
            XC = 1.0 / (w * C)

            zl2 = Rk ** 2 + XL ** 2
            zc2 = R ** 2 + XC ** 2

            gl = Rk / zl2
            bl = XL / zl2

            gc = R / zc2
            bc = XC / zc2

            g = gl + gc
            b = bl - bc

            y = math.hypot(g, b)
            I = U * y
            I1 = U / math.sqrt(zl2)
            I2 = U / math.sqrt(zc2)
            phi = math.degrees(math.atan2(b, g))

            lt = by_step.get(i, {})
            exp_data = {
                "phi": ReportFiller._num(lt.get("phi_deg")),
                "I": ReportFiller._num(lt.get("i_rms")),
                "I1": ReportFiller._num(lt.get("i1_rms")),
                "I2": ReportFiller._num(lt.get("i2_rms")),
            }

            experiments.append({
                "f": f,
                "phi": phi,
                "I": I,
                "I1": I1,
                "I2": I2,
                "exp": exp_data,
            })

        current_resonance = {
            "f0": f0,
            "experiments": experiments,
        }

        new_context = context.copy()
        new_context["current_resonance"] = current_resonance
        return new_context

    @staticmethod
    def parse_measurements(
        context: Dict[str, Any],
        url: str,
    ) -> Dict[str, Any]:
        with urllib.request.urlopen(url) as response:
            data = json.loads(response.read().decode())
        
        new_context = context.copy()
        new_context['ltspice_measurements'] = data
        return new_context

    @staticmethod
    def plot_frequency_response(
        data: Dict[str, Any],
        path: str,
    ) -> None:
        experiments: List[Dict[str, Any]] = data.get("experiments") or []
        if not experiments:
            return

        freqs = [row["f"] for row in experiments]
        f0 = data.get("f0")

        sample_exp = experiments[0].get("exp") or {}
        metric_keys = [
            key for key in experiments[0].keys()
            if key not in ("f", "exp") and key in sample_exp
        ]

        if not metric_keys:
            return

        fig, ax = plt.subplots(figsize=(8.5, 5.0))
        prop_cycle = plt.rcParams["axes.prop_cycle"].by_key()["color"]

        for idx, key in enumerate(metric_keys):
            color = prop_cycle[idx % len(prop_cycle)]
            calc_vals = [row.get(key) for row in experiments]
            exp_vals = [(row.get("exp") or {}).get(key) for row in experiments]

            ax.plot(
                freqs,
                calc_vals,
                color=color,
                marker="o",
                markersize=4,
                linestyle="-",
                label=f"{key} (calc)",
            )
            if any(v is not None for v in exp_vals):
                ax.plot(
                    freqs,
                    exp_vals,
                    color=color,
                    marker="s",
                    markersize=4,
                    linestyle="--",
                    label=f"{key} (exp)",
                )

        if f0 is not None:
            ax.axvline(f0, color="black", linestyle=":", linewidth=1.2, label="f0")

        ax.set_xlabel("f, Hz")
        ax.set_ylabel("Value")
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.legend(loc="best", fontsize=8, ncol=2)
        fig.tight_layout()

        fig.savefig(path, dpi=300)
        plt.close(fig)