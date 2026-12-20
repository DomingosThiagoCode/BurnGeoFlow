"""Gera quadros narrativos a partir de uma publicação retrospectiva assinada.

Somente visualização; nenhuma mudança nos resultados científicos ou downloads GEE.
python -m scripts.gerar_story_retro PUBLICACAO > frontend/public/story/24340828.json
"""
from collections import defaultdict
from hashlib import sha256
import argparse
import json
from pathlib import Path

from backend.app.repositories.eventos import RepositorioEventos
from burngeoflow.analises.indicadores_patches import calcular, VERSAO
from burngeoflow.analises.paisagem import carregar_p1, projetar_patches
from burngeoflow.analises.incrementos import partes_poligonais

VIEWBOX = [0, 0, 1000, 760]
MARGEM = 55
TOLERANCIA_SVG = 0.75


def gerar(pasta: Path):
    manifesto = pasta / "manifesto.json"
    meta = json.loads(manifesto.read_text(encoding="utf8"))
    evento = int(meta["id_incendio"])
    arquivos = dict(raiz=pasta, manifesto_patches=manifesto, serie=pasta/"serie.csv",
                    p1=pasta/f"P1_componentes_{evento}.geojson",
                    p2=pasta/f"P2_regiao_movel_{evento}.geojson")
    meta, serie = RepositorioEventos(pasta)._patches(arquivos, evento)
    hashes = {k: sha256(arquivos[k].read_bytes()).hexdigest() for k in ("p1","p2","serie")}
    # Recalcular pelo núcleo atual, sem confiar em tabelas derivadas legadas.
    doc = calcular(arquivos["p1"], arquivos["p2"], serie)
    patches = carregar_p1(arquivos["p1"])
    projecao, _ = projetar_patches(patches, permitir_partes_sem_area=True)
    if projecao != doc["projecao"]:
        raise ValueError("Projeção das geometrias não corresponde aos descritores")
    grupos = defaultdict(list)
    indice = {}
    for p in patches:
        grupos[p.data].append(p.geometria)
        indice[p.data,p.rank] = p.geometria
    limites = [p.geometria.bounds for p in patches]
    x0,y0 = min(b[0] for b in limites),min(b[1] for b in limites)
    x1,y1 = max(b[2] for b in limites),max(b[3] for b in limites)
    escala = min((1000-2*MARGEM)/(x1-x0), (760-2*MARGEM)/(y1-y0))
    cx,cy = (x0+x1)/2,(y0+y1)/2

    def coord(x,y):
        return [round(500+(x-cx)*escala,1),round(380-(y-cy)*escala,1)]

    def path(geometrias):
        caminhos = []
        for g in geometrias:
            # Não simplificar insumos científicos; só a cópia de desenho.
            for p in partes_poligonais(g, descartar_sem_area=True):
                p = p.simplify(TOLERANCIA_SVG/escala, preserve_topology=True)
                for ring in (p.exterior,*p.interiors):
                    pontos = [coord(x,y) for x,y in ring.coords[:-1]]
                    if len({tuple(pt) for pt in pontos}) >= 3:
                        caminhos.append("M"+"L".join(f"{x:g},{y:g}" for x,y in pontos)+"Z")
        return "".join(caminhos)

    descritores = defaultdict(dict)
    for p in doc["pontos"]:
        descritores[p["data"]][p["ponto"]] = coord(p["x_laea_m"],p["y_laea_m"])
    frames=[]
    anterior=None
    for r in doc["serie"]:
        d=r["data"]
        rank=int(r["rank_p2"]) if r["rank_p2"] not in ("",None) else None
        geom=indice[d,rank] if rank is not None else None
        ganho=geom.difference(anterior) if geom is not None and anterior is not None else None
        frames.append(dict(date=d,area_km2=float(r["total_km2"]),
                           p2_km2=float(r["p2_km2"]) if geom is not None else None,
                           componentes=int(r["patches"]),rank_p2=rank,
                           p1=path(grupos[d]),p2=path([geom]) if geom is not None else "",
                           igt=path([ganho]) if ganho is not None else "",tr=descritores[d]))
        anterior=geom
    if hashes != {k:sha256(arquivos[k].read_bytes()).hexdigest() for k in hashes}:
        raise ValueError("Fontes alteradas durante a geração")
    return dict(id=evento,source="JRC/GWIS GlobFire v2 (MODIS MCD64A1) — publicação BurnGeoFlow",
                metodologia=meta["versao"],versao_indicadores=VERSAO,assinatura=hashes,
                ambiente=doc["ambiente"],validacao_externa=False,
                dates=[frames[0]["date"],frames[-1]["date"]],nObservacoes=len(frames),
                method="LAEA local; simplificação de 0,75 unidades SVG apenas para exibição. Não usar para medidas analíticas.",
                bbox_wgs84=projecao["limites_lonlat"],projecao_laea=projecao["definicao_laea_proj4"],
                viewBox=VIEWBOX,frames=frames)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("publicacao",type=Path)
    print(json.dumps(gerar(p.parse_args().publicacao),ensure_ascii=False,allow_nan=False,separators=(",",":")))


if __name__=="__main__":
    main()
