from pathlib import Path
import subprocess
import cairosvg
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
            'throughput': round(len(ii) * f_sim / sum(ii) / 1e3, 2),
            'avg': {
                'n_lat': round(sum(n_lat) / len(n_lat)),
                'ii': round(sum(ii) / len(ii)),
            }
        }

    @staticmethod
    def plot_wavedrom_diagrams(base_path: str, pattern: str = "*.json"):
        root = Path(base_path)
        if not root.exists():
            raise FileNotFoundError(f"Base path does not exist: {root}")

        for json_path in sorted(root.rglob(pattern)):
            if not json_path.is_file():
                continue

            svg_path = json_path.with_suffix(".svg")
            pdf_path = json_path.with_suffix(".pdf")

            subprocess.run(
                [
                    "wavedrompy",
                    "--input",
                    str(json_path),
                    "--svg",
                    str(svg_path),
                ],
                check=True,
            )

            cairosvg.svg2pdf(url=str(svg_path), write_to=str(pdf_path))