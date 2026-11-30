from lib.functions import Functions
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import math

class ReportFiller:
    @staticmethod
    def plot_function_domain(path: str):
        cbrt_grid = np.ones((1, 2 ** 16), dtype=np.uint8)
        sqrt_grid = np.ones((1, 2 ** 16), dtype=np.uint8)

        bit_len = 16
        byte_count = math.ceil(bit_len / 8)
        f = Functions(bit_len)
        for i, b in enumerate(range(0, 2 ** bit_len)):
            x = b.to_bytes(byte_count, "big", signed=False)
            try:
                res = f.sqrt(x)
                res_val = int.from_bytes(res, "big", signed=False)
                if res_val != math.floor(math.sqrt(b)):
                    sqrt_grid[0, i] = 0
                    print("Mismatch for sqrt({}): expected {}, got {}".format(b, math.floor(math.sqrt(b)), res_val))
            except ValueError:
                sqrt_grid[0, i] = 0
                print("ValueError for sqrt({})".format(b))
        for i, a in enumerate(range(0, 2 ** bit_len)):
            x = a.to_bytes(byte_count, "big", signed=False)
            try:
                res = f.cbrt(x)
                res_val = int.from_bytes(res, "big", signed=False)
                if res_val != f.bin_cbrt(a):
                    cbrt_grid[0, i] = 0
                    print("Mismatch for cbrt({}): expected {}, got {}".format(a, f.bin_cbrt(a), res_val))
            except ValueError:
                cbrt_grid[0, i] = 0
                print("ValueError for cbrt({})".format(a))

        fig, axes = plt.subplots(nrows=2, ncols=1, figsize=(10, 4))
        
        cmap = ListedColormap(["#e74c3c", "#2ecc71"])

        cbrt_float = cbrt_grid.astype(float)
        sqrt_float = sqrt_grid.astype(float)

        axes[0].imshow(
            cbrt_float,
            aspect="auto",
            cmap=cmap,
            vmin=0,
            vmax=1,
            extent=[0, 2 ** 16, 0, 1],
            interpolation="nearest"
        )
        axes[0].set_ylabel("cbrt", fontsize=10)
        axes[0].set_yticks([])

        axes[1].imshow(
            sqrt_float,
            aspect="auto",
            cmap=cmap,
            vmin=0,
            vmax=1,
            extent=[0, 2 ** 16, 0, 1],
            interpolation="nearest"
        )
        axes[1].set_ylabel("sqrt", fontsize=10)
        axes[1].set_yticks([])
        axes[1].set_xlabel("Input value (0 to $2^{16}-1$)", fontsize=10)

        legend_elements = [
            Patch(facecolor="#2ecc71", label="Valid"),
            Patch(facecolor="#e74c3c", label="Mismatch")
        ]
        fig.legend(handles=legend_elements, loc="upper right", bbox_to_anchor=(0.99, 0.95))

        plt.tight_layout(rect=[0, 0, 1, 0.90])
        plt.savefig(path, dpi=300)
        plt.close(fig)