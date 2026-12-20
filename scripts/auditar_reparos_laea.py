"""Diagnóstico D-013/D-014 de reparos após reprojeção, sem alterar produtos.

Uso: python -m scripts.auditar_reparos_laea PUBLICACAO
A área de anéis inválidos é apenas referência numérica; diferenças entre
linework e structure são evidência de sensibilidade, não escolha de método.
A geometria de origem continua a referência de conectividade dos patches.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time

import pyproj
import shapely as s

from scripts.auditar_patches_publicados import _ler, _sha
from scripts.auditar_linhagens_retro import componentes_internos


def poligonal(geom):
    partes = []
    pilha = [geom]
    while pilha:
        g = pilha.pop()
        if g.geom_type == "Polygon" and not g.is_empty and g.area > 0:
            partes.append(g)
        elif g.geom_type in ("MultiPolygon","GeometryCollection"):
            pilha.extend(g.geoms)
    return s.union_all(partes)


def diagnosticar_reparo(g):
    """Compara reparos disponíveis em GEOS, sem aprovar nenhum."""
    linework = s.make_valid(g,method="linework")
    structure = s.make_valid(g,method="structure",keep_collapsed=False)
    a, b = poligonal(linework), poligonal(structure)
    diagnostico = dict(
        motivo=s.is_valid_reason(g), tipo_antes=g.geom_type,
        area_invalida_referencia_m2=g.area, perimetro_invalido_referencia_m=g.length,
        partes_antes=len(s.get_parts(g)), tipo_linework_bruto=linework.geom_type,
        tipo_structure_bruto=structure.geom_type,
        tipo_linework=a.geom_type, tipo_structure=b.geom_type,
        area_linework_m2=a.area, area_structure_m2=b.area,
        diferenca_area_linework_referencia_m2=abs(a.area-g.area),
        diferenca_area_structure_referencia_m2=abs(b.area-g.area),
        diferenca_simetrica_variantes_m2=None, delta_perimetro_linework_m=a.length-g.length,
        delta_perimetro_structure_m=b.length-g.length,
        partes_linework=len(s.get_parts(a)) if not a.is_empty else 0,
        partes_structure=len(s.get_parts(b)) if not b.is_empty else 0,
        componentes_logicos_linework=componentes_internos(a) if not a.is_empty else 0,
        componentes_logicos_structure=componentes_internos(b) if not b.is_empty else 0,
        variantes_poligonais_validas=(a.is_valid and b.is_valid and a.area>0 and b.area>0))
    if diagnostico["variantes_poligonais_validas"]:
        diagnostico["diferenca_simetrica_variantes_m2"]=a.symmetric_difference(b).area
    return diagnostico


def auditar(publicacao: Path):
    inicio=time.perf_counter()
    meta=json.loads((publicacao/"manifesto.json").read_text(encoding="utf8"))
    evento=meta["id_incendio"]
    p1=publicacao/f"P1_componentes_{evento}.geojson"
    hash_= _sha(p1)
    if hash_ != meta["sha256_p1"]:
        raise ValueError("SHA-256 P1 divergente do manifesto")
    grupos=_ler(p1)
    registros=[(dia,props,g) for dia,regs in grupos.items() for props,g in regs]
    limites=[g.bounds for _,_,g in registros]
    oeste,sul=min(b[0] for b in limites),min(b[1] for b in limites)
    leste,norte=max(b[2] for b in limites),max(b[3] for b in limites)
    if leste-oeste>180:
        raise ValueError("Evento cruza antimeridiano")
    definicao=(f"+proj=laea +lat_0={(sul+norte)/2:.10f} +lon_0={(oeste+leste)/2:.10f} "
               "+datum=WGS84 +units=m +no_defs")
    proj=pyproj.Transformer.from_crs("EPSG:4326",definicao,always_xy=True)
    reparos, falhas = [], []
    for dia,props,g in registros:
        rank=props["rank"]
        if not g.is_valid:
            falhas.append(dict(data=dia,rank=rank,motivo="P1 original inválido"))
            continue
        metrico=s.transform(g,proj.transform,interleaved=False)
        if metrico.is_valid:
            continue
        try:
            r=diagnosticar_reparo(metrico)
            r.update(data=dia,rank=rank)
            reparos.append(r)
        except (s.errors.GEOSException,ValueError) as exc:
            falhas.append(dict(data=dia,rank=rank,motivo=str(exc)))
    if _sha(p1)!=hash_:
        raise ValueError("P1 alterado durante auditoria")
    maximos={k:max((abs(r[k]) for r in reparos if r[k] is not None),default=0.) for k in (
        "diferenca_area_linework_referencia_m2","diferenca_area_structure_referencia_m2",
        "diferenca_simetrica_variantes_m2","delta_perimetro_linework_m","delta_perimetro_structure_m")}
    return dict(id_incendio=evento,sha256_p1=hash_,definicao_laea_proj4=definicao,
                ambiente=dict(shapely=s.__version__,geos=s.geos_version_string,pyproj=pyproj.__version__),
                componentes_data=len(registros),reparos=len(reparos),maximos=maximos,
                alteracao_componentes_logicos_linework=sum(
                    r["componentes_logicos_linework"]!=1 for r in reparos),
                variantes_nao_comparaveis=sum(not r["variantes_poligonais_validas"] for r in reparos),
                falhas=falhas,registros=reparos,segundos=time.perf_counter()-inicio,
                validacao_externa=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("publicacao",type=Path)
    args=p.parse_args()
    doc=auditar(args.publicacao)
    print(json.dumps(doc,indent=2,ensure_ascii=False,allow_nan=False))
    if doc["falhas"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
