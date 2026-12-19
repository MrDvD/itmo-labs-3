import json
import os
from pathlib import Path

import lib.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict

from lib.report import ReportFiller

def generate_context() -> Dict[str, Any]:
    context: Dict[str, Any] = {}

    context = ReportFiller.calc_control_run_table(
        context,
        {
            'A': [4.5, 0.9, 0.6, 6.0],
            'rho': [0.8511, 0.949, 0.819, 0.87303],
            'l': [0, 0.743, 0, 0.743],
            'm': [0.8511, 0.949, 0.819, 3.3621],
            'w': [0, 7.82929, 0, 2.83685],
            'u': [10, 17.82929, 10, 12.83685],
            'pi': [0.8511, 0.949, 0.819, 0.56348],
            'lambdap': [0.08511, 0.0949, 0.0819, 0.26191],
        }
    )

    context = ReportFiller.build_experiment_tables(context)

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
                context = json.load(f)

    if context is None:
        context = generate_context()
        with open('temp/context_cache.json', 'w') as f:
            json.dump(context, f, indent=2, ensure_ascii=False)

    if cfg['generate_plots']:
        ReportFiller.plot_experiment_groups(
            context,
            str(pics_dir)
        )

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()