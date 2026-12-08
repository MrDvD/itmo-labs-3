from typing import Dict, Any, Literal
from pathlib import Path
import matplotlib.pyplot as plt

MetricKey = Literal["noise_level", "desync_level", "voltage_level"]

class ReportFiller:
    @staticmethod
    def encode_message(
        context: Dict[str, Any],
        message: str,
        encoding_table: Dict[str, str],
        key: str
    ) -> Dict[str, Any]:
        encoding_message = {
            'initial_message': message,
            'hex_list': list(),
            'binary_list': list(),
            'length': 0,
        }
        for c in message:
            if c in encoding_table:
                encoding_message['hex_list'].append(encoding_table[c])
                encoding_message['binary_list'] += list(bin(int(encoding_table[c], 16))[2:].zfill(8))
            else:
                raise ValueError(f"Character '{c}' not found in encoding table.")
        encoding_message['hex'] = ' '.join(encoding_message['hex_list'])
        binary_list = encoding_message['binary_list']
        binary_bytes = [''.join(binary_list[i:i+4]) for i in range(0, len(binary_list), 4)]
        encoding_message['binary'] = ' '.join(binary_bytes)
        encoding_message['length'] = len(message)

        new_context = context.copy()
        new_context[key] = encoding_message
        return new_context

    @staticmethod
    def measure_min_bandwidth(context: Dict[str, Any]) -> Dict[str, Any]:
        min_bandwidth = {
            'nrz': {
                'lower_harmonic': 1.3,
                'upper_harmonic': 6.3,
                'lower_harmonic_num': 8,
                'upper_harmonic_num': 40,
            },
            'rz': {
                'lower_harmonic': 5.0,
                'upper_harmonic': 10.9,
                'lower_harmonic_num': 32,
                'upper_harmonic_num': 70,
            },
            'm2': {
                'lower_harmonic': 5.9,
                'upper_harmonic': 10.9,
                'lower_harmonic_num': 38,
                'upper_harmonic_num': 70,
            },
            '4b5b': {
                'lower_harmonic': 2.5,
                'upper_harmonic': 8.3,
                'lower_harmonic_num': 20,
                'upper_harmonic_num': 66,
            },
            'scrambled': {
                'lower_harmonic': 2.5,
                'upper_harmonic': 7.5,
                'lower_harmonic_num': 16,
                'upper_harmonic_num': 48,
            },
        }

        for key in min_bandwidth:
            min_bandwidth[key]['bandwidth'] = (
                round(min_bandwidth[key]['upper_harmonic'] - min_bandwidth[key]['lower_harmonic'], 1)
            )

        new_context = context.copy()
        new_context['min_bandwidth'] = min_bandwidth
        return new_context

    @staticmethod
    def measure_max_levels(context: Dict[str, Any]) -> Dict[str, Any]:
        max_levels = {
            'nrz': {
                'noise_level': 0.10,
                'desync_level': 0.69,
                'voltage_level': 0.67,
            },
            'rz': {
                'noise_level': 0.04,
                'desync_level': 0.04,
                'voltage_level': 0.14,
            },
            'm2': {
                'noise_level': 0.06,
                'desync_level': 0.19,
                'voltage_level': 1.00,
            },
            '4b5b': {
                'noise_level': 0.0,
                'desync_level': 0.07,
                'voltage_level': 0.01,
            },
            'scrambled': {
                'noise_level': 0.03,
                'desync_level': 0.59,
                'voltage_level': 0.12,
            },
        }
        
        new_context = context.copy()
        new_context['max_levels'] = max_levels
        return new_context

    @staticmethod
    def estimate_error_rate(context: Dict[str, Any]) -> Dict[str, Any]:
        error_rate = {
            'nrz': 4.39,
            'rz': 1.5,
            'm2': 0.08,
            '4b5b': 1.19,
            'scrambled': 1.92,
        }

        new_context = context.copy()
        new_context['error_rate'] = error_rate
        return new_context

    @staticmethod
    def calculate_real_channel_levels(context: Dict[str, Any], max_levels: Dict[str, Any]) -> Dict[str, Any]:
        noise_level = round(sum([max_levels[key]['noise_level'] for key in max_levels]) / len(max_levels), 2)
        desync_level = round(sum([max_levels[key]['desync_level'] for key in max_levels]) / len(max_levels), 2)
        voltage_level = round(sum([max_levels[key]['voltage_level'] for key in max_levels]) / len(max_levels), 2)

        new_context = context.copy()
        new_context['real_channel_levels'] = {
            'noise_level': noise_level,
            'desync_level': desync_level,
            'threshold_voltage': voltage_level,
        }
        return new_context

    @staticmethod
    def measure_real_bandwidth(context: Dict[str, Any]) -> Dict[str, Any]:
        real_channel_bandwidth = {
            'nrz': {
                'lower_harmonic': 1.9,
                'upper_harmonic': 6.3,
                'lower_harmonic_num': 12,
                'upper_harmonic_num': 40,
            },
            'rz': {
                'lower_harmonic': 1.3,
                'upper_harmonic': 8.8,
                'lower_harmonic_num': 8,
                'upper_harmonic_num': 56,
            },
            'm2': {
                'lower_harmonic': 3.8,
                'upper_harmonic': 8.8,
                'lower_harmonic_num': 24,
                'upper_harmonic_num': 56,
            },
            '4b5b': {
                'lower_harmonic': 0.8,
                'upper_harmonic': 6.0,
                'lower_harmonic_num': 6,
                'upper_harmonic_num': 48,
            },
            'scrambled': {
                'lower_harmonic': 0.6,
                'upper_harmonic': 5.6,
                'lower_harmonic_num': 4,
                'upper_harmonic_num': 36,
            },
        }

        for key in real_channel_bandwidth:
            real_channel_bandwidth[key]['bandwidth'] = (
                round(real_channel_bandwidth[key]['upper_harmonic'] - real_channel_bandwidth[key]['lower_harmonic'], 1)
            )
        
        new_context = context.copy()
        new_context['real_channel_bandwidth'] = real_channel_bandwidth
        return new_context

    @staticmethod
    def save_metric_plot(
        max_levels: dict[str, dict[str, float]],
        output_path: str,
        metric: MetricKey,
    ):
        methods = list(max_levels.keys())
        values = [max_levels[method][metric] for method in methods]
        display_labels = [
            m.upper() if m in {"nrz", "rz", "m2"} else m.capitalize()
            for m in methods
        ]
        colors = ["#4C72B0", "#55A868", "#C44E52", "#8172B3", "#CCB974"]

        fig, ax = plt.subplots(figsize=(7, 4))
        bars = ax.bar(
            display_labels,
            values,
            width=1.0,
            color=colors[: len(methods)],
            edgecolor="black",
            linewidth=0.6,
        )
        ax.set_ylabel("Value")
        ax.set_ylim(0, max(values, default=0) * 1.15 or 1.0)
        ax.grid(axis="y", linestyle="--", alpha=0.5)
        ax.bar_label(bars, fmt="%.2f", padding=3)

        fig.tight_layout()
        fig.savefig(output_path, format="pdf")
        plt.close(fig)