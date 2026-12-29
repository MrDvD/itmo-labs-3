import os
from pathlib import Path
import lib.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict

from lib.report import ReportFiller

if __name__ == "__main__":
    cfg = config.load('config.yml')

    report_dir = Path(cfg['report']['dir'])

    pics_path = report_dir / 'pics'
    os.makedirs(pics_path, exist_ok=True)

    resources_dir = report_dir / 'resources'

    function_domain_path = os.path.join(pics_path, 'function_domain.pdf')

    context: Dict[str, Any] = {}

    context['pipeline_metrics'] = ReportFiller.calc_pipeline_metrics(
        n_lat=[245, 364, 324, 348, 248, 245, 248, 245, 248],
        ii=[245, 19, 241, 157, 348, 248, 245, 248, 245],
        f_sim=100 * 1e6
    )

    ReportFiller.plot_wavedrom_diagrams(str(resources_dir), pattern="*.json")

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()