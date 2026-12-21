"""BIC exploratório da série P1 publicada, sem GEE e sem modificar o Atlas.

python -m scripts.comparar_bic_p1 PUBLICACAO --min-observacoes 7 --min-dias 0 --max-quebras 2
Os argumentos são cenários de investigação, não parâmetros científicos aprovados.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

from burngeoflow.analises.segmentacao_bic_retro import comparar, alinhar_transicoes_p2


def executar(publicacao: Path, *, min_observacoes, min_dias, max_quebras, limite_candidatos=100_000, rho_diario=0.):
    meta=json.loads((publicacao/"manifesto.json").read_text(encoding="utf8"))
    if meta.get("versao")!="patches-retro-1":
        raise ValueError("Metodologia da publicação incompatível")
    bruto=(publicacao/"serie.csv").read_bytes()
    sha=hashlib.sha256(bruto).hexdigest()
    if meta.get("sha256_serie"):
        if meta["sha256_serie"]!=sha:
            raise ValueError("SHA-256 da série diverge do manifesto")
    else:
        with zipfile.ZipFile(publicacao/f"BurnGeoFlow_{meta['id_incendio']}.zip") as z:
            if hashlib.sha256(z.read("serie.csv")).hexdigest()!=sha:
                raise ValueError("Série diverge do ZIP histórico")
    linhas=list(csv.DictReader(io.StringIO(bruto.decode("utf8"),newline="")))
    if len(linhas)!=meta["datas_p1"]:
        raise ValueError("Calendário da série diverge do manifesto")
    r=comparar(linhas,min_observacoes=min_observacoes,min_dias=min_dias,
               max_quebras=max_quebras,limite_candidatos=limite_candidatos,rho_diario=rho_diario)
    r.update(id_incendio=meta["id_incendio"],sha256_serie=sha,
             alinhamento_p2=alinhar_transicoes_p2(r,linhas))
    return r


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("publicacao",type=Path)
    p.add_argument("--min-observacoes",type=int,required=True)
    p.add_argument("--min-dias",type=int,required=True)
    p.add_argument("--max-quebras",type=int,required=True)
    p.add_argument("--limite-candidatos",type=int,default=100_000)
    p.add_argument("--rho-diario",type=float,default=0.,help="Correlação diária fixa de sensibilidade. Zero preserva independência.")
    a=p.parse_args()
    print(json.dumps(executar(a.publicacao,min_observacoes=a.min_observacoes,
                             min_dias=a.min_dias,max_quebras=a.max_quebras,
                             limite_candidatos=a.limite_candidatos,rho_diario=a.rho_diario),
                     ensure_ascii=False,allow_nan=False,indent=2))


if __name__=="__main__":
    main()
