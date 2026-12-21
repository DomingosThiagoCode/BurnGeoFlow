"""Homologa o catálogo por recorte, sem exportar P1/P2. Padrão somente cache."""

from argparse import ArgumentParser
from pathlib import Path
import json
from hashlib import sha256

from burngeoflow.aquisicao.catalogo import catalogo, consultar_gee
from burngeoflow.aquisicao.limites_ibge import resolver_uf_ou_brasil
from burngeoflow.aquisicao.recortes_catalogo import recortar, tamanho


def sem_rede(*args):
    raise ValueError(
        "Consulta ausente no cache. Para uma consulta remota use --consultar."
    )


def homologar(base, area, inicio, fim, remota=False):
    params = (base, area["geometria"], area["origem"], inicio, fim)
    r = catalogo(
        *params, atualizar=remota, consulta=consultar_gee if remota else sem_rede
    )
    repeticao = catalogo(*params, consulta=sem_rede)
    if (
        repeticao.pop("origem") != "cache local"
        or {k: v for k, v in r.items() if k != "origem"} != repeticao
    ):
        raise ValueError("Releitura divergente do catálogo")
    eventos = r["eventos"]
    partes = recortar(area["geometria"])
    return dict(
        origem=r["origem"],
        inicio=inicio,
        fim=fim,
        consultado_utc=r["consultado_utc"],
        regra=r["regra"],
        hash_aoi=r["aoi_sha256"],
        fonte=r["origem_aoi"],
        registros=sum(e["registros_na_aoi"] for e in eventos),
        eventos_ano=len(eventos),
        ids_distintos=len({e["id"] for e in eventos}),
        recortes=len(partes),
        maior_geojson_bytes=max(map(tamanho, partes)),
        cache_identico=True,
        eventos_sha256=sha256(json.dumps(eventos, sort_keys=True).encode()).hexdigest(),
    )


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("base", type=Path, help="Diretório catalogo_globfire")
    ap.add_argument(
        "--consultar",
        action="store_true",
        help="Consulta metadados ao GEE e atualiza o cache",
    )
    ap.add_argument("--inicio", default="2020-09-01")
    ap.add_argument("--fim", default="2020-09-01")
    a = ap.add_mutually_exclusive_group(required=True)
    a.add_argument("--regiao", help="Brasil ou UF:MS")
    a.add_argument(
        "--aoi", type=Path, help="GeoJSON desenhado ou JSON do limite em cache"
    )
    args = ap.parse_args()
    if args.regiao:
        pasta = args.base / "limites"
        if not args.consultar:
            sigla = (
                "brasil" if args.regiao == "Brasil" else "uf_" + args.regiao[3:].lower()
            )
            if not (pasta / f"malha_ibge_2024_{sigla}.json").is_file():
                ap.error("Limite ausente em modo local")
        area = resolver_uf_ou_brasil(args.regiao, pasta)
    else:
        area = json.loads(args.aoi.read_bytes())
        if "geometria" not in area:
            g = area["geometry"] if area.get("type") == "Feature" else area
            area = dict(geometria=g, origem="AOI desenhada em WGS84")
    print(
        json.dumps(
            homologar(args.base, area, args.inicio, args.fim, args.consultar),
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
