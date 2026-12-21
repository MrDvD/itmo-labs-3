import json
import os
from pathlib import Path

import lib.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict

from lib.report import ReportFiller

CONTEXT_CACHE_VERSION = 4

def generate_context() -> Dict[str, Any]:
    context: Dict[str, Any] = {}

    print("Conducting network experiments...")
    context = ReportFiller.conduct_network_experiments(
        context,
        network_population_values=cfg['network']['population_values'],
        network_arrival_rates=cfg['network']['arrival_rates'],
        network_arrival_rate_factors=cfg['network']['arrival_rate_factors'],
        network_measure_time=cfg['network']['measure_time'],
        network_warmup=cfg['network']['warmup'],
        network_replications=cfg['network']['replications'],
        seed=cfg['random_seed'],
        network_service_laws=cfg['network']['service_laws'],
        capacities=cfg['network']['capacities'],
        service_means=cfg['network']['service_means']
    )

    print("Conducting comparison experiments...")
    context = ReportFiller.conduct_comparison_experiments(
        context,
        comparison_measure_time=cfg['network']['measure_time'],
        comparison_warmup=cfg['network']['warmup'],
        comparison_replications=cfg['network']['replications'],
        seed=cfg['random_seed'],
        comparison_service_laws=cfg['network']['service_laws'],
        capacities=cfg['network']['capacities'],
        service_means=cfg['network']['service_means']
    )

    print("Conducting debottlenecking experiments...")
    context = ReportFiller.conduct_debottlenecking_experiments(
        context,
        population_values=cfg['network']['population_values'],
        arrival_rates=cfg['network']['arrival_rates'],
        arrival_rate_factors=cfg['network']['arrival_rate_factors'],
        measure_time=cfg['network']['measure_time'],
        warmup=cfg['network']['warmup'],
        replications=3,
        seed=cfg['random_seed'],
        service_laws=cfg['network']['service_laws'],
        capacities=cfg['network']['capacities'],
        service_means=cfg['network']['service_means']
    )

    print("Building network experiment tables...")
    context = ReportFiller.build_network_experiment_tables(
        context,
        context['network_experiment_results'],
    )

    return context

if __name__ == "__main__":
    cfg = config.load('config.yml')

    pics_dir = Path(cfg['report']['dir']) / 'pics'
    os.makedirs(pics_dir, exist_ok=True)

    context = None
    if cfg['cache_context']:
        if not os.path.exists('temp'):
            os.makedirs('temp')
        if os.path.exists('temp/context_cache.json'):
            with open('temp/context_cache.json', 'r') as f:
                cached = json.load(f)
            if cached.get('version') == CONTEXT_CACHE_VERSION:
                context = cached.get('context')

    if context is None:
        context = generate_context()
        with open('temp/context_cache.json', 'w') as f:
            json.dump(
                {'version': CONTEXT_CACHE_VERSION, 'context': context},
                f,
                indent=2,
                ensure_ascii=False,
            )

    if cfg['generate_plots']:
        ReportFiller.plot_network_experiments(
            context['network_experiment_results'],
            str(pics_dir)
        )
        ReportFiller.plot_comparison_experiments(
            context['comparison_experiment_results'],
            str(pics_dir)
        )
        context = ReportFiller.plot_debottlenecking_experiments(
            context,
            context['debottlenecking_experiment_results'],
            str(pics_dir)
        )

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()