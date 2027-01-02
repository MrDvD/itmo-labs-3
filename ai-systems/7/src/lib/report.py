import time

from pandas import DataFrame, Series
import pandas as pd
import numpy as np
from typing import Any, Dict, List, Tuple
from pathlib import Path
from matplotlib import pyplot as plt
import math
from sklearn.base import BaseEstimator
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

class MyRandomForest(BaseEstimator):
    def __init__(
        self,
        n_estimators: int = 100,
        max_features: int | None = None,
        max_depth: int | None = None,
        min_samples_split: int = 2,
        min_samples_leaf: int = 1,
        random_state: int | None = None,
    ):
        self.n_estimators = n_estimators
        self.max_features = max_features
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.random_state = random_state
        self.trees: List[DecisionTreeClassifier] = []

    def fit(self, X: DataFrame, y: DataFrame) -> None:
        self.trees = []
        for i in range(self.n_estimators):
            random_state = self.random_state + i if self.random_state is not None else None
            X_boot = X.sample(
                n=len(X),
                replace=True,
                random_state=random_state
            )
            y_boot = y.loc[X_boot.index]
            tree = DecisionTreeClassifier(
                max_features=self.max_features,
                max_depth=self.max_depth,
                min_samples_split=self.min_samples_split,
                min_samples_leaf=self.min_samples_leaf,
                random_state=random_state,
            )
            tree.fit(X_boot, y_boot)
            self.trees.append(tree)

    def predict_proba(self, X: DataFrame) -> DataFrame:
        classes = self.trees[0].classes_
        per_class_means = {}

        for c_idx, cls in enumerate(classes):
            cols = [
                pd.Series(
                    pd.DataFrame(tree.predict_proba(X)).iloc[:, c_idx].to_numpy(),
                    index=X.index,
                )
                for tree in self.trees
            ]
            per_class_means[cls] = pd.concat(cols, axis=1).mean(axis=1)

        self.classes_ = classes

        return pd.DataFrame(per_class_means, index=X.index)

    def predict(self, X: DataFrame) -> Series:
        proba_df = self.predict_proba(X)
        return proba_df.idxmax(axis=1)

class ReportFiller:
    @staticmethod
    def plot_distributions(
        df: DataFrame,
        features: List[str],
        pics_dir: Path,
        bins: int = 30,
        prefix: str = "distributions",
    ) -> List[Path]:
        valid_features = [col for col in features if col in df.columns]
        if not valid_features:
            return []

        output_dir = Path(pics_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        max_per_pdf = 6
        ncols = 2
        saved_paths: List[Path] = []

        chunks = [
            valid_features[i : i + max_per_pdf]
            for i in range(0, len(valid_features), max_per_pdf)
        ]

        for page_idx, chunk in enumerate(chunks, start=1):
            nrows = math.ceil(len(chunk) / ncols)
            fig, axes = plt.subplots(
                nrows=nrows,
                ncols=ncols,
                figsize=(12, 4 * nrows),
                constrained_layout=True,
            )
            axes_flat = axes.ravel() if hasattr(axes, "ravel") else [axes]

            for ax, col in zip(axes_flat, chunk):
                series = df[col].dropna()
                if pd.api.types.is_numeric_dtype(series):
                    ax.hist(series, bins=bins, edgecolor="black", alpha=0.75)
                else:
                    counts = series.astype(str).value_counts().head(20)
                    ax.bar(counts.index, counts.values, alpha=0.75)
                    ax.tick_params(axis="x", rotation=45)

                ax.set_title(col)
                ax.set_ylabel("Count")

            for ax in axes_flat[len(chunk) :]:
                ax.set_visible(False)

            pdf_path = output_dir / f"{prefix}_{page_idx:02d}.pdf"
            fig.savefig(pdf_path, format="pdf")
            plt.close(fig)
            saved_paths.append(pdf_path)

        return saved_paths

    @staticmethod
    def plot_classes_distribution(
        df: DataFrame,
        features: List[str],
        pics_dir: Path,
        prefix: str = "classes_distribution",
    ) -> List[Path]:
        valid_features = [col for col in features if col in df.columns]
        if not valid_features:
            return []

        output_dir = Path(pics_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        max_per_pdf = 6
        ncols = 2
        saved_paths: List[Path] = []

        chunks = [
            valid_features[i : i + max_per_pdf]
            for i in range(0, len(valid_features), max_per_pdf)
        ]

        for page_idx, chunk in enumerate(chunks, start=1):
            nrows = math.ceil(len(chunk) / ncols)
            fig, axes = plt.subplots(
                nrows=nrows,
                ncols=ncols,
                figsize=(12, 4 * nrows),
                constrained_layout=True,
            )
            axes_flat = axes.ravel() if hasattr(axes, "ravel") else [axes]

            for ax, col in zip(axes_flat, chunk):
                counts = df[col].dropna().astype(str).value_counts().sort_index()
                ax.bar(counts.index, counts.values, alpha=0.75)
                ax.tick_params(axis="x", rotation=45)
                ax.set_title(col)
                ax.set_ylabel("Count")

            for ax in axes_flat[len(chunk) :]:
                ax.set_visible(False)

            pdf_path = output_dir / f"{prefix}_{page_idx:02d}.pdf"
            fig.savefig(pdf_path, format="pdf")
            plt.close(fig)
            saved_paths.append(pdf_path)

        return saved_paths
        

    @staticmethod
    def make_eda(
        df: DataFrame,
        input_features: List[str],
        target: str
    ) -> Tuple[DataFrame, Series, List[str]]:
        if df.isna().sum().sum() > 0:
            raise ValueError("Found unhandled missing values.")

        X = df[input_features].copy()
        y = df[target].copy()

        X = pd.get_dummies(X).copy()
        
        return X, y, X.columns.tolist()

    @staticmethod
    def _macro_auc(model: Any, X_test: DataFrame, y_test: Series) -> float:
        proba = model.predict_proba(X_test)
        proba_df = (
            proba
            if isinstance(proba, DataFrame)
            else pd.DataFrame(proba, index=X_test.index, columns=model.classes_)
        )

        classes = np.asarray(model.classes_)
        if len(classes) == 2:
            y_bin = (np.asarray(y_test) == classes[1]).astype(int)
            return float(roc_auc_score(y_bin, proba_df.iloc[:, 1].to_numpy()))

        present = [c for c in classes if c in set(y_test)]
        aligned = proba_df[present].to_numpy()
        return float(
            roc_auc_score(
                y_test,
                aligned,
                labels=present,
                multi_class="ovr",
                average="macro",
            )
        )

    @staticmethod
    def compare_forests(
        X: DataFrame,
        y: Series,
        random_state: int | None = None
    ) -> Dict[str, Any]:
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=random_state)

        my_forest = MyRandomForest(
            random_state=random_state
        )
        t0_my = time.perf_counter()
        my_forest.fit(X_train, y_train)
        t1_my = time.perf_counter()
        y_pred_my = my_forest.predict(X_test)
        auc_my = ReportFiller._macro_auc(my_forest, X_test, y_test)

        t0_their = time.perf_counter()
        their_forest = RandomForestClassifier(
            random_state=random_state
        )
        their_forest.fit(X_train, y_train)
        t1_their = time.perf_counter()
        y_pred_their = their_forest.predict(X_test)
        auc_their = ReportFiller._macro_auc(their_forest, X_test, y_test)

        return {
            'my': {
                'auc': auc_my,
                'train_time': t1_my - t0_my
            },
            'sklearn': {
                'auc': auc_their,
                'train_time': t1_their - t0_their
            }
        }

    @staticmethod
    def plot_forests_comparison(
        comparison_results: Dict[str, Any],
        pics_dir: Path,
        filename: str = "forests_comparison.pdf",
    ):
        output_dir = Path(pics_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        models = list(comparison_results.keys())
        aucs = [comparison_results[m]["auc"] for m in models]
        train_times = [comparison_results[m]["train_time"] for m in models]

        fig, (ax_auc, ax_time) = plt.subplots(
            nrows=1,
            ncols=2,
            figsize=(10, 4),
            constrained_layout=True,
        )

        bars_auc = ax_auc.bar(models, aucs, alpha=0.8)
        ax_auc.set_title("AUC")
        ax_auc.set_ylabel("AUC")
        ax_auc.tick_params(axis="x")
        ax_auc.bar_label(bars_auc, fmt="%.4f", padding=3)

        bars_time = ax_time.bar(models, train_times, alpha=0.8)
        ax_time.set_title("Training Time")
        ax_time.set_ylabel("Seconds")
        ax_time.tick_params(axis="x")
        ax_time.bar_label(bars_time, fmt="%.3f", padding=3)

        pdf_path = output_dir / filename
        fig.savefig(pdf_path, format="pdf")
        plt.close(fig)