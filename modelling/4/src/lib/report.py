from pathlib import Path
from typing import Dict, Any
from lib.own_gpss import run_network_experiments
import matplotlib.pyplot as plt

class ReportFiller:
    @staticmethod
    def build_network_experiment_tables(context: Dict[str, Any]) -> Dict[str, Any]:
        """Run the four-node study and prepare appendix and plotting data."""
        results = run_network_experiments(
            population_values=context.get(
                "network_population_values",
                (1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50),
            ),
            arrival_rates=context.get("network_arrival_rates"),
            arrival_rate_factors=context.get(
                "network_arrival_rate_factors",
                (0.25, 0.5, 0.75, 0.9, 0.98, 1.0, 1.02, 1.1, 1.25),
            ),
            measure_time=float(context.get("network_measure_time", 20000)),
            warmup=float(context.get("network_warmup", 2000)),
            replications=int(context.get("network_replications", 5)),
            seed=int(context.get("seed", 475878)),
            service_laws=tuple(context.get("network_service_laws", ("E", "Er", "H2"))),
        )

        closed_rows = []
        for law, points in results["closed"].items():
            for point in points:
                aggregate = point["aggregate"]
                node_utilization = {
                    node: stats["avg_utilization"]["mean"]
                    for node, stats in aggregate["node_stats"].items()
                }
                closed_rows.append({
                    "service_law_node2": law,
                    "population": point["population"],
                    "throughput": aggregate["throughput"],
                    "avg_utilization": aggregate["avg_utilization"],
                    "max_utilization": aggregate["max_utilization"],
                    "avg_service_time": aggregate["avg_service_time"],
                    "avg_waiting_time": aggregate["avg_waiting_time"],
                    "avg_response_time": aggregate["avg_response_time"],
                    "avg_number_in_queue": aggregate["avg_number_in_queue"],
                    "avg_number_in_system": aggregate["avg_number_in_system"],
                    "node_utilization": node_utilization,
                    "runs": point["runs"],
                })

        open_rows = []
        for law, points in results["open"].items():
            for point in points:
                aggregate = point["aggregate"]
                node_utilization = {
                    node: {
                        "mean": stats["avg_utilization"]["mean"],
                        "ci95": stats["avg_utilization"]["ci95"],
                    }
                    for node, stats in aggregate["node_stats"].items()
                }
                open_rows.append({
                    "service_law_node2": law,
                    "arrival_rate": point["arrival_rate"],
                    "throughput": aggregate["throughput"],
                    "arrival_rate_observed": aggregate["arrival_rate"],
                    "completed": aggregate["completed"],
                    "arrivals": aggregate["arrivals"],
                    "completion_ratio": point["completion_ratio"],
                    "empirically_sustainable": point["empirically_sustainable"],
                    "avg_service_time": aggregate["avg_service_time"],
                    "avg_waiting_time": aggregate["avg_waiting_time"],
                    "avg_response_time": aggregate["avg_response_time"],
                    "avg_number_in_queue": aggregate["avg_number_in_queue"],
                    "avg_number_in_system": aggregate["avg_number_in_system"],
                    "max_queue": aggregate["max_queue"],
                    "theoretical_node_utilization": point["theoretical_node_utilization"],
                    "node_utilization": node_utilization,
                    "runs": point["runs"],
                })

        def table_number(summary: Dict[str, Any]) -> str:
            return f"{summary['mean']:.4f} $\\pm$ {summary['ci95']:.4f}"

        closed_latex_rows = [
            f"{row['population']} & {row['service_law_node2']} & "
            f"{table_number(row['throughput'])} & "
            f"{table_number(row['max_utilization'])} & "
            f"{table_number(row['avg_number_in_queue'])} & "
            f"{table_number(row['avg_waiting_time'])} \\\\"
            for row in closed_rows
        ]
        open_latex_rows = [
            f"{row['arrival_rate']:.5f} & {row['service_law_node2']} & "
            f"{table_number(row['throughput'])} & "
            f"{row['completion_ratio']:.4f} & "
            f"{table_number(row['avg_number_in_queue'])} & "
            f"{'да' if row['empirically_sustainable'] else 'нет'} \\\\"
            for row in open_rows
        ]
        appendix = "\n".join([
            r"\begin{longtblr}[caption={ЗСеМО: влияние числа заявок и закона обслуживания},label={tab:closed_network_experiments}]",
            "{colspec={Q[c] Q[c] Q[c] Q[c] Q[c] Q[c]},hlines,vlines,row{1}={font=" + chr(92) + "bfseries}}",
            "$M$ & Закон узла 2 & $X$ & $" + chr(92) + "rho_{" + chr(92) + "max}$ & $L_q$ & $W_q$, с " + chr(92) * 2,
            *closed_latex_rows,
            r"\end{longtblr}",
            "",
            r"\begin{longtblr}[caption={РСеМО: влияние интенсивности входного потока и закона обслуживания},label={tab:open_network_experiments}]",
            "{colspec={Q[c] Q[c] Q[c] Q[c] Q[c] Q[c]},hlines,vlines,row{1}={font=" + chr(92) + "bfseries}}",
            "$" + chr(92) + "lambda$ & Закон узла 2 & $X$ & Доля выходов & $L_q$ & Устойчивость " + chr(92) * 2,
            *open_latex_rows,
            r"\end{longtblr}",
            "",
            r"Критические значения и узкие места: ",
            "; ".join(
                f"{law}: $M^*={threshold['critical_population']['population'] if threshold['critical_population'] else 'не определено'}$, "
                f"$\\lambda^*_{{теор}}={threshold['theoretical_critical_arrival_rate']:.5f}$, "
                f"узел {threshold['bottleneck_node']}"
                for law, threshold in results["thresholds"].items()
            ) + ".",
        ])

        new_context = context.copy()
        new_context["network_experiment_results"] = results
        new_context["network_experiment_tables"] = {
            "closed": closed_rows,
            "open": open_rows,
            "thresholds": results["thresholds"],
        }
        new_context["network_experiment_appendix"] = appendix
        return new_context

    @staticmethod
    def plot_network_experiments(
        context: Dict[str, Any],
        pics_dir: str,
    ) -> Dict[str, str]:
        """Plot throughput saturation and node loads from network experiment data."""
        results = context.get("network_experiment_results")
        if not results:
            raise ValueError("context['network_experiment_results'] is empty or missing")

        out_dir = Path(pics_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        saved_paths: Dict[str, str] = {}
        colors = {"E": "#176b5b", "Er": "#c05a32", "H2": "#3267a8"}

        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        for law, points in results["closed"].items():
            xs = [point["population"] for point in points]
            means = [point["aggregate"]["throughput"]["mean"] for point in points]
            errors = [point["aggregate"]["throughput"]["ci95"] for point in points]
            ax.errorbar(xs, means, yerr=errors, marker="o", capsize=3, color=colors.get(law), label=law)
        ax.axhline(
            results["theory"]["critical_arrival_rate"],
            color="#555555", linestyle="--", label="Теоретическая пропускная способность",
        )
        ax.set(title="Производительность ЗСеМО по числу заявок", xlabel="Число заявок $M$", ylabel="Производительность $X$, 1/с")
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend()
        fig.tight_layout()
        path = out_dir / "closed_network_throughput.pdf"
        fig.savefig(str(path), format="pdf")
        plt.close(fig)
        saved_paths["closed_throughput"] = str(path)

        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        for law, points in results["open"].items():
            xs = [point["arrival_rate"] for point in points]
            means = [point["aggregate"]["throughput"]["mean"] for point in points]
            errors = [point["aggregate"]["throughput"]["ci95"] for point in points]
            ax.errorbar(xs, means, yerr=errors, marker="o", capsize=3, color=colors.get(law), label=law)
        rates = results["config"]["arrival_rates"]
        ax.plot(rates, rates, color="#555555", linestyle="--", label="$X=\\lambda$")
        ax.axvline(
            results["theory"]["critical_arrival_rate"],
            color="#8d3f32", linestyle=":", label="Теоретическое $\\lambda^*$",
        )
        ax.set(title="Производительность РСеМО по интенсивности входа", xlabel="Интенсивность $\\lambda$, 1/с", ylabel="Выходная производительность $X$, 1/с")
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend()
        fig.tight_layout()
        path = out_dir / "open_network_throughput.pdf"
        fig.savefig(str(path), format="pdf")
        plt.close(fig)
        saved_paths["open_throughput"] = str(path)

        fig, axes = plt.subplots(2, 2, figsize=(10, 7), sharex=True)
        for node, ax in zip(("1", "2", "3", "4"), axes.flat):
            for law, points in results["open"].items():
                xs = [point["arrival_rate"] for point in points]
                stats = [point["aggregate"]["node_stats"][node]["avg_utilization"] for point in points]
                ax.errorbar(
                    xs,
                    [item["mean"] for item in stats],
                    yerr=[item["ci95"] for item in stats],
                    marker="o",
                    capsize=2,
                    color=colors.get(law),
                    label=law,
                )
            ax.axhline(1.0, color="#8d3f32", linestyle=":")
            ax.set_title(f"Узел {node}")
            ax.set_ylabel("Загрузка $\\rho$")
            ax.grid(True, linestyle="--", alpha=0.35)
        for ax in axes[-1, :]:
            ax.set_xlabel("Интенсивность $\\lambda$, 1/с")
        axes[0, 0].legend()
        fig.tight_layout()
        path = out_dir / "open_network_node_utilization.pdf"
        fig.savefig(str(path), format="pdf")
        plt.close(fig)
        saved_paths["open_node_utilization"] = str(path)
        return saved_paths