import math
import statistics

import sys
sys.path.insert(0, "/opt/gpss.py")

from gpss.parser import Parser
from gpss.simulation import Simulation


SCALE = 1000          # time scale: 1.0 -> 1000 integer ticks
FUNC_POINTS = 100     # number of points in each discrete approximation

def _cdf_for_law(mean_scaled, law):
    m = float(mean_scaled)

    if law == "E":
        return lambda x: 1.0 - math.exp(-x / m)

    if law == "Er":
        theta = m / 2.0
        return lambda x: 1.0 - math.exp(-x / theta) * (1.0 + x / theta)

    if law == "H2":
        q = (1.0 - math.sqrt(3.0 / 5.0)) / 2.0
        t1 = m / (2.0 * q)
        t2 = m / (2.0 * (1.0 - q))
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


NETWORK_CAPACITIES = {"1": 2, "2": 1, "3": 2, "4": 1}
NETWORK_SERVICE_MEANS = {"1": 1.0, "2": 10.0, "3": 4.5, "4": 20.0}
NETWORK_ROUTING = {
    "p10": 0.1,
    "p12": 0.3,
    "p13": 0.3,
    "p14": 1.0 - 0.1 - 0.3 - 0.3,
}
NETWORK_VISIT_RATIOS = {"1": 1.0, "2": 0.3, "3": 0.3, "4": 0.9}
NETWORK_SERVICE_LAWS = ("E", "Er", "H2")


def _build_network_program(
    network_type,
    measure_time,
    warmup,
    service_law,
    population=None,
    arrival_rate=None,
):
    if network_type not in ("closed", "open"):
        raise ValueError("network_type must be 'closed' or 'open'")
    if service_law not in NETWORK_SERVICE_LAWS:
        raise ValueError(f"Unknown network service law: {service_law}")
    if network_type == "closed" and (population is None or int(population) < 1):
        raise ValueError("closed network population must be a positive integer")
    if network_type == "open" and (arrival_rate is None or float(arrival_rate) <= 0):
        raise ValueError("open network arrival_rate must be positive")

    measure_ticks = max(1, int(round(float(measure_time) * SCALE)))
    warmup_ticks = max(0, int(round(float(warmup) * SCALE)))
    phase_start = max(1, warmup_ticks)
    laws = {node: (service_law if node == "2" else "E") for node in NETWORK_CAPACITIES}
    lines = [f"; {network_type} four-node network, node 2 service law {service_law}"]

    if network_type == "open":
        interarrival_mean = int(round(SCALE / float(arrival_rate or 0.0)))
        _add_function(
            lines, "Arrival", 20,
            _quantile_points(interarrival_mean, "E"),
        )

    for node, capacity in NETWORK_CAPACITIES.items():
        lines.append(f"ST{node} STORAGE {capacity}")
        service_law_for_node = laws[node]
        _add_function(
            lines, f"Srv{node}", 550 + int(node),
            _quantile_points(
                int(round(NETWORK_SERVICE_MEANS[node] * SCALE)),
                service_law_for_node,
            ),
        )

    if network_type == "closed":
            lines.append(f"GENERATE 0,,,{int(population or 0)}")
    else:
        lines.extend([
            "GENERATE FN$Arrival",
            "SOURCE_COUNT QUEUE QIN",
            "DEPART QIN",
            "TRANSFER ,S1_ADMIT",
        ])

    for node in NETWORK_CAPACITIES:
        lines.extend([
            f"S{node}_ADMIT QUEUE Q{node}",
            f"S{node}_ENTER ENTER ST{node},1",
            f"DEPART Q{node}",
            f"ADVANCE FN$Srv{node}",
            f"LEAVE ST{node},1",
        ])
        if node == "1":
            if network_type == "closed":
                lines.extend([
                    "THROUGHPUT_COUNT QUEUE QOUT",
                    "DEPART QOUT",
                ])
            if network_type == "closed":
                lines.append("N1_ROUTE TRANSFER .1,NEXT12,S1_ADMIT")
            else:
                lines.append("N1_ROUTE TRANSFER .1,NEXT12,DROP")
            lines.extend([
                "NEXT12 TRANSFER .3333333333,NEXT13,S2_ADMIT",
                "NEXT13 TRANSFER .5,S4_ADMIT,S3_ADMIT",
            ])
        elif node in ("2", "3"):
            lines.append("TRANSFER ,S4_ADMIT")
        elif network_type == "closed":
            lines.append("TRANSFER ,S1_ADMIT")
        else:
            lines.extend([
                "OUTPUT_COUNT QUEUE QOUT",
                "DEPART QOUT",
                "TERMINATE 0",
            ])

    if network_type == "closed":
        lines.extend([
            "DROP TRANSFER ,S1_ADMIT",
        ])
    else:
        lines.extend([
            "DROP QUEUE QOUT",
            "DEPART QOUT",
            "TERMINATE 0",
        ])

    lines.extend([
        f"WARMUP_TIMER GENERATE 0,,{phase_start},1",
        "TERMINATE 1",
        f"MEASURE_TIMER GENERATE 0,,{phase_start + measure_ticks},1",
        "TERMINATE 1",
        "START 1,NP",
        "RESET",
        "START 1,NP",
        "END",
    ])
    return "\n".join(lines) + "\n"


def _network_metrics_from_sim(sim, network_type, population=None):
    elapsed_ticks = max(1, sim.rel_time)
    elapsed = elapsed_ticks / SCALE
    nodes = {}
    queues = {}
    total_service_ticks = 0
    total_service_entries = 0
    total_waiting_ticks = 0
    total_waiting_entries = 0

    for node, storage in sim.storages.items():
        busy_ticks = storage.utilization + (sim.time - storage.last_change) * storage.content
        queue = sim.queues[f"Q{node}"]
        queue_ticks = queue.utilization + (sim.time - queue.last_change) * queue.content
        total_service_ticks += busy_ticks
        total_service_entries += storage.entries
        total_waiting_ticks += queue_ticks
        total_waiting_entries += queue.entries
        nodes[node.removeprefix("ST")] = {
            "capacity": int(storage.capacity),
            "entries": int(storage.entries),
            "avg_utilization": busy_ticks / (elapsed_ticks * storage.capacity),
            "avg_busy_servers": busy_ticks / elapsed_ticks,
            "avg_service_time": (
                busy_ticks / storage.entries / SCALE if storage.entries else 0.0
            ),
            "avg_number_in_service": busy_ticks / elapsed_ticks,
        }
        queues[queue.name] = {
            "entries": int(queue.entries),
            "max_content": int(queue.max_content),
            "avg_content": queue_ticks / elapsed_ticks,
            "avg_waiting_time": (
                queue_ticks / queue.entries / SCALE if queue.entries else 0.0
            ),
        }

    closed_population = int(population or 0)
    arrivals = int(sim.queues["QIN"].entries) if network_type == "open" else closed_population
    completed = int(sim.queues["QOUT"].entries)
    throughput = completed / elapsed if elapsed > 0 else 0.0
    average_utilization = statistics.mean(
        node["avg_utilization"] for node in nodes.values()
    )
    queue_length = sum(queue["avg_content"] for queue in queues.values())
    number_in_system = sum(node["avg_number_in_service"] for node in nodes.values()) + queue_length
    avg_service_time = (
        total_service_ticks / total_service_entries / SCALE if total_service_entries else 0.0
    )
    avg_waiting_time = (
        total_waiting_ticks / total_waiting_entries / SCALE if total_waiting_entries else 0.0
    )

    return {
        "network_type": network_type,
        "population": closed_population if network_type == "closed" else None,
        "arrival_rate": arrivals / elapsed if network_type == "open" and elapsed else None,
        "arrivals": arrivals,
        "completed": completed,
        "in_flight": max(arrivals - completed, 0) if network_type == "open" else closed_population,
        "throughput": throughput,
        "measurement_time": elapsed,
        "avg_utilization": average_utilization,
        "max_utilization": max((node["avg_utilization"] for node in nodes.values()), default=0.0),
        "avg_service_time": avg_service_time,
        "avg_waiting_time": avg_waiting_time,
        "avg_response_time": number_in_system / throughput if throughput > 0 else 0.0,
        "avg_number_in_queue": queue_length,
        "avg_number_in_system": number_in_system,
        "max_queue": max((q["max_content"] for q in queues.values()), default=0),
        "node_stats": nodes,
        "queue_stats": queues,
    }


def _run_network_case(
    network_type,
    measure_time,
    warmup,
    service_law,
    seed,
    population=None,
    arrival_rate=None,
):
    program = _build_network_program(
        network_type=network_type,
        measure_time=measure_time,
        warmup=warmup,
        service_law=service_law,
        population=population,
        arrival_rate=arrival_rate,
    )
    sim = _run_model(program, seed)
    metrics = _network_metrics_from_sim(
        sim,
        network_type=network_type,
        population=population,
    )
    metrics["seed"] = int(seed)
    return metrics


def _network_metric_summary(values):
    if not values:
        return {"mean": 0.0, "std": 0.0, "ci95": 0.0, "min": 0.0, "max": 0.0, "n": 0}
    mean = statistics.mean(values)
    std = statistics.stdev(values) if len(values) > 1 else 0.0
    return {
        "mean": mean,
        "std": std,
        "ci95": 1.96 * std / math.sqrt(len(values)) if len(values) > 1 else 0.0,
        "min": min(values),
        "max": max(values),
        "n": len(values),
    }


def _summarize_network_runs(runs):
    scalar_metrics = (
        "arrivals", "completed", "in_flight", "arrival_rate", "throughput",
        "measurement_time", "avg_utilization", "max_utilization", "avg_service_time",
        "avg_waiting_time", "avg_response_time", "avg_number_in_queue",
        "avg_number_in_system", "max_queue",
    )
    aggregate = {
        metric: _network_metric_summary([
            float(run[metric]) for run in runs if run.get(metric) is not None
        ])
        for metric in scalar_metrics
    }
    aggregate["node_stats"] = {}
    aggregate["queue_stats"] = {}

    node_names = sorted({name for run in runs for name in run["node_stats"]}, key=int)
    for node in node_names:
        metrics = sorted({
            metric for run in runs for metric in run["node_stats"].get(node, {})
        })
        aggregate["node_stats"][node] = {
            metric: _network_metric_summary([
                float(run["node_stats"][node][metric])
                for run in runs if node in run["node_stats"]
            ])
            for metric in metrics
        }

    queue_names = sorted({name for run in runs for name in run["queue_stats"]})
    for queue in queue_names:
        metrics = sorted({
            metric for run in runs for metric in run["queue_stats"].get(queue, {})
        })
        aggregate["queue_stats"][queue] = {
            metric: _network_metric_summary([
                float(run["queue_stats"][queue][metric])
                for run in runs if queue in run["queue_stats"]
            ])
            for metric in metrics
        }
    return aggregate


def _estimate_critical_population(points, relative_tolerance=0.03, tail_points=3):
    if len(points) < tail_points:
        return None
    tail = points[-tail_points:]
    asymptotic = statistics.mean(point["aggregate"]["throughput"]["mean"] for point in tail)
    if asymptotic <= 0:
        return None
    for index, point in enumerate(points):
        later = points[index:]
        if all(
            abs(item["aggregate"]["throughput"]["mean"] - asymptotic)
            <= relative_tolerance * asymptotic
            for item in later
        ):
            return {
                "population": int(point["population"]),
                "throughput_reference": asymptotic,
                "relative_tolerance": relative_tolerance,
            }
    return None


def run_network_experiments(
    population_values=(1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50),
    arrival_rates=None,
    arrival_rate_factors=(0.25, 0.5, 0.75, 0.9, 0.98, 1.0, 1.02, 1.1, 1.25),
    measure_time: float = 20000.0,
    warmup: float = 2000.0,
    replications=5,
    seed=475878,
    service_laws=NETWORK_SERVICE_LAWS,
):
    """Run population and input-rate sweeps for the four-node closed/open network."""
    populations = tuple(sorted({int(value) for value in population_values}))
    if not populations or populations[0] < 1:
        raise ValueError("population_values must contain positive integers")
    if int(replications) < 1:
        raise ValueError("replications must be at least one")
    if float(measure_time) <= 0 or float(warmup) < 0:
        raise ValueError("measure_time must be positive and warmup nonnegative")

    critical_rate = min(
        NETWORK_CAPACITIES[node] / (NETWORK_VISIT_RATIOS[node] * NETWORK_SERVICE_MEANS[node])
        for node in NETWORK_CAPACITIES
    )
    rates = (
        tuple(sorted({float(value) for value in arrival_rates}))
        if arrival_rates is not None
        else tuple(sorted({critical_rate * float(factor) for factor in arrival_rate_factors}))
    )
    if not rates or rates[0] <= 0:
        raise ValueError("arrival rates must be positive")

    results = {
        "config": {
            "population_values": list(populations),
            "arrival_rates": list(rates),
            "arrival_rate_factors": list(arrival_rate_factors),
            "measure_time": float(measure_time),
            "warmup": float(warmup),
            "replications": int(replications),
            "seed": int(seed),
            "time_scale": SCALE,
            "function_points": FUNC_POINTS,
            "critical_population_tolerance": 0.03,
        },
        "assumptions": {
            "routing": dict(NETWORK_ROUTING),
            "unlabelled_probability": "p14 is the complement; p14=0.3",
            "closed_p10": "immediate return from node 1 to node 1 via node 0",
            "open_p10": "exit from node 1 to the sink",
            "single_successor_routes": "nodes 2 and 3 route to node 4; closed node 4 routes to node 1; open node 4 exits",
            "service_means": dict(NETWORK_SERVICE_MEANS),
            "server_counts": dict(NETWORK_CAPACITIES),
            "node2_service_laws": {
                "E": "exponential",
                "Er": "Erlang-2",
                "H2": "hyperexponential with CV=2",
            },
            "confidence_interval": "normal 95% interval across independent replications",
        },
        "theory": {
            "visit_ratios_per_external_arrival": dict(NETWORK_VISIT_RATIOS),
            "node_capacity_rates": {
                node: NETWORK_CAPACITIES[node] / (
                    NETWORK_VISIT_RATIOS[node] * NETWORK_SERVICE_MEANS[node]
                )
                for node in NETWORK_CAPACITIES
            },
            "critical_arrival_rate": critical_rate,
            "bottleneck_node": min(
                NETWORK_CAPACITIES,
                key=lambda node: NETWORK_CAPACITIES[node] / (
                    NETWORK_VISIT_RATIOS[node] * NETWORK_SERVICE_MEANS[node]
                ),
            ),
        },
        "closed": {},
        "open": {},
        "thresholds": {},
    }

    run_index = 0
    for law in service_laws:
        closed_points = []
        for population in populations:
            runs = []
            for replication in range(int(replications)):
                run_seed = int(seed) + run_index * 1000 + replication
                runs.append(_run_network_case(
                    "closed", measure_time, warmup, law, run_seed,
                    population=population,
                ))
            run_index += 1
            closed_points.append({
                "population": population,
                "service_law_node2": law,
                "runs": runs,
                "aggregate": _summarize_network_runs(runs),
            })

        open_points = []
        for rate in rates:
            runs = []
            for replication in range(int(replications)):
                run_seed = int(seed) + run_index * 1000 + replication
                runs.append(_run_network_case(
                    "open", measure_time, warmup, law, run_seed,
                    arrival_rate=rate,
                ))
            run_index += 1
            open_points.append({
                "arrival_rate": rate,
                "service_law_node2": law,
                "theoretical_node_utilization": {
                    node: rate * NETWORK_VISIT_RATIOS[node] * NETWORK_SERVICE_MEANS[node]
                    / NETWORK_CAPACITIES[node]
                    for node in NETWORK_CAPACITIES
                },
                "runs": runs,
                "aggregate": _summarize_network_runs(runs),
            })

        results["closed"][law] = closed_points
        results["open"][law] = open_points
        population_threshold = _estimate_critical_population(closed_points)

        sustainable_rates = []
        for point in open_points:
            completed = point["aggregate"]["completed"]["mean"]
            arrivals = point["aggregate"]["arrivals"]["mean"]
            completion_ratio = completed / arrivals if arrivals > 0 else 0.0
            upper_utilizations = [
                stats["avg_utilization"]["mean"] + stats["avg_utilization"]["ci95"]
                for stats in point["aggregate"]["node_stats"].values()
            ]
            point["completion_ratio"] = completion_ratio
            point["empirically_sustainable"] = (
                completion_ratio >= 0.95 and all(value < 1.0 for value in upper_utilizations)
            )
            if point["empirically_sustainable"]:
                sustainable_rates.append(point["arrival_rate"])

        results["thresholds"][law] = {
            "critical_population": population_threshold,
            "theoretical_critical_arrival_rate": critical_rate,
            "highest_tested_empirically_sustainable_arrival_rate": (
                max(sustainable_rates) if sustainable_rates else None
            ),
            "bottleneck_node": results["theory"]["bottleneck_node"],
        }

    return results