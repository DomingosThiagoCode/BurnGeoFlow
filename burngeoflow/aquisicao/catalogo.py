"""Catálogo de metadados GlobFire, independente da aquisição geométrica."""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from burngeoflow.aquisicao.earth_engine import ASSET, ANO_MINIMO, ANO_MAXIMO, inicializar
from burngeoflow.config import carregar_configuracao_gee
from .recortes_catalogo import LIMITE_GEOJSON, tamanho, recortar, unir_registros

def janela(inicio, fim, margem):
    """Período ISO de no máximo 366 dias, com margem e anos adjacentes."""
    if not isinstance(inicio, str) or not isinstance(fim, str):
        raise ValueError("As datas devem usar o formato YYYY-MM-DD.")
    if not all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) for v in (inicio, fim)):
        raise ValueError("As datas devem usar o formato YYYY-MM-DD.")
    try:
        a, b = date.fromisoformat(inicio), date.fromisoformat(fim)
    except ValueError as exc:
        raise ValueError("Data inexistente ou inválida.") from exc
    if not isinstance(margem, int) or not 0 <= margem <= 365:
        raise ValueError("A margem deve estar entre 0 e 365 dias.")
    if a > b:
        raise ValueError("A primeira data deve ser anterior à última.")
    if (b - a).days > 365:
        raise ValueError("Escolha um período de no máximo 366 dias corridos.")
    if a.year < ANO_MINIMO or b.year > ANO_MAXIMO:
        raise ValueError("Período deve estar entre 2001 e 2020.")
    x = max(date(ANO_MINIMO, 1, 1), a - timedelta(days=margem))
    y = min(date(ANO_MAXIMO, 12, 31), b + timedelta(days=margem))
    return x, y, range(x.year, y.year + 1)

def agregar(ano, pares):
    grupos = defaultdict(list)
    for chave, quantidade in pares.items():
        id_, millis = chave.split(":")
        dia = datetime.fromtimestamp(int(millis)/1000, timezone.utc).date()
        grupos[int(id_)].append((dia, int(quantidade)))
    saida = []
    for id_, linhas in grupos.items():
        datas = sorted({d for d, _ in linhas})
        duracao = (datas[-1] - datas[0]).days + 1
        saida.append(dict(id=id_, ano=ano, registros_na_aoi=sum(n for _, n in linhas),
            registros_totais=None, datas_distintas=len(datas), primeira_data=str(datas[0]),
            ultima_data=str(datas[-1]), dias_periodo=duracao, lacunas=duracao-len(datas)))
    return saida

def consultar_gee(geometria, inicio, fim, anos):
    ee = inicializar(carregar_configuracao_gee())
    partes = recortar(geometria)
    fracionar = tamanho(geometria) > LIMITE_GEOJSON
    def millis(d):
        return int(datetime.combine(d, datetime.min.time(), timezone.utc).timestamp()*1000)
    eventos = []
    for ano in anos:
        fc = ee.FeatureCollection(f"{ASSET}/{ano}").filter(
            ee.Filter.gte("IDate", millis(inicio))).filter(
            ee.Filter.lt("IDate", millis(fim + timedelta(days=1)))).filter(
            ee.Filter.notNull(["Id", "IDate"]))
        def chave(f):
            par = ee.Number(f.get("Id")).format("%.0f").cat(":").cat(
                ee.Number(f.get("IDate")).format("%.0f"))
            if fracionar:
                par = par.cat(":").cat(ee.String(f.get("system:index")))
            return ee.Feature(None, {"par": par})

        def histograma(obj):
            aoi = (ee.Geometry(obj,proj="EPSG:4326",geodesic=False)
                   if fracionar else ee.Geometry(obj))
            return fc.filterBounds(aoi).map(chave).aggregate_histogram("par").getInfo()

        pares = (unir_registros(histograma(obj) for obj in partes)
                 if fracionar else histograma(partes[0]))
        eventos.extend(agregar(ano, pares))
    return sorted(eventos, key=lambda e: (e["ano"], e["id"]))

def _assinatura(eventos):
    return sha256(json.dumps(eventos,sort_keys=True,allow_nan=False).encode()).hexdigest()


def validar_eventos(eventos, inicio, fim):
    vistos = set()
    if not isinstance(eventos, list):
        raise ValueError("Catálogo sem lista de eventos")
    for e in eventos:
        if not isinstance(e,dict) or any(type(e.get(k)) is not int for k in ("id","ano")):
            raise ValueError("ID ou ano inválido")
        chave = (e["ano"],e["id"])
        if chave in vistos or e["id"]<=0 or not inicio.year <= e["ano"] <= fim.year:
            raise ValueError("Evento repetido ou incompatível com a janela")
        vistos.add(chave)
        if set(e) == {"id","ano"}:  # seleção mínima usada por consultas injetadas
            continue
        campos=("registros_na_aoi","dias_periodo","datas_distintas","lacunas")
        if (any(type(e.get(k)) is not int for k in campos)
                or not all(isinstance(e.get(k),str) for k in ("primeira_data","ultima_data"))):
            raise ValueError("Metadados incompletos")
        a,b = date.fromisoformat(e["primeira_data"]),date.fromisoformat(e["ultima_data"])
        dias=(b-a).days+1
        if not (inicio<=a<=b<=fim and dias==e["dias_periodo"]
                and 1<=e["datas_distintas"]<=min(dias,e["registros_na_aoi"])
                and dias-e["datas_distintas"]==e["lacunas"]):
            raise ValueError("Calendário ou contagem de registros incompatível")


def catalogo(base, geometria, origem, inicio, fim, margem=0, atualizar=False, consulta=consultar_gee):
    from shapely.geometry import shape
    g = shape(geometria)
    if g.geom_type not in ("Polygon", "MultiPolygon") or g.is_empty or not g.is_valid:
        raise ValueError("AOI deve ser um Polygon ou MultiPolygon válido.")
    if not (-180 <= g.bounds[0] <= g.bounds[2] <= 180 and -90 <= g.bounds[1] <= g.bounds[3] <= 90):
        raise ValueError("AOI deve estar em longitude/latitude WGS84.")
    if not origem.strip():
        raise ValueError("Informe a origem da delimitação.")
    x,y,anos = janela(inicio,fim,margem)
    pedido = dict(esquema=1, fonte=ASSET, aoi_sha256=sha256(json.dumps(geometria,sort_keys=True).encode()).hexdigest(),
        origem_aoi=origem, inicio=inicio,fim=fim,margem=margem, inicio_efetivo=str(x),fim_efetivo=str(y),
        regra="intersecao_AOI_IDate_UTC")
    if tamanho(geometria) > LIMITE_GEOJSON:
        pedido.update(esquema=2, regra="intersecao_AOI_plana_WGS84_partes_indice_IDate_UTC")
    chave = sha256(json.dumps(pedido,sort_keys=True).encode()).hexdigest()
    pasta = Path(base); pasta.mkdir(parents=True,exist_ok=True)
    arquivo = pasta / (chave+".json")
    if arquivo.is_file() and not atualizar:
        try:
            guardado = json.loads(arquivo.read_text(encoding="utf-8"))
            if not isinstance(guardado, dict) or any(
                guardado.get(k) != v for k, v in pedido.items()
            ) or not isinstance(guardado.get("eventos"), list):
                raise ValueError("Conteúdo incompatível.")
            if "eventos_sha256" in guardado and guardado["eventos_sha256"] != _assinatura(guardado["eventos"]):
                raise ValueError("A lista de eventos foi alterada.")
            validar_eventos(guardado["eventos"], x, y)
        except (OSError, ValueError, TypeError) as exc:
            raise ValueError(
                "Cache de catálogo inválido ou corrompido. Use Atualizar consulta GEE."
            ) from exc
        return {**guardado, "origem":"cache local"}
    eventos = consulta(geometria,x,y,anos)
    validar_eventos(eventos, x, y)
    doc = {**pedido,"eventos_sha256":_assinatura(eventos),"consultado_utc":datetime.now(timezone.utc).isoformat(),"eventos":eventos}
    with NamedTemporaryFile(mode="w",encoding="utf-8",dir=pasta,delete=False) as tmp:
        json.dump(doc,tmp,ensure_ascii=False); nome=tmp.name
    Path(nome).replace(arquivo)
    return {**doc,"origem":"GEE"}

def total_evento(id_, ano):
    from burngeoflow.aquisicao.earth_engine import selecionar_evento
    ee = inicializar(carregar_configuracao_gee())
    return int(selecionar_evento(ee,id_,ano).size().getInfo())
