"""Aquisição automática de áreas queimadas acumuladas pelo Earth Engine.

A fase de exportação de patches usa apenas P1 remoto.
O modo histórico, separado, replica as seções 5-12 do script GEE CDG_incendio:
- união acumulada dos perímetros diários;
- P1: todos os componentes da geometria acumulada;
- P2: maior componente inicial, seguido pelo maior overlap com o anterior;
  distância ao anterior somente quando não existe overlap.

A aquisição usa ee.data.computeFeatures com paginação. Não exige Drive.
A rotina só publica os GeoJSONs solicitados depois de validá-los.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic
from typing import Any, Callable

from burngeoflow.config import ConfiguracaoGEE, carregar_configuracao_gee
from burngeoflow.aquisicao.exportacao_batch import (
    ErroLote, materializar, limpar_apos_validacao,
)
from burngeoflow.validacao.produtos import verificar
from burngeoflow.aquisicao.geometrias import (
    ErroGeometria, diagnosticar, normalizar_produtos,
)

ASSET = "JRC/GWIS/GlobFire/v2/DailyPerimeters"
ANO_MINIMO, ANO_MAXIMO = 2001, 2020
ERRO_GEOMETRICO_M = 100


class ErroAquisicao(RuntimeError):
    """Erro operacional de aquisição, distinto das falhas científicas."""


def inicializar(config: ConfiguracaoGEE, *, solicitar_login: bool = False) -> Any:
    """Inicializa o GEE sem versionar tokens e sem login interativo implícito."""
    try:
        import ee
    except ImportError as exc:
        raise ErroAquisicao(
            "Pacote Earth Engine ausente. Instale requirements-gee.txt."
        ) from exc
    try:
        if solicitar_login:
            ee.Authenticate()
        ee.Initialize(project=config.projeto)
    except Exception as exc:
        raise ErroAquisicao(
            "Falha na autenticação GEE. Confira EE_PROJECT_ID, habilite o Earth "
            "Engine no Google Cloud e execute 'earthengine authenticate'. "
            f"Detalhe técnico: {type(exc).__name__}: {exc}"
        ) from exc
    return ee


def selecionar_evento(ee: Any, id_incendio: int, ano: int) -> Any:
    """Cria expressão diferida; não faz chamada à rede."""
    if id_incendio <= 0:
        raise ErroAquisicao("O ID do incêndio precisa ser positivo.")
    if ano < ANO_MINIMO or ano > ANO_MAXIMO:
        raise ErroAquisicao(
            f"GlobFire v2 DailyPerimeters cobre {ANO_MINIMO}-{ANO_MAXIMO}."
        )
    return ee.FeatureCollection(f"{ASSET}/{ano}").filter(
        ee.Filter.eq("Id", id_incendio)
    )


def consultar_evento(ee: Any, id_incendio: int, ano: int) -> tuple[Any, int]:
    colecao = selecionar_evento(ee, id_incendio, ano)
    try:
        registros = int(colecao.size().getInfo())
    except Exception as exc:
        raise ErroAquisicao(
            f"Erro ao consultar {ASSET}/{ano}: {type(exc).__name__}: {exc}"
        ) from exc
    if registros == 0:
        raise ErroAquisicao(f"ID {id_incendio} não encontrado no ano {ano}.")
    return colecao, registros


def localizar_evento(
    ee: Any, id_incendio: int, ano: int | None,
    informar: Callable[[str], None] = print,
) -> tuple[Any, int, int]:
    """Procura ano, quando omitido. O catálogo está separado em 20 coleções."""
    if ano is not None:
        evento, registros = consultar_evento(ee, id_incendio, ano)
        return evento, ano, registros
    if id_incendio <= 0:
        raise ErroAquisicao("O ID do incêndio precisa ser positivo.")
    for candidato in range(ANO_MAXIMO, ANO_MINIMO - 1, -1):
        informar(f"[GEE] Consultando ano {candidato}")
        colecao = selecionar_evento(ee, id_incendio, candidato)
        try:
            qtd = int(colecao.size().getInfo())
        except Exception as exc:
            raise ErroAquisicao(
                f"Falha consultando {candidato}: {type(exc).__name__}: {exc}. "
                "Informe --ano para restringir a pesquisa."
            ) from exc
        if qtd:
            return colecao, candidato, qtd
    raise ErroAquisicao(
        f"ID {id_incendio} não encontrado nas coleções de {ANO_MINIMO}-{ANO_MAXIMO}."
    )


def construir_produtos(
    ee: Any, evento: Any, id_incendio: int, ano: int,
    *, erro_m: int = ERRO_GEOMETRICO_M, somente_p1: bool = False,
) -> tuple[Any, Any | None, int]:
    """Constrói P1 acumulado, com P2 progressivo apenas no modo histórico."""
    if erro_m <= 0:
        raise ErroAquisicao("erro_m deve ser positivo.")
    datas = ee.List(evento.aggregate_array("IDate")).distinct().sort()
    try:
        qtd_datas = int(datas.size().getInfo())
    except Exception as exc:
        raise ErroAquisicao(f"Falha lendo datas IDate: {exc}") from exc
    if qtd_datas < 1:
        raise ErroAquisicao("Evento sem datas IDate válidas.")

    def geometria_diaria(data: Any) -> Any:
        return evento.filter(
            ee.Filter.eq("IDate", ee.Number(data))
        ).geometry().dissolve(erro_m)

    def componentes(geometria: Any, data: Any) -> Any:
        data = ee.Number(data)
        partes = ee.Geometry(geometria).geometries()

        def componente(g: Any) -> Any:
            geom = ee.Geometry(g)
            return ee.Feature(geom, {
                "id_incendio": id_incendio,
                "ano_dataset": ano,
                "data_millis": data,
                "data": ee.Date(data).format("YYYY-MM-dd"),
                "area_km2": geom.area(erro_m).divide(1e6),
            })

        ordenados = ee.FeatureCollection(partes.map(componente)).sort(
            "area_km2", False
        )
        quantidade = ordenados.size()
        lista = ordenados.toList(quantidade)

        def ranquear(i: Any) -> Any:
            indice = ee.Number(i)
            return ee.Feature(lista.get(indice)).set({
                "rank": indice.add(1),
                "eh_maior": indice.eq(0),
            })

        ranqueados = ee.FeatureCollection(
            ee.List.sequence(0, quantidade.subtract(1)).map(ranquear)
        )
        total = ee.Number(ranqueados.aggregate_sum("area_km2"))

        def metadados(f: Any) -> Any:
            feicao = ee.Feature(f)
            area = ee.Number(feicao.get("area_km2"))
            return feicao.set({
                "numero_componentes": quantidade,
                "area_total_km2": total,
                "proporcao_area_pct": area.divide(total).multiply(100),
            })

        return ranqueados.map(metadados)

    primeira = ee.Number(datas.get(0))
    acumulado_inicial = geometria_diaria(primeira)
    p1_inicial = componentes(acumulado_inicial, primeira)
    if somente_p1:
        estado_inicial = ee.Dictionary({
            "geom_acumulada": acumulado_inicial,
            "lista_componentes": p1_inicial.toList(p1_inicial.size()),
        })
    else:
        rm_base = ee.Feature(p1_inicial.filter(ee.Filter.eq("rank", 1)).first())
        area_inicial = ee.Number(rm_base.get("area_km2"))
        total_inicial = ee.Number(rm_base.get("area_total_km2"))
        n_inicial = ee.Number(rm_base.get("numero_componentes"))
        rm_inicial = rm_base.set({
            "ordem_temporal": 1, "rank_global": 1,
            "metodo_continuidade": "inicial_maior_area",
            "overlap_prev_km2": 0, "overlap_prev_pct": 0,
            "overlap_candidato_pct": 0, "distancia_prev_m": 0,
            "delta_area_km2": 0, "delta_area_pct": 0,
            "delta_area_total_km2": 0, "delta_num_componentes": 0,
            "rm_eh_maior": True,
            "proporcao_rm_pct": area_inicial.divide(total_inicial).multiply(100),
        })
        estado_inicial = ee.Dictionary({
            "geom_acumulada": acumulado_inicial,
            "geom_rm_anterior": rm_inicial.geometry(),
            "area_rm_anterior": area_inicial,
            "area_total_anterior": total_inicial,
            "numero_componentes_anterior": n_inicial,
            "lista_rm": ee.List([rm_inicial]),
            "lista_componentes": p1_inicial.toList(p1_inicial.size()),
        })

    def transicao(data: Any, estado_bruto: Any) -> Any:
        estado = ee.Dictionary(estado_bruto)
        data = ee.Number(data)
        geom_anterior = ee.Geometry(estado.get("geom_acumulada"))
        geometria_atual = geom_anterior.union(geometria_diaria(data), erro_m)
        atuais = componentes(geometria_atual, data)
        lista_componentes = ee.List(estado.get("lista_componentes")).cat(
            atuais.toList(atuais.size())
        )
        if somente_p1:
            return ee.Dictionary({
                "geom_acumulada": geometria_atual,
                "lista_componentes": lista_componentes,
            })
        rm_anterior = ee.Geometry(estado.get("geom_rm_anterior"))
        area_rm_anterior = ee.Number(estado.get("area_rm_anterior"))
        total_anterior = ee.Number(estado.get("area_total_anterior"))
        n_anterior = ee.Number(estado.get("numero_componentes_anterior"))
        n = atuais.size()
        total = ee.Number(atuais.aggregate_sum("area_km2"))

        def comparar(f: Any) -> Any:
            feicao = ee.Feature(f)
            area_intersecao = feicao.geometry().intersection(
                rm_anterior, erro_m
            ).area(erro_m).divide(1e6)
            area_candidato = ee.Number(feicao.get("area_km2"))
            pct_anterior = ee.Number(ee.Algorithms.If(
                area_rm_anterior.gt(0),
                area_intersecao.divide(area_rm_anterior).multiply(100), 0
            ))
            pct_candidato = ee.Number(ee.Algorithms.If(
                area_candidato.gt(0),
                area_intersecao.divide(area_candidato).multiply(100), 0
            ))
            return feicao.set({
                "overlap_prev_km2": area_intersecao,
                "overlap_prev_pct": pct_anterior,
                "overlap_candidato_pct": pct_candidato,
                "distancia_prev_m": feicao.geometry().distance(
                    rm_anterior, erro_m
                ),
            })

        candidatos = atuais.map(comparar)
        maior_overlap = ee.Number(candidatos.aggregate_max("overlap_prev_km2"))
        escolhido = ee.Feature(ee.Algorithms.If(
            maior_overlap.gt(0),
            candidatos.sort("overlap_prev_km2", False).first(),
            candidatos.sort("distancia_prev_m", True).first(),
        ))
        metodo = ee.String(ee.Algorithms.If(
            maior_overlap.gt(0), "sobreposicao", "distancia_fallback"
        ))
        area_atual = ee.Number(escolhido.get("area_km2"))
        rank_atual = ee.Number(escolhido.get("rank"))
        delta = area_atual.subtract(area_rm_anterior)
        delta_pct = ee.Number(ee.Algorithms.If(
            area_rm_anterior.gt(0),
            delta.divide(area_rm_anterior).multiply(100), 0
        ))
        rm_atual = escolhido.set({
            "ordem_temporal": ee.Number(datas.indexOf(data)).add(1),
            "rank_global": rank_atual,
            "metodo_continuidade": metodo,
            "delta_area_km2": delta, "delta_area_pct": delta_pct,
            "delta_area_total_km2": total.subtract(total_anterior),
            "delta_num_componentes": ee.Number(n).subtract(n_anterior),
            "rm_eh_maior": rank_atual.eq(1),
            "proporcao_rm_pct": area_atual.divide(total).multiply(100),
        })
        return ee.Dictionary({
            "geom_acumulada": geometria_atual,
            "geom_rm_anterior": rm_atual.geometry(),
            "area_rm_anterior": area_atual,
            "area_total_anterior": total,
            "numero_componentes_anterior": n,
            "lista_rm": ee.List(estado.get("lista_rm")).add(rm_atual),
            "lista_componentes": lista_componentes,
        })

    estado_final = ee.Dictionary(
        datas.slice(1).iterate(transicao, estado_inicial)
    )
    p1 = ee.FeatureCollection(
        ee.List(estado_final.get("lista_componentes"))
    ).sort("data_millis")
    p2 = None if somente_p1 else ee.FeatureCollection(
        ee.List(estado_final.get("lista_rm"))
    ).sort("data_millis")
    return p1, p2, qtd_datas



# Esquema explicitamente escalar: Export.table.toAsset não aceita colunas
# com objetos Feature, nem sempre infere o esquema de listas produzidas por
# ee.List.iterate. O P2 científico original permanece intocado.
P2_CAMPOS_NUMERICOS = (
    "id_incendio", "ano_dataset", "data_millis", "area_km2", "rank",
    "numero_componentes", "area_total_km2", "proporcao_area_pct",
    "ordem_temporal", "rank_global", "overlap_prev_km2", "overlap_prev_pct",
    "overlap_candidato_pct", "distancia_prev_m", "delta_area_km2",
    "delta_area_pct", "delta_area_total_km2", "delta_num_componentes",
    "proporcao_rm_pct",
)
P2_CAMPOS_TEXTO = ("data", "metodo_continuidade")
P2_CAMPOS_BOOLEANOS = ("eh_maior", "rm_eh_maior")


def preparar_p2_exportacao(ee: Any, p2: Any) -> Any:
    """Reconstrói apenas o ESQUEMA da tabela, preservando a geometria P2.

    Cada feição da lista criada por iterate recebe os 23 atributos escalares
    esperados, explicitamente tipados. Os booleanos derivam do rank, conforme
    as definições do próprio rastreador. Não invoca a API interativa.
    """
    def normalizar(linha: Any) -> Any:
        f = ee.Feature(linha)
        propriedades = {
            campo: ee.Number(f.get(campo)) for campo in P2_CAMPOS_NUMERICOS
        }
        propriedades.update({
            campo: ee.String(f.get(campo)) for campo in P2_CAMPOS_TEXTO
        })
        propriedades["eh_maior"] = ee.Number(f.get("rank")).eq(1)
        propriedades["rm_eh_maior"] = ee.Number(f.get("rank_global")).eq(1)
        return ee.Feature(f.geometry(), propriedades)

    return p2.map(normalizar).sort("data_millis")

def informar_terminal(mensagem: str) -> None:
    """Mostra mensagens imediatamente no terminal."""
    print(mensagem, flush=True)


def tempo_decorrido(segundos: float) -> str:
    """Tempo já decorrido, não previsão de término."""
    minutos, segundos_restantes = divmod(int(max(0, segundos)), 60)
    return f"{minutos:02d}:{segundos_restantes:02d}"


@contextmanager
def aviso_espera(
    etapa: str, *, informar: Callable[[str], None] = informar_terminal,
    intervalo_s: float = 30.0,
):
    """Aviso periódico enquanto o cliente espera uma resposta síncrona do GEE.

    Não significa que o servidor avançou; não consulta o GEE novamente.
    O thread daemon para ao receber a resposta ou uma exceção.
    """
    if intervalo_s <= 0:
        raise ValueError("Intervalo do aviso precisa ser positivo.")
    fim = Event()
    inicio = monotonic()
    informar(f"[GEE] {etapa}: extraindo dados, aguarde... ")
    
    def avisar() -> None:
        while not fim.wait(intervalo_s):
            informar(
                f"[GEE] {etapa}: aguardando resposta do servidor há "
                f"{tempo_decorrido(monotonic() - inicio)}. "
                "Sem porcentagem ou previsão de conclusão."
            )

    thread = Thread(target=avisar, daemon=True, name="burngeoflow-gee-heartbeat")
    thread.start()
    try:
        yield
    finally:
        fim.set()
        thread.join(timeout=1)


def salvar_json_atomico(caminho: Path, conteudo: dict) -> None:
    """Nunca deixa JSON parcial em disco."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(caminho.name + '.tmp')
    temporario.write_text(json.dumps(conteudo, ensure_ascii=False) + '\n', encoding='utf-8')
    os.replace(temporario, caminho)


def pastas_brutas(pasta: Path, id_incendio: int) -> tuple[Path, Path, Path]:
    raiz = pasta / 'brutos_gee'
    return (
        raiz / f'P1_componentes_{id_incendio}.geojson',
        raiz / f'P2_regiao_movel_{id_incendio}.geojson',
        raiz / 'diagnostico_geometrias.json',
    )


def salvar_bruto(pasta: Path, id_incendio: int, nome: str, fc: dict) -> Path:
    p1, p2, _ = pastas_brutas(pasta, id_incendio)
    destino = p1 if nome == 'P1' else p2
    salvar_json_atomico(destino, fc)
    return destino


def identificar_geojson(caminho: Path) -> dict[str, str]:
    with caminho.open("rb") as arquivo:
        return {"arquivo": caminho.name, "sha256": file_digest(arquivo, "sha256").hexdigest()}


def _ler_bruto(caminho: Path) -> tuple[dict, dict[str, str]]:
    try:
        conteudo = caminho.read_bytes()
        assinatura = {'arquivo': caminho.name, 'sha256': sha256(conteudo).hexdigest()}
        return json.loads(conteudo.decode('utf-8')), assinatura
    except (ValueError, OSError) as exc:
        raise ErroAquisicao(f'GeoJSON bruto ilegível: {caminho}: {exc}') from exc


def preparar_e_publicar(
    pasta: Path, id_incendio: int, bruto_p1: dict, bruto_p2: dict | None = None,
    informar: Callable[[str], None] = informar_terminal,
    *, _assinaturas_brutos: dict[str, dict[str, str]] | None = None,
    datas_esperadas: int | None = None,
) -> tuple[Path, Path | None, dict, dict]:
    """Registra diagnóstico e só publica produtos validados, preservando brutos."""
    p1_bruto, p2_bruto, diagnostico_path = pastas_brutas(pasta, id_incendio)
    somente_p1 = bruto_p2 is None
    caminhos_brutos = {'P1': p1_bruto}
    produtos = {'P1': bruto_p1}
    if somente_p1:
        diagnostico_path = diagnostico_path.with_name('diagnostico_geometrias_p1.json')
    else:
        caminhos_brutos['P2'] = p2_bruto
        produtos['P2'] = bruto_p2
    if _assinaturas_brutos is None:
        _assinaturas_brutos = {}
        produtos_lidos = []
        for nome, produto in produtos.items():
            caminho = caminhos_brutos[nome]
            if not caminho.exists():
                salvar_bruto(pasta, id_incendio, nome, produto)
            lido, assinatura = _ler_bruto(caminho)
            if lido != produto:
                raise ErroAquisicao(f'Proveniência divergente para {nome} bruto: {caminho}.')
            _assinaturas_brutos[nome] = assinatura
            produtos_lidos.append(lido)
        bruto_p1 = produtos_lidos[0]
        bruto_p2 = None if somente_p1 else produtos_lidos[1]

    def conferir_brutos():
        for nome, caminho in caminhos_brutos.items():
            try:
                assinatura = identificar_geojson(caminho)
            except OSError as exc:
                raise ErroAquisicao(f'Bruto {nome} ficou inacessível: {caminho}.') from exc
            if assinatura != _assinaturas_brutos[nome]:
                raise ErroAquisicao(f'Bruto {nome} mudou durante a publicação: {caminho}.')

    conferir_brutos()
    diagnostico = {
        'versao_proveniencia': 1,
        'geojsons_brutos': _assinaturas_brutos,
        'P1': diagnosticar(bruto_p1, 'P1'),
        'status': 'em_analise',
    }
    if not somente_p1:
        diagnostico['P2'] = diagnosticar(bruto_p2, 'P2')
    salvar_json_atomico(diagnostico_path, diagnostico)
    informar(f'[GEE] Diagnóstico geométrico salvo em {diagnostico_path}')
    try:
        p1, p2, auditoria = normalizar_produtos(bruto_p1, bruto_p2)
    except ErroGeometria as exc:
        diagnostico['status'] = 'requer_analise'
        diagnostico['erro'] = str(exc)
        salvar_json_atomico(diagnostico_path, diagnostico)
        raise ErroAquisicao(
            f'Geometria inválida identificada; nenhum componente com área positiva foi descartado. '
            f'{exc} Dados brutos preservados em {diagnostico_path.parent}'
        ) from exc
    diagnostico.update(auditoria)
    diagnostico['status'] = 'normalizado'
    salvar_json_atomico(diagnostico_path, diagnostico)
    informar(
        f'[GEE] Geometrias ajustadas: {len(auditoria["geometrias_convertidas"])} coleções '
        f'e {len(auditoria["sem_area_excluidos"])} feições sem área (ver diagnóstico).'
    )
    try:
        if somente_p1:
            datas_brutas = {f["properties"]["data"] for f in bruto_p1["features"]}
            datas_normalizadas = {f["properties"]["data"] for f in p1["features"]}
            if datas_brutas != datas_normalizadas:
                raise ErroAquisicao("A normalização do P1 eliminou uma observação inteira.")
            if datas_esperadas is not None and len(datas_normalizadas) != datas_esperadas:
                raise ErroAquisicao(
                    f"P1 contém {len(datas_normalizadas)} datas; esperadas {datas_esperadas}."
                )
        caminho1, caminho2, resumo = publicar_geojsons(
            pasta, id_incendio, p1, p2, conferir_entradas=conferir_brutos
        )
    except (OSError, ValueError, KeyError, TypeError, ErroAquisicao) as exc:
        diagnostico['status'] = 'falha_validacao'
        diagnostico['erro'] = str(exc)
        salvar_json_atomico(diagnostico_path, diagnostico)
        raise ErroAquisicao(
            f'Validação final rejeitou {"P1" if somente_p1 else "P1/P2"}: {exc}. '
            f'Os GeoJSONs brutos e o relatório estão em {diagnostico_path.parent}'
        ) from exc
    diagnostico['status'] = 'validado'
    diagnostico['verificacao'] = resumo
    diagnostico['geojsons_publicados'] = {
        'P1': identificar_geojson(caminho1),
    }
    if caminho2 is not None:
        diagnostico['geojsons_publicados']['P2'] = identificar_geojson(caminho2)
    salvar_json_atomico(diagnostico_path, diagnostico)
    return caminho1, caminho2, resumo, auditoria


def reprocessar_brutos(
    id_incendio: int, pasta: Path, *,
    informar: Callable[[str], None] = informar_terminal,
    somente_p1: bool = False,
) -> tuple[Path, Path | None, dict]:
    """Revalida GeoJSONs baixados anteriormente SEM acessar o Earth Engine."""
    p1_path, p2_path, diag = pastas_brutas(pasta, id_incendio)
    if not p1_path.is_file() or (not somente_p1 and not p2_path.is_file()):
        raise ErroAquisicao(
            f'Brutos ausentes em {diag.parent}; é preciso completar a aquisição GEE.'
        )
    if somente_p1:
        novo_diag = diag.with_name('diagnostico_geometrias_p1.json')
        # Uma aquisição histórica pode ter só o diagnóstico assinado do par.
        if novo_diag.is_file():
            diag = novo_diag
    informar(f'[GEE] Reprocessando {"P1" if somente_p1 else "P1/P2"} brutos em disco (sem requisições GEE).')
    try:
        anterior = json.loads(diag.read_text(encoding='utf-8'))
    except FileNotFoundError:
        anterior = {}
    except (ValueError, OSError) as exc:
        raise ErroAquisicao(f'Diagnóstico de proveniência ilegível: {diag}: {exc}') from exc
    if not isinstance(anterior, dict):
        raise ErroAquisicao(f'Diagnóstico de proveniência inválido: {diag}.')

    assinaturas = anterior.get('geojsons_brutos', {})
    assinado = 'versao_proveniencia' in anterior or 'geojsons_brutos' in anterior
    produtos = []
    assinaturas_lidas = {}
    fontes = [('P1', p1_path)] if somente_p1 else [('P1', p1_path), ('P2', p2_path)]
    for nome, caminho in fontes:
        produto, atual = _ler_bruto(caminho)
        if assinado and (not isinstance(assinaturas, dict) or assinaturas.get(nome) != atual):
            raise ErroAquisicao(f'Proveniência divergente para {nome} bruto: {caminho}.')
        produtos.append(produto)
        assinaturas_lidas[nome] = atual
    p1, p2 = produtos[0], None if somente_p1 else produtos[1]
    destino1, destino2, resumo, auditoria = preparar_e_publicar(
        pasta, id_incendio, p1, p2, informar=informar,
        _assinaturas_brutos=assinaturas_lidas,
    )
    return destino1, destino2, {
        'id_incendio': id_incendio,
        'origem': 'brutos_gee_em_disco',
        'datas': resumo['datas'],
        'componentes_p1': resumo['registros_p1'],
        **({'regioes_p2': resumo['registros_p2']} if not somente_p1 else {}),
        'modificacoes': {
            'colecoes': len(auditoria['geometrias_convertidas']),
            'sem_area': len(auditoria['sem_area_excluidos']),
        },
        'diagnostico': str(diag.with_name('diagnostico_geometrias_p1.json') if somente_p1 else diag),
    }

def obter_geojson(
    ee: Any, colecao: Any, *, pagina: int = 50, limite: int = 50000,
    rotulo: str = "GeoJSON",
    informar: Callable[[str], None] = informar_terminal,
    intervalo_aviso_s: float = 30.0,
    pasta_paginas: Path | None = None,
    chave_cache: str | None = None,
) -> dict:
    """Obtém feições por páginas. O GEE retorna EPSG:4326 em GeoJSON.

    Não usa fileFormat: formatos DataFrame fazem paginação interna diferente.
    """
    if not 1 <= pagina <= 1000:
        raise ErroAquisicao("A página precisa conter de 1 a 1000 feições.")
    feicoes: list[dict] = []
    token: str | None = None
    vistos: set[str] = set()
    indice_pagina = 0
    if pasta_paginas is not None and not chave_cache:
        raise ErroAquisicao('Informe chave_cache ao armazenar páginas do GEE.')
    while True:
        params: dict[str, Any] = {"expression": colecao, "pageSize": pagina}
        if token is not None:
            params["pageToken"] = token
        indice_pagina += 1
        arquivo_pagina = (
            pasta_paginas / f"pagina_{indice_pagina:05d}.json"
            if pasta_paginas is not None else None
        )
        do_cache = arquivo_pagina is not None and arquivo_pagina.is_file()
        contexto = f"{rotulo}, página {indice_pagina}"
        if do_cache:
            contexto = f"{contexto}, cache {arquivo_pagina}"
            try:
                recuperado = json.loads(arquivo_pagina.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise ErroAquisicao(f"Cache GEE ilegível: {contexto}.") from exc
            if (not isinstance(recuperado, dict)
                    or recuperado.get("chave_cache") != chave_cache
                    or "token_entrada" not in recuperado
                    or recuperado["token_entrada"] != token):
                raise ErroAquisicao(
                    f"Cache GEE incompatível: {contexto}. "
                    "Não será reutilizado para evitar misturar conjuntos diferentes."
                )
            resposta = recuperado.get("resposta")
        else:
            try:
                with aviso_espera(
                    contexto, informar=informar, intervalo_s=intervalo_aviso_s,
                ):
                    resposta = ee.data.computeFeatures(params)
            except Exception as exc:
                raise ErroAquisicao(
                    f"Falha na exportação paginada, após {len(feicoes)} feições: "
                    f"{type(exc).__name__}: {exc}"
                ) from exc
        if (not isinstance(resposta, dict)
                or not isinstance(resposta.get("features"), list)):
            raise ErroAquisicao(f"Resposta inválida de computeFeatures: {contexto}.")
        novas_feicoes = resposta["features"]
        for indice, feicao in enumerate(novas_feicoes, start=len(feicoes)):
            if (not isinstance(feicao, dict) or feicao.get("type") != "Feature"
                    or not isinstance(feicao.get("geometry"), dict)
                    or not isinstance(feicao.get("properties"), dict)):
                raise ErroAquisicao(f"Feição {indice} inválida: {contexto}.")
        proximo = resposta.get("next_page_token")
        if proximo is None:
            proximo = resposta.get("nextPageToken")
        if proximo is not None and not isinstance(proximo, str):
            raise ErroAquisicao(f"Token de paginação inválido: {contexto}.")
        if proximo in vistos:
            raise ErroAquisicao(f"Paginação GEE repetiu um token: {contexto}.")
        if len(feicoes) + len(novas_feicoes) > limite:
            raise ErroAquisicao(
                f"Limite de {limite} feições excedido. "
                "A exportação em lotes precisará ser habilitada para esse evento."
            )
        if not (feicoes or novas_feicoes or proximo):
            raise ErroAquisicao(f"Nenhuma feição obtida pelo GEE: {contexto}.")
        if do_cache:
            informar(f"[GEE] {rotulo}, página {indice_pagina}: "
                    "reutilizada do cache local.")
        elif arquivo_pagina is not None:
            salvar_json_atomico(arquivo_pagina, {
                "chave_cache": chave_cache,
                "token_entrada": token,
                "resposta": resposta,
            })
        feicoes.extend(novas_feicoes)
        informar(f"[GEE] {rotulo}: página {indice_pagina} recebida; "
                f"{len(feicoes)} feições obtidas até agora.")
        if not proximo:
            break
        vistos.add(proximo)
        token = proximo
    informar(f"[GEE] {rotulo}: extração concluída, "
            f"{len(feicoes)} feições recebidas.")
    return {"type": "FeatureCollection", "features": feicoes}


def publicar_geojsons(
    pasta: Path, id_incendio: int, p1: dict, p2: dict | None,
    *, conferir_entradas: Callable[[], None] | None = None,
) -> tuple[Path, Path | None, dict]:
    """Valida e publica apenas os produtos solicitados, atomicamente."""
    pasta.mkdir(parents=True, exist_ok=True)
    destinos = [pasta / f"P1_componentes_{id_incendio}.geojson"]
    entradas = [p1]
    if p2 is not None:
        destinos.append(pasta / f"P2_regiao_movel_{id_incendio}.geojson")
        entradas.append(p2)
    with TemporaryDirectory(prefix=".gee-", dir=pasta) as temp:
        temporarios = [Path(temp) / d.name for d in destinos]
        for entrada, caminho in zip(entradas, temporarios):
            caminho.write_text(
                json.dumps(entrada, ensure_ascii=False, separators=(",", ":")) + "\n",
                encoding="utf-8",
            )
        try:
            resumo = verificar(*temporarios)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise ErroAquisicao(
                f"Produtos exportados reprovados pelo validador: {exc}"
            ) from exc
        if resumo["id_incendio"] != id_incendio:
            raise ErroAquisicao("ID obtido diverge do solicitado.")
        if conferir_entradas is not None:
            conferir_entradas()
        backups = [Path(temp) / (d.name + ".backup") for d in destinos]
        existentes = [caminho.exists() for caminho in destinos]
        try:
            for destino, backup, tinha in zip(destinos, backups, existentes):
                if tinha:
                    os.replace(destino, backup)
            for origem, destino in zip(temporarios, destinos):
                os.replace(origem, destino)
            if conferir_entradas is not None:
                conferir_entradas()
        except (OSError, ErroAquisicao):
            for destino, backup, tinha in zip(destinos, backups, existentes):
                if tinha and backup.exists():
                    os.replace(backup, destino)
                elif not tinha and destino.exists():
                    destino.unlink()
            raise
    return destinos[0], destinos[1] if p2 is not None else None, resumo


def adquirir(
    id_incendio: int, pasta: Path, *,
    ano: int | None = None,
    projeto: str | None = None,
    autenticar: bool = False,
    pagina: int = 50,
    modo_gee: str = "auto",
    ee_modulo: Any | None = None,
    informar: Callable[[str], None] = informar_terminal,
    somente_p1: bool = False,
) -> tuple[Path, Path | None, dict]:
    """Exporta P1 (ou o par histórico): modo automático usa batch em eventos extensos.

    Batch materializa a expressão em asset EE e só depois lê as páginas.
    A integridade geométrica continua condicionada ao validador existente.
    """
    if modo_gee not in ("auto", "interativo", "lote"):
        raise ErroAquisicao("modo_gee deve ser auto, interativo ou lote.")
    if ee_modulo is None:
        config = carregar_configuracao_gee(projeto=projeto)
        ee_modulo = inicializar(config, solicitar_login=autenticar)
        projeto_usado = config.projeto
    else:
        projeto_usado = projeto or "teste-sem-rede"
    evento, ano_usado, n_registros = localizar_evento(
        ee_modulo, id_incendio, ano, informar=informar
    )
    informar(f"[GEE] ID={id_incendio}, ano={ano_usado}, registros={n_registros}")
    p1_ee, p2_ee, n_datas = construir_produtos(
        ee_modulo, evento, id_incendio, ano_usado, somente_p1=somente_p1
    )
    colecoes = {"P1": p1_ee}
    if not somente_p1:
        colecoes["P2"] = p2_ee
    informar(f"[GEE] {n_datas} datas; exportando " + ("apenas P1 acumulado" if somente_p1 else "P1 e P2"))

    bruto1, bruto2, diagnostico_path = pastas_brutas(pasta, id_incendio)
    raiz_brutos = diagnostico_path.parent
    if somente_p1:
        diagnostico_path = diagnostico_path.with_name("diagnostico_geometrias_p1.json")
    assinatura_base = (
        f"{ASSET}/{ano_usado}:id={id_incendio}:alg={'acumulado_p1_v1' if somente_p1 else 'acumulado_v1'}:"
        f"max_erro={ERRO_GEOMETRICO_M}:pagina={pagina}"
    )
    # Em auto, o corte de 20 observações é apenas uma heurística de custo:
    # não representa um limite oficial do GEE nem validação científica.
    estrategia = ("lote" if n_datas >= 20 else "interativo") if modo_gee == "auto" else modo_gee
    informar(f"[GEE] Estratégia de exportação: {estrategia} ({n_datas} datas)")
    assets_batch = None
    checkpoint_batch = None

    def baixar_produtos(colecoes: dict[str, Any], *, metodo: str) -> tuple[dict, dict | None]:
        pasta_metodo = raiz_brutos / ("paginas_interativas" if metodo == "interativo"
                                      else "paginas_batch")
        bruto = {}
        for nome in colecoes:
            # Pastas por asset/session evitam misturar paginação de tarefas distintas.
            assinatura = (assinatura_base + ":" + nome if metodo == "interativo"
                          else assinatura_base + ":batch:" + nome + ":"
                          + str(assets_batch[nome]))
            pasta_atual = (pasta_metodo / str(assets_batch[nome]).rsplit("/", 1)[-1]
                           if assets_batch else raiz_brutos / (f"paginas_{nome}_apenas" if somente_p1 else f"paginas_{nome}"))
            bruto[nome] = obter_geojson(
                ee_modulo, colecoes[nome], pagina=pagina,
                rotulo=f"{nome} ({'asset batch' if metodo == 'lote' else 'componentes'})",
                informar=informar, pasta_paginas=pasta_atual,
                chave_cache=assinatura,
            )
            salvar_bruto(pasta, id_incendio, nome, bruto[nome])
            if nome == "P1" and not somente_p1:
                informar("[GEE] P1 bruto salvo; iniciando leitura de P2.")
        return bruto["P1"], bruto.get("P2")

    if estrategia == "interativo":
        try:
            p1, p2 = baixar_produtos(colecoes, metodo="interativo")
        except ErroAquisicao as exc:
            msg = str(exc).lower()
            if modo_gee != "auto" or not any(
                x in msg for x in ("timed out", "timeout", "deadline exceeded",
                                   "computation timed out")
            ):
                raise
            informar("[GEE] Timeout interativo detectado; alternando para batch.")
            estrategia = "lote"

    if estrategia == "lote":
        if projeto_usado == "teste-sem-rede":
            raise ErroAquisicao(
                "Exportação batch exige projeto Google Cloud real e permissão em assets."
            )
        try:
            produtos_batch = dict(colecoes)
            if not somente_p1:
                produtos_batch["P2"] = preparar_p2_exportacao(ee_modulo, p2_ee)
            assets_batch, checkpoint_batch = materializar(
                ee_modulo, produtos_batch,
                projeto=projeto_usado, incendio=id_incendio, ano=ano_usado,
                assinatura=assinatura_base + ":batch_v1",
                pasta=raiz_brutos, informar=informar,
            )
        except ErroLote as exc:
            raise ErroAquisicao(f"Falha no processamento GEE em lote: {exc}") from exc
        p1, p2 = baixar_produtos({
            nome: ee_modulo.FeatureCollection(assets_batch[nome])
            for nome in colecoes
        }, metodo="lote")
    informar("[GEE] " + ("P1 bruto salvo." if somente_p1 else "P2 bruto salvo.") + " Diagnosticando geometrias...")
    if not somente_p1 and len(p2["features"]) != n_datas:
        raise ErroAquisicao(
            f"P2 contém {len(p2['features'])} geometrias e eram esperadas {n_datas}."
        )
    caminho_p1, caminho_p2, resumo, auditoria = preparar_e_publicar(
        pasta, id_incendio, p1, p2, informar=informar,
        datas_esperadas=n_datas if somente_p1 else None,
    )
    informar("[GEE] " + ("P1 validado e gravado" if somente_p1 else "P1 e P2 validados e gravados") + " no disco.")
    metadados = {
        "id_incendio": id_incendio,
        "ano_dataset": ano_usado,
        "colecao": f"{ASSET}/{ano_usado}",
        "registros_fonte": n_registros,
        "datas": n_datas,
        "componentes_p1": len(p1["features"]),
        **({"regioes_p2": len(p2["features"])} if not somente_p1 else {}),
        "pagina": pagina,
        "estrategia_gee": estrategia,
        "assets_batch_temporarios": list(assets_batch.values()) if assets_batch else [],
        "max_erro_m": ERRO_GEOMETRICO_M,
        "projeto_google_cloud": projeto_usado,
        "momento_utc": datetime.now(timezone.utc).isoformat(),
        "validacao_estrutura": resumo,
        "validacao_independente": False,
        "metodo": ("acumulado_union__somente_p1" if somente_p1 else "acumulado_union__p2_overlap_e_distancia_fallback"),
        "assinatura_aquisicao": assinatura_base,
        "brutos_gee": str(raiz_brutos),
        "diagnostico_geometrias": str(diagnostico_path),
        "modificacoes_geometricas": {
            "colecoes_convertidas": len(auditoria["geometrias_convertidas"]),
            "feicoes_sem_area": len(auditoria["sem_area_excluidos"]),
        },
    }
    salvar_json_atomico(pasta / f"aquisicao_{id_incendio}.json", metadados)
    # Limpeza não é pré-requisito para o resultado local ser válido.
    # Somente assets explicitamente criados por esta execução são removidos.
    if assets_batch is not None and checkpoint_batch is not None:
        limpar_apos_validacao(
            ee_modulo, assets_batch, checkpoint_batch, informar=informar
        )
    return caminho_p1, caminho_p2, metadados
