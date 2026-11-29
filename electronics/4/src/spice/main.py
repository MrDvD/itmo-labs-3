import re
import subprocess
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
    if schema_number < 1 or schema_number > 3:
        raise HTTPException(404)

    filename = f"schema{schema_number}.png"
    target = (SCHEMAS_DIR / filename).resolve()

    return FileResponse(
        target,
        filename=filename,
    )

@app.get(f"{api['prefix']}{api['oscillograms_endpoint']}/{{oscillogram_number}}")
async def get_oscillogram_image(oscillogram_number: int):
    if oscillogram_number < 1 or oscillogram_number > 3:
        raise HTTPException(404)

    filename = f"osc_schema{oscillogram_number}.png"
    target = (SCHEMAS_DIR / filename).resolve()

    return FileResponse(
        target,
        filename=filename,
    )

@app.get(f"{api['prefix']}{api['vax1_endpoint']}")
async def get_vax1_params():
    log_path = '/schemas/1.log'
    try:
        with open(log_path, 'r') as f:
            content = f.read()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Log file not found")
    
    vax_s_match = re.search(r'vax_s:\s*-I\(V2\)=([-\d\.]+)\s+at\s+([\d\.]+)', content)
    vax_e_match = re.search(r'vax_e:\s*-I\(V2\)=([-\d\.]+)\s+at\s+([\d\.]+)', content)
    
    if not vax_s_match or not vax_e_match:
        raise HTTPException(status_code=500, detail="Could not parse vax parameters from log file")
    
    return {
        "mid": float(vax_s_match.group(1)),
        "max": float(vax_e_match.group(1)),
    }

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=api['port'])