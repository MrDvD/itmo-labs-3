import numpy as np
from sklearn.ensemble import BaggingRegressor, StackingRegressor
from sklearn.linear_model import LinearRegression, RidgeCV
from sklearn.metrics import root_mean_squared_error, mean_absolute_percentage_error
from sklearn.model_selection import GridSearchCV, train_test_split
from scipy.optimize import minimize
import pandas as pd
from pandas import DataFrame
from typing import Any, Dict, List, Tuple
from sklearn.neighbors import KNeighborsRegressor

from sklearn.tree import DecisionTreeRegressor
from matplotlib import pyplot as plt

class ReportFiller:
    @staticmethod
    def prepare_data(
        original_df: DataFrame,
        target_col: str,
        threshold: float,
        test_size: float,
        random_state: int,
    ) -> Tuple[DataFrame, DataFrame, DataFrame, DataFrame]:
        processed_df = original_df.copy()

        processed_df.drop(columns=['Unnamed: 0', 'Service history', 'title'], inplace=True)

        processed_df['Previous Owners'] = processed_df['Previous Owners'].fillna(0)
        processed_df['Doors'] = processed_df['Doors'].fillna(processed_df['Doors'].median())
        processed_df['Seats'] = processed_df['Seats'].fillna(processed_df['Seats'].median())

        # preprocess Engine column
        processed_df["Engine"] = pd.to_numeric(
            processed_df["Engine"].astype(str).str.replace("L", "", regex=False), errors="coerce"
        )
        processed_df['Engine'] = processed_df['Engine'].fillna(processed_df['Engine'].median())

        # preprocess Emission Class column
        processed_df["Emission Class"] = pd.to_numeric(
            processed_df["Emission Class"].astype(str).str.replace("Euro ", "", regex=False), errors="coerce"
        )
        processed_df['Emission Class'] = processed_df['Emission Class'].fillna(processed_df['Emission Class'].median())
        processed_df['Emission Class'] = processed_df['Emission Class'].apply(
            lambda x: f"Euro {int(x)}"
        )

        if processed_df.isna().sum().sum() > 0:
            raise ValueError("There are still missing values in the DataFrame after preprocessing.")

        col_categorial = ['Body type', 'Fuel type', 'Gearbox', 'Body type', 'Emission Class']
        for col in col_categorial:
            freqs = processed_df[col].value_counts(normalize=True)
            rare_classes = freqs[freqs < threshold].index
            processed_df[col] = processed_df[col].replace(
                rare_classes, "Other"
            )

        processed_df = pd.get_dummies(processed_df, columns=col_categorial)

        X = processed_df.drop(columns=[target_col])
        y = processed_df[target_col]
        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=test_size,
            random_state=random_state,
        )

        X_train.reset_index(drop=True, inplace=True)
        X_test.reset_index(drop=True, inplace=True)
        y_train.reset_index(drop=True, inplace=True)
        y_test.reset_index(drop=True, inplace=True)

        return X_train, X_test, y_train, y_test

    @staticmethod
    def do_bagging(
        context: Dict[str, Any],
        X_train: DataFrame,
        y_train: DataFrame,
        X_test: DataFrame,
        y_test: DataFrame,
        gridsearch_params: Dict[str, Any],
        random_state: int,
    ) -> Dict[str, Any]:
        rg1 = BaggingRegressor(random_state=random_state,)

        rg1.fit(X_train, y_train)
        y_pred1 = rg1.predict(X_test)

        rmse1 = root_mean_squared_error(y_test, y_pred1)
        mape1 = mean_absolute_percentage_error(y_test, y_pred1)

        rg2 = BaggingRegressor(
            estimator=DecisionTreeRegressor(random_state=random_state),
            random_state=random_state,
        )

        gs = GridSearchCV(
            estimator=rg2,
            param_grid=gridsearch_params,
            scoring='neg_mean_squared_error',
        )

        gs.fit(X_train, y_train)
        y_pred2 = gs.predict(X_test)

        rmse2 = root_mean_squared_error(y_test, y_pred2)
        mape2 = mean_absolute_percentage_error(y_test, y_pred2)

        new_context = context.copy()
        new_context["bagging"] = {
            "rmse1": rmse1,
            "mape1": mape1,
            "params1": rg1.get_params(),
            "rmse2": rmse2,
            "mape2": mape2,
            "params2": gs.best_params_,
        }
        return new_context

    @staticmethod
    def do_base_models(
        context: Dict[str, Any],
        X_train: DataFrame,
        y_train: DataFrame,
        X_test: DataFrame,
        y_test: DataFrame,
        random_state: int,
    ) -> Dict[str, Any]:
        lr = LinearRegression()
        knn = KNeighborsRegressor()
        dt = DecisionTreeRegressor(random_state=random_state)

        lr.fit(X_train, y_train)
        knn.fit(X_train, y_train)
        dt.fit(X_train, y_train)

        y_pred_lr = lr.predict(X_test)
        y_pred_knn = knn.predict(X_test)
        y_pred_dt = dt.predict(X_test)

        rmse_lr = root_mean_squared_error(y_test, y_pred_lr)
        rmse_knn = root_mean_squared_error(y_test, y_pred_knn)
        rmse_dt = root_mean_squared_error(y_test, y_pred_dt)

        mape_lr = mean_absolute_percentage_error(y_test, y_pred_lr)
        mape_knn = mean_absolute_percentage_error(y_test, y_pred_knn)
        mape_dt = mean_absolute_percentage_error(y_test, y_pred_dt)

        new_context = context.copy()
        new_context["base_models"] = {
            "rmse_lr": rmse_lr,
            "mape_lr": mape_lr,
            "rmse_knn": rmse_knn,
            "mape_knn": mape_knn,
            "rmse_dt": rmse_dt,
            "mape_dt": mape_dt,
        }
        return new_context

    @staticmethod
    def do_blending(
        context: Dict[str, Any],
        X_train: DataFrame,
        y_train: DataFrame,
        X_test: DataFrame,
        y_test: DataFrame,
        test_size: float,
        random_state: int,
    ) -> Dict[str, Any]:
        X_base_train, X_meta_train, y_base_train, y_meta_train = train_test_split(
            X_train, y_train, test_size=test_size, random_state=random_state
        )

        X_base_train.reset_index(drop=True, inplace=True)
        X_meta_train.reset_index(drop=True, inplace=True)
        y_base_train.reset_index(drop=True, inplace=True)
        y_meta_train.reset_index(drop=True, inplace=True)

        lr = LinearRegression()
        knn = KNeighborsRegressor()
        dt = DecisionTreeRegressor(random_state=random_state)

        lr.fit(X_base_train, y_base_train)
        knn.fit(X_base_train, y_base_train)
        dt.fit(X_base_train, y_base_train)

        y_pred_lr_test = np.ravel(lr.predict(X_test))
        y_pred_knn_test = np.ravel(knn.predict(X_test))
        y_pred_dt_test = np.ravel(dt.predict(X_test))

        rmse_lr = root_mean_squared_error(y_test, y_pred_lr_test)
        rmse_knn = root_mean_squared_error(y_test, y_pred_knn_test)
        rmse_dt = root_mean_squared_error(y_test, y_pred_dt_test)

        mape_lr = mean_absolute_percentage_error(y_test, y_pred_lr_test)
        mape_knn = mean_absolute_percentage_error(y_test, y_pred_knn_test)
        mape_dt = mean_absolute_percentage_error(y_test, y_pred_dt_test)

        y_pred_lr_meta = np.ravel(lr.predict(X_meta_train))
        y_pred_knn_meta = np.ravel(knn.predict(X_meta_train))
        y_pred_dt_meta = np.ravel(dt.predict(X_meta_train))

        X_meta_train_df = pd.DataFrame({
            'lr': y_pred_lr_meta,
            'knn': y_pred_knn_meta,
            'dt': y_pred_dt_meta
        })

        n_models = X_meta_train_df.shape[1]

        def loss_func(weights):
            blended_pred = np.dot(X_meta_train_df.values, weights)
            return np.mean((y_meta_train - blended_pred) ** 2)

        constraints = ({'type': 'eq', 'fun': lambda w: 1.0 - np.sum(w)})
        bounds = [(0, 1)] * n_models
        init_weights = np.ones(n_models) / n_models

        result = minimize(
            loss_func,
            init_weights,
            method='SLSQP',
            bounds=bounds,
            constraints=constraints
        )
        optimal_weights = result.x

        X_meta_test = pd.DataFrame({
            'lr': y_pred_lr_test,
            'knn': y_pred_knn_test,
            'dt': y_pred_dt_test
        })

        y_pred_blender = np.dot(X_meta_test.values, optimal_weights)

        rmse_blender = root_mean_squared_error(y_test, y_pred_blender)
        mape_blender = mean_absolute_percentage_error(y_test, y_pred_blender)

        new_context = context.copy()
        new_context["blending"] = {
            "rmse_lr": rmse_lr,
            "mape_lr": mape_lr,
            "rmse_knn": rmse_knn,
            "mape_knn": mape_knn,
            "rmse_dt": rmse_dt,
            "mape_dt": mape_dt,
            "weights": optimal_weights.tolist(),
            "rmse_blender": rmse_blender,
            "mape_blender": mape_blender,
        }
        return new_context

    @staticmethod
    def do_stacking(
        context: Dict[str, Any],
        X_train: DataFrame,
        y_train: DataFrame,
        X_test: DataFrame,
        y_test: DataFrame,
        random_state: int,
        key: str,
        bagging_params: Dict[str, Any],
        use_bagging: bool = False,
        use_ridge: bool = False,
        grid_search_params: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        new_context = context.copy()
        new_context[key] = dict()
        
        lr = LinearRegression()
        knn = KNeighborsRegressor()
        dt = DecisionTreeRegressor(random_state=random_state)

        lr.fit(X_train, y_train)
        knn.fit(X_train, y_train)

        estimators = [
            ('lr', lr),
            ('knn', knn),
        ]

        if grid_search_params is None:
            dt.fit(X_train, y_train)
            dt_for_stack = dt
        else:
            dt.fit(X_train, y_train)
            new_context[key] = {
                "rmse_regular_dt": root_mean_squared_error(y_test, dt.predict(X_test)),
                "mape_regular_dt": mean_absolute_percentage_error(y_test, dt.predict(X_test)),
            }
            
            dt_for_stack = dt
            gs = GridSearchCV(
                estimator=dt,
                param_grid=grid_search_params,
                scoring='neg_mean_squared_error',
            )
            gs.fit(X_train, y_train)
            dt_for_stack = gs.best_estimator_
        
        estimators.append(('dt', dt_for_stack))

        bagging_kwargs: Dict[str, Any] = {}
        estimator_kwargs: Dict[str, Any] = {}
        for k, v in bagging_params.items():
            if k.startswith("estimator__"):
                estimator_kwargs[k[len("estimator__"):]] = v
            else:
                bagging_kwargs[k] = v

        base_estimator = DecisionTreeRegressor(
            random_state=random_state, **estimator_kwargs
        )
        bagging_model = BaggingRegressor(
            estimator=base_estimator, random_state=random_state, **bagging_kwargs
        )
        bagging_model.fit(X_train, y_train)
        new_context[key].update({
            "rmse_bagging": root_mean_squared_error(y_test, bagging_model.predict(X_test)),
            "mape_bagging": mean_absolute_percentage_error(y_test, bagging_model.predict(X_test))
        })

        sr = StackingRegressor(
            final_estimator=LinearRegression(),
            estimators=estimators,
        )
        sr.fit(X_train, y_train)
        y_pred_sr = sr.predict(X_test)

        if use_bagging:
            estimators.append(('bagging', bagging_model))
            new_context[key].update({
                "rmse_without_bagging": root_mean_squared_error(y_test, y_pred_sr),
                "mape_without_bagging": mean_absolute_percentage_error(y_test, y_pred_sr),
            })

        if use_ridge:
            sr_ridge = StackingRegressor(
                final_estimator=RidgeCV(),
                estimators=estimators,
            )
            sr_ridge.fit(X_train, y_train)
            new_context[key].update({
                "rmse_sr_ridge": root_mean_squared_error(y_test, sr_ridge.predict(X_test)),
                "mape_sr_ridge": mean_absolute_percentage_error(y_test, sr_ridge.predict(X_test)),
            })

        sr.fit(X_train, y_train)
        y_pred_sr = sr.predict(X_test)

        rmse_sr = root_mean_squared_error(y_test, y_pred_sr)
        mape_sr = mean_absolute_percentage_error(y_test, y_pred_sr)

        rmse_lr = root_mean_squared_error(y_test, lr.predict(X_test))
        mape_lr = mean_absolute_percentage_error(y_test, lr.predict(X_test))

        rmse_knn = root_mean_squared_error(y_test, knn.predict(X_test))
        mape_knn = mean_absolute_percentage_error(y_test, knn.predict(X_test))

        rmse_dt = root_mean_squared_error(y_test, dt_for_stack.predict(X_test))
        mape_dt = mean_absolute_percentage_error(y_test, dt_for_stack.predict(X_test))

        new_context[key].update({
            "rmse_sr": rmse_sr,
            "mape_sr": mape_sr,
            "rmse_dt": rmse_dt,
            "mape_dt": mape_dt,
            "rmse_lr": rmse_lr,
            "mape_lr": mape_lr,
            "rmse_knn": rmse_knn,
            "mape_knn": mape_knn,
        })
        return new_context

    @staticmethod
    def plot_comparing_metrics(
        metric_names: List[str],
        metric_values: List[Tuple[float, ...]],
        model_names: List[str],
        path: str,
    ) -> None:
        fig, axes = plt.subplots(len(metric_names), 1, figsize=(8, 4 * len(metric_names)), squeeze=False)
        
        for i, (name, values) in enumerate(zip(metric_names, metric_values)):
            ax = axes[i, 0]
            x_indices = range(len(values))
            
            bars = ax.bar(
                x_indices, 
                values, 
                width=1,
                color=['#4C72B0', '#DD8452', '#55A868', '#C44E52', '#8172B2'], 
                edgecolor='black', 
                alpha=0.85
            )
            
            for bar in bars:
                height = bar.get_height()
                ax.annotate(
                    f'{height:.3e}',
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha='center', 
                    va='bottom',
                    fontsize=9
                )

            ax.set_ylabel(name, fontsize=10)
            ax.set_xticks(list(x_indices))
            
            if model_names and len(model_names) == len(values):
                ax.set_xticklabels(model_names, fontsize=9)
            else:
                ax.set_xticklabels([f"Model {j+1}" for j in x_indices], fontsize=9)

            pad = 1.5
            ax.set_xlim(-0.5 - pad, len(values) - 0.5 + pad)
            
            ax.grid(axis='y', linestyle='--', alpha=0.5)
            ax.set_axisbelow(True)

        plt.tight_layout()
        plt.savefig(path, format='pdf')
        plt.close(fig)