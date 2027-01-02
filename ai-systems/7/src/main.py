import os

import lib.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict
from pathlib import Path

from lib.report import ReportFiller
import pandas as pd

INPUT_FEATURES = [
    "age",
    "Medu",
    "Fedu",
    "absences",
    "failures",
    "G3",
    "famsup",
    "schoolsup",
    "higher"
]

TARGET_FEATURE = "studytime"

if __name__ == "__main__":
    cfg = config.load('config.yml')

    report_dir = Path(cfg['report']['dir'])
    pics_path = report_dir / 'pics'
    os.makedirs(pics_path, exist_ok=True)

    student_mat = pd.read_csv('/lab/student-mat.csv', sep=';')
    student_por = pd.read_csv('/lab/student-por.csv', sep=';')
    df = pd.concat((student_mat, student_por)).reset_index()

    context: Dict[str, Any] = {}

    ReportFiller.plot_distributions(
        df,
        ["age", "Medu", "Fedu", "absences", "G3"],
        pics_path,
    )

    ReportFiller.plot_classes_distribution(
        df,
        ["famsup", "schoolsup", "higher", "failures", "studytime"],
        pics_path,
    )

    X, y, resulting_features = ReportFiller.make_eda(
        df,
        INPUT_FEATURES,
        TARGET_FEATURE,
    )

    context['forests_comparison'] = ReportFiller.compare_forests(
        X,
        y,
        random_state=cfg['random_state']
    )

    ReportFiller.plot_forests_comparison(
        context['forests_comparison'],
        pics_path,
    )

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()