"""
gpss_experiments.py

Run all 27 GPSS experiment variants using martendo/gpss.py.
Results are returned as a dictionary and are not written to disk.
"""

import argparse
import math
import re
import json
import statistics
from pathlib import Path

import sys
from typing import Any, Dict
sys.path.insert(0, "/opt/gpss.py")

from gpss.parser import Parser
from gpss.simulation import Simulation


# ---------------------------------------------------------------------------
# Global settings
# ---------------------------------------------------------------------------

SCALE = 1000          # time scale: 1.0 -> 1000 integer ticks
FUNC_POINTS = 100     # number of points in each discrete approximation
TRACE_PATH = Path(__file__).resolve().parents[2] / ".devcontainer" / "gpss" / "trace.txt"

# Experiment plan from the table.
# input laws:  P = Poisson/exponential, T = trace/deterministic,
#              A = approximating flow (Erlang-2 here)
# service laws: E = exponential, Er = Erlang-2, H = hyperexponential CV=1.5
VARIANTS = [
    # id, K, E, a, input, b, service
    {"id": 1,  "K": 3, "E": 1,   "a": 2.0,   "input": "P", "b": 0.6,  "service": "E"},
    {"id": 2,  "K": 3, "E": 1,   "a": 2.0,   "input": "P", "b": 1.8,  "service": "E"},
    {"id": 3,  "K": 3, "E": 1,   "a": 4.0,   "input": "P", "b": 6.0,  "service": "E"},
    {"id": 4,  "K": 3, "E": 1,   "a": 4.0,   "input": "P", "b": 8.4,  "service": "E"},
    {"id": 5,  "K": 3, "E": 1,   "a": 4.0,   "input": "P", "b": 10.8, "service": "E"},

    {"id": 6,  "K": 3, "E": 1,   "a": 4.0,   "input": "T", "b": 6.0,  "service": "E"},
    {"id": 7,  "K": 3, "E": 1,   "a": 4.0,   "input": "T", "b": 8.4,  "service": "E"},
    {"id": 8,  "K": 3, "E": 1,   "a": 4.0,   "input": "T", "b": 10.8, "service": "E"},
    {"id": 9,  "K": 3, "E": 1,   "a": 4.0,   "input": "A", "b": 6.0,  "service": "E"},
    {"id": 10, "K": 3, "E": 1,   "a": 4.0,   "input": "A", "b": 8.4,  "service": "E"},
    {"id": 11, "K": 3, "E": 1,   "a": 4.0,   "input": "A", "b": 10.8, "service": "E"},

    {"id": 12, "K": 3, "E": 1,   "a": 4.0,   "input": "P", "b": 6.0,  "service": "Er"},
    {"id": 13, "K": 3, "E": 1,   "a": 2.857, "input": "P", "b": 6.0,  "service": "Er"},
    {"id": 14, "K": 3, "E": 1,   "a": 2.222, "input": "P", "b": 6.0,  "service": "Er"},
    {"id": 15, "K": 3, "E": 1,   "a": 4.0,   "input": "P", "b": 6.0,  "service": "H"},
    {"id": 16, "K": 3, "E": 1,   "a": 2.857, "input": "P", "b": 6.0,  "service": "H"},
    {"id": 17, "K": 3, "E": 1,   "a": 2.222, "input": "P", "b": 6.0,  "service": "H"},

    {"id": 18, "K": 3, "E": 10,  "a": 4.0,   "input": "P", "b": 6.0,  "service": "E"},
    {"id": 19, "K": 3, "E": 100, "a": 4.0,   "input": "P", "b": 6.0,  "service": "E"},
    {"id": 20, "K": 3, "E": 10,  "a": 3.0,   "input": "P", "b": 8.1,  "service": "E"},
    {"id": 21, "K": 3, "E": 100, "a": 3.0,   "input": "P", "b": 8.1,  "service": "E"},

    {"id": 22, "K": 1, "E": 1,   "a": 10.0,  "input": "P", "b": 5.0,  "service": "E"},
    {"id": 23, "K": 1, "E": 1,   "a": 8.571, "input": "P", "b": 6.0,  "service": "E"},
    {"id": 24, "K": 1, "E": 1,   "a": 7.778, "input": "P", "b": 7.0,  "service": "E"},
    {"id": 25, "K": 2, "E": 1,   "a": 5.0,   "input": "P", "b": 5.0,  "service": "E"},
    {"id": 26, "K": 2, "E": 1,   "a": 4.286, "input": "P", "b": 6.0,  "service": "E"},
    {"id": 27, "K": 2, "E": 1,   "a": 3.889, "input": "P", "b": 7.0,  "service": "E"},

    {"id": 28, "K": 3, "E": 1,   "a": 2.857, "input": "P", "b": 6.0,  "service": "E"},
    {"id": 29, "K": 3, "E": 1,   "a": 2.222, "input": "P", "b": 6.0,  "service": "E"},
]


# ---------------------------------------------------------------------------
# Distribution approximation
# ---------------------------------------------------------------------------

def _cdf_for_law(mean_scaled, law):
    m = float(mean_scaled)

    if law == "E":
        return lambda x: 1.0 - math.exp(-x / m)

    if law == "Er":
        theta = m / 2.0
        return lambda x: 1.0 - math.exp(-x / theta) * (1.0 + x / theta)

    if law == "H": # hyperexponential with CV=1.5
        q = 0.1899
        t1 = 2.633 * m
        t2 = 0.617 * m
        return lambda x: (
            q * (1.0 - math.exp(-x / t1))
            + (1.0 - q) * (1.0 - math.exp(-x / t2))
        )

    raise ValueError(f"Unknown law: {law}")


def _bisect_inverse(cdf, target, hi):
    """Invert a monotone CDF by bisection."""
    lo = 0.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if cdf(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def _quantile_points(mean_scaled, law, n=FUNC_POINTS):
    """
    Build discrete FUNCTION points approximating the law.

    The returned list is [(x_i, y_i), ...] where:
      x_i = i/n
      y_i = inverse CDF at midpoint of interval i, rounded to integer.
    """
    cdf = _cdf_for_law(mean_scaled, law)
    hi = max(1.0, float(mean_scaled) * 50.0)
    points = []

    for i in range(1, n + 1):
        q = (i - 0.5) / n
        x = _bisect_inverse(cdf, q, hi)
        y = max(1, int(round(x)))
        points.append((i / n, y))

    return points


def _add_function(lines, name, rn, points):
    lines.append(f"{name} FUNCTION RN{rn},D{len(points)}")
    for x, y in points:
        lines.append(f"{x:.10f},{int(y)}")


def _trace_intervals(target_mean=None, scale=SCALE):
    raw = []
    for line_number, line in enumerate(TRACE_PATH.read_text().splitlines(), start=1):
        value = line.strip()
        if not value:
            continue
        if value.count(",") != 1:
            raise ValueError(f"Invalid trace value at {TRACE_PATH}:{line_number}: {value!r}")
        interval = float(value.replace(",", "."))
        if not math.isfinite(interval) or interval <= 0:
            raise ValueError(f"Trace intervals must be finite and positive at {TRACE_PATH}:{line_number}")
        raw.append(interval)

    if not raw:
        raise ValueError(f"Trace file contains no intervals: {TRACE_PATH}")

    if target_mean is not None:
        mean_raw = statistics.mean(raw)
        factor = float(target_mean) / mean_raw
        raw = [x * factor for x in raw]

    return [max(1, int(round(x * scale))) for x in raw]


def _add_trace_generators(lines, arrival_count, target_mean):
    intervals = _trace_intervals(target_mean=target_mean)
    cycle = sum(intervals)
    first_times = []
    current_time = 0
    for interval in intervals:
        current_time += interval
        first_times.append(current_time)

    for index, first_time in enumerate(first_times):
        if index >= arrival_count:
            break
        count = (arrival_count - index + len(intervals) - 1) // len(intervals)
        lines.append(
            f"TRACE{index:03d} GENERATE {cycle},0,{first_time},{count}"
        )
        lines.append("TRANSFER ,ROUTING,")


# ---------------------------------------------------------------------------
# GPSS model generation
# ---------------------------------------------------------------------------

def _service_laws(k, law):
    if k == 3:
        if law == "E":
            return ["E", "E", "H"]
        if law == "Er":
            return ["Er", "Er", "Er"]
        if law == "H":
            return ["H", "H", "H"]
    return [law] * k


def _build_program(
    variant: Dict[str, Any],
    measure,
    snap,
    warmup=0
):
    k = int(variant["K"])
    cap = int(variant["E"])
    a = float(variant["a"])
    b = float(variant["b"])
    input_law = variant["input"]
    service_law = variant["service"]
    laws = _service_laws(k, service_law)

    a_scaled = int(round(a * SCALE))
    b_scaled = int(round(b * SCALE))

    lines = [f"; variant {variant['id']} generated for gpss.py"]

    # Functions
    if input_law != "T":
        arrival_law = "E" if input_law == "P" else "Er"
        _add_function(
            lines, "Arrival", 20,
            _quantile_points(a_scaled, arrival_law)
        )

    for j, law in enumerate(laws, start=1):
        _add_function(
            lines, f"Srv{j}", 550 + j,
            _quantile_points(b_scaled, law)
        )

    # The finite buffer is before server 2 for K>=2, before server 1 for K=1.
    buffer_server = 2 if k >= 2 else 1
    if cap > 0:
        lines.append(f"BUF{buffer_server} STORAGE {cap}")

    # Arrival stream
    if input_law == "T":
        _add_trace_generators(
            lines, int(measure) + int(warmup), target_mean=a
        )
    else:
        lines.append("GENERATE FN$Arrival")

    # Routing
    if k == 2:
        # 75% -> S1, 25% -> S2
        lines.append("ROUTING TRANSFER .75,S2_ADMIT,S1_ADMIT")
    elif k == 3:
        # 75% -> S1, 25% -> next; then 60% of remaining -> S2, 40% -> S3
        lines.append("ROUTING TRANSFER .75,NEXT1,S1_ADMIT")
        lines.append("NEXT1 TRANSFER .60,S3_ADMIT,S2_ADMIT")
    else:
        lines.append("ROUTING TRANSFER ,S1_ADMIT,")

    # Server admission and service blocks
    for j in range(1, k + 1):
        lines.append(f"S{j}_ADMIT TRANSFER BOTH,S{j}_ENTER,DROP")

        if j == buffer_server and cap > 0:
            lines.append(f"S{j}_ENTER ENTER BUF{j},1")
            lines.append(f"QUEUE Q{j}")
            lines.append(f"SEIZE SRV{j}")
            lines.append(f"DEPART Q{j}")
            lines.append(f"LEAVE BUF{j},1")
            lines.append(f"ADVANCE FN$Srv{j}")
            lines.append(f"RELEASE SRV{j}")
            lines.append("TERMINATE 1")
        else:
            lines.append(f"S{j}_ENTER SEIZE SRV{j}")
            lines.append(f"ADVANCE FN$Srv{j}")
            lines.append(f"RELEASE SRV{j}")
            lines.append("TERMINATE 1")

    lines.append("DROP TERMINATE 1")

    # Optional warm-up with RESET. Default is 0 to avoid boundary effects.
    if warmup and warmup > 0:
        lines.append(f"START {int(warmup)},NP")
        lines.append("RESET")

    lines.append(f"START {int(measure)},NP,{int(snap)}")
    lines.append("END")

    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Running and extracting results
# ---------------------------------------------------------------------------

def _run_model(program, seed):
    parser = Parser()
    parser.parse(program=program)

    if parser.errors:
        msg = "\n".join(str(e) for e in parser.errors)
        raise RuntimeError(f"GPSS parse errors:\n{msg}")

    sim = Simulation()
    sim.RNG_SEED = int(seed)
    sim.run(parser)
    return sim


def _parse_snapshots(reports):
    """
    Parse gpss.py text reports into cumulative utilization snapshots.
    Returns list of (relative_clock, avg_facility_utilization_fraction).
    """
    snapshots = []

    for report in reports:
        m = re.search(r"Relative Clock:\s*([0-9.]+)", report)
        if not m:
            continue

        clock = float(m.group(1)) / SCALE

        # Only facility utilizations, not storage utilizations.
        if "Facilities:" in report:
            facility_part = report.split("Facilities:", 1)[1]
            facility_part = facility_part.split("Queues:", 1)[0]
        else:
            facility_part = report

        utils = [
            float(x) / 100.0
            for x in re.findall(r"Avg\. utilization:\s*([0-9.]+)%", facility_part)
        ]
        if not utils:
            continue

        snapshots.append((clock, sum(utils) / len(utils)))

    return snapshots


def _interval_utilization(snapshots):
    """
    Convert cumulative utilization snapshots into interval utilization.
    """
    out = []
    prev_t = 0.0
    prev_u = 0.0

    for t, u in snapshots:
        if t > prev_t:
            interval_u = (u * t - prev_u * prev_t) / (t - prev_t)
            out.append((t, interval_u))
        prev_t = t
        prev_u = u

    return out


def _estimate_transient(interval_snapshots, tol_abs=0.02, tol_frac=0.05):
    """
    Heuristic: first time after which interval utilization stays close
    to its tail average.
    """
    if len(interval_snapshots) < 4:
        return None

    clocks = [t for t, _ in interval_snapshots]
    vals = [u for _, u in interval_snapshots]

    tail_len = max(3, len(vals) // 5)
    final = statistics.mean(vals[-tail_len:])
    tolerance = max(tol_abs, abs(final) * tol_frac)

    last_bad = -1
    for i, value in enumerate(vals):
        if abs(value - final) > tolerance:
            last_bad = i

    if last_bad < 0:
        return clocks[0]
    if last_bad + 1 < len(clocks):
        return clocks[last_bad + 1]
    return clocks[-1]


def _metrics_from_sim(sim, measure_n, include_snapshots=False):
    facilities = list(sim.facilities.values())
    queues = list(sim.queues.values())
    storages = list(sim.storages.values())

    served = sum(int(f.entries) for f in facilities)
    total = int(measure_n)
    dropped = max(total - served, 0)
    loss_probability = dropped / total if total > 0 else 0.0

    utilizations = [f.average_utilization for f in facilities]
    avg_utilization = (
        sum(utilizations) / len(utilizations) if utilizations else 0.0
    )

    total_busy_time = sum(f.utilization for f in facilities)
    avg_service_time = (
        total_busy_time / served / SCALE if served > 0 else 0.0
    )

    total_wait_time = sum(q.utilization for q in queues)
    avg_waiting_time = (
        total_wait_time / served / SCALE if served > 0 else 0.0
    )

    avg_response_time = avg_service_time + avg_waiting_time

    avg_number_in_system = (
        sum(utilizations)
        + sum(q.average_content for q in queues)
    )

    measurement_time = sim.rel_time / SCALE
    throughput = served / measurement_time if measurement_time > 0 else 0.0
    max_queue = max((q.max_content for q in queues), default=0)

    snapshots = _parse_snapshots(sim.reports)
    interval_snaps = _interval_utilization(snapshots)
    transient_time = _estimate_transient(interval_snaps)

    facility_stats = {}
    for f in facilities:
        facility_stats[f.name] = {
            "avg_utilization": f.average_utilization,
            "entries": int(f.entries),
            "avg_service_time": (
                f.average_time / SCALE if f.average_time >= 0 else None
            ),
        }

    buffer_stats = {}
    for s in storages:
        buffer_stats[s.name] = {
            "capacity": int(s.capacity),
            "avg_content": s.average_content,
            "avg_time_in_buffer": (
                s.average_time / SCALE if s.average_time >= 0 else None
            ),
            "entries": int(s.entries),
            "max_content": int(s.max_content),
            "avg_utilization": s.average_utilization,
        }

    queue_stats = {}
    for q in queues:
        queue_stats[q.name] = {
            "max_content": int(q.max_content),
            "avg_content": q.average_content,
            "avg_waiting_time": (
                q.average_time / SCALE if q.average_time >= 0 else None
            ),
            "entries": int(q.entries),
        }

    result = {
        "served": int(served),
        "dropped": int(dropped),
        "completed": int(total),
        "loss_probability": loss_probability,
        "avg_utilization": avg_utilization,
        "min_utilization": min(utilizations) if utilizations else 0.0,
        "max_utilization": max(utilizations) if utilizations else 0.0,
        "avg_service_time": avg_service_time,
        "avg_waiting_time": avg_waiting_time,
        "avg_response_time": avg_response_time,
        "avg_number_in_system": avg_number_in_system,
        "max_queue": max_queue,
        "throughput": throughput,
        "measurement_time": measurement_time,
        "transient_time": transient_time,
        "facility_stats": facility_stats,
        "buffer_stats": buffer_stats,
        "queue_stats": queue_stats,
    }

    if include_snapshots:
        result["snapshots"] = [
            {"time": t, "avg_utilization": u} for t, u in snapshots
        ]
        result["interval_utilization"] = [
            {"time": t, "interval_avg_utilization": u}
            for t, u in interval_snaps
        ]

    return result


def _aggregate_runs(runs):
    keys = [
        "served",
        "dropped",
        "completed",
        "loss_probability",
        "avg_utilization",
        "avg_service_time",
        "avg_waiting_time",
        "avg_response_time",
        "avg_number_in_system",
        "max_queue",
        "throughput",
        "measurement_time",
        "transient_time",
    ]

    aggregate = {}

    for key in keys:
        values = []
        for run in runs:
            value = run.get(key)
            if isinstance(value, (int, float)) and value is not None:
                values.append(float(value))

        if not values:
            continue

        aggregate[key] = {
            "mean": statistics.mean(values),
            "std": statistics.pstdev(values) if len(values) > 1 else 0.0,
            "min": min(values),
            "max": max(values),
            "n": len(values),
        }

    return aggregate


def run_control_run(measure=100000, snap=None, warmup=0, replications=1, seed=475878):
    """Run the original three-server system and return report comparison metrics."""
    if snap is None:
        snap = max(1, int(measure) // 40)

    variant = {
        "id": 0,
        "K": 3,
        "E": 1,
        "a": 1.0 / 0.6,
        "input": "P",
        "b": 10.0,
        "service": "E",
    }
    routing = (0.75, 0.15, 0.10)
    runs = []

    program = _build_program(variant, measure, snap, warmup)
    for replication in range(int(replications)):
        run_seed = int(seed) + replication
        sim = _run_model(program, run_seed)
        runs.append(_metrics_from_sim(sim, measure_n=measure))

    per_server = []
    for server_index, routing_probability in enumerate(routing, start=1):
        server_name = f"SRV{server_index}"
        queue_name = f"Q{server_index}"
        samples = [run["facility_stats"][server_name] for run in runs]
        utilization = statistics.mean(sample["avg_utilization"] for sample in samples)
        queue_length = statistics.mean(
            run["queue_stats"].get(queue_name, {}).get("avg_content", 0.0)
            for run in runs
        )
        throughput = statistics.mean(
            sample["entries"] / run["measurement_time"]
            if run["measurement_time"] > 0 else 0.0
            for sample, run in zip(samples, runs)
        )
        waiting_time = queue_length / throughput if throughput > 0 else 0.0
        service_time = statistics.mean(
            sample["avg_service_time"] or 0.0 for sample in samples
        )

        per_server.append({
            "offered_load": 0.6 * routing_probability * variant["b"],
            "utilization": utilization,
            "queue_length": queue_length,
            "number_in_system": utilization + queue_length,
            "waiting_time": waiting_time,
            "time_in_system": service_time + waiting_time,
            "throughput": throughput,
        })

    mean_utilization = statistics.mean(
        server["utilization"] for server in per_server
    )
    total_queue_length = sum(server["queue_length"] for server in per_server)
    total_throughput = sum(server["throughput"] for server in per_server)
    total_waiting_time = (
        total_queue_length / total_throughput if total_throughput > 0 else 0.0
    )
    mean_service_time = statistics.mean(run["avg_service_time"] for run in runs)

    routing = (0.75, 0.15, 0.10)
    for i, p in enumerate(routing, start=1):
        srv = f"SRV{i}"
        routed = measure * p
        served_i = statistics.mean(
            run["facility_stats"][srv]["entries"] for run in runs
        )
        dropped_i = max(routed - served_i, 0)
        loss_i = dropped_i / routed if routed > 0 else 0.0
        per_server[i - 1]["loss_probability"] = loss_i

    return {
        "config": {
            "arrival_rate": 0.6,
            "routing": list(routing),
            "service_time_mean": variant["b"],
            "service_laws": _service_laws(3, "E"),
            "queue_capacity": 1,
            "measure": int(measure),
            "warmup": int(warmup),
            "replications": int(replications),
            "seed": int(seed),
        },
        "servers": per_server,
        "system": {
            "offered_load": sum(server["offered_load"] for server in per_server),
            "mean_utilization": mean_utilization,
            "queue_length": total_queue_length,
            "number_in_system": sum(
                server["utilization"] for server in per_server
            ) + total_queue_length,
            "waiting_time": total_waiting_time,
            "time_in_system": mean_service_time + total_waiting_time,
            "loss_probability": statistics.mean(
                run["loss_probability"] for run in runs
            ),
            "throughput": total_throughput,
        },
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def run_experiments(
    measure=10000,
    snap=None,
    warmup=0,
    replications=1,
    seed=12345,
    include_snapshots=False,
):
    if snap is None:
        snap = max(1, int(measure) // 40)

    results = {
        "config": {
            "measure": int(measure),
            "snap": int(snap),
            "warmup": int(warmup),
            "replications": int(replications),
            "seed": int(seed),
            "time_scale": SCALE,
            "function_points": FUNC_POINTS,
        },
        "assumptions": {
            "routing": "K=3: 0.75/0.15/0.10; K=2: 0.75/0.25; K=1: all to S1",
            "buffer_server": "server 2 for K>=2, server 1 for K=1",
            "T_input": "trace-driven interarrival intervals repeated cyclically",
            "A_input": "Erlang-2 approximation",
            "Er_service": "Erlang-2",
            "H_service": "hyperexponential CV=1.5, balanced means",
            "K3_E_service": "first two exponential, third hyperexponential",
        },
        "variants": {},
    }

    for variant in VARIANTS:
        vid = str(variant["id"])
        runs = []

        program = _build_program(
            variant,
            measure=measure,
            snap=snap,
            warmup=warmup,
        )

        for rep in range(int(replications)):
            sim = _run_model(program, seed + variant["id"] * 1000 + rep)
            metrics = _metrics_from_sim(
                sim,
                measure_n=measure,
                include_snapshots=include_snapshots,
            )
            metrics["replication"] = rep
            metrics["seed"] = seed + variant["id"] * 1000 + rep
            runs.append(metrics)

        results["variants"][vid] = {
            "params": dict(variant),
            "service_laws": _service_laws(
                int(variant["K"]), variant["service"]
            ),
            "runs": runs,
            "aggregate": _aggregate_runs(runs),
        }

    return results


def get_gpss_control_results(
    measure=100000, snap=None, warmup=0, replications=1, seed=475878,
):
    """
    Run the control experiment and return a flat dict in the same
    {metric: [П1, П2, П3, Σ]} shape as WINMARK_REFERENCE.
    """
    result = run_control_run(
        measure=measure, snap=snap, warmup=warmup,
        replications=replications, seed=seed,
    )
    servers = result["servers"]
    system  = result["system"]
    col = lambda key: [s[key] for s in servers]
    return {
        'A':       col("offered_load")     + [system["offered_load"]],
        'rho':     col("utilization")      + [system["mean_utilization"]],
        'l':       col("queue_length")     + [system["queue_length"]],
        'm':       col("number_in_system") + [system["number_in_system"]],
        'w':       col("waiting_time")     + [system["waiting_time"]],
        'u':       col("time_in_system")   + [system["time_in_system"]],
        'pi':      col("loss_probability") + [system["loss_probability"]],
        'lambdap': col("throughput")       + [system["throughput"]],
    }

if __name__ == "__main__":
    argument_parser = argparse.ArgumentParser(description="Run GPSS experiments.")
    arguments = argument_parser.parse_args()

    result = run_experiments(
        measure=10000,
        replications=1,
        warmup=0,
        include_snapshots=False,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))