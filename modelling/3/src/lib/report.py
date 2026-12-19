import math
from pathlib import Path
import statistics
from typing import Dict, Any, List
from lib.own_gpss import get_gpss_control_results, run_experiments
import matplotlib.pyplot as plt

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
        default_sample_sizes = tuple(
            int(n) for n in context.get("sample_sizes", (1000, 5000, 10000))
        )
        default_replications = int(context.get("replications", 5))
        transient_ids = {1, 2, 3, 4, 5}
        transient_sample_sizes = (500, 1000, 5000, 10000, 50000)
        transient_replications = 3

        warmup = int(context.get("warmup", 0))
        base_seed = int(context.get("seed", 12345))

        # Collect all (n_val, reps) pairs needed across transient and standard variants
        needed_runs = set()
        for n_val in default_sample_sizes:
            needed_runs.add((n_val, default_replications))
        for n_val in transient_sample_sizes:
            needed_runs.add((n_val, transient_replications))

        ordered_runs = sorted(needed_runs, key=lambda pair: (pair[0], pair[1]))
        results_cache: Dict[tuple, Dict[str, Any]] = {}
        for idx, (n_val, reps) in enumerate(ordered_runs):
            results_cache[(n_val, reps)] = run_experiments(
                measure=n_val,
                replications=reps,
                warmup=warmup,
                seed=base_seed + idx * 100000,
                include_snapshots=False,
            )

        sample_ref = results_cache[(default_sample_sizes[0], default_replications)]
        variant_ids = sorted(sample_ref["variants"].keys(), key=int)
        tables = []

        for vid in variant_ids:
            vid_int = int(vid)
            is_transient = vid_int in transient_ids
            sizes_for_vid = transient_sample_sizes if is_transient else default_sample_sizes
            reps_for_vid = transient_replications if is_transient else default_replications

            params = sample_ref["variants"][vid]["params"]
            groups = []
            prev_pi = None
            prev_w = None

            for n_val in sizes_for_vid:
                results = results_cache[(n_val, reps_for_vid)]
                vdata = results["variants"][vid]
                runs = vdata.get("runs", [])[:reps_for_vid]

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
                "id": vid_int,
                "params": params,
                "groups": groups,
            })

        new_context = context.copy()
        new_context["experiment_tables"] = tables
        return new_context

    @staticmethod
    def _group_stats_from_tables(
        experiment_tables: List[Dict[str, Any]],
        variant_ids: List[int],
    ) -> Dict[int, List[Dict[str, Any]]]:
        """Compute per-N aggregated metrics and CIs directly from context['experiment_tables']."""
        tables_by_id = {int(t["id"]): t for t in experiment_tables}
        out: Dict[int, List[Dict[str, Any]]] = {}

        for vid in variant_ids:
            table = tables_by_id.get(vid)
            if not table:
                out[vid] = []
                continue

            params = table["params"]
            series = []

            for group in table.get("groups", []):
                n_val = int(group["N"])
                rows = group.get("rows", [])

                pi_vals = [float(r["pi"]) for r in rows]
                w_vals = [float(r["w"]) for r in rows]
                rho_vals = [float(r["rho"]) for r in rows]
                l_vals = [float(r["l"]) for r in rows]
                # O is % change of w; if present in raw runs or needed as response time, fallback to w
                u_vals = [float(r.get("u", r["w"])) for r in rows]

                n_rep = len(rows)
                pi_mean = statistics.mean(pi_vals) if pi_vals else 0.0
                w_mean = statistics.mean(w_vals) if w_vals else 0.0
                rho_mean = statistics.mean(rho_vals) if rho_vals else 0.0
                l_mean = statistics.mean(l_vals) if l_vals else 0.0
                u_mean = statistics.mean(u_vals) if u_vals else 0.0

                w_std = float(group.get("sigma", statistics.stdev(w_vals) if n_rep > 1 else 0.0))
                w_delta = float(
                    group.get("delta", 1.96 * w_std / math.sqrt(n_rep) if n_rep > 1 else 0.0)
                )
                pi_std = statistics.stdev(pi_vals) if n_rep > 1 else 0.0
                pi_delta = 1.96 * pi_std / math.sqrt(n_rep) if n_rep > 1 else 0.0

                series.append({
                    "id": vid,
                    "N": n_val,
                    "params": params,
                    "rho": rho_mean,
                    "pi": pi_mean,
                    "pi_delta": pi_delta,
                    "w": w_mean,
                    "w_delta": w_delta,
                    "u": u_mean,
                    "l": l_mean,
                })

            out[vid] = series

        return out

    @staticmethod
    def _style_axes(ax, title: str, xlabel: str, ylabel: str) -> None:
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.legend(fontsize=8, loc="best")

    @staticmethod
    def _aggregate_group_point(group: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
        rows = group.get("rows", [])
        n_rows = len(rows)
        rho_mean = statistics.mean(float(r["rho"]) for r in rows) if n_rows else 0.0
        l_mean = statistics.mean(float(r["l"]) for r in rows) if n_rows else 0.0
        w_mean = statistics.mean(float(r["w"]) for r in rows) if n_rows else 0.0
        pi_mean = statistics.mean(float(r["pi"]) for r in rows) if n_rows else 0.0

        if "delta" in group and group["delta"] is not None:
            w_delta = float(group["delta"])
        elif n_rows > 1:
            w_std = statistics.stdev(float(r["w"]) for r in rows)
            w_delta = 1.96 * w_std / math.sqrt(n_rows)
        else:
            w_delta = 0.0

        return {
            "N": int(group["N"]),
            "params": params,
            "rho": rho_mean,
            "l": l_mean,
            "w": w_mean,
            "pi": pi_mean,
            "w_delta": w_delta,
            "sigma": float(group.get("sigma", 0.0) or 0.0),
            "D": group.get("D"),
        }

    @staticmethod
    def plot_experiment_groups(
        context: Dict[str, Any],
        pics_dir: str,
    ) -> Dict[str, str]:
        out_dir = Path(pics_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        experiment_tables = context.get("experiment_tables", [])
        if not experiment_tables:
            raise ValueError("context['experiment_tables'] is empty or missing")

        groups_spec = [
            {
                "key": "group_1_transient_rho",
                "filename": "group_1_rho_transient.pdf",
                "ids": [1, 2, 3, 4, 5],
                "mode": "group1",
            },
            {
                "key": "group_2_input_flow",
                "filename": "group_2_input_flow.pdf",
                "ids": [6, 7, 8, 9, 10, 11],
                "ref_ids": [3, 4, 5],  # поток P (K=3, E=1, a=4.0) при сопоставимой загрузке
                "ref_label": "P (вар. 3–5)",
                "mode": "by_rho_law",
                "law_field": "input",
            },
            {
                "key": "group_3_service_law",
                "filename": "group_3_service_law.pdf",
                "ids": [12, 13, 14, 15, 16, 17],
                "ref_ids": [3, 28, 29],  # закон обслуживания E при сопоставимой загрузке
                "ref_label": "E (вар. 3, 28, 29)",
                "mode": "by_rho_law",
                "law_field": "service",
            },
            {
                "key": "group_4_buffer_capacity",
                "filename": "group_4_buffer_capacity.pdf",
                "ids": [18, 19, 20, 21],
                "ref_ids": [3, 5],  # K=3, E=1, P, E опорные точки при сопоставимой загрузке
                "ref_label": "E=1 (вар. 3, 5)",
                "mode": "buffer",
            },
            {
                "key": "group_5_servers_count",
                "filename": "group_5_servers_count.pdf",
                "ids": [22, 23, 24, 25, 26, 27],
                "ref_ids": [3, 4, 5],  # K=3, E=1, P, E reference points at matching rho
                "ref_label": "K=3 (вар. 3–5)",
                "mode": "servers",
            },
        ]

        all_ids = list(dict.fromkeys(
            vid
            for g in groups_spec
            for vid in (g["ids"] + g.get("ref_ids", []))
        ))
        stats_by_vid = ReportFiller._group_stats_from_tables(experiment_tables, all_ids)
        saved_paths: Dict[str, str] = {}

        plt.rcParams.update({"font.size": 9})

        for spec in groups_spec:
            mode = spec["mode"]

            if mode == "group1":
                fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
                ax_rho, ax_l, ax_w = axes

                table_by_id = {
                    int(t["id"]): t for t in experiment_tables if int(t["id"]) in spec["ids"]
                }
                vids = [vid for vid in spec["ids"] if vid in table_by_id]
                xs = list(range(len(vids)))
                labels = []
                series_by_n: Dict[int, List[Dict[str, Any]]] = {}

                for vid in vids:
                    t = table_by_id[vid]
                    params = t.get("params", {})
                    labels.append(f"v{vid}\n(a={params.get('a')}, b={params.get('b')})")
                    for grp in t.get("groups", []):
                        pt = ReportFiller._aggregate_group_point(grp, params)
                        series_by_n.setdefault(pt["N"], []).append(pt)

                markers = ["o", "s", "^", "d", "P"]
                for idx, n_val in enumerate(sorted(series_by_n)):
                    pts = series_by_n[n_val]
                    marker = markers[idx % len(markers)]
                    lbl = f"N={n_val}"
                    ax_rho.plot(xs, [p["rho"] for p in pts], marker=marker, label=lbl)
                    ax_l.plot(xs, [p["l"] for p in pts], marker=marker, label=lbl)
                    ax_w.errorbar(
                        xs,
                        [p["w"] for p in pts],
                        yerr=[p["w_delta"] for p in pts],
                        marker=marker,
                        capsize=3,
                        label=lbl,
                    )

                for ax, title, ylabel in (
                    (ax_rho, "Фактическая загрузка $\\rho$", "$\\rho$"),
                    (ax_l, "Средняя длина очереди $l$", "$l$"),
                    (ax_w, "Время ожидания $w$ (±95% ДИ)", "$w$"),
                ):
                    ReportFiller._style_axes(ax, title, "Вариант", ylabel)
                    ax.set_xticks(xs)
                    ax.set_xticklabels(labels, fontsize=8)
                    ax.legend()

            elif mode == "by_rho_law":
                law_field = spec["law_field"]
                fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
                ax_w, ax_l, ax_pi = axes

                by_law: Dict[str, List[Dict[str, Any]]] = {}
                for vid in spec["ids"]:
                    series = stats_by_vid.get(vid, [])
                    if not series:
                        continue
                    pt = series[-1]
                    law = pt["params"][law_field]
                    by_law.setdefault(law, []).append(pt)

                for law, pts in sorted(by_law.items()):
                    pts = sorted(pts, key=lambda d: d["rho"])
                    rhos = [d["rho"] for d in pts]
                    ax_w.errorbar(rhos, [d["w"] for d in pts], yerr=[d["w_delta"] for d in pts], marker="o", capsize=3, label=law)
                    ax_l.plot(rhos, [d["l"] for d in pts], marker="s", label=law)
                    ax_pi.errorbar(rhos, [d["pi"] for d in pts], yerr=[d["pi_delta"] for d in pts], marker="^", capsize=3, label=law)

                ref_pts = [
                    stats_by_vid[vid][-1]
                    for vid in spec.get("ref_ids", [])
                    if stats_by_vid.get(vid)
                ]
                if ref_pts:
                    ref_pts = sorted(ref_pts, key=lambda d: d["rho"])
                    ref_rhos = [d["rho"] for d in ref_pts]
                    ref_label = spec.get("ref_label", "ref")
                    ax_w.errorbar(
                        ref_rhos,
                        [d["w"] for d in ref_pts],
                        yerr=[d["w_delta"] for d in ref_pts],
                        marker="D",
                        linestyle="--",
                        capsize=3,
                        label=ref_label,
                    )
                    ax_l.plot(
                        ref_rhos,
                        [d["l"] for d in ref_pts],
                        marker="D",
                        linestyle="--",
                        label=ref_label,
                    )
                    ax_pi.errorbar(
                        ref_rhos,
                        [d["pi"] for d in ref_pts],
                        yerr=[d["pi_delta"] for d in ref_pts],
                        marker="D",
                        linestyle="--",
                        capsize=3,
                        label=ref_label,
                    )

                ReportFiller._style_axes(ax_w, "Среднее время ожидания $w$ (±95% ДИ)", "$\\rho$", "$w$")
                ReportFiller._style_axes(ax_l, "Средняя длина очереди $l$", "$\\rho$", "$l$")
                ReportFiller._style_axes(ax_pi, "Вероятность потерь $\\pi$ (±95% ДИ)", "$\\rho$", "$\\pi$")

            elif mode == "buffer":
                fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
                ax_w, ax_l, ax_pi = axes

                by_cap: Dict[int, List[Dict[str, Any]]] = {}
                for vid in spec["ids"]:
                    series = stats_by_vid.get(vid, [])
                    if not series:
                        continue
                    pt = series[-1]
                    cap = int(pt["params"]["E"])
                    by_cap.setdefault(cap, []).append(pt)

                for cap, pts in sorted(by_cap.items()):
                    pts = sorted(pts, key=lambda d: d["rho"])
                    rhos = [d["rho"] for d in pts]
                    ax_w.errorbar(rhos, [d["w"] for d in pts], yerr=[d["w_delta"] for d in pts], marker="o", capsize=3, label=f"E={cap}")
                    ax_l.plot(rhos, [d["l"] for d in pts], marker="s", label=f"E={cap}")
                    ax_pi.errorbar(rhos, [d["pi"] for d in pts], yerr=[d["pi_delta"] for d in pts], marker="^", capsize=3, label=f"E={cap}")

                ref_pts = [
                    stats_by_vid[vid][-1]
                    for vid in spec.get("ref_ids", [])
                    if stats_by_vid.get(vid)
                ]
                if ref_pts:
                    ref_pts = sorted(ref_pts, key=lambda d: d["rho"])
                    ref_rhos = [d["rho"] for d in ref_pts]
                    ref_label = spec.get("ref_label", "E=1 (ref)")
                    ax_w.errorbar(
                        ref_rhos,
                        [d["w"] for d in ref_pts],
                        yerr=[d["w_delta"] for d in ref_pts],
                        marker="D",
                        linestyle="--",
                        capsize=3,
                        label=ref_label,
                    )
                    ax_l.plot(
                        ref_rhos,
                        [d["l"] for d in ref_pts],
                        marker="D",
                        linestyle="--",
                        label=ref_label,
                    )
                    ax_pi.errorbar(
                        ref_rhos,
                        [d["pi"] for d in ref_pts],
                        yerr=[d["pi_delta"] for d in ref_pts],
                        marker="D",
                        linestyle="--",
                        capsize=3,
                        label=ref_label,
                    )

                ReportFiller._style_axes(ax_w, "Время ожидания $w$ по ёмкости $E$", "$\\rho$", "$w$")
                ReportFiller._style_axes(ax_l, "Длина очереди $l$ по ёмкости $E$", "$\\rho$", "$l$")
                ReportFiller._style_axes(ax_pi, "Вероятность потерь $\\pi$ по ёмкости $E$", "$\\rho$", "$\\pi$")

            elif mode == "servers":
                fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
                ax_w, ax_l = axes

                by_k: Dict[int, List[Dict[str, Any]]] = {}
                for vid in spec["ids"]:
                    series = stats_by_vid.get(vid, [])
                    if not series:
                        continue
                    pt = series[-1]
                    k_val = int(pt["params"]["K"])
                    by_k.setdefault(k_val, []).append(pt)

                for k_val, pts in sorted(by_k.items()):
                    pts = sorted(pts, key=lambda d: d["rho"])
                    rhos = [d["rho"] for d in pts]
                    ax_w.errorbar(rhos, [d["w"] for d in pts], yerr=[d["w_delta"] for d in pts], marker="o", capsize=3, label=f"K={k_val}")
                    ax_l.plot(rhos, [d["l"] for d in pts], marker="s", label=f"K={k_val}")

                ref_pts = [
                    stats_by_vid[vid][-1]
                    for vid in spec.get("ref_ids", [])
                    if stats_by_vid.get(vid)
                ]
                if ref_pts:
                    ref_pts = sorted(ref_pts, key=lambda d: d["rho"])
                    ref_rhos = [d["rho"] for d in ref_pts]
                    ref_label = spec.get("ref_label", "K=3 (ref)")
                    ax_w.errorbar(
                        ref_rhos,
                        [d["w"] for d in ref_pts],
                        yerr=[d["w_delta"] for d in ref_pts],
                        marker="D",
                        linestyle="--",
                        capsize=3,
                        label=ref_label,
                    )
                    ax_l.plot(
                        ref_rhos,
                        [d["l"] for d in ref_pts],
                        marker="D",
                        linestyle="--",
                        label=ref_label,
                    )

                ReportFiller._style_axes(ax_w, "Время ожидания $w$ по числу приборов $K$", "$\\rho$", "$w$")
                ReportFiller._style_axes(ax_l, "Длина очереди $l$ по числу приборов $K$", "$\\rho$", "$l$")

            fig.tight_layout(rect=[0, 0, 1, 0.94])

            pdf_path = out_dir / spec["filename"]
            fig.savefig(pdf_path, format="pdf")
            plt.close(fig)
            saved_paths[spec["key"]] = str(pdf_path)

        return saved_paths