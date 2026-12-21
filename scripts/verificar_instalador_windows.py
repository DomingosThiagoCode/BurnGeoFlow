"""Exercita o atalho Windows em cópia temporária limpa, sem conta ou requisição GEE."""

import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import zipfile


def verificar(raiz):
    if os.name != "nt":
        raise OSError("O instalador .cmd deve ser verificado no Windows")
    with TemporaryDirectory() as tmp:
        base = Path(tmp) / "instalacao isolada"
        base.mkdir()
        for arquivo in [
            "BAIXAR_PATCHES.cmd",
            "requirements-patches.txt",
            "baixar_patches.py",
            "executar_pipeline.py",
        ]:
            shutil.copy2(raiz / arquivo, base)
        shutil.copytree(
            raiz / "burngeoflow",
            base / "burngeoflow",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        features = []
        for i, x in enumerate((-56.99, -56.98), 1):
            anel = [[-57, -17], [x, -17], [x, -16.99], [-57, -16.99], [-57, -17]]
            features.append(
                dict(
                    type="Feature",
                    properties=dict(id_incendio=123, rank=1, data=f"2020-01-0{i}"),
                    geometry=dict(type="Polygon", coordinates=[anel]),
                )
            )
        entrada = base / "P1 local.geojson"
        entrada.write_text(
            json.dumps(dict(type="FeatureCollection", features=features)),
            encoding="utf8",
        )
        env = {**os.environ, "PYTHONUTF8": "1", "BURNGEOFLOW_SEM_EXPLORER": "1"}
        subprocess.run(
            ["cmd.exe", "/d", "/c", "BAIXAR_PATCHES.cmd"],
            input='123\n"P1 local.geojson"\n\n',
            cwd=base,
            env=env,
            text=True,
            check=True,
            timeout=420,
        )
        subprocess.run(
            [str(base / ".venv-patches/Scripts/python.exe"), "-m", "pip", "check"],
            cwd=base,
            check=True,
        )
        for suite in ("test_homologar_piloto.py", "test_confirmar_e5.py"):
            subprocess.run(
                [str(base / ".venv-patches/Scripts/python.exe"), "-m", "unittest",
                 "discover", "-s", "tests", "-p", suite, "-v"],
                cwd=raiz,
                env=env,
                check=True,
                timeout=120,
            )
        with zipfile.ZipFile(base / "Downloads/BurnGeoFlow_123.zip") as z:
            if z.testzip():
                raise ValueError("Falha no CRC do ZIP")
            d = json.loads(z.read("indicadores-retro-3/indicadores.json"))
            if (
                d["id_incendio"] != 123
                or len(d["indicadores"]) != 1
                or len(d["pontos"]) != 10
            ):
                raise ValueError(
                    "Indicadores não correspondem às duas posições sintéticas"
                )
    print(
        "Instalação limpa, atalho, caminho com espaços, ZIP e indicadores verificados."
    )


if __name__ == "__main__":
    verificar(Path(__file__).resolve().parents[1])
