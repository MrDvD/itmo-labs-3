from pathlib import Path
from typing import Dict, Any, Tuple
from lib.own_gpss import run_network_experiments
import matplotlib.pyplot as plt
import numpy as np

class ReportFiller:
    @staticmethod
    def conduct_comparison_experiments(
        context: Dict[str, Any],
        comparison_measure_time: float,
        comparison_warmup: float,
        comparison_replications: int,
        seed: int,
        comparison_service_laws: Tuple[str, ...],
    ) -> Dict[str, Any]:
        results = run_network_experiments(
            population_values=(5,),
            arrival_rates=None,
            arrival_rate_factors=(1.0,),
            measure_time=comparison_measure_time,
            warmup=comparison_warmup,
            replications=comparison_replications,
            seed=seed,
            service_laws=comparison_service_laws,
        )

        new_context = context.copy()
        new_context["comparison_experiment_results"] = results
        return new_context

    @staticmethod
    def conduct_network_experiments(
        context: Dict[str, Any],
        network_population_values: Tuple[int, ...],
        network_arrival_rates: Tuple[float, ...],
        network_arrival_rate_factors: Tuple[float, ...],
        network_measure_time: float,
        network_warmup: float,
        network_replications: int,
        seed: int,
        network_service_laws: Tuple[str, ...],
    ) -> Dict[str, Any]:
        results = run_network_experiments(
            population_values=network_population_values,
            arrival_rates=network_arrival_rates,
            arrival_rate_factors=network_arrival_rate_factors,
            measure_time=network_measure_time,
            warmup=network_warmup,
            replications=network_replications,
            seed=seed,
            service_laws=network_service_laws,
        )

        new_context = context.copy()
        new_context["network_experiment_results"] = results
        return new_context

    @staticmethod
    def build_network_experiment_tables(
        context: Dict[str, Any],
        network_experiment_results: Dict[str, Any],
    ) -> Dict[str, Any]:
        closed_rows = []
        for law, points in network_experiment_results["closed"].items():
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
        for law, points in network_experiment_results["open"].items():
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
                for law, threshold in network_experiment_results["thresholds"].items()
            ) + ".",
        ])

        new_context = context.copy()
        new_context["network_experiment_tables"] = {
            "closed": closed_rows,
            "open": open_rows,
            "thresholds": network_experiment_results["thresholds"],
        }
        new_context["network_experiment_appendix"] = appendix
        return new_context

    @staticmethod
    def _ordinal_x(raw_xs):
        ticks = sorted({float(x) for x in raw_xs})
        pos_map = {v: i for i, v in enumerate(ticks)}
        return ticks, pos_map

    @staticmethod
    def _apply_ordinal_xticks(ax, ticks, max_labels=12):
        positions = np.arange(len(ticks))
        if len(ticks) > max_labels:
            step = int(np.ceil(len(ticks) / max_labels))
            positions = positions[::step]
            labels = [f"{ticks[i]:g}" for i in positions]
        else:
            labels = [f"{v:g}" for v in ticks]
        ax.set_xticks(positions)
        ax.set_xticklabels(labels, rotation=35, ha="right")

    @staticmethod
    def plot_network_experiments(
        network_experiment_results: Dict[str, Any],
        pics_dir: str,
    ):
        out_dir = Path(pics_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        colors = {"E": "#176b5b", "Er": "#c05a32", "H2": "#3267a8"}

        all_pop = [
            point["population"]
            for points in network_experiment_results["closed"].values()
            for point in points
        ]
        closed_ticks, closed_pos = ReportFiller._ordinal_x(all_pop)

        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        for law, points in network_experiment_results["closed"].items():
            xs = [closed_pos[float(point["population"])] for point in points]
            means = [point["aggregate"]["throughput"]["mean"] for point in points]
            errors = [point["aggregate"]["throughput"]["ci95"] for point in points]
            ax.errorbar(xs, means, yerr=errors, marker="o", capsize=3, color=colors.get(law), label=law)
        ax.axhline(
            network_experiment_results["theory"]["critical_arrival_rate"],
            color="#555555", linestyle="--", label="Теоретическая пропускная способность",
        )
        ax.set(xlabel="Число заявок $M$", ylabel="Производительность $X$, 1/с")
        ReportFiller._apply_ordinal_xticks(ax, closed_ticks)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend()
        fig.tight_layout()
        path = out_dir / "closed_network_throughput.pdf"
        fig.savefig(str(path), format="pdf")
        plt.close(fig)

        all_rates = [
            point["arrival_rate"]
            for points in network_experiment_results["open"].values()
            for point in points
        ]
        open_ticks, open_pos = ReportFiller._ordinal_x(all_rates)
        open_grid = np.arange(len(open_ticks), dtype=float)

        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        for law, points in network_experiment_results["open"].items():
            xs = [open_pos[float(point["arrival_rate"])] for point in points]
            means = [point["aggregate"]["throughput"]["mean"] for point in points]
            errors = [point["aggregate"]["throughput"]["ci95"] for point in points]
            ax.errorbar(xs, means, yerr=errors, marker="o", capsize=3, color=colors.get(law), label=law)
        rates = np.asarray(network_experiment_results["config"]["arrival_rates"], dtype=float)
        rate_positions = np.interp(rates, open_ticks, open_grid)
        ax.plot(rate_positions, rates, color="#555555", linestyle="--", label="$X=\\lambda$")
        crit = float(network_experiment_results["theory"]["critical_arrival_rate"])
        crit_pos = float(np.interp(crit, open_ticks, open_grid))
        ax.axvline(
            crit_pos,
            color="#8d3f32", linestyle=":", label="Теоретическое $\\lambda^*$",
        )
        ax.set(xlabel="Интенсивность $\\lambda$, 1/с", ylabel="Выходная производительность $X$, 1/с")
        ReportFiller._apply_ordinal_xticks(ax, open_ticks)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend()
        fig.tight_layout()
        path = out_dir / "open_network_throughput.pdf"
        fig.savefig(str(path), format="pdf")
        plt.close(fig)

        fig, axes = plt.subplots(2, 2, figsize=(10, 7), sharex=True)
        for node, ax in zip(("1", "2", "3", "4"), axes.flat):
            for law, points in network_experiment_results["open"].items():
                xs = [open_pos[float(point["arrival_rate"])] for point in points]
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
            ReportFiller._apply_ordinal_xticks(ax, open_ticks)
        axes[0, 0].legend()
        fig.tight_layout()
        path = out_dir / "open_network_node_utilization.pdf"
        fig.savefig(str(path), format="pdf")
        plt.close(fig)

        fig, axes = plt.subplots(2, 2, figsize=(10, 7), sharex=True)
        for node, ax in zip(("1", "2", "3", "4"), axes.flat):
            for law, points in network_experiment_results["closed"].items():
                xs = [closed_pos[float(point["population"])] for point in points]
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
            ax.set_xlabel("Число заявок $M$")
            ReportFiller._apply_ordinal_xticks(ax, closed_ticks)
        axes[0, 0].legend()
        fig.tight_layout()
        path = out_dir / "closed_network_node_utilization.pdf"
        fig.savefig(str(path), format="pdf")
        plt.close(fig)

    @staticmethod
    def plot_comparison_experiments(
        comparison_experiment_results: Dict[str, Any],
        pics_dir: str,
    ):
        out_dir = Path(pics_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        closed_data = comparison_experiment_results["closed"]
        open_data = comparison_experiment_results["open"]
        laws = [law for law in closed_data if law in open_data]
        if not laws:
            return

        metrics = [
            ("avg_number_in_queue", "Длина очереди"),
            ("avg_number_in_system", "Число заявок"),
            ("avg_waiting_time", "Время ожидания, с"),
            ("avg_response_time", "Время пребывания, с"),
            ("throughput", "Производительность, 1/с"),
        ]

        x = np.arange(len(laws), dtype=float)
        width = 0.36

        fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.6))
        flat_axes = list(axes.flat)

        for ax, (metric_key, title) in zip(flat_axes, metrics):
            closed_means = [closed_data[law][0]["aggregate"][metric_key]["mean"] for law in laws]
            closed_ci = [closed_data[law][0]["aggregate"][metric_key].get("ci95", 0.0) for law in laws]
            open_means = [open_data[law][0]["aggregate"][metric_key]["mean"] for law in laws]
            open_ci = [open_data[law][0]["aggregate"][metric_key].get("ci95", 0.0) for law in laws]

            ax.bar(
                x - width / 2,
                closed_means,
                width,
                yerr=closed_ci,
                capsize=3,
                color="#176b5b",
                label="ЗСеМО",
            )
            ax.bar(
                x + width / 2,
                open_means,
                width,
                yerr=open_ci,
                capsize=3,
                color="#c05a32",
                label="РСеМО",
            )
            ax.set_title(title)
            ax.set_xticks(x)
            ax.set_xticklabels(laws)
            ax.grid(True, axis="y", linestyle="--", alpha=0.35)

        # Hide unused 6th slot and place a shared legend there
        unused_ax = flat_axes[len(metrics)]
        unused_ax.axis("off")
        handles, labels = flat_axes[0].get_legend_handles_labels()
        unused_ax.legend(handles, labels, loc="center", frameon=True, fontsize=11)

        fig.tight_layout()
        path = out_dir / "comparison_metrics.pdf"
        fig.savefig(str(path), format="pdf")
        plt.close(fig)