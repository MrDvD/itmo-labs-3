import os
import common.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict

from report.lib.report import ReportFiller

def prepare_freq_response_data(data: Dict[str, Any]) -> Dict[str, Any]:
    prepared_experiments = []
    for row in data.get("experiments") or []:
        new_row: Dict[str, Any] = {}
        for k, v in row.items():
            if k == "phi":
                new_row["phi_8"] = v / 8 if v is not None else None
            elif k == "exp" and isinstance(v, dict):
                new_exp: Dict[str, Any] = {}
                for ek, ev in v.items():
                    if ek == "phi":
                        new_exp["phi_8"] = ev / 8 if ev is not None else None
                    else:
                        new_exp[ek] = ev
                new_row["exp"] = new_exp
            else:
                new_row[k] = v
        prepared_experiments.append(new_row)

    prepared_data = data.copy()
    prepared_data["experiments"] = prepared_experiments
    return prepared_data

if __name__ == "__main__":
    cfg = config.load('config.yml')

    pics_path = os.path.join(cfg['report']['dir'], 'pics')
    os.makedirs(pics_path, exist_ok=True)

    freq_response_path = os.path.join(pics_path, 'freq_response.png')
    freq_response_path_2 = os.path.join(pics_path, 'freq_response_2.png')

    context: Dict[str, Any] = {
        'variant_number': cfg['variant_num'],
        'transient': cfg['transient'],
        'resonance': cfg['resonance'],
        'freq_response_path': os.path.relpath(freq_response_path, cfg['report']['dir']),
        'freq_response_path_2': os.path.relpath(freq_response_path_2, cfg['report']['dir']),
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

    ReportFiller.plot_frequency_response(
        prepare_freq_response_data(context["voltage_resonance"]),
        freq_response_path,
    )

    ReportFiller.plot_frequency_response(
        prepare_freq_response_data(context["current_resonance"]),
        freq_response_path_2,
    )

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()