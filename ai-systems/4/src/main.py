import os
import lib.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict
import pandas as pd
from lib.context import ContextCache
from lib.report import ReportFiller
from pandas import DataFrame
import numpy as np

REGION_NAME = {
    int(k): v for k, v in {
        '2661': 'Санкт-Петербург',
        '3446': 'Ленинградская область',
        '3': 'Москва',
        '81': 'Московская область',
        '2843': 'Краснодарский край',
        '2871': 'Нижегородская область',
        '3230': 'Ростовская область',
        '3106': 'Самарская область',
        '2922': 'Республика Татарстан',
        '2900': 'Ставропольский край',
        '2722': 'Республика Башкортостан',
        '6171': 'Свердловская область',
        '4417': 'Республика Коми',
        '5282': 'Челябинская область',
        '5368': 'Иркутская область',
        '5520': 'Пермский край',
        '6817': 'Алтайский край',
        '9579': 'Республика Бурятия',
        '2604': 'Ярославская область',
        '1010': 'Удмуртская Республика',
        '7793': 'Псковская область',
        '13919': 'Республика Северная Осетия — Алания',
        '2860': 'Кемеровская область',
        '3019': 'Чувашская Республика',
        '4982': 'Республика Марий Эл',
        '9648': 'Кабардино-Балкарская Республика',
        '5241': 'Республика Мордовия',
        '3870': 'Красноярский край',
        '3991': 'Тюменская область',
        '2359': 'Республика Хакасия',
        '9654': 'Новосибирская область',
        '2072': 'Воронежская область',
        '8090': 'Республика Карелия',
        '4007': 'Республика Дагестан',
        '11171': 'Республика Саха (Якутия)',
        '10160': 'Забайкальский край',
        '7873': 'Республика Крым',
        '6937': 'Республика Крым',
        '2594': 'Кировская область',
        '8509': 'Республика Калмыкия',
        '11416': 'Республика Адыгея',
        '11991': 'Карачаево-Черкесская Республика',
        '5178': 'Республика Тыва',
        '13913': 'Республика Ингушетия',
        '6309': 'Республика Алтай',
        '5952': 'Белгородская область',
        '6543': 'Архангельская область',
        '2880': 'Тверская область',
        '5993': 'Пензенская область',
        '2484': 'Ханты-Мансийский автономный округ',
        '4240': 'Липецкая область',
        '5789': 'Владимирская область',
        '14880': 'Ямало-Ненецкий автономный округ',
        '1491': 'Рязанская область',
        '2885': 'Чеченская Республика',
        '5794': 'Смоленская область',
        '2528': 'Саратовская область',
        '4374': 'Вологодская область',
        '4695': 'Волгоградская область',
        '2328': 'Калужская область',
        '5143': 'Тульская область',
        '2806': 'Тамбовская область',
        '14368': 'Мурманская область',
        '5736': 'Новгородская область',
        '7121': 'Курская область',
        '4086': 'Хабаровский край',
        '821': 'Брянская область',
        '10582': 'Астраханская область',
        '7896': 'Калининградская область',
        '8640': 'Омская область',
        '5703': 'Курганская область',
        '10201': 'Томская область',
        '4249': 'Ульяновская область',
        '3153': 'Оренбургская область',
        '4189': 'Костромская область',
        '2814': 'Орловская область',
        '13098': 'Камчатский край',
        '8894': 'Ивановская область',
        '7929': 'Амурская область',
        '16705': 'Магаданская область',
        '69': 'Еврейская автономная область',
        '4963': 'Приморский край',
        '1901': 'Сахалинская область',
        '61888': 'Ненецкий автономный округ'
    }.items()
}

def build_context(
    context_base: Dict[str, Any],
    dynamic_context: ContextCache,
    df: DataFrame,
) -> Dict[str, Any]:
    versions: Dict[str, Any] = cfg["context_versions"]

    processed_data_context, processed_data = ReportFiller.preprocess_data(
        df,
        region=5282,
        region_name=REGION_NAME,
    )

    def get_preprocessed_data() -> Dict[str, Any]:
        return processed_data_context

    preprocessed_data = dynamic_context.get_or_compute(
        key="preprocessed_data",
        version=versions.get("preprocessed_data", versions["default"]),
        compute_fn=lambda: get_preprocessed_data(),
    )

    scaled_train_X, scaled_test_X, scaled_train_y, scaled_test_y = ReportFiller.prepare_for_ml(
        processed_data,
        target=target,
        random_state=cfg['random_state'],
        do_scale=True
    )

    def get_ridge_regression() -> Dict[str, Any]:
        print("Training Ridge Regression model...")
        return ReportFiller.train_ridge_regression(
            scaled_train_X,
            scaled_train_y,
            scaled_test_X,
            scaled_test_y
        )

    ridge_regression = dynamic_context.get_or_compute(
        key="ridge_regression",
        version=versions.get("ridge_regression", versions["default"]),
        compute_fn=lambda: get_ridge_regression(),
    )

    def get_svr() -> Dict[str, Any]:
        print("Training Support Vector Regression model...")
        return ReportFiller.train_svr(
            scaled_train_X,
            scaled_train_y,
            scaled_test_X,
            scaled_test_y
        )

    svr = dynamic_context.get_or_compute(
        key="svr",
        version=versions.get("svr", versions["default"]),
        compute_fn=lambda: get_svr(),
    )

    def get_decision_tree_with_scaling() -> Dict[str, Any]:
        print("Training Decision Tree model (with scaling)...")
        return ReportFiller.train_decision_tree(
            scaled_train_X,
            scaled_train_y,
            scaled_test_X,
            scaled_test_y,
            random_state=cfg['random_state'],
        )

    decision_tree_with_scaling = dynamic_context.get_or_compute(
        key="decision_tree_with_scaling",
        version=versions.get("decision_tree_with_scaling", versions["default"]),
        compute_fn=lambda: get_decision_tree_with_scaling(),
    )

    original_train_X, original_test_X, original_train_y, original_test_y = ReportFiller.prepare_for_ml(
        processed_data,
        target=target,
        random_state=cfg['random_state'],
        do_scale=False
    )

    def get_decision_tree_no_scaling() -> Dict[str, Any]:
        print("Training Decision Tree model (without scaling)...")
        return ReportFiller.train_decision_tree(
            original_train_X,
            original_train_y,
            original_test_X,
            original_test_y,
            random_state=cfg['random_state'],
        )

    decision_tree_no_scaling = dynamic_context.get_or_compute(
        key="decision_tree_no_scaling",
        version=versions.get("decision_tree_no_scaling", versions["default"]),
        compute_fn=lambda: get_decision_tree_no_scaling(),
    )

    def get_grid_search_ridge_regression() -> Dict[str, Any]:
        print("Performing Grid Search for Ridge Regression model...")
        return ReportFiller.grid_search_ridge(
            scaled_train_X,
            scaled_train_y,
            scaled_test_X,
            scaled_test_y,
            alphas=np.logspace(-3, 3, 20).tolist(),
            n_jobs=cfg['cores'],
        )

    grid_search_ridge_regression = dynamic_context.get_or_compute(
        key="grid_search_ridge_regression",
        version=versions.get("grid_search_ridge_regression", versions["default"]),
        compute_fn=lambda: get_grid_search_ridge_regression(),
    )

    def get_grid_search_decision_tree() -> Dict[str, Any]:
        print("Performing Grid Search for Decision Tree model...")
        return ReportFiller.grid_search_decision_tree(
            scaled_train_X,
            scaled_train_y,
            scaled_test_X,
            scaled_test_y,
            max_depths=[i for i in range(1, 11)],
            criterions=['squared_error', 'absolute_error'],
            n_jobs=cfg['cores'],
        )

    grid_search_decision_tree = dynamic_context.get_or_compute(
        key="grid_search_decision_tree",
        version=versions.get("grid_search_decision_tree", versions["default"]),
        compute_fn=lambda: get_grid_search_decision_tree(),
    )

    def get_grid_search_svr() -> Dict[str, Any]:
        print("Performing Grid Search for Support Vector Regression model...")
        return ReportFiller.grid_search_svr(
            scaled_train_X,
            scaled_train_y,
            scaled_test_X,
            scaled_test_y,
            Cs=[0.1+i*(99/190) for i in range(20)],
            n_jobs=cfg['cores'],
        )

    grid_search_svr = dynamic_context.get_or_compute(
        key="grid_search_svr",
        version=versions.get("grid_search_svr", versions["default"]),
        compute_fn=lambda: get_grid_search_svr(),
    )

    return dynamic_context.to_context()

if __name__ == "__main__":
    cfg = config.load('config.yml')

    report_dir = cfg['report']['dir']
    pics_path = os.path.join(report_dir, 'pics')
    os.makedirs(pics_path, exist_ok=True)

    df = pd.read_csv('/tmp/rus_real_estate.csv', sep=',')
    target = cfg['target_column']

    context_builder = ContextCache(
        cache_path='temp/context_dynamic.json',
        force_regenerate=cfg['generate_context'],
    )

    context: Dict[str, Any] = dict()
    context = build_context(
        context,
        context_builder,
        df,
    )
    context_builder.save()

    ReportFiller.plot_target_distribution(
        context['preprocessed_data']['processed_target'],
        target_name='Price',
        output_dir=pics_path,
    )

    ReportFiller.plot_basic_metrics(
        models=[
            context['ridge_regression'] | {'label': 'Ridge Regression'},
            context['svr'] | {'label': 'Support Vector Regression'},
        ],
        output_path=os.path.join(pics_path, 'simple_models_metrics.pdf')
    )

    ReportFiller.plot_basic_metrics(
        models=[
            context['decision_tree_with_scaling'] | {'label': 'С масштабированием'},
            context['decision_tree_no_scaling'] | {'label': 'Без масштабирования'},
        ],
        output_path=os.path.join(pics_path, 'decision_tree_metrics.pdf')
    )

    ReportFiller.plot_basic_metrics(
        models=[
            context['grid_search_ridge_regression'] | {'label': 'Ridge'},
            context['grid_search_svr'] | {'label': 'SVR'},
            context['grid_search_decision_tree'] | {'label': 'DT'},
        ],
        output_path=os.path.join(pics_path, 'grid_search_metrics.pdf')
    )

    ReportFiller.plot_feature_importances(
        feature_importances=context['decision_tree_with_scaling']['feature_importances'],
        output_path=os.path.join(pics_path, 'decision_tree_feature_importances.pdf')
    )

    ReportFiller.plot_feature_importances(
        feature_importances=context['ridge_regression']['feature_importances'],
        output_path=os.path.join(pics_path, 'ridge_feature_importances.pdf')
    )

    ReportFiller.plot_feature_importances(
        feature_importances=context['svr']['feature_importances'],
        output_path=os.path.join(pics_path, 'svr_feature_importances.pdf')
    )

    ReportFiller.plot_grid_search_difference(
        comparisons=[
            ("Ridge", context["ridge_regression"], context["grid_search_ridge_regression"]),
            ("SVR", context["svr"], context["grid_search_svr"]),
            ("Decision Tree", context["decision_tree_with_scaling"], context["grid_search_decision_tree"]),
        ],
        output_path=os.path.join(pics_path, 'grid_search_difference.pdf')
    )

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()