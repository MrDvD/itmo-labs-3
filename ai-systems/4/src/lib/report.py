from typing import Any, Dict, List, Tuple
import matplotlib.pyplot as plt
from pandas import DataFrame
import scipy as sci

class ReportFiller:
    @staticmethod
    def preprocess_data(
        context: Dict[str, Any],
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

        new_context = context.copy()
        new_context['preprocessed_data'] = {
            'top_regions': top_regions,
            'normal_test': {
                'statistic': res.statistic,
                'pvalue': res.pvalue,
            },
        }
        return new_context, selected_df

    @staticmethod
    def plot_target_distribution(df: DataFrame, target: str, output_dir: str) -> None:
        plt.figure(figsize=(10, 6))
        plt.hist(df[target], bins=50, color='blue', alpha=0.7)
        plt.xlabel(target)
        plt.ylabel('Количество')
        plt.grid(axis='y', alpha=0.75)
        plt.savefig(f'{output_dir}/price_distribution.pdf')
        plt.close()

    @staticmethod
    def prepare_for_ml(
        df: DataFrame,
        target: str
    ):
        pass