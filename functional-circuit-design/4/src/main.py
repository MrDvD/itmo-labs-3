import os
import lib.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict

from lib.report import ReportFiller

if __name__ == "__main__":
    cfg = config.load('config.yml')

    pics_path = os.path.join(cfg['report']['dir'], 'pics')
    resources_path = os.path.join(cfg['report']['dir'], 'resources')
    os.makedirs(pics_path, exist_ok=True)

    function_domain_path = os.path.join(pics_path, 'function_domain.pdf')

    context: Dict[str, Any] = {
        'function_domain_path': os.path.relpath(function_domain_path, 'report'),
        'experiment': cfg['experiment'],
    }

    ReportFiller.plot_wavedrom_diagrams(resources_path)

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()