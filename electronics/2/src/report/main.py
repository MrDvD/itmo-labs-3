import os
import common.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict

from report.lib.report import ReportFiller

if __name__ == "__main__":
    cfg = config.load('config.yml')

    pics_path = os.path.join(cfg['report']['dir'], 'pics')
    os.makedirs(pics_path, exist_ok=True)

    context: Dict[str, Any] = {
        'variant_number': cfg['variant_num'],
        'transient': cfg['transient'],
        'resonance': cfg['resonance'],
    }

    # ReportFiller.generate_images(
    #     ReportFiller.get_api_url(cfg, 'generate_images_endpoint')
    # )

    context = ReportFiller.get_schemas_paths(
        context,
        6,
        ReportFiller.get_api_url(cfg, 'schemas_endpoint'),
        'schemas_paths',
    )

    context = ReportFiller.get_schemas_paths(
        context,
        6,
        ReportFiller.get_api_url(cfg, 'oscillograms_endpoint'),
        'oscillograms_paths'
    )

    context = ReportFiller.parse_measurements(
        context,
        ReportFiller.get_api_url(cfg, 'measurements_endpoint'),
    )

    context = ReportFiller.fill_transient_values(context)
    context = ReportFiller.fill_voltage_resonance(context)
    context = ReportFiller.fill_current_resonance(context)

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()