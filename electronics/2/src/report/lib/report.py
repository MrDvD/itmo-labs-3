import tempfile
from typing import Any, Dict
from pathlib import Path
import json
import urllib.request
import urllib.error
import math

class ReportFiller:
    @staticmethod
    def get_api_url(cfg: Dict[str, Any], endpoint_key: str) -> str:
        return f"http://{cfg['api']['host']}:{cfg['api']['port']}{cfg['api']['prefix']}{cfg['api'][endpoint_key]}"

    @staticmethod
    def generate_images(url: str) -> None:
        with urllib.request.urlopen(urllib.request.Request(url)) as response:
            response.read()
    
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
    def fill_voltage_resonance(context: Dict[str, Any]) -> Dict[str, Any]:
        voltage_resonance = dict()

        params = context.get('resonance', {})

        L = params.get('L') * 1e-3
        C = params.get('C') * 1e-6
        Rk = params.get('R_k')
        R = params.get('R_11')
        U = params.get('U')
        rho = math.sqrt(L * C)
        Q = rho / (R + Rk)

        f0 = 1 / (2 * math.pi * math.sqrt(L * C))

        voltage_resonance['f0'] = f0
        voltage_resonance['Q'] = Q

        experiments = list()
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

            experiments.append({
                'f': f,
                'phi': phi,
                'I': I,
                'U_R1': U_R1,
                'U_C': Uc,
                'U_k': Uk,
            })

        voltage_resonance['experiments'] = experiments

        new_context = context.copy()
        new_context['voltage_resonance'] = voltage_resonance
        return new_context

    @staticmethod
    def fill_current_resonance(context: Dict[str, Any]) -> Dict[str, Any]:
        current_resonance = dict()

        params = context.get('resonance', {})

        L = params.get('L') * 1e-3
        C = params.get('C') * 1e-6
        Rk = params.get('R_k')
        R = params.get('R_12')
        U = params.get('U')
        rho = math.sqrt(L * C)
        Q = rho / (R + Rk)

        f0 = 1 / (2 * math.pi * math.sqrt(L * C))

        current_resonance['f0'] = f0

        experiments = list()
        for i in range(1, 21):
            f = f0 * i * 0.1
            w = 2 * math.pi * f
            XL = w * L
            XC = 1 / (w * C)
            bl = XL / math.hypot(Rk, XL)
            gl = Rk / math.hypot(Rk, XL)
            bc = XC / math.hypot(R, XC)
            gc = R / math.hypot(R, XC)
            yl = math.hypot(bl, gl)
            yc = math.hypot(bc, gc)
            b = bl - bc
            g = gl + gc
            y = math.hypot(g, b)
            I = U * y
            I1 = I * yl
            I2 = I * yc
            phi = math.degrees(math.atan(b / g))

            experiments.append({
                'f': f,
                'phi': phi,
                'I': I,
                'I1': I1,
                'I2': I2,
                'phi': phi,
            })

        current_resonance['experiments'] = experiments

        new_context = context.copy()
        new_context['current_resonance'] = current_resonance
        return new_context