import re
import subprocess
from typing import Dict, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
import common.config as config
import uvicorn
import os
from pathlib import Path

app = FastAPI()
cfg = config.load('config.yml')
api = cfg['api']

LTSPICE_EXE = os.getenv("LTSPICE_PATH", "")
SCHEMAS_DIR = Path('/schemas')

@app.get(f"{api['prefix']}{api['generate_images_endpoint']}")
def generate_images():
    subprocess.run(["bash", "/app/.devcontainer/screenshots.sh"], check=True)
    return

@app.get(f"{api['prefix']}{api['schemas_endpoint']}/{{schema_number}}")
async def get_schema_image(schema_number: int):
    if schema_number < 1:
        raise HTTPException(404)

    filename = f"schema{schema_number}.png"
    target = (SCHEMAS_DIR / filename).resolve()

    return FileResponse(
        target,
        filename=filename,
    )

@app.get(f"{api['prefix']}{api['oscillograms_endpoint']}/{{oscillogram_number}}")
async def get_oscillogram_image(oscillogram_number: int):
    if oscillogram_number < 1:
        raise HTTPException(404)

    filename = f"osc_schema{oscillogram_number}.png"
    target = (SCHEMAS_DIR / filename).resolve()

    return FileResponse(
        target,
        filename=filename,
    )

def parse_ltspice_log(log_path: str | Path) -> List[Dict[str, Optional[float]]]:
    text = Path(log_path).read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    step_freqs: List[float] = []
    for line in lines:
        m = re.match(r"^\s*\.step\s+f=([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)", line)
        if m:
            step_freqs.append(float(m.group(1)))

    measurements: Dict[str, Dict[int, Optional[float]]] = {}
    current_meas: Optional[str] = None
    in_table = False

    for line in lines:
        m_header = re.match(r"^\s*Measurement:\s+(\S+)\s*$", line)
        if m_header:
            current_meas = m_header.group(1)
            measurements.setdefault(m_header.group(1), {})
            in_table = False
            continue

        m_fail = re.match(r'^\s*Measurement\s+"([^"]+)"\s+FAIL\'ed', line)
        if m_fail:
            measurements.setdefault(m_fail.group(1), {})
            continue

        if current_meas is not None:
            if re.match(r"^\s*step(?:\s|$)", line):
                in_table = True
                continue

            if in_table:
                parts = line.strip().split()
                if len(parts) >= 2 and parts[0].isdigit():
                    step_idx = int(parts[0])
                    try:
                        measurements[current_meas][step_idx] = float(parts[1])
                    except ValueError:
                        measurements[current_meas][step_idx] = None
                elif line.strip() == "":
                    current_meas = None
                    in_table = False

    all_steps = sorted(
        {
            *(range(1, len(step_freqs) + 1)),
            *(s for d in measurements.values() for s in d.keys()),
        }
    )

    meas_names = list(measurements.keys())
    result: List[Dict[str, Optional[float]]] = []

    for s in all_steps:
        row: Dict[str, Optional[float]] = {
            "step": s,
            "f": step_freqs[s - 1] if 1 <= s <= len(step_freqs) else None,
        }
        for name in meas_names:
            row[name] = measurements[name].get(s)
        result.append(row)

    return result

@app.get(f"{api['prefix']}{api['measurements_endpoint']}")
async def get_measurements():
    filename_1 = "LAB2.7.log"
    target_1 = (SCHEMAS_DIR / filename_1).resolve()
    data_1 = parse_ltspice_log(target_1)

    filename_2 = "LAB2.8.log"
    target_2 = (SCHEMAS_DIR / filename_2).resolve()
    data_2 = parse_ltspice_log(target_2)

    return {
        "voltage_resonance": data_1,
        "current_resonance": data_2,
    }

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=api['port'])