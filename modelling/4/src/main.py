import json
import os
from pathlib import Path

import lib.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict

from lib.report import ReportFiller

def generate_context() -> Dict[str, Any]:
    context: Dict[str, Any] = {}

    context = ReportFiller.build_network_experiment_tables(context)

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
        ReportFiller.plot_network_experiments(context, str(pics_dir))

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()