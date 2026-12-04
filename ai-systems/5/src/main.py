import json
import os
import lib.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict
import pandas as pd

from lib.report import ReportFiller

def refresh_cache() -> Dict[str, Any]:
    used_cars = pd.read_csv('/lab/dataset.csv', sep=',')
    context: Dict[str, Any] = dict()

    print("Preparing data...")
    X_train, X_test, y_train, y_test = ReportFiller.prepare_data(
        original_df=used_cars,
        target_col='Price',
        threshold=0.02,
        test_size=0.2,
        random_state=cfg['random_seed']
    )

    bagging_gridsearch_params = {
        'n_estimators': [10, 25, 50, 100, 200],
        'max_features': [0.2, 0.5, 0.7, 1.0],
        'max_samples': [0.5, 0.75, 1.0],
        'estimator__max_depth': [4, 6, 8, 10, 20, None],
    }

    dt_gridsearch_params = {
        'max_depth': [4, 6, 8, 10, 20, None],
    }

    print("Performing bagging...")
    context = ReportFiller.do_bagging(
        context,
        X_train=X_train,
        y_train=y_train,
        X_test=X_test,
        y_test=y_test,
        gridsearch_params=bagging_gridsearch_params,
        random_state=cfg['random_seed'],
    )

    print("Performing blending...")
    context = ReportFiller.do_blending(
        context,
        X_train=X_train,
        y_train=y_train,
        X_test=X_test,
        y_test=y_test,
        test_size=0.2,
        random_state=cfg['random_seed'],
    )

    print("Performing regular stacking...")
    context = ReportFiller.do_stacking(
        context,
        X_train=X_train,
        y_train=y_train,
        X_test=X_test,
        y_test=y_test,
        random_state=cfg['random_seed'],
        key='regular_stacking',
    )

    print("Performing stacking with bagging...")
    context = ReportFiller.do_stacking(
        context,
        X_train=X_train,
        y_train=y_train,
        X_test=X_test,
        y_test=y_test,
        random_state=cfg['random_seed'],
        bagging_params=context['bagging']['params2'],
        key='stacking_with_bagging',
    )

    print("Performing stacking with grid searched decision tree...")
    context = ReportFiller.do_stacking(
        context,
        X_train=X_train,
        y_train=y_train,
        X_test=X_test,
        y_test=y_test,
        random_state=cfg['random_seed'],
        grid_search_params=dt_gridsearch_params,
        key='stacking_with_grid_searched_dt',
    )

    print("Performing stacking with ridge regression...")
    context = ReportFiller.do_stacking(
        context,
        X_train=X_train,
        y_train=y_train,
        X_test=X_test,
        y_test=y_test,
        random_state=cfg['random_seed'],
        use_ridge=True,
        key='stacking_with_ridge',
    )

    return context

if __name__ == "__main__":
    cfg = config.load('config.yml')

    report_dir = cfg['report']['dir']
    pics_path = os.path.join(report_dir, 'pics')
    os.makedirs(pics_path, exist_ok=True)

    context: Dict[str, Any] = {}

    if cfg['caching'] and os.path.exists(os.path.join(report_dir, 'context.json')):
        with open(os.path.join(report_dir, 'context.json'), 'r') as f:
            context = json.load(f)
    else:
        context = refresh_cache()
        with open(os.path.join(report_dir, 'context.json'), 'w') as f:
            json.dump(context, f, indent=4)

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()