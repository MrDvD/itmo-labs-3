import os
import lib.config as config
from lib.artifacts import ArtifactsFiller
from typing import Any, Dict

from lib.report import ReportFiller

if __name__ == "__main__":
    cfg = config.load('config.yml')

    report_dir = cfg['report']['dir']
    pics_path = os.path.join(report_dir, 'pics')
    
    context: Dict[str, Any] = {}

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

    b4b5_table = {
        "0000": "11110", "0001": "01001", "0010": "10100", "0011": "10101",
        "0100": "01010", "0101": "01011", "0110": "01110", "0111": "01111",
        "1000": "10010", "1001": "10011", "1010": "10110", "1011": "10111",
        "1100": "11010", "1101": "11011", "1110": "11100", "1111": "11101",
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

    artifacts = ArtifactsFiller(context, [cfg['report']['dir']])
    artifacts.compile_patterns()