"""Compara área, perímetro e forma de linework e structure (D-013/D-014).

Diagnóstico local sobre os resultados da auditoria LAEA e indicadores retro-3.
Não altera geometrias, métricas de produção, tolerâncias ou decisão científica.
"""
from __future__ import annotations

import argparse
import json
from math import isclose, isfinite, pi, sqrt
from pathlib import Path


def _chave(r):
    return r["data"], int(r["rank"])


def _medidas(a, p):
    if not (isfinite(a) and isfinite(p) and a > 0 and p > 0):
        raise ValueError("Área/perímetro não comparável")
    return dict(area_m2=a, perimetro_m=p, indice_forma=p/(2*sqrt(pi*a)))


def _variacao(a, b):
    return dict(linework=a, structure=b, delta=b-a, delta_pct=100*(b-a)/a)


def _maximos(registros, campos):
    out={}
    for campo in campos:
        if registros:
            r=max(registros,key=lambda r: abs(r[campo]["delta_pct"]))
            out[campo]=dict(**{k:v for k,v in r.items() if k not in campos},
                            **r[campo])
        else:
            out[campo]=None
    return out


def avaliar(auditoria, indicadores):
    if (indicadores["versao"]!="indicadores-retro-3"
        or auditoria["id_incendio"]!=indicadores["id_incendio"]
        or auditoria["definicao_laea_proj4"]!=indicadores["projecao"]["definicao_laea_proj4"]):
        raise ValueError("Auditoria e indicadores incompatíveis")
    assinatura=indicadores.get("assinatura")
    if assinatura is not None and assinatura["sha256_p1"]!=auditoria["sha256_p1"]:
        raise ValueError("SHA-256 P1 divergente")
    if auditoria["falhas"] or auditoria["variantes_nao_comparaveis"]:
        raise ValueError("Há reparos não comparáveis; inspecione o diagnóstico")
    patches={_chave(r):r for r in indicadores["metricas_patch"]}
    if len(patches)!=len(indicadores["metricas_patch"]) or len(patches)!=auditoria["componentes_data"]:
        raise ValueError("Contagem de patches divergente")
    p2={(r["data"],int(r["rank_p2"])) for r in indicadores["pontos"]}
    if not p2.issubset(patches) or len({d for d,_ in p2})!=len(p2):
        raise ValueError("P2 não corresponde às métricas patch")
    reparos={_chave(r):r for r in auditoria["registros"]}
    if len(reparos)!=auditoria["reparos"] or set(reparos)!={k for k,r in patches.items() if r["reparo_projecao"]}:
        raise ValueError("Conjunto de reparos divergente")
    campos=("area_m2","perimetro_m","indice_forma")
    medidas={}
    registros=[]
    for k, p in sorted(patches.items()):
        original=_medidas(p["area_laea_km2"]*1e6,p["perimetro_laea_km"]*1000)
        if k in reparos:
            r=reparos[k]
            a=_medidas(r["area_linework_m2"],r["perimetro_invalido_referencia_m"]+r["delta_perimetro_linework_m"])
            b=_medidas(r["area_structure_m2"],r["perimetro_invalido_referencia_m"]+r["delta_perimetro_structure_m"])
            # Checagem de identidade numérica da auditoria independente, não
            # critério científico de aceitação geométrica.
            if any(not isclose(a[c],original[c],rel_tol=1e-9,abs_tol=1e-6) for c in campos):
                raise ValueError(f"Linework não coincide com as métricas publicadas: {k}")
            registros.append(dict(data=k[0],rank=k[1],p2=k in p2,
                                  **{c:_variacao(a[c],b[c]) for c in campos}))
        else:
            a=b=original
        medidas[k]=(a,b)
    transicoes=[]
    for r in indicadores["indicadores"]:
        k0=(r["data_anterior"],int(r["rank_anterior"]))
        k1=(r["data_atual"],int(r["rank_atual"]))
        if k0 not in p2 or k1 not in p2:
            raise ValueError("Transição não corresponde ao P2")
        if k0 not in reparos and k1 not in reparos:
            continue
        t=dict(data_anterior=k0[0],data_atual=k1[0])
        for campo, nome in (("area_m2","razao_area"),("indice_forma","razao_forma")):
            a,b=(medidas[k1][i][campo]/medidas[k0][i][campo] for i in (0,1))
            t[nome]=_variacao(a,b)
        transicoes.append(t)
    rp2=[r for r in registros if r["p2"]]
    return dict(versao="sensibilidade-reparos-1",id_incendio=auditoria["id_incendio"],
                sha256_p1=auditoria["sha256_p1"],assinatura_indicadores_verificada=assinatura is not None,
                definicao_laea_proj4=auditoria["definicao_laea_proj4"],
                total_patches=len(patches),total_reparos=len(registros),total_reparos_p2=len(rp2),
                total_transicoes_p2=len(indicadores["indicadores"]),transicoes_p2_afetadas=len(transicoes),
                maximos_p1=_maximos(registros,campos),maximos_p2=_maximos(rp2,campos),
                maximos_razoes_p2=_maximos(transicoes,("razao_area","razao_forma")),
                registros=registros,transicoes=transicoes,validacao_externa=False,
                escopo="Área, perímetro, índice de forma e razões temporais; não mede efeito em centroides, IGT, extremos ou topologia.")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("auditoria",type=Path)
    p.add_argument("indicadores",type=Path)
    args=p.parse_args()
    a,b=(json.loads(x.read_text(encoding="utf8")) for x in (args.auditoria,args.indicadores))
    print(json.dumps(avaliar(a,b),ensure_ascii=False,allow_nan=False,indent=2))


if __name__=="__main__":
    main()
