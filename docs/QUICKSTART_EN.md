# BurnGeoFlow quick start

BurnGeoFlow acquires GlobFire v2 data and explores changes in accumulated
burned area. The atlas at `/` provides maps, timelines, directional plots,
catalog search and a processing panel. The narrative at `/apresentacao/`
illustrates historical observations for event 24340828.

## Installation

Use Python 3.11 or newer, Node.js 24 and Git. Start from the repository
root. Create and activate the Python environment on Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

For Linux Bash:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

With the environment active, run the same commands on both platforms:

```sh
python -m pip install -r requirements.txt
cd frontend
npm ci
npm run build
cd ..
python iniciar_burngeoflow.py
```

Open <http://127.0.0.1:8000>. FastAPI serves the compiled frontend on
the loopback address `127.0.0.1`. After updating the source,
reinstall Python requirements and rebuild the frontend.

## Local inputs and Earth Engine

Inspect an event in the processing panel before starting a job. When valid
local P1/P2 inputs are available for the reference event, select **Local**
or run `python executar_pipeline.py --id 24340828 --origem local`. Inspect
and preserve legacy outputs before recalculating if you need them for
comparison. Run `python executar_pipeline.py --help` for configurable
input and output paths.

For a new event that requires remote acquisition, copy `.env.example` to
`.env`, set `EE_PROJECT_ID` to your Earth Engine-enabled Google Cloud
project, and run `earthengine authenticate`. Batch exports require
permission to write temporary assets. Check remote tasks and local logs
before retrying an interrupted job.

## Scientific scope

The default pipeline still uses legacy P1 and progressive P2. Connected
P1 and retrospective P2 are available as versioned experimental products.
The indicators describe observed burned-area geometry. External sensor
validation and independent confirmation are pending. Review the full
operating instructions, scientific decisions and validation protocol.
[Portuguese README](../README.md) · [Methodology](METODOLOGIA.md) ·
[Operational guide](REFERENCIA_OPERACIONAL.md) · [Draft validation protocol](PROTOCOLO_VALIDACAO_E5.md)
