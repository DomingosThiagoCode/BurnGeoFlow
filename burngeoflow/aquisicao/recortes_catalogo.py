"""Subdivide AOIs grandes sem simplificar os limites. União local por ID da feição."""

from collections import Counter
import json
from shapely.geometry import MultiPolygon, box, shape, mapping

# Folga para serialização da expressão EE e metadados de consulta.
LIMITE_GEOJSON = 3_000_000
MAX_PARTES = 32


def tamanho(obj):
    return len(json.dumps(obj, separators=(",", ":"), allow_nan=False).encode())


def _poligonos(geom):
    if geom.is_empty:
        return
    if geom.geom_type == "Polygon":
        yield geom
    elif geom.geom_type in ("MultiPolygon", "GeometryCollection"):
        for g in geom.geoms:
            yield from _poligonos(g)


def recortar(aoi, limite=LIMITE_GEOJSON):
    if tamanho(aoi) <= limite:
        return [aoi]
    partes = []
    fila = [(shape(aoi), 0)]
    while fila:
        g, n = fila.pop()
        obj = mapping(g)
        if tamanho(obj) <= limite:
            partes.append(obj)
            continue
        if n >= 12 or len(partes) + len(fila) + 2 > MAX_PARTES:
            raise ValueError(
                "Área detalhada demais para o catálogo. Selecione uma região menor."
            )
        x, y, u, v = g.bounds
        if u - x >= v - y:
            c = (x + u) / 2
            caixas = box(x, y, c, v), box(c, y, u, v)
        else:
            c = (y + v) / 2
            caixas = box(x, y, u, c), box(x, c, u, v)
        for caixa in caixas:
            ps = list(_poligonos(g.intersection(caixa)))
            if not ps:
                continue
            parte = ps[0] if len(ps) == 1 else MultiPolygon(ps)
            if not parte.is_valid:
                raise ValueError("Recorte geográfico inválido para a consulta")
            fila.append((parte, n + 1))
    if not partes:
        raise ValueError("Área sem partes poligonais")
    return partes


def unir_registros(respostas):
    # A mesma feição pode intersectar vários recortes. Id + IDate não é
    # uma identidade de registro, há diversos polígonos no mesmo dia.
    chaves = {}
    for resposta in respostas:
        for chave, n in resposta.items():
            evento, millis, indice = chave.split(":", 2)
            par = evento + ":" + millis
            if not indice or n != 1 or chaves.setdefault(indice, par) != par:
                raise ValueError(
                    "Identidade de feição ausente, repetida ou conflitante no catálogo"
                )
    return Counter(chaves.values())
