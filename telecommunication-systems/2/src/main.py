import os
import lib.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict

from lib.report import ReportFiller

if __name__ == "__main__":
    cfg = config.load('config.yml')

    report_dir = cfg['report']['dir']
    pics_path = os.path.join(report_dir, 'pics')

    noise_metric_path = os.path.join(pics_path, 'noise_metric.pdf')
    desync_metric_path = os.path.join(pics_path, 'desync_metric.pdf')
    voltage_metric_path = os.path.join(pics_path, 'voltage_metric.pdf')
    
    context: Dict[str, Any] = {
        'noise_metric_path': os.path.relpath(noise_metric_path, report_dir),
        'desync_metric_path': os.path.relpath(desync_metric_path, report_dir),
        'voltage_metric_path': os.path.relpath(voltage_metric_path, report_dir),
    }

    encoding_table = {
        "A": "41", "N": "4E", "a": "61", "n": "6E", " ": "20",
        "B": "42", "O": "4F", "b": "62", "o": "6F", ",": "2C",
        "C": "43", "P": "50", "c": "63", "p": "70", ".": "2E",
        "D": "44", "Q": "51", "d": "64", "q": "71", "0": "30",
        "E": "45", "R": "52", "e": "65", "r": "72", "1": "31",
        "F": "46", "S": "53", "f": "66", "s": "73", "2": "32",
        "G": "47", "T": "54", "g": "67", "t": "74", "3": "33",
        "H": "48", "U": "55", "h": "68", "u": "75", "4": "34",
        "I": "49", "V": "56", "i": "69", "v": "76", "5": "35",
        "J": "4A", "W": "57", "j": "6A", "w": "77", "6": "36",
        "K": "4B", "X": "58", "k": "6B", "x": "78", "7": "37",
        "L": "4C", "Y": "59", "l": "6C", "y": "79", "8": "38",
        "M": "4D", "Z": "5A", "m": "6D", "z": "7A", "9": "39",
    }

    context = ReportFiller.encode_message(
        context,
        cfg['initial_message'],
        encoding_table,
        'encoding_message'
    )
    context = ReportFiller.measure_min_bandwidth(context)
    context = ReportFiller.measure_max_levels(context)
    context = ReportFiller.estimate_error_rate(context)
    context = ReportFiller.calculate_real_channel_levels(
        context,
        context['max_levels'],
    )
    context = ReportFiller.measure_real_bandwidth(context)

    ReportFiller.save_metric_plot(
        context['max_levels'],
        noise_metric_path,
        'noise_level',
    )
    ReportFiller.save_metric_plot(
        context['max_levels'],
        desync_metric_path,
        'desync_level',
    )
    ReportFiller.save_metric_plot(
        context['max_levels'],
        voltage_metric_path,
        'voltage_level',
    )

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()