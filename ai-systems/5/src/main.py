import json
import os
import lib.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict
import pandas as pd

from lib.report import ReportFiller

def refresh_cache(
    cached_context: Dict[str, Any],
    refresh_blending: bool,
) -> Dict[str, Any]:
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
    if not refresh_blending and 'bagging' in cached_context:
        context['bagging'] = cached_context['bagging']
    else:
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
        bagging_params=context['bagging']['params2'],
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
        use_bagging=True,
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
        bagging_params=context['bagging']['params2'],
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
        bagging_params=context['bagging']['params2'],
        key='stacking_with_ridge',
    )

    return context

if __name__ == "__main__":
    cfg = config.load('config.yml')

    report_dir = cfg['report']['dir']
    pics_path = os.path.join(report_dir, 'pics')
    os.makedirs(pics_path, exist_ok=True)

    bagging_comparison_path = os.path.join(pics_path, 'bagging_comparison.pdf')
    blending_base_models_comparison_path = os.path.join(pics_path, 'blending_base_models_comparison.pdf')
    blending_comparison_path = os.path.join(pics_path, 'blending_comparison.pdf')
    stacking_comparison_path = os.path.join(pics_path, 'stacking_comparison.pdf')
    stacking_with_bagging_comparison_path = os.path.join(pics_path, 'stacking_with_bagging_comparison.pdf')
    stacking_with_blending_comparison_path = os.path.join(pics_path, 'stacking_with_blending_comparison.pdf')
    stacking_with_grid_search_comparison_path = os.path.join(pics_path, 'stacking_with_grid_search_comparison.pdf')
    stacking_with_ridge_comparison_path = os.path.join(pics_path, 'stacking_with_ridge_comparison.pdf')
    grid_search_dt_comparison_path = os.path.join(pics_path, 'grid_search_dt_comparison.pdf')

    with open(os.path.join(report_dir, 'context.json'), 'r') as f:
        context = json.load(f)
    if cfg['caching'] and os.path.exists(os.path.join(report_dir, 'context.json')):
        print("Context loaded from cache...")
    else:
        print("Refreshing cache...")
        context = refresh_cache(
            context,
            refresh_blending=cfg['refresh_blending'],
        )
        with open(os.path.join(report_dir, 'context.json'), 'w') as f:
            json.dump(context, f, indent=4)

    context.update({
        'bagging_comparison_path': os.path.relpath(bagging_comparison_path, cfg['report']['dir']),
        'blending_base_models_comparison_path': os.path.relpath(blending_base_models_comparison_path, cfg['report']['dir']),
        'blending_comparison_path': os.path.relpath(blending_comparison_path, cfg['report']['dir']),
        'stacking_comparison_path': os.path.relpath(stacking_comparison_path, cfg['report']['dir']),
        'stacking_with_bagging_comparison_path': os.path.relpath(stacking_with_bagging_comparison_path, cfg['report']['dir']),
        'stacking_with_grid_search_comparison_path': os.path.relpath(stacking_with_grid_search_comparison_path, cfg['report']['dir']),
        'stacking_with_ridge_comparison_path': os.path.relpath(stacking_with_ridge_comparison_path, cfg['report']['dir']),
        'grid_search_dt_comparison_path': os.path.relpath(grid_search_dt_comparison_path, cfg['report']['dir']),
    })

    ReportFiller.plot_comparing_metrics(
        metric_names=['RMSE', 'MAPE'],
        metric_values=[
            (context['bagging']['rmse1'], context['bagging']['rmse2']),
            (context['bagging']['mape1'], context['bagging']['mape2']),
        ],
        model_names=['Default', 'GridSearchCV'],
        path=bagging_comparison_path,
    )

    ReportFiller.plot_comparing_metrics(
        metric_names=['RMSE', 'MAPE'],
        metric_values=[
            (context['blending']['rmse_lr'], context['blending']['rmse_dt'], context['blending']['rmse_knn']),
            (context['blending']['mape_lr'], context['blending']['mape_dt'], context['blending']['mape_knn']),
        ],
        model_names=['LR', 'DT', 'kNN'],
        path=blending_base_models_comparison_path,
    )

    ReportFiller.plot_comparing_metrics(
        metric_names=['RMSE', 'MAPE'],
        metric_values=[
            (context['blending']['rmse_blender'], context['bagging']['rmse2']),
            (context['blending']['mape_blender'], context['bagging']['mape2']),
        ],
        model_names=['Blending', 'Bagging'],
        path=blending_comparison_path,
    )

    ReportFiller.plot_comparing_metrics(
        metric_names=['RMSE', 'MAPE'],
        metric_values=[
            (context['regular_stacking']['rmse_sr'], context['regular_stacking']['rmse_lr'], context['regular_stacking']['rmse_dt'], context['regular_stacking']['rmse_knn'], context['blending']['rmse_blender'], context['regular_stacking']['rmse_bagging']),
            (context['regular_stacking']['mape_sr'], context['regular_stacking']['mape_lr'], context['regular_stacking']['mape_dt'], context['regular_stacking']['mape_knn'], context['blending']['mape_blender'], context['regular_stacking']['mape_bagging']),
        ],
        model_names=['Regular', 'LR', 'DT', 'kNN', 'Blending', 'Bagging'],
        path=stacking_comparison_path,
    )

    ReportFiller.plot_comparing_metrics(
        metric_names=['RMSE', 'MAPE'],
        metric_values=[
            (context['stacking_with_bagging']['rmse_without_bagging'], context['stacking_with_bagging']['rmse_sr']),
            (context['stacking_with_bagging']['mape_without_bagging'], context['stacking_with_bagging']['mape_sr']),
        ],
        model_names=['Regular', 'With Bagging'],
        path=stacking_with_bagging_comparison_path,
    )

    ReportFiller.plot_comparing_metrics(
        metric_names=['RMSE', 'MAPE'],
        metric_values=[
            (context['stacking_with_grid_searched_dt']['rmse_regular_dt'], context['stacking_with_grid_searched_dt']['rmse_dt']),
            (context['stacking_with_grid_searched_dt']['mape_regular_dt'], context['stacking_with_grid_searched_dt']['mape_dt']),
        ],
        model_names=['Regular', 'Grid Search'],
        path=grid_search_dt_comparison_path,
    )

    ReportFiller.plot_comparing_metrics(
        metric_names=['RMSE', 'MAPE'],
        metric_values=[
            (context['regular_stacking']['rmse_sr'], context['stacking_with_grid_searched_dt']['rmse_sr']),
            (context['regular_stacking']['mape_sr'], context['stacking_with_grid_searched_dt']['mape_sr']),
        ],
        model_names=['Regular', 'Grid Search DT'],
        path=stacking_with_grid_search_comparison_path,
    )

    ReportFiller.plot_comparing_metrics(
        metric_names=['RMSE', 'MAPE'],
        metric_values=[
            (context['stacking_with_ridge']['rmse_sr'], context['stacking_with_ridge']['rmse_sr_ridge']),
            (context['stacking_with_ridge']['mape_sr'], context['stacking_with_ridge']['mape_sr_ridge']),
        ],
        model_names=['Regular', 'Ridge'],
        path=stacking_with_ridge_comparison_path,
    )

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()