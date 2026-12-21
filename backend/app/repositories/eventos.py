"""Repositório de leitura de execuções locais; nenhuma alteração no pipeline."""
from __future__ import annotations

import csv
from datetime import date
from functools import lru_cache
from hashlib import sha256
import json
import math
import re
import zipfile
from pathlib import Path
from typing import Any

from backend.app.core.errors import DadosInconsistentes, EventoNaoEncontrado
from backend.app.repositories.geojson_index import IndiceGeoJSON, validar_data


@lru_cache(maxsize=128)
def _ler_tabela_cache(caminho: str, tamanho: int, modificado_ns: int) -> tuple:
    with Path(caminho).open(encoding="utf-8-sig", newline="") as arq:
        rows = list(csv.DictReader(arq))
    return tuple(tuple(row.items()) for row in rows)


@lru_cache(maxsize=128)
def _ler_json_cache(caminho: str, tamanho: int, modificado_ns: int) -> dict:
    with Path(caminho).open(encoding="utf-8") as arq:
        obj = json.load(arq)
    if not isinstance(obj, dict):
        raise DadosInconsistentes(f"JSON não é objeto: {caminho}")
    return obj


@lru_cache(maxsize=128)
def _sha_cache(caminho: str, tamanho: int, modificado_ns: int) -> str:
    h = sha256()
    with Path(caminho).open("rb") as arq:
        for bloco in iter(lambda: arq.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def _hash_arquivo(caminho: Path) -> str:
    s = caminho.stat()
    return _sha_cache(str(caminho), s.st_size, s.st_mtime_ns)


def _csv_rows(caminho: Path) -> list[dict]:
    if not caminho.is_file():
        return []
    s = caminho.stat()
    return [dict(t) for t in _ler_tabela_cache(
        str(caminho), s.st_size, s.st_mtime_ns,
    )]


def _json_obj(caminho: Path) -> dict:
    if not caminho.is_file():
        return {}
    s = caminho.stat()
    return dict(_ler_json_cache(
        str(caminho), s.st_size, s.st_mtime_ns,
    ))


@lru_cache(maxsize=128)
def _conferir_serie_zip(pacote: str, tamanho: int, modificado_ns: int, digest: str):
    with zipfile.ZipFile(pacote) as z:
        if sha256(z.read("serie.csv")).hexdigest() != digest:
            raise DadosInconsistentes("Série de patches diverge do ZIP publicado")


class RepositorioEventos:
    """Filesystem é a fonte da verdade. SQLite só fará sentido para jobs."""

    def __init__(self, execucoes: Path):
        self.base = Path(execucoes).expanduser().resolve()

    def arquivos(self, incendio: int) -> dict[str, Path]:
        if not isinstance(incendio, int) or incendio <= 0:
            raise EventoNaoEncontrado("ID de evento inválido")
        raiz = self.base / str(incendio)
        # Cada exportação é publicada atomicamente em um diretório de job.
        # Nunca combinar P1/P2 dessa versão com indicadores da execução histórica.
        pasta_patches = raiz / "patches"
        candidatos = []
        if pasta_patches.is_dir():
            for pasta in pasta_patches.iterdir():
                if not pasta.is_dir() or not re.fullmatch(r"[a-f0-9-]{32,36}", pasta.name):
                    continue
                manifesto = pasta / "manifesto.json"
                # O manifesto identifica uma publicação final; se um
                # artefato desaparecer depois, não voltar silenciosamente
                # a um pacote mais antigo ou ao P2 progressivo.
                if manifesto.is_file():
                    candidatos.append((manifesto.stat().st_mtime_ns, pasta.name, pasta))
        atual = max(candidatos)[2] if candidatos else None
        dados = atual if atual else raiz / "dados" / f"estudo_caso_{incendio}"
        resultados = (atual if atual else raiz) / "resultados"
        arquivos = {
            "raiz": atual if atual else raiz,
            "p1": dados / f"P1_componentes_{incendio}.geojson",
            "p2": dados / f"P2_regiao_movel_{incendio}.geojson",
            "serie": resultados / "etapa5" / f"serie_diaria_integrada_{incendio}.csv",
            "transicoes": resultados / "etapa5" / f"transicoes_integradas_{incendio}.csv",
            "resumo5": resultados / "etapa5" / f"resumo_etapa5_{incendio}.json",
            "resumo6": resultados / "etapa6" / f"resumo_validacao_{incendio}.json",
            "resumo4": resultados / "etapa4" / f"resumo_regiao_movel_{incendio}.json",
            "pontos_tr": resultados / "etapa4" / f"pontos_representativos_{incendio}.csv",
            "segmentos_tr": resultados / "etapa4" / f"segmentos_trajetorias_{incendio}.csv",
            "indicadores_tr": resultados / "etapa4" / f"indicadores_regiao_{incendio}.csv",
        }
        if atual:
            arquivos.update({
                "serie": atual / "serie.csv",
                "manifesto_patches": atual / "manifesto.json",
            })
        return arquivos

    def estado_local(self, incendio: int) -> dict:
        """Identifica produtos já publicados, sem executar a análise ou o GEE."""
        from burngeoflow.analises.indicadores_patches import VERSAO

        arquivos = self.arquivos(incendio)
        estado = {k: arquivos[k].is_file() for k in ("p1", "p2", "serie")}
        estado.update(patches="manifesto_patches" in arquivos, processado=False)
        if not estado["patches"] or not all(estado[k] for k in ("p1", "p2", "serie")):
            return estado
        pasta = arquivos["raiz"] / VERSAO
        if not all((pasta / nome).is_file() for nome in (
            "indicadores.json", "serie.csv", "transicoes.csv", "indicadores.csv",
        )):
            return estado
        try:
            meta = _json_obj(arquivos["manifesto_patches"])
            doc = _json_obj(pasta / "indicadores.json")
            assinatura = {k: meta[k] for k in ("sha256_p1", "sha256_p2")}
            assinatura["sha256_serie"] = _hash_arquivo(arquivos["serie"])
            if not meta.get("sha256_serie"):
                pacote = arquivos["raiz"] / f"BurnGeoFlow_{incendio}.zip"
                if not pacote.is_file():
                    return estado
                _conferir_serie_zip(str(pacote), pacote.stat().st_size,
                                    pacote.stat().st_mtime_ns, assinatura["sha256_serie"])
            # Estado de publicação, não uma homologação científica. Não
            # recalcular indicadores nem reler as geometrias no catálogo.
            estado["processado"] = (
                meta.get("id_incendio") == incendio
                and meta.get("versao") == "patches-retro-1"
                and doc.get("id_incendio") == incendio
                and doc.get("versao") == VERSAO
                and doc.get("assinatura") == assinatura
                and len(doc.get("serie", [])) == meta.get("datas_p1")
                and bool(doc.get("serie"))
                and (not meta.get("sha256_serie")
                     or meta["sha256_serie"] == assinatura["sha256_serie"])
            )
        except (OSError, ValueError, KeyError, TypeError, DadosInconsistentes, zipfile.BadZipFile):
            pass
        return estado

    def _patches(self, arquivos: dict[str, Path], incendio: int) -> tuple[dict, list[dict]]:
        """Valida a publicação atual, sem importar tabelas antigas."""
        try:
            meta = _json_obj(arquivos["manifesto_patches"])
            if meta.get("id_incendio") != incendio or meta.get("versao") != "patches-retro-1":
                raise DadosInconsistentes("Manifesto de patches incompatível com ID/metodologia")
            for nome in ("p1", "p2"):
                if not meta.get(f"sha256_{nome}") or _hash_arquivo(arquivos[nome]) != meta[f"sha256_{nome}"]:
                    raise DadosInconsistentes(f"SHA-256 de {nome.upper()} diverge do manifesto de patches")
            if meta.get("sha256_serie"):
                if _hash_arquivo(arquivos["serie"]) != meta["sha256_serie"]:
                    raise DadosInconsistentes("SHA-256 da série diverge do manifesto de patches")
            else:
                # Exportações antigas sem hash da série: comparar com o ZIP
                # publicado junto dos GeoJSONs, quando ele ainda está disponível.
                pacote = arquivos["raiz"] / f"BurnGeoFlow_{incendio}.zip"
                if not pacote.is_file():
                    raise DadosInconsistentes("Série sem SHA-256 e sem ZIP de referência")
                _conferir_serie_zip(str(pacote), pacote.stat().st_size,
                                    pacote.stat().st_mtime_ns,
                                    _hash_arquivo(arquivos["serie"]))
            linhas = _csv_rows(arquivos["serie"])
            if not linhas:
                raise DadosInconsistentes("Série de patches vazia")
            datas = [validar_data(r["data"]) for r in linhas]
            if datas != sorted(set(datas)) or len(datas) != meta["datas_p1"]:
                raise DadosInconsistentes("Calendário P1 incompatível com manifesto")
            datas_p2 = []
            for i, row in enumerate(linhas):
                n = int(row["patches"])
                a, maior = float(row["total_km2"]), float(row["maior_km2"])
                if n < 1 or not all(math.isfinite(x) and x > 0 for x in (a, maior)) or maior > a + 1e-9:
                    raise DadosInconsistentes("Áreas ou contagem P1 inválidas")
                row["id_incendio"] = str(incendio)
                if row.get("p2_km2"):
                    rank = int(row["rank_p2"])
                    b = float(row["p2_km2"])
                    if not 1 <= rank <= n or not math.isfinite(b) or not 0 < b <= maior + 1e-9:
                        raise DadosInconsistentes("Área/rank P2 inválidos")
                    if datas_p2:
                        dias = (date.fromisoformat(datas[i]) - date.fromisoformat(datas[i-1])).days
                        if int(row["dias"]) != dias:
                            raise DadosInconsistentes("Intervalo P2 incompatível com as datas")
                        vals = [float(row[k]) for k in ("nova_p2_km2","incorporada_km2","perda_p2_km2")]
                        if any(not math.isfinite(x) or x < 0 for x in vals):
                            raise DadosInconsistentes("Balanço P2 inválido")
                    elif any(row.get(k) for k in ("dias","nova_p2_km2","incorporada_km2","perda_p2_km2")):
                        raise DadosInconsistentes("A primeira posição P2 não possui transição")
                    datas_p2.append(row["data"])
                elif any(row.get(k) for k in ("rank_p2","dias","nova_p2_km2","incorporada_km2","perda_p2_km2")):
                    raise DadosInconsistentes("Atributos temporais sem posição P2")
            if (not datas_p2 or len(datas_p2) != meta["datas_p2"] or
                    datas_p2 != datas[-len(datas_p2):] or
                    datas_p2[0] != meta["inicio_p2"] or datas_p2[-1] != meta["fim_p2"] or
                    int(linhas[-1]["rank_p2"]) != 1):
                raise DadosInconsistentes("Calendário/seleção P2 incompatível com manifesto")
            return meta, linhas
        except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as exc:
            raise DadosInconsistentes(f"Publicação de patches inconsistente: {exc}") from exc

    def _indicadores(self, arquivos, incendio):
        from burngeoflow.analises.indicadores_patches import obter
        meta, linhas = self._patches(arquivos, incendio)
        try:
            return obter(arquivos["raiz"], incendio, meta, linhas), None
        except Exception as exc:
            # Uma falha de análise não impede consultar a geometria publicada.
            return None, f"Falha nos indicadores: {exc}"

    @staticmethod
    def _linhas_api(linhas):
        return [{k: None if v is None else str(v) for k,v in r.items()} for r in linhas]

    def _obrigatorios(self, incendio: int) -> dict[str, Path]:
        arquivos = self.arquivos(incendio)
        if not arquivos["p1"].is_file() or not arquivos["p2"].is_file():
            if "manifesto_patches" in arquivos:
                raise DadosInconsistentes("Publicação atual perdeu P1/P2; não reutilizar produto anterior")
            raise EventoNaoEncontrado(
                f"ID {incendio}: P1/P2 não encontrados. "
                "Execute primeiro o pipeline."
            )
        return arquivos

    def listar(self) -> list[int]:
        if not self.base.is_dir():
            return []
        ids = []
        for pasta in self.base.iterdir():
            if not pasta.is_dir() or not pasta.name.isdecimal():
                continue
            numero = int(pasta.name)
            try:
                self._obrigatorios(numero)
            except (EventoNaoEncontrado, DadosInconsistentes):
                continue
            ids.append(numero)
        return sorted(set(ids))

    def _resumos(self, arquivos: dict[str, Path], incendio: int):
        r5 = _json_obj(arquivos["resumo5"])
        r6 = _json_obj(arquivos["resumo6"])
        for doc in (r5, r6):
            if doc and doc.get("id_incendio") != incendio:
                raise DadosInconsistentes("Resumo de outro ID no diretório")
        return r5, r6

    def _proveniencia(self, arquivos: dict[str, Path], resumo5: dict):
        for nome in ("p1", "p2"):
            esperado = resumo5.get(f"sha256_{nome}")
            if esperado and _hash_arquivo(arquivos[nome]) != esperado:
                raise DadosInconsistentes(
                    f"{nome.upper()} não corresponde ao SHA-256 da Etapa 5"
                )

    def preliminares(self, incendio: int) -> dict:
        arquivos = self._obrigatorios(incendio)
        if "manifesto_patches" in arquivos:
            _, linhas = self._patches(arquivos, incendio)
            return {"fonte": "Série de patches (WGS84 integral)", "etapas": {},
                    "linhas": [{"data": r["data"], "area_p1_atributo_km2": float(r["total_km2"]),
                                "area_p2_atributo_km2": float(r["p2_km2"]) if r["p2_km2"] else None,
                                "numero_patches": int(r["patches"])} for r in linhas]}
        indice = IndiceGeoJSON(arquivos["raiz"])
        p1, m1 = indice.obter("p1", arquivos["p1"], incendio)
        p2, m2 = indice.obter("p2", arquivos["p2"], incendio)
        def valor(v):
            try:
                n = float(v)
                return n if math.isfinite(n) and n >= 0 else None
            except (TypeError, ValueError):
                return None
        linhas = []
        for dia, qtd in sorted(m1["datas"].items()):
            # Área total declarada no produto original, não soma de patches.
            # Não atribuir valores LAEA a dados de outra proveniência.
            with (p1 / (dia + ".jsonl")).open(encoding="utf-8") as f:
                props = json.loads(next(f))["properties"]
            a = valor(props.get("area_total_km2"))
            b = None
            if dia in m2["datas"]:
                with (p2 / (dia + ".jsonl")).open(encoding="utf-8") as f:
                    b = valor(json.loads(next(f))["properties"].get("area_km2"))
            linhas.append({"data": dia, "area_p1_atributo_km2": a,
                           "area_p2_atributo_km2": b, "numero_patches": qtd})
        manifesto = _json_obj(arquivos["raiz"] / "execucao.json")
        etapas = {k: v.get("status", "desconhecido") for k, v in manifesto.get("etapas", {}).items()
                  if isinstance(v, dict)}
        return {"fonte": "Atributos originais dos GeoJSONs; não são métricas LAEA auditadas.",
                "linhas": linhas, "etapas": etapas}

    def series(self, incendio: int) -> list[dict]:
        arquivos = self._obrigatorios(incendio)
        if "manifesto_patches" in arquivos:
            doc, _ = self._indicadores(arquivos, incendio)
            return self._linhas_api(doc["serie"]) if doc else self._patches(arquivos, incendio)[1]
        r5, _ = self._resumos(arquivos, incendio)
        if r5:
            self._proveniencia(arquivos, r5)
        linhas = _csv_rows(arquivos["serie"])
        if linhas:
            datas = [row.get("data") for row in linhas]
            if len(set(datas)) != len(datas):
                raise DadosInconsistentes("Datas duplicadas na série")
            if any(int(row["id_incendio"]) != incendio for row in linhas):
                raise DadosInconsistentes("Série de outro incêndio")
            linhas.sort(key=lambda x: x["data"])
        return linhas

    def transicoes(self, incendio: int) -> list[dict]:
        arquivos = self._obrigatorios(incendio)
        if "manifesto_patches" in arquivos:
            doc, _ = self._indicadores(arquivos, incendio)
            return self._linhas_api(doc["transicoes"]) if doc else []
        r5, _ = self._resumos(arquivos, incendio)
        if r5:
            self._proveniencia(arquivos, r5)
        trans = _csv_rows(arquivos["transicoes"])
        if trans:
            if any(int(row["id_incendio"]) != incendio for row in trans):
                raise DadosInconsistentes("Transições de outro incêndio")
            trans.sort(key=lambda x: (x["data_anterior"], x["data_atual"]))
            datas = [row["data"] for row in self.series(incendio)]
            if datas and list(zip(datas, datas[1:])) != [
                (r["data_anterior"], r["data_atual"]) for r in trans
            ]:
                raise DadosInconsistentes("Transições e série têm datas diferentes")
        return trans

    def resumo(self, incendio: int) -> dict:
        arquivos = self._obrigatorios(incendio)
        if "manifesto_patches" in arquivos:
            meta, linhas = self._patches(arquivos, incendio)
            datas = [r["data"] for r in linhas]
            doc, erro = self._indicadores(arquivos, incendio)
            n_revisao = sum(bool(r.get("requer_revisao")) for r in meta.get("reparos_origem", []))
            n_proj = sum(r.get("diferenca_reparo_m2",0)>1 for r in doc["metricas_patch"]) if doc else 0
            n_reparos = sum(bool(r.get("reparo_projecao")) for r in doc["metricas_patch"]) if doc else 0
            nota = (f" {n_revisao} reparos na origem e {n_proj} em LAEA superaram o limiar de revisão de 1 m²." if n_revisao or n_proj else "")
            if n_reparos:
                nota += (f" Houve {n_reparos} reparos após reprojeção. Mesmo com área estável, "
                         "perímetro, forma e direções podem ser sensíveis ao reparo.")
            if meta.get("linhagem_ambigua"):
                nota += " P2 com empate integral. Consulte os candidatos no manifesto."
            return {
                "id_incendio": incendio, "datas": datas,
                "periodo_inicio": datas[0], "periodo_fim": datas[-1],
                "total_datas": len(datas), "tem_series": True,
                "tem_transicoes": bool(doc and doc["transicoes"]),
                "status_cientifico": ("indicadores_calculados_revisao" if nota else "indicadores_calculados") if doc else "falha_indicadores",
                "validacao_externa_concluida": False,
                "dias_sobreposicao_p1_pendentes": [],
                "observacao": erro or "Áreas WGS84; forma e TR/IGT em LAEA local. Sem validação científica externa."+nota,
                "metodologia": meta["versao"],
                "versao_indicadores": doc["versao"] if doc else None,
                "exportacao_id": arquivos["raiz"].name,
                "datas_p2": meta["datas_p2"],
                "inicio_p2": meta["inicio_p2"],
            }
        r5, r6 = self._resumos(arquivos, incendio)
        if r5:
            self._proveniencia(arquivos, r5)
        serie = _csv_rows(arquivos["serie"])
        if serie:
            datas = sorted(row["data"] for row in serie)
        else:
            indice, manifest = IndiceGeoJSON(
                arquivos["raiz"]
            ).obter("p1", arquivos["p1"], incendio)
            datas = sorted(manifest["datas"])
        if len(set(datas)) != len(datas):
            raise DadosInconsistentes("Datas duplicadas")
        return {
            "id_incendio": incendio,
            "datas": datas,
            "periodo_inicio": datas[0] if datas else None,
            "periodo_fim": datas[-1] if datas else None,
            "total_datas": len(datas),
            "tem_series": bool(serie),
            "tem_transicoes": arquivos["transicoes"].is_file(),
            "status_cientifico": r6.get("status_cientifico", "sem_analise"),
            "metodologia": "legado_progressivo",
            "validacao_externa_concluida": bool(
                r6.get("validacao_externa_concluida", False)
            ),
            "dias_sobreposicao_p1_pendentes": r6.get(
                "dias_sobreposicao_p1_acima_1m2", []
            ),
            "observacao": (
                "Análise espacial descritiva. A existência de métricas "
                "não comprova validação científica externa."
            ),
        }


    def analise_regiao(self, incendio: int) -> dict:
        """Expõe saídas originais da Etapa 4 somente com proveniência consistente.

        Nunca recalcula indicadores e não combina arquivos históricos com
        geometrias P1/P2 de outra execução.
        """
        arqs = self._obrigatorios(incendio)
        if "manifesto_patches" in arqs:
            doc, erro = self._indicadores(arqs, incendio)
            if erro:
                raise DadosInconsistentes(erro)
            return {"disponivel": True, **{k: self._linhas_api(doc[k]) for k in ("pontos", "segmentos", "indicadores")}}
        chaves = ("resumo4", "pontos_tr", "segmentos_tr", "indicadores_tr")
        if not all(arqs[k].is_file() for k in chaves):
            return {"disponivel": False, "pontos": [],
                    "segmentos": [], "indicadores": []}
        meta = _json_obj(arqs["resumo4"])
        if int(meta.get("id_incendio", -1)) != incendio:
            raise DadosInconsistentes("Resumo da Etapa 4 pertence a outro evento")
        if not meta.get("sha256_p1") or not meta.get("sha256_p2"):
            raise DadosInconsistentes("Etapa 4 sem hashes de P1/P2")
        self._proveniencia(arqs, meta)

        pontos = _csv_rows(arqs["pontos_tr"])
        segmentos = _csv_rows(arqs["segmentos_tr"])
        indicadores = _csv_rows(arqs["indicadores_tr"])
        datas = self.resumo(incendio)["datas"]
        pares = list(zip(datas, datas[1:]))
        tipos = {"centroide", "norte", "sul", "leste", "oeste"}

        if not datas or len(pontos) != len(datas)*5 or len(segmentos) != len(pares)*5 or len(indicadores) != len(pares):
            raise DadosInconsistentes("Contagens da Etapa 4 incompatíveis com P1/P2")
        for grupo in (pontos, segmentos, indicadores):
            if any(int(r.get("id_incendio", -1)) != incendio for r in grupo):
                raise DadosInconsistentes("Etapa 4 contém registros de outro evento")
        if set((r.get("data"), r.get("ponto")) for r in pontos) != {
            (d, tipo) for d in datas for tipo in tipos
        }:
            raise DadosInconsistentes("Pontos da Etapa 4 não correspondem às datas do evento")
        if set((r.get("data_anterior"), r.get("data_atual"), r.get("ponto")) for r in segmentos) != {
            (a, b, tipo) for a, b in pares for tipo in tipos
        }:
            raise DadosInconsistentes("Segmentos da Etapa 4 não correspondem às transições")
        if set((r.get("data_anterior"), r.get("data_atual")) for r in indicadores) != set(pares):
            raise DadosInconsistentes("Indicadores da Etapa 4 não correspondem às transições")
        if any(int(meta.get(k, -1)) != n for k, n in (
            ("datas", len(datas)), ("pontos", len(pontos)),
            ("segmentos", len(segmentos)), ("transicoes", len(pares)),
        )):
            raise DadosInconsistentes("Resumo e tabelas da Etapa 4 divergem")

        return {
            "disponivel": True,
            "pontos": sorted(pontos, key=lambda r: (r["data"], r["ponto"])),
            "segmentos": sorted(segmentos, key=lambda r: (r["data_anterior"], r["ponto"])),
            "indicadores": sorted(indicadores, key=lambda r: r["data_anterior"]),
        }

    def camada(self, incendio: int, dia: str,
               layer: str) -> tuple[Path | None, dict]:
        validar_data(dia)
        arquivos = self._obrigatorios(incendio)
        if "manifesto_patches" in arquivos:
            meta, linhas = self._patches(arquivos, incendio)
            row = next((r for r in linhas if r["data"] == dia), None)
            if row is None:
                raise EventoNaoEncontrado(f"Data {dia} não consta no evento")
            if layer == "p2" and not row["p2_km2"]:
                # Ausência legítima antes do início da linhagem retrospectiva.
                return None, {"sha256": meta["sha256_p2"]}
            pasta, manifest = IndiceGeoJSON(arquivos["raiz"]).obter(
                layer, arquivos[layer], incendio, esperado_sha=meta[f"sha256_{layer}"],
            )
            esperadas = {r["data"]: int(r["patches"]) if layer == "p1" else 1
                         for r in linhas if layer == "p1" or r["p2_km2"]}
            if manifest["datas"] != esperadas:
                raise DadosInconsistentes("Calendário/contagem do GeoJSON difere da série")
            return pasta, manifest
        r5, _ = self._resumos(arquivos, incendio)
        indice, manifesto = IndiceGeoJSON(
            arquivos["raiz"]
        ).obter(
            layer, arquivos[layer], incendio,
            esperado_sha=r5.get(f"sha256_{layer}"),
        )
        if dia not in manifesto["datas"]:
            raise EventoNaoEncontrado(
                f"Data {dia} não encontrada para {layer.upper()}"
            )
        return indice, manifesto

    def dia(self, incendio: int, dia: str) -> dict:
        validar_data(dia)
        meta = self.resumo(incendio)
        if dia not in meta["datas"]:
            raise EventoNaoEncontrado("Data não consta no evento")
        linha = next(
            (r for r in self.series(incendio) if r["data"] == dia), None
        )
        transicao = next(
            (r for r in self.transicoes(incendio)
             if r["data_atual"] == dia), None
        )
        return {
            "data": dia, "metricas": linha, "transicao": transicao,
        }
