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

Use **Processamento** in the atlas or the current `--patches` command.
The first command reads a local accumulated P1 file. The second reads
an existing raw cache for the event. Both work offline.

```sh
python executar_pipeline.py --patches --id 24340828 --origem local --p1 path/to/P1_componentes_24340828.geojson
python executar_pipeline.py --patches --id 24340828 --origem brutos
```

Each successful run creates a new ZIP under `execucoes/ID/patches/KEY`.
The ZIP contains P1, P2, the series, provenance and retrospective indicators.
If the analysis stops after geometry export, check the error before using
the ZIP. Resume with the same input to reuse compatible checkpoints.
Running without `--patches` invokes the historical workflow.

For a new event that requires remote acquisition, copy `.env.example` to
`.env`, set `EE_PROJECT_ID` to your Earth Engine-enabled Google Cloud
project, and run `earthengine authenticate`. Batch exports require
permission to write temporary assets. Check remote tasks and local logs
before retrying an interrupted job.

## Scientific scope

The atlas uses connected P1 and reconstructs P2 backwards from the largest
final component through positive area overlap. P2 may start later than P1.
A single observation has no temporal transitions.
The [12-event pilot](RESULTADOS_PILOTO.md) found 158 comparable directions
in 163 P2 intervals. Only three fires supported the temporal block comparison.
The mean improvement changed sign when one fire was left out.
The [internal confirmation](RESULTADOS_E5.md) covered 16 new fires.
Eleven had enough valid observations. Adding centroid motion and shape
change reduced error in 10 of 11 relative to event metrics plus P2 area
share. The median change in mean absolute error was −0.03054. Compared
with the training mean, the extended model improved in 6 of 11 and
the average errors were nearly identical. [Event table](confirmacao/eventos_e5.csv)
and [figure](confirmacao/comparacao_e5.svg).

The indicators describe contemporaneous geometry. Forecasting and
external sensor validation remain outside the scope of this test. Review the full
operating instructions, scientific decisions and validation protocol.
[Portuguese README](../README.md) · [Methodology](METODOLOGIA.md) ·
[Operational guide](REFERENCIA_OPERACIONAL.md) · [Validation protocol](PROTOCOLO_VALIDACAO_E5.md)
