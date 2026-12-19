import math
import statistics
from typing import Dict, Any
from lib.own_gpss import get_gpss_control_results, run_experiments

class ReportFiller:
    @staticmethod
    def calc_control_run_table(
        context: Dict[str, Any],
        winmark_results: Dict[str, Any],
    ) -> Dict[str, Any]:
        
        new_context = context.copy()
        new_context["control_run_table"] = {
            'winmark': winmark_results,
            'gpss': get_gpss_control_results(),
        }
        return new_context

    @staticmethod
    def build_experiment_tables(context: Dict[str, Any]) -> Dict[str, Any]:
        sample_sizes = context.get("sample_sizes", (1000, 5000, 10000))
        replications = 5
        warmup = int(context.get("warmup", 0))
        base_seed = int(context.get("seed", 12345))

        results_by_n = [
            (
                int(n),
                run_experiments(
                    measure=int(n),
                    replications=replications,
                    warmup=warmup,
                    seed=base_seed + idx * 100000,
                    include_snapshots=False,
                ),
            )
            for idx, n in enumerate(sample_sizes)
        ]

        variant_ids = sorted(results_by_n[0][1]["variants"].keys(), key=int)
        tables = []

        for vid in variant_ids:
            params = results_by_n[0][1]["variants"][vid]["params"]
            groups = []
            prev_pi = None
            prev_w = None

            for n_val, results in results_by_n:
                vdata = results["variants"][vid]
                runs = vdata.get("runs", [])

                w_values = [float(r["avg_waiting_time"]) for r in runs]
                n_rep = len(w_values)
                w_mean = statistics.mean(w_values) if n_rep > 0 else 0.0

                if n_rep > 1:
                    sigma = statistics.stdev(w_values)
                    delta = 1.96 * sigma / math.sqrt(n_rep)
                else:
                    sigma = 0.0
                    delta = 0.0

                D = (delta / w_mean * 100.0) if w_mean > 0 else None

                rows = []
                for run in runs:
                    q_stats = run.get("queue_stats", {})
                    l_val = sum(q.get("avg_content", 0.0) for q in q_stats.values())
                    pi_val = float(run["loss_probability"])
                    w_val = float(run["avg_waiting_time"])

                    if prev_pi is None or prev_pi == 0.0:
                        pi_pct_diff = None
                    else:
                        pi_pct_diff = (pi_val - prev_pi) / prev_pi * 100.0

                    if prev_w is None or prev_w == 0.0:
                        w_pct_diff = None
                    else:
                        w_pct_diff = (w_val - prev_w) / prev_w * 100.0

                    rows.append({
                        "N_loss": int(run["dropped"]),
                        "pi": pi_val,
                        "Pi": pi_pct_diff,
                        "l": float(l_val),
                        "rho": float(run["avg_utilization"]),
                        "w": w_val,
                        "O": w_pct_diff,
                    })

                    prev_pi = pi_val
                    prev_w = w_val

                groups.append({
                    "N": int(n_val),
                    "sigma": sigma,
                    "delta": delta,
                    "D": D,
                    "rows": rows,
                })

            tables.append({
                "id": int(vid),
                "params": params,
                "groups": groups,
            })

        new_context = context.copy()
        new_context["experiment_tables"] = tables
        return new_context