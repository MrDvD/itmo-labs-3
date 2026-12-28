from typing import List, Dict, Any

class ReportFiller:
    @staticmethod
    def calc_pipeline_metrics(
        n_lat: List[int],
        ii: List[int],
        f_sim: float,
    ) -> Dict[str, Any]:
        return {
            'n_lat': n_lat,
            't_lat': [n / f_sim * 1e9 for n in n_lat],
            'ii': ii,
            'throughput': len(ii) * f_sim / sum(ii) / 1e3,
        }