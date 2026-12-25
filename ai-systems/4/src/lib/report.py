import time
from typing import Any, Dict, List, Tuple
import matplotlib.pyplot as plt
from pandas import DataFrame
import scipy as sci
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor
from sklearn.metrics import root_mean_squared_error

class ReportFiller:
    @staticmethod
    def preprocess_data(
        df: DataFrame,
        region: int,
        region_name: Dict[int, str],
    ) -> Tuple[Dict[str, Any], DataFrame]:
        selected_df = df[df['region'] == region].copy()
        if (selected_df.isna().sum() > 0).any():
            raise ValueError("DataFrame contains NaN values.")

        selected_df['year'] = selected_df['date'].apply(lambda x: int(x.split('-')[0]))
        selected_df = selected_df.drop(columns=['date', 'time'])

        target = 'price'
        l = selected_df[target].quantile(0.01)
        r = selected_df[target].quantile(0.99)

        selected_df = selected_df[(selected_df[target] >= l) & (selected_df[target] <= r)]
        selected_df = selected_df.reset_index(drop=True)

        top_regions_raw = df.groupby('region').size().sort_values(ascending=False).reset_index(name='count').assign(region_name=lambda r: r['region'].map(region_name)).head(10)

        top_regions: List[Dict[str, str]] = list()
        for _, row in top_regions_raw.iterrows():
            top_regions.append({
                'id': row['region'],
                'name': row['region_name'],
                'count': row['count'],
            })

        res = sci.stats.normaltest(selected_df[target])

        return {
            'top_regions': top_regions,
            'normal_test': {
                'statistic': res.statistic,
                'pvalue': res.pvalue,
            },
            'processed_target': selected_df[target].tolist(),
        }, selected_df

    @staticmethod
    def plot_target_distribution(target: List[float], target_name: str, output_dir: str) -> None:
        plt.figure(figsize=(10, 6))
        plt.hist(target, bins=50, color='blue', alpha=0.7)
        plt.xlabel(target_name)
        plt.ylabel('Количество')
        plt.grid(axis='y', alpha=0.75)
        plt.savefig(f'{output_dir}/price_distribution.pdf')
        plt.close()

    @staticmethod
    def prepare_for_ml(
        df: DataFrame,
        target: str,
        random_state: int,
        do_scale: bool
    ) -> Tuple[DataFrame, DataFrame, DataFrame, DataFrame]:
        X, y = df.drop(columns=[target]).copy(), df[target].copy()
        train_X, test_X, train_y, test_y = train_test_split(X, y, test_size=0.3, random_state=random_state)
        scaled_train_X, scaled_test_X = train_X.copy(), test_X.copy()
        if do_scale:
            pipe = Pipeline(
                [
                    ('scaler', StandardScaler())
                ]
            )
            pipe.fit(train_X)
            scaled_train_X = DataFrame(pipe.transform(train_X))
            scaled_test_X = DataFrame(pipe.transform(test_X))
        return scaled_train_X, scaled_test_X, train_y, test_y

    @staticmethod
    def train_ridge_regression(
        train_X: DataFrame,
        train_y: DataFrame,
        test_X: DataFrame,
        test_y: DataFrame
    ) -> Dict[str, Any]:
        model = Ridge()
        t0 = time.perf_counter()
        model.fit(train_X, train_y)
        t1 = time.perf_counter()
        pred_y = model.predict(test_X)
        rmse = root_mean_squared_error(test_y, pred_y)

        return {
            'rmse': rmse,
            'train_time': t1 - t0,
        }

    @staticmethod
    def train_svr(
        train_X: DataFrame,
        train_y: DataFrame,
        test_X: DataFrame,
        test_y: DataFrame
    ) -> Dict[str, Any]:
        model = SVR(kernel='linear')
        t0 = time.perf_counter()
        model.fit(train_X, train_y)
        t1 = time.perf_counter()
        pred_y = model.predict(test_X)
        rmse = root_mean_squared_error(test_y, pred_y)

        return {
            'rmse': rmse,
            'train_time': t1 - t0,
        }

    @staticmethod
    def train_decision_tree(
        train_X: DataFrame,
        train_y: DataFrame,
        test_X: DataFrame,
        test_y: DataFrame,
        random_state: int,
    ) -> Dict[str, Any]:
        model = DecisionTreeRegressor(random_state=random_state)
        t0 = time.perf_counter()
        model.fit(train_X, train_y)
        t1 = time.perf_counter()
        pred_y = model.predict(test_X)
        rmse = root_mean_squared_error(test_y, pred_y)

        return {
            'rmse': rmse,
            'train_time': t1 - t0,
        }

    @staticmethod
    def plot_decision_tree_metrics(
        decision_tree_with_scaling: Dict[str, float],
        decision_tree_no_scaling: Dict[str, float],
        output_dir: str
    ) -> None:
        configs = [
            ('RMSE', 'rmse', 'RMSE'),
            ('Время обучения (сек)', 'train_time', 'Секунды'),
        ]
        labels = ['С масштабированием', 'Без масштабирования']
        values_by_metric = [
            [decision_tree_with_scaling['rmse'], decision_tree_no_scaling['rmse']],
            [decision_tree_with_scaling['train_time'], decision_tree_no_scaling['train_time']],
        ]

        fig, axes = plt.subplots(1, 2, figsize=(12, 5))

        for ax, (title, _, ylabel), vals in zip(axes, configs, values_by_metric):
            bars = ax.bar(labels, vals, color=['blue', 'green'], alpha=0.7)
            ax.set_title(title)
            ax.set_ylabel(ylabel)
            ax.grid(axis='y', alpha=0.75)
            ax.bar_label(bars, fmt='%.4g', padding=3)

        fig.tight_layout()
        fig.savefig(f'{output_dir}/decision_tree_metrics.pdf')
        plt.close(fig)

    @staticmethod
    def grid_search_ridge(
        context: Dict[str, Any],
        train_X: DataFrame,
        train_y: DataFrame,
        test_X: DataFrame,
        test_y: DataFrame,
    ) -> Dict[str, Any]:
        return {}

    @staticmethod
    def grid_search_svr(
        context: Dict[str, Any],
        train_X: DataFrame,
        train_y: DataFrame,
        test_X: DataFrame,
        test_y: DataFrame,
    ) -> Dict[str, Any]:
        return {}

    @staticmethod
    def grid_search_decision_tree(
        context: Dict[str, Any],
        train_X: DataFrame,
        train_y: DataFrame,
        test_X: DataFrame,
        test_y: DataFrame,
    ) -> Dict[str, Any]:
        return {}