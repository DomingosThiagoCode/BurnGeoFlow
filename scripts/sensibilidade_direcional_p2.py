"""Varia somente o reparador LAEA do P2 e compara descritores com a publicação."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import pyproj
import shapely
from shapely.geometry import shape
from burngeoflow.analises.incrementos import calcular_incremento
from burngeoflow.analises.regioes_moveis import pontos_cardeais, distancia_direcao
from burngeoflow.processamento.leitura import feicoes
from scripts.avaliar_tr_igt_retro import angulo


def medir(pasta):
    doc = json.loads((pasta / "indicadores-retro-3/indicadores.json").read_bytes())
    evento = doc["id_incendio"]
    caminho = pasta / f"P2_regiao_movel_{evento}.geojson"
    with caminho.open("rb") as f:
        sha = file_digest(f, "sha256").hexdigest()
    if doc["versao"] != "indicadores-retro-3" or sha != doc["assinatura"]["sha256_p2"]:
        raise ValueError("P2 ou versão divergente")
    crs = doc["projecao"]["definicao_laea_proj4"]
    tr = pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    inv = pyproj.Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    geod = pyproj.Geod(ellps="WGS84")
    pts = {(p["data"], p["ponto"]): p for p in doc["pontos"]}
    tx = {t["data_atual"]: t for t in doc["transicoes"]}
    anterior = None
    posicoes = []
    pares = []
    for f in feicoes(caminho):
        dia = f["properties"]["data"]
        g = shape(f["geometry"])
        m = shapely.transform(g, tr.transform, interleaved=False)
        reparo = not m.is_valid
        if reparo:
            m = shapely.make_valid(m, method="structure", keep_collapsed=False)
        if (
            m.is_empty
            or not m.is_valid
            or m.geom_type not in ("Polygon", "MultiPolygon")
        ):
            raise ValueError(f"Reparo alternativo inválido em {dia}")
        novos = pontos_cardeais(g, m, tr, inv)
        deslocamentos = {}
        for nome, (_, xy, _) in novos.items():
            p = pts[dia, nome]
            deslocamentos[nome] = float(
                shapely.distance(
                    shapely.Point(xy), shapely.Point(p["x_laea_m"], p["y_laea_m"])
                )
            )
        centro = novos["centroide"][0]
        posicoes.append(dict(data=dia, reparo=reparo, delta_m=deslocamentos))
        if anterior:
            data0, m0, c0, rep0 = anterior
            if rep0 or reparo:
                linha, partes, _ = calcular_incremento(
                    m0,
                    m,
                    inv,
                    geod,
                    evento=evento,
                    dia0=data0,
                    dia1=dia,
                    descartar_sem_area=True,
                )
                orig = tx[dia]
                if orig["data_anterior"] != data0:
                    raise ValueError("Calendário de transições incompatível")
                _, tr_az = distancia_direcao(geod, c0, centro)
                item = dict(
                    data=dia,
                    delta_ganho_m2=(linha["area_nova_km2"] - orig["igt_area_nova_km2"])
                    * 1e6,
                    delta_partes=len(partes) - orig["igt_num_componentes_novas"],
                )
                for sigla, a, b in [
                    ("tr", tr_az, orig["tr_azimute_centroide_graus"]),
                    (
                        "igt",
                        linha["azimute_medio_ponderado_graus"],
                        orig["igt_azimute_medio_ponderado_graus"],
                    ),
                ]:
                    item[sigla + "_delta_graus"] = (
                        angulo(a, b) if None not in (a, b) else None
                    )
                    item[sigla + "_mudou_definicao"] = (a is None) != (b is None)
                pares.append(item)
        anterior = (dia, m, centro, reparo)
    if len(pts) != 5 * len(posicoes):
        raise ValueError("Quantidade de descritores divergente")
    return dict(
        id_incendio=evento, sha256_p2=sha, posicoes=posicoes, pares_afetados=pares
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("publicacao", type=Path)
    print(json.dumps(medir(ap.parse_args().publicacao), allow_nan=False))
