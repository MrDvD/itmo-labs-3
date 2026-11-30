from lib.functions import Functions
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

class ReportFiller:
    @staticmethod
    def plot_function_domain(path: str, size: int):
        domain_grid = np.ones((2 ** 4 // size, 2 ** 4 // size), dtype=np.uint8)

        f = Functions(16)
        for i, a in enumerate(range(0, 2 ** 4, size)):
            x = a.to_bytes(2, "big", signed=False)
            for j, b in enumerate(range(0, 2 ** 4, size)):
                y = b.to_bytes(2, "big", signed=False)
                try:
                    f.f(x, y)
                except ValueError:
                    domain_grid[j, i] = 0

        fig, ax = plt.subplots(figsize=(8, 8))
        
        # Red for ValueError (0), Green for Valid (1)
        cmap = ListedColormap(["#e74c3c", "#2ecc71"])
        ax.imshow(
            domain_grid,
            origin="lower",
            extent=[0, 2 ** 4, 0, 2 ** 4],
            cmap=cmap,
            vmin=0,
            vmax=1,
            interpolation="nearest",
            aspect="equal",
        )

        ax.set_xlabel("a")
        ax.set_ylabel("b")

        legend_elements = [
            Patch(facecolor="#2ecc71", label="Valid Domain"),
            Patch(facecolor="#e74c3c", label="ValueError")
        ]
        ax.legend(handles=legend_elements, loc="upper right")

        print(domain_grid.sum(), domain_grid.size)   # 256 256  -> all valid, it's the norm bug
        print(np.unique(domain_grid))                # [1]     -> confirms uniform

        plt.tight_layout()
        plt.savefig(path, dpi=300)
        plt.close(fig)