"""Verificador independente dos indicadores publicados em indicadores-retro-3.

Uso: python -m scripts.auditar_formulas_retro PUBLICACAO INDICADORES_JSON
Não chama os módulos de cálculo TR/IGT/paisagem. Usa GEOS/PROJ como a
implementação original; verifica a álgebra e a geometria projetada, não
a validade científica do sensor, da política de reparo ou dos limiares.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import json
import math
from pathlib import Path

import ijson
import pyproj
import shapely as sh
from shapely.geometry import shape

PONTOS = ("centroide", "norte", "sul", "leste", "oeste")
REL, ABS = 1e-9, 1e-9  # comparador de valores numéricos, não limiar científico


def hash_file(path):
    h = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024**2), b""):
            h.update(block)
    return h.hexdigest()


def features(path):
    with path.open("rb") as f:
        yield from ijson.items(f, "features.item", use_float=True)


def index(rows, *keys):
    result = {}
    for row in rows:
        k = tuple(row[x] for x in keys)
        if k in result:
            raise ValueError(f"Chave repetida: {keys}={k}")
        result[k] = row
    return result


def parts(g):
    if g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g] if g.area > 0 else []
    if hasattr(g, "geoms"):
        return [p for child in g.geoms for p in parts(child)]
    if g.area != 0:
        raise ValueError(f"Componente inesperado: {g.geom_type}")
    return []


def projected(g, transformer):
    p = sh.transform(g, transformer.transform, interleaved=False)
    if not p.is_valid:
        p = sh.make_valid(p)
        if p.geom_type == "GeometryCollection":
            p = sh.union_all(parts(p))
    if not p.is_valid or p.area <= 0:
        raise ValueError("Geometria de referência inválida")
    return p


def ratio(a, b):
    return a/b if b else None


def angle_error(a, b):
    return abs((a-b+180) % 360-180)


class Checks:
    def __init__(self):
        self.count = Counter()
        self.max_error = defaultdict(float)
        self.fail = Counter()
        self.examples = []

    def check(self, field, got, expected, where="", *, angular=False):
        self.count[field] += 1
        if got is None or expected is None:
            ok = got is expected
        elif isinstance(expected, bool) or isinstance(expected, str):
            ok = got == expected
        else:
            a, b = float(got), float(expected)
            err = angle_error(a,b) if angular else abs(a-b)
            if math.isfinite(err):
                self.max_error[field] = max(self.max_error[field], err)
            ok = math.isfinite(err) and (err <= ABS if angular else
                    math.isclose(a, b, rel_tol=REL, abs_tol=ABS))
        if not ok:
            self.fail[field] += 1
            if len(self.examples) < 30:
                self.examples.append(dict(campo=field, local=where,
                    obtido=got, esperado=expected))

    def row(self, prefix, row, expected, where):
        for k, value in expected.items():
            self.check(prefix+"."+k, row[k], value, where,
                       angular="azimute" in k and "diferenca" not in k)

    def keys(self, prefix, actual, expected):
        if set(actual) != set(expected):
            raise ValueError(f"{prefix}: conjunto de chaves divergente")

    def report(self):
        return dict(verificacoes=sum(self.count.values()),
                    falhas=sum(self.fail.values()), contagens=dict(self.count),
                    falhas_por_campo=dict(self.fail),
                    max_erro_absoluto=dict(self.max_error), exemplos=self.examples)


def audit(publication, doc):
    c = Checks()
    eid = doc["id_incendio"]
    if doc["versao"] != "indicadores-retro-3":
        raise ValueError("Versão de indicadores não suportada")
    meta = json.loads((publication/"manifesto.json").read_text())
    p1 = publication/f"P1_componentes_{eid}.geojson"
    p2 = publication/f"P2_regiao_movel_{eid}.geojson"
    signatures = {f"sha256_{k}": hash_file(p)
                  for k,p in (("p1",p1),("p2",p2),("serie",publication/"serie.csv"))}
    for k,v in signatures.items():
        if (k != "sha256_serie" or k in meta) and meta.get(k) != v:
            raise ValueError(f"Hash fonte incompatível: {k}")
    if doc.get("assinatura") is not None and doc["assinatura"] != signatures:
        raise ValueError("Indicadores não correspondem às fontes")
    series = index(doc["serie"],"data")
    metrics = index(doc["metricas_patch"],"data","rank")
    pts = index(doc["pontos"],"data","ponto")
    segs = index(doc["segmentos"],"data_anterior","data_atual","ponto")
    trs = index(doc["indicadores"],"data_anterior","data_atual")
    trans = index(doc["transicoes"],"data_anterior","data_atual")
    inc = index(doc["incrementos"],"data_anterior","data_atual","componente_rank")
    loss = index(doc["reducoes"],"data_anterior","data_atual","componente_rank")
    parents = defaultdict(set)
    children = defaultdict(set)
    for r in doc["vinculos"]:
        a,b = r["data_anterior"],r["data_atual"]
        parents[a,b,r["rank_atual"]].add(r["rank_anterior"])
        children[a,b,r["rank_anterior"]].add(r["rank_atual"])
    # Reconstituição da projeção documentada a partir de todos os limites.
    # Lê P1 uma vez, projeta de modo independente e retém apenas P2.
    crs = pyproj.CRS.from_proj4(doc["projecao"]["definicao_laea_proj4"])
    fwd = pyproj.Transformer.from_crs("EPSG:4326",crs,always_xy=True)
    inv = pyproj.Transformer.from_crs(crs,"EPSG:4326",always_xy=True)
    geod = pyproj.Geod(ellps="WGS84")
    groups = defaultdict(list)
    selected = {}
    bounds = []
    checked_patches = set()
    for f in features(p1):
        prop = f["properties"]
        d,r = prop["data"],prop["rank"]
        key = d,r
        if key in checked_patches:
            raise ValueError(f"P1 repetido: {key}")
        checked_patches.add(key)
        g = shape(f["geometry"])
        bounds.append(g.bounds)
        p = projected(g, fwd)
        m = metrics[key]
        a, l = p.area/1e6, p.length/1000
        form = l / math.sqrt(4*math.pi*a)
        c.row("patch",m,dict(area_km2=prop["area_km2"],area_laea_km2=a,perimetro_laea_km=l,indice_forma=form),str(key))
        groups[d].append(m)
        if series[d,]["rank_p2"] not in (None,"") and r == int(series[d,]["rank_p2"]):
            selected[d] = (r,g,p)
    c.keys("P1/metricas", checked_patches, metrics)
    c.keys("datas P1",groups,{d for d, in series})
    box = [min(b[0] for b in bounds),min(b[1] for b in bounds),
           max(b[2] for b in bounds),max(b[3] for b in bounds)]
    for i,b in enumerate(box):
        c.check("projecao.limite",doc["projecao"]["limites_lonlat"][i],b,str(i))
    c.check("projecao.lon_0", crs.coordinate_operation.params[1].value,(box[0]+box[2])/2)
    c.check("projecao.lat_0", crs.coordinate_operation.params[0].value,(box[1]+box[3])/2)
    p2_dates = set()
    for f in features(p2):
        d = f["properties"]["data"]
        r,g,_ = selected[d]
        if d in p2_dates or f["properties"]["rank_global"] != r:
            raise ValueError(f"P2 divergente: {d}")
        p2_dates.add(d)
        # P2 deve corresponder exatamente ao mesmo componente publicado.
        target = shape(f["geometry"])
        c.check("p2.geometria",target.equals_exact(g,0) or target.equals(g),True,d)
    c.keys("datas P2",p2_dates,selected)
    # P1: agregações aritméticas das áreas WGS84 e dos descritores LAEA.
    for d, group in groups.items():
        row = series[d,]
        total = float(row["total_km2"])
        largest = max(float(m["area_km2"]) for m in group)
        a = math.fsum(m["area_laea_km2"] for m in group)
        c.row("serie",row,dict(patches=len(group),maior_km2=largest,
            perimetro_p1_laea_km=math.fsum(m["perimetro_laea_km"] for m in group),
            indice_forma_medio_ponderado_area=math.fsum(m["area_laea_km2"]*m["indice_forma"] for m in group)/a,
            fragmentacao_divisao=1-math.fsum((m["area_km2"]/total)**2 for m in group),
            area_secundaria_km2=total-largest,densidade_patches_por_km2=len(group)/total,
            dominancia_maior_pct=100*largest/total),d)
        if d in selected:
            m = metrics[d,selected[d][0]]
            c.row("serie",row,dict(p2_km2=m["area_km2"],
                p2_perimetro_laea_km=m["perimetro_laea_km"],p2_indice_forma=m["indice_forma"],
                representatividade_p2_pct=100*m["area_km2"]/total),d)
        else:
            c.row("serie",row,dict(p2_perimetro_laea_km=None,p2_indice_forma=None,
                representatividade_p2_pct=None),d)
    # TR: extremos do anel exterior WGS84, centro de área LAEA.
    c.keys("pontos",pts,{(d,n) for d in selected for n in PONTOS})
    for d,(r,g,p) in selected.items():
        cx,cy = p.centroid.coords[0]
        ll = inv.transform(cx,cy)
        vertices = set(v[:2] for polygon in parts(g) for v in polygon.exterior.coords[:-1])
        for n in PONTOS:
            if n == "centroide":
                lon,lat = ll
                x,y = cx,cy
                nt = 1
            else:
                axis = int(n in ("norte","sul"))
                edge = (max if n in ("norte","leste") else min)(v[axis] for v in vertices)
                ties = [v for v in vertices if abs(v[axis]-edge)<=1e-12]
                lon,lat = sorted(ties,key=lambda v:(abs(v[1-axis]-ll[1-axis]),v[1-axis],v))[0]
                x,y = fwd.transform(lon,lat)
                nt = len(ties)
            c.row("ponto",pts[d,n],dict(rank_p2=r,longitude=lon,latitude=lat,
                      x_laea_m=x,y_laea_m=y,empates_extremo=nt),f"{d}/{n}")
    days = sorted(groups)
    pdays = sorted(selected)
    pairs = set(zip(days,days[1:]))
    ppairs = set(zip(pdays,pdays[1:]))
    c.keys("transicoes",trans,pairs)
    c.keys("TR",trs,ppairs)
    c.keys("segmentos",segs,{(a,b,n) for a,b in ppairs for n in PONTOS})
    checked_inc,checked_loss = set(),set()
    for a,b in sorted(pairs):
        t = trans[a,b]
        dt = (date.fromisoformat(b)-date.fromisoformat(a)).days
        key = f"{a}/{b}"
        c.row("transicao",t,dict(dias_intervalo=dt,
            taxa_nova_evento_km2_dia=t["area_nova_evento_km2"]/dt,
            eventos_convergencia=sum(len(parents[a,b,m["rank"]])>1 for m in groups[b]),
            eventos_divisao=sum(len(children[a,b,m["rank"]])>1 for m in groups[a]),
            eventos_surgimento_sem_sobreposicao=sum(not parents[a,b,m["rank"]] for m in groups[b]),
            eventos_desaparecimento=sum(not children[a,b,m["rank"]] for m in groups[a])),key)
        if (a,b) not in ppairs:
            continue
        tr = trs[a,b]
        for n in PONTOS:
            p,q = pts[a,n],pts[b,n]
            dx,dy = (q["x_laea_m"]-p["x_laea_m"])/1000,(q["y_laea_m"]-p["y_laea_m"])/1000
            az,_,dist = geod.inv(p["longitude"],p["latitude"],q["longitude"],q["latitude"])
            c.row("segmento",segs[a,b,n],dict(dias_intervalo=dt,
                distancia_geodesica_km=dist/1000,azimute_geodesico_graus=az%360 if dist>1e-6 else None,
                delta_x_laea_km=dx,delta_y_laea_km=dy,
                delta_eixo_orientado_km=dict(centroide=None,norte=dy,sul=-dy,leste=dx,oeste=-dx)[n],
                distancia_media_km_dia=dist/1000/dt),f"{key}/{n}")
        n,s = [segs[a,b,x]["delta_y_laea_km"] for x in ("norte","sul")]
        e,w = [segs[a,b,x]["delta_x_laea_km"] for x in ("leste","oeste")]
        ns,ew = abs(n-s),abs(e-w)
        r0,_,g0 = selected[a]
        r1,_,g1 = selected[b]
        A,B = g0.area/1e6,g1.area/1e6
        m0,m1 = metrics[a,r0],metrics[b,r1]
        gain,red = g1.difference(g0),g0.difference(g1)
        G,L = gain.area/1e6,red.area/1e6
        # Identidades independentes do cálculo de interseção/união.
        inter,union = A-L,A+G
        xmin,ymin,xmax,ymax = [v/1000 for v in g0.bounds]
        Xmin,Ymin,Xmax,Ymax = [v/1000 for v in g1.bounds]
        adv = dict(norte=Ymax-ymax,sul=ymin-Ymin,leste=Xmax-xmax,oeste=xmin-Xmin)
        cen = segs[a,b,"centroide"]
        c.row("tr",tr,dict(rank_anterior=r0,rank_atual=r1,
            area_anterior_km2=A,area_atual_km2=B,area_nova_p2_km2=G,area_perdida_p2_km2=L,
            incremento_liquido_km2=B-A,retencao_area_anterior_pct=100*inter/A,
            jaccard_geometrico=inter/union,perimetro_anterior_km=m0["perimetro_laea_km"],
            perimetro_atual_km=m1["perimetro_laea_km"],indice_forma_anterior=m0["indice_forma"],
            indice_forma_atual=m1["indice_forma"],delta_indice_forma=m1["indice_forma"]-m0["indice_forma"],
            deslocamento_centroide_km=cen["distancia_geodesica_km"],
            azimute_centroide_graus=cen["azimute_geodesico_graus"],
            **{f"avanco_{k}_km":v for k,v in adv.items()},
            delta_amplitude_ns_km=adv["norte"]+adv["sul"],
            delta_amplitude_lo_km=adv["leste"]+adv["oeste"],
            tr_extent_ns_km=ns,tr_extent_lo_km=ew,tr_relativo_norte=ratio(n,ns),
            tr_relativo_sul=ratio(s,ns),tr_relativo_leste=ratio(e,ew),tr_relativo_oeste=ratio(w,ew),
            tr_assimetria_ns_lo=ratio(ns,ew),tr_razao_area_atual_anterior=B/A,
            tr_variacao_area_pct=100*(B/A-1),tr_razao_forma_atual_anterior=m1["indice_forma"]/m0["indice_forma"],
            lacuna_temporal=dt>1,dias_intervalo=dt),key)
        origin = inv.transform(g0.centroid.x,g0.centroid.y)
        def direction(start,end):
            az,_,dist=geod.inv(*start,*end)
            return az%360 if dist>1e-6 else None
        vectors=[]
        for geom,rows,checked,label in ((gain,inc,checked_inc,"incremento"),(red,loss,checked_loss,"reducao")):
            ps=sorted(parts(geom),key=lambda v:(-v.area,v.centroid.x,v.centroid.y))
            for rank,part in enumerate(ps,1):
                k=a,b,rank
                checked.add(k)
                ll=inv.transform(part.centroid.x,part.centroid.y)
                az=direction(origin,ll) if label=="incremento" else direction(ll,origin)
                c.row(label,rows[k],dict(area_km2=part.area/1e6,
                    centroide_longitude=ll[0],centroide_latitude=ll[1],
                    **{f"azimute_{label}_graus":az,f"fracao_area_{'incremento' if label=='incremento' else 'reduzida'}":part.area/geom.area}),str(k))
                if label=="incremento" and az is not None:
                    vectors.append(part.area*complex(math.cos(math.radians(az)),math.sin(math.radians(az))))
        resultant=complex(math.fsum(v.real for v in vectors),math.fsum(v.imag for v in vectors))
        concentration=ratio(abs(resultant),gain.area)
        azi=math.degrees(math.atan2(resultant.imag,resultant.real))%360 if concentration is not None and concentration>=.01 else None
        azi_gain=direction(origin,inv.transform(gain.centroid.x,gain.centroid.y)) if G else None
        azi_tr=cen["azimute_geodesico_graus"]
        c.row("igt",t,dict(igt_area_nova_km2=G,igt_area_reduzida_km2=L,
            igt_area_nova_km2_por_dia=G/dt,igt_num_componentes_novas=len(parts(gain)),
            igt_num_componentes_reducao=len(parts(red)),igt_concentracao_direcional=concentration,
            igt_azimute_medio_ponderado_graus=azi,igt_azimute_ponderado_graus=azi,
            igt_azimute_centroide_area_nova_graus=azi_gain,
            diferenca_angular_tr_igt_graus=angle_error(azi_tr,azi) if azi_tr is not None and azi is not None else None,
            reducao_maior_que_1m2=L>1e-6),key)
        c.check("igt.balanco_area_km2",G-L,B-A,key)
    c.keys("incrementos",checked_inc,inc)
    c.keys("reducoes",checked_loss,loss)
    return dict(id_incendio=eid,versao=doc["versao"],fontes_sha256=signatures,
                documento_assinado=doc.get("assinatura")==signatures,
                tolerancia_comparador=dict(rel=REL,abs=ABS),
                validacao_externa=False,**c.report())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("publicacao",type=Path)
    parser.add_argument("indicadores",type=Path)
    args=parser.parse_args()
    report=audit(args.publicacao,json.loads(args.indicadores.read_text()))
    report["indicadores_sha256"] = hash_file(args.indicadores)
    print(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
    return int(report["falhas"]>0)


if __name__ == "__main__":
    raise SystemExit(main())
