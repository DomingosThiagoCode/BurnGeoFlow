"""Checkpoints locais para cálculos retrospectivos, segregados por entrada e código."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import platform
from tempfile import NamedTemporaryFile
from time import monotonic

import numpy as np
import psutil
import pyproj
import shapely


def _json(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def _gravar(path, dados):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        nome = Path(tmp.name)
        tmp.write(dados)
    try:
        nome.replace(path)
    finally:
        nome.unlink(missing_ok=True)


def codigo():
    raiz = Path(__file__).resolve().parents[1]
    nomes = [
        "analises/" + nome + ".py"
        for nome in (
            "retomada",
            "indicadores_patches",
            "paisagem",
            "regioes_moveis",
            "incrementos",
            "tr_igt",
        )
    ] + ["processamento/medida.py", "processamento/leitura.py"]
    return {nome: sha256((raiz / nome).read_bytes()).hexdigest() for nome in nomes}


class Retomada:
    def __init__(self, raiz, assinatura, evento, versao, verificar_fontes=None):
        self.verificar_fontes = verificar_fontes
        self.inicio = monotonic()
        self.evento = evento
        self.reusados = 0
        self.contexto = {}
        self.pico = 0
        self.processo = psutil.Process()
        deps = dict(
            entradas=assinatura,
            codigo=codigo(),
            evento=evento,
            versao=versao,
            python=platform.python_version(),
            plataforma=platform.platform(),
            numpy=np.__version__,
            shapely=shapely.__version__,
            geos=shapely.geos_version_string,
            pyproj=pyproj.__version__,
            proj=pyproj.proj_version_str,
        )
        self.chave = sha256(json.dumps(deps, sort_keys=True).encode()).hexdigest()
        self.pasta = Path(raiz) / self.chave
        _gravar(self.pasta / "dependencias.json", _json(deps).encode())

    def registrar(self, etapa, **detalhes):
        self.pico = max(self.pico, self.processo.memory_info().rss)
        self.contexto = dict(
            id_incendio=self.evento,
            etapa=etapa,
            reutilizados=self.reusados,
            segundos=round(monotonic() - self.inicio, 3),
            pico_rss_amostrado_bytes=self.pico,
            **detalhes,
        )
        _gravar(self.pasta / "estado.json", _json(self.contexto).encode())
        if (
            etapa != "intervalo"
            or detalhes["indice"] % 10 == 0
            or detalhes["indice"] == detalhes["total"]
        ):
            print("[ANÁLISE] " + _json(self.contexto), flush=True)

    def falha(self, exc):
        _gravar(
            self.pasta / "falha.json",
            _json(
                dict(**self.contexto, tipo=type(exc).__name__, mensagem=str(exc)[:1000])
            ).encode(),
        )

    def obter(self, nome):
        path = self.pasta / (nome + ".json")
        if not path.is_file():
            return None
        try:
            doc = json.loads(path.read_bytes())
            dados = doc["dados"]
            if (
                doc["nome"] != nome
                or doc["chave"] != self.chave
                or sha256(_json(dados).encode()).hexdigest() != doc["sha256"]
            ):
                raise ValueError("Conteúdo alterado")
        except (KeyError, TypeError, ValueError, UnicodeError) as exc:
            raise ValueError(
                f"Checkpoint inválido em {nome}. Preserve-o para diagnóstico."
            ) from exc
        self.reusados += 1
        return dados

    def salvar(self, nome, dados):
        doc = dict(
            chave=self.chave,
            nome=nome,
            dados=dados,
            sha256=sha256(_json(dados).encode()).hexdigest(),
        )
        _gravar(self.pasta / (nome + ".json"), _json(doc).encode())
