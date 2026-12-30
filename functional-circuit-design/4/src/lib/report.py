from pathlib import Path
import cairosvg
import subprocess

class ReportFiller:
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