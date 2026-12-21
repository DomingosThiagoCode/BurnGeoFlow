"""Browser smoke test do React compilado com API simulada e sem GEE.

Instalar somente no CI ou no ambiente de QA:
    pip install playwright
    python -m playwright install chromium
    python scripts/smoke_browser.py

O teste reproduz o carregamento e um clique de mapa em Chromium real.
Não usa GeoJSONs privados e não faz uma validação de desempenho no Windows.
"""
from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "frontend" / "dist"
EVENTO = 24340828
OUTRO_EVENTO = 24194371
PATCH_EVENTO = 24777166
PATCH_MULTI = 99999999  # ID sintético, exclusivo do smoke
DATAS = ["2020-09-10", "2020-09-11", "2020-09-12"]
JOBS = []


def resumo(evento=EVENTO):
    return {
        "id_incendio": evento,
        "datas": DATAS,
        "periodo_inicio": DATAS[0],
        "periodo_fim": DATAS[-1],
        "total_datas": 3,
        "tem_series": True,
        "tem_transicoes": True,
        "status_cientifico": "revisao_geometrica_pendente",
        "validacao_externa_concluida": False,
        "dias_sobreposicao_p1_pendentes": [],
        "observacao": "Dados sintéticos para teste de browser.",
    }


def camada(dia, layer):
    x = -56 + DATAS.index(dia) * .01
    return {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {
                "data": dia, "rank": 1, "rank_global": 1,
                "id_incendio": EVENTO, "area_km2": 1.2,
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [x, -17], [x+.02, -17],
                    [x+.02, -16.98], [x, -16.98], [x, -17],
                ]],
            },
        }],
    }


def responder_api(route):
    uri = urlparse(route.request.url)
    caminho = uri.path
    evento = int(caminho.split("/")[3]) if caminho.startswith("/api/events/") else EVENTO
    if caminho == "/api/events":
        dados = [{"id_incendio": EVENTO}, {"id_incendio": OUTRO_EVENTO}, {"id_incendio": PATCH_EVENTO}, {"id_incendio": PATCH_MULTI}]
    elif caminho == "/api/catalogo/regioes":
        dados = {"biomas":["Pantanal","Amazônia","Cerrado","Caatinga","Mata Atlântica","Pampa"],
                 "pais":"Brasil",
                 "ufs":[{"codigo":"MS","nome":"Mato Grosso do Sul"},
                        {"codigo":"RJ","nome":"Rio de Janeiro"}]}
    elif caminho == "/api/catalogo":
        pedido = route.request.post_data_json
        assert pedido.get("regiao") in ("Pantanal", "UF:MS", "Brasil") or (
            pedido.get("geometria", {}).get("type") == "Polygon"
        ), pedido
        assert pedido["inicio"] == "2020-01-01" and pedido["fim"] == "2020-12-31"
        dados = {"origem":"cache local","consultado_utc":"2020-12-31T00:00:00Z",
                 "inicio_efetivo":"2020-01-01","fim_efetivo":"2020-12-31",
                 "eventos":[{"id":EVENTO,"ano":2020,"registros_na_aoi":947,
                 "registros_totais":None,"datas_distintas":57,"primeira_data":DATAS[0],
                 "ultima_data":DATAS[-1],"dias_periodo":3,"lacunas":0,
                 "local":{"p1":True,"p2":True,"serie":True,"patches":True,"processado":True}}] +
                 [{"id":24000000+i,"ano":2020,"registros_na_aoi":900-i*50,
                   "registros_totais":None,"datas_distintas":50-i,
                   "primeira_data":DATAS[0],"ultima_data":DATAS[-1],
                   "dias_periodo":3,"lacunas":0,
                   "local":{"p1":False,"p2":False,"serie":False}}
                  for i in range(1,8)]}
    elif caminho == "/api/jobs":
        if route.request.method == "POST":
            pedido = route.request.post_data_json
            assert pedido["id_incendio"] in (EVENTO, OUTRO_EVENTO), pedido
            assert pedido["origem"] == "auto" and pedido["patches"] is True, pedido
            dados = {"id": str(len(JOBS)+1)*32,"incendio":pedido["id_incendio"],"origem":"auto",
                     "ano":pedido["ano"],"patches":True,
                     "status":"queued" if JOBS else "running","pid":None,
                     "created_at":"2020-12-31T00:00:00Z","started_at":None,
                     "finished_at":None,"heartbeat_at":None,
                     "exit_code":None,"error":None}
            JOBS.append(dados)
        else:
            dados = JOBS
    elif caminho.startswith("/api/jobs/") and caminho.endswith("/logs"):
        dados = {"job_id":caminho.split("/")[3],"lines":[],"truncated":False}
    elif caminho.startswith("/api/jobs/") and caminho.endswith("/interromper"):
        dados = next(j for j in JOBS if j["id"] == caminho.split("/")[3])
        dados["status"] = "interrupted"
    elif caminho.endswith("/estado-local"):
        dados = {"processado": evento == EVENTO}
    elif caminho.endswith("/overview"):
        dados = resumo(evento)
        if evento == PATCH_EVENTO:
            dados.update(datas=DATAS[:1], periodo_fim=DATAS[0], total_datas=1,
                         metodologia="patches-retro-1", exportacao_id="3"*32,
                         datas_p2=1, inicio_p2=DATAS[0], tem_transicoes=False,
                         status_cientifico="indicadores_calculados")
        elif evento == PATCH_MULTI:
            dados.update(metodologia="patches-retro-1",exportacao_id="4"*32,
                         datas_p2=3,inicio_p2=DATAS[0],
                         status_cientifico="indicadores_calculados")
    elif caminho.endswith("/series"):
        dados = [{
            "id_incendio": str(evento), "data": d,
            "area_total_laea_km2": str(i + 10 + (100 if evento == OUTRO_EVENTO else 0)),
            "p2_area_laea_km2": str(i + 8),
            "numero_patches": "1",
            "dominancia_cobertura_p2_pct": "80",
            "dominancia_maior_patch_pct": "80",
            "indice_forma_medio_ponderado_area": "1.5",
        } for i, d in enumerate(DATAS)]
        if evento == PATCH_EVENTO:
            dados = [{"id_incendio":str(evento), "data":DATAS[0], "patches":"1",
                      "total_km2":"0.213858", "maior_km2":"0.213858",
                      "rank_p2":"1", "p2_km2":"0.213858", "dias":"",
                      "nova_p2_km2":"", "incorporada_km2":"", "perda_p2_km2":"", "p2_indice_forma":"1.16", "p2_perimetro_laea_km":"1.89"}]
        elif evento == PATCH_MULTI:
            dados = [{"id_incendio":str(evento),"data":d,"patches":"1",
                      "total_km2":str(i+1),"maior_km2":str(i+1),"rank_p2":"1",
                      "p2_km2":str(i+1),"dias":str(1) if i else "",
                      "p2_indice_forma":"1.16","p2_perimetro_laea_km":str(i+1)}
                     for i,d in enumerate(DATAS)]
    elif caminho.endswith("/analysis"):
        nomes = ("centroide", "norte", "sul", "leste", "oeste")
        dados = {
            "disponivel": True,
            "pontos": [{
                "id_incendio": str(evento), "data": d, "ponto": nome,
                "x_laea_m": str(1000 + i * 200 + j * 40),
                "y_laea_m": str(2000 + i * 100 + j * 70),
                "longitude": str(-56.3 + i*.015 + j*.002),
                "latitude": str(-17.0 + i*.008 + j*.002),
            } for i, d in enumerate(DATAS) for j, nome in enumerate(nomes)],
            "segmentos": [{
                "id_incendio": str(evento),
                "data_anterior": DATAS[i-1], "data_atual": DATAS[i],
                "ponto": nome, "azimute_geodesico_graus": str(50+j*25),
                "distancia_geodesica_km": "1.5",
            } for i in range(1, len(DATAS)) for j, nome in enumerate(nomes)],
            "indicadores": [{
                "id_incendio": str(evento),
                "data_anterior": DATAS[i-1], "data_atual": DATAS[i],
                "deslocamento_centroide_km": "1.5",
                "avanco_norte_km": "0.5", "avanco_sul_km": "0.1",
                "avanco_leste_km": "0.7", "avanco_oeste_km": "0.2",
                "delta_amplitude_ns_km": "0.4", "delta_amplitude_lo_km": "0.5",
                "indice_forma_atual": "1.7", "delta_indice_forma": "0.1",
                "perimetro_atual_km": "10.0", "jaccard_geometrico": "0.7",
            } for i in range(1, len(DATAS))],
        }
        if evento == PATCH_EVENTO:
            dados["pontos"] = [p for p in dados["pontos"] if p["data"] == DATAS[0]]
            dados["segmentos"] = []
            dados["indicadores"] = []
        elif evento == PATCH_MULTI:
            for i,r in enumerate(dados["indicadores"]):
                r.update(tr_razao_area_atual_anterior="2" if i==0 else "1.5",
                         tr_razao_forma_atual_anterior="1",
                         tr_extent_ns_km="0.2",tr_extent_lo_km="0" if i==0 else "0.4",
                         tr_assimetria_ns_lo=None if i==0 else "0.5")
    elif caminho.endswith("/transitions"):
        dados = [{
            "id_incendio": str(evento),
            "data_anterior": DATAS[i-1],
            "data_atual": DATAS[i],
            "dias_intervalo": "1",
            "area_nova_evento_km2": "1",
            "p2_incremento_ja_queimado_km2": "0.5",
            "eventos_convergencia": "1",
            "tr_azimute_centroide_graus": "80",
            "tr_deslocamento_centroide_km": "1",
            "igt_azimute_ponderado_graus": "55",
            "p2_incremento_geometrico_km2": "2",
        } for i in range(1, len(DATAS))]
        if evento == PATCH_EVENTO:
            dados = []
    elif caminho.endswith("/geometry"):
        dia = caminho.split("/")[-2]
        layer = "p2" if "layer=p2" in uri.query else "p1"
        dados = camada(dia, layer)
    elif caminho.endswith("/logs"):
        dados = {"job_id": "0" * 32, "lines": [], "truncated": False}
    else:
        route.fulfill(status=404, content_type="application/json", body="{}")
        return
    route.fulfill(
        status=200, content_type="application/json",
        body=json.dumps(dados),
    )


def testar() -> None:
    if not (DIST / "index.html").is_file():
        raise RuntimeError("Execute npm run build antes do smoke test")
    handler = partial(SimpleHTTPRequestHandler, directory=str(DIST))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--disable-dev-shm-usage", "--use-gl=angle",
                      "--use-angle=swiftshader"],
            )
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            errors = []
            assets = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.on("request", lambda req: assets.append(req.url))
            page.route("**/api/**", responder_api)
            base = "http://127.0.0.1:" + str(httpd.server_port)
            page.goto(base, wait_until="networkidle", timeout=30000)
            page.get_by_role("heading", name="Explorador de incêndios", exact=True).wait_for()
            assert page.locator(".brand-icon svg").count() == 1, "Marca topográfica ausente"
            assert page.locator(".kpi-card").first.evaluate(
                "el => getComputedStyle(el).borderRadius"
            ) == "0px", "Os indicadores não devem manter cartões arredondados"
            page.get_by_role(
                "button", name="Abrir mapa do evento",
            ).wait_for()
            assert "Evento " + str(EVENTO) in page.locator("main").inner_text()
            assert page.locator(".kpi-card").count() == 5
            assert "3 dias" in page.locator(".kpi-card").last.inner_text()
            assert not any("/geometry?" in url for url in assets), (
                "Página inicial acessou geometrias desnecessariamente"
            )
            assert not any("MapPanel-" in url for url in assets), (
                "Mapa foi carregado antes da ação do usuário"
            )
            assert not errors, f"Falhas JavaScript na página inicial: {errors}"
            barra = page.locator(".atlas-rail-links")

            def abrir_modulo(nome):
                barra.get_by_role("button", name=nome).click()
                # O seletor nativo do Playwright não desloca o ponteiro da barra.
                page.mouse.move(page.viewport_size["width"] // 2, 140)
                page.wait_for_function(
                    "() => document.activeElement === document.querySelector('main h1')"
                    " && document.querySelector('.atlas-rail').offsetWidth <= 69"
                )

            abrir_modulo("Explorar incêndios")
            page.get_by_role("heading", name="Catálogo GlobFire").wait_for()
            page.get_by_label("Bioma", exact=True).select_option("Pantanal")
            page.get_by_label("Ano", exact=True).select_option("2020")
            page.get_by_role("button", name="Buscar incêndios").click()
            page.locator(".catalog-table").get_by_text(str(EVENTO)+" / 2020", exact=True).wait_for()
            assert page.locator(".catalog-table tbody tr").count()==5
            page.locator(".catalog-table").get_by_text("Já processado", exact=True).wait_for()
            assert page.locator(".catalog-table").get_by_text("Já processado", exact=True).count() == 1
            page.get_by_role("button", name="Próxima página").click()
            page.get_by_text("Página 2 de 2").wait_for()
            assert page.locator(".catalog-table tbody tr").count()==3
            page.get_by_label("Buscar ID").fill(str(EVENTO))
            page.get_by_text("Página 1 de 1").wait_for()
            assert page.locator(".catalog-table tbody tr").count()==1
            page.get_by_label("Buscar ID").fill("")
            page.get_by_label("Ordenar").select_option("id")
            page.get_by_text("Página 1 de 2").wait_for()
            page.get_by_label("Ordenar").select_option("registros_na_aoi")
            page.get_by_label("Área de pesquisa").select_option("uf")
            page.get_by_label("Estado").select_option("MS")
            page.get_by_role("button", name="Buscar incêndios").click()
            page.locator(".catalog-table").get_by_text(str(EVENTO)+" / 2020", exact=True).wait_for()
            page.once("dialog", lambda dialog: dialog.accept())
            page.get_by_role("button", name="Processar ID").first.click()
            page.get_by_text("Execução criada. Acompanhe no painel de processamento.").wait_for()
            abrir_modulo("Processamento")
            page.get_by_role("heading", name="Processamento de eventos").wait_for()
            page.get_by_label("ID GlobFire").wait_for()
            assert page.locator("#processamento input[type=checkbox]").count() == 0
            page.get_by_text("Fila automática", exact=False).wait_for()
            page.get_by_label("ID GlobFire").fill(str(EVENTO))
            page.locator("#processamento").get_by_text("Já processado", exact=True).wait_for()
            page.get_by_label("ID GlobFire").fill(str(OUTRO_EVENTO))
            page.get_by_role("button", name="Adicionar à fila").click()
            page.get_by_text("1º na fila", exact=True).wait_for()
            page.once("dialog", lambda dialog: dialog.accept())
            page.get_by_role("button", name="Retirar da fila").click()
            page.get_by_text("Tarefa retirada da fila.", exact=True).wait_for()
            assert not errors, f"Falhas JavaScript no catálogo/jobs: {errors}"
            abrir_modulo("Visão geral")
            page.get_by_role("heading", name="Explorador de incêndios").wait_for()
            page.get_by_role(
                "button", name="Abrir mapa do evento",
            ).click()
            page.locator(".maplibregl-canvas").wait_for(timeout=30000)
            page.wait_for_function(
                "() => document.querySelector('.maplibregl-canvas') !== null",
                timeout=30000,
            )
            page.wait_for_timeout(1000)
            assert any("/geometry?" in url for url in assets), (
                "Mapa não solicitou a geometria após ativação"
            )
            assert any("MapPanel-" in url for url in assets), (
                "Código cartográfico não foi carregado sob demanda"
            )
            assert not errors, f"Falhas JavaScript após abrir mapa: {errors}"
            evidencias = ROOT / "artifacts" / "atlas"
            evidencias.mkdir(parents=True, exist_ok=True)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(150)
            page.screenshot(path=str(evidencias / "01-mapa-desktop.png"), full_page=True)
            page.get_by_role(
                "button", name="Fechar mapa e liberar memória",
            ).click()
            page.get_by_role(
                "button", name="Abrir mapa do evento",
            ).wait_for()
            assert page.locator(".sidebar").evaluate(
                "el => getComputedStyle(el).position"
            ) == "sticky", "A barra lateral precisa acompanhar a rolagem"
            page.get_by_role("tab", name="Paisagem").click()
            page.get_by_role("heading", name="Paisagem e componentes").wait_for()
            assert page.locator(".chart-panel").count() == 4
            page.get_by_role("tab", name="Expansão").click()
            page.get_by_role("heading", name="Expansão e incorporação geométrica").wait_for()
            page.evaluate("window.scrollTo(0, 530)")
            page.wait_for_timeout(100)
            lateral = page.locator(".sidebar").bounding_box()
            cabecalho = page.locator(".global-header").bounding_box()
            assert lateral is not None and cabecalho is not None and abs(
                lateral["y"] - (cabecalho["y"] + cabecalho["height"])
            ) < 4, "Barra lateral não acompanhou a rolagem do desktop"
            page.evaluate("window.scrollTo(0, 0)")
            page.get_by_role("tab", name="Movimento").click()
            page.get_by_role("heading", name="Cinco trajetórias representativas").wait_for()
            page.get_by_role("tab", name="Direções").click()
            page.get_by_role("heading", name="Direções e rosáceas").wait_for()
            assert page.locator(".rose-card").count() == 7
            rosa = page.locator(".rose-card").first
            rosa.locator("path.rose-sector").first.click()
            rosa.get_by_text("Transições do setor", exact=False).wait_for()
            rosa.get_by_role("button", name="Ver deslocamento selecionado no mapa").click()
            page.get_by_role("button", name="Limpar destaque TR").wait_for()
            assert page.locator(".map-legend").get_by_text("TR ·",exact=False).count()>=1
            page.get_by_role("button", name="Limpar destaque TR").click()
            abrir_modulo("Direções")
            rosa = page.locator(".rose-card").first
            rosa.locator("path.rose-sector").first.click()
            rosa.get_by_role("button", name="Limpar seleção").click()
            rosa.get_by_role("button", name="Ampliar rosácea TR · Centroide").click()
            assert "rose-card-expanded" in (rosa.get_attribute("class") or "")
            page.get_by_label("A partir de").select_option(DATAS[-1])
            page.get_by_label("Até").select_option(DATAS[1])
            page.get_by_text("Sem azimutes válidos para este período.").first.wait_for()
            page.get_by_role("button", name="Limpar período").click()
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(150)
            page.screenshot(path=str(evidencias / "02-rosaceas-desktop.png"), full_page=True)
            page.get_by_role("tab", name="Forma").click()
            page.get_by_role("heading", name="Forma e deformação").wait_for()
            assert page.locator(".chart-panel").count() == 4
            # Trocar o incêndio em cada módulo, sem voltar à visão geral.
            for aba, titulo in (
                ("Paisagem", "Paisagem e componentes"),
                ("Expansão", "Expansão e incorporação geométrica"),
                ("Movimento", "Cinco trajetórias representativas"),
                ("Direções", "Direções e rosáceas"),
                ("Forma", "Forma e deformação"),
            ):
                page.get_by_role("tab", name=aba).click()
                page.get_by_role("heading", name=titulo).wait_for()
                hash_anterior = page.evaluate("window.location.hash")
                seletor = page.get_by_label("Incêndio ativo", exact=True)
                assert seletor.count() == 1 and seletor.is_visible()
                with page.expect_response(
                    lambda resp: f"/api/events/{OUTRO_EVENTO}/series" in resp.url
                    and resp.status == 200
                ):
                    seletor.select_option(str(OUTRO_EVENTO))
                page.locator(".event-identifier").get_by_text(
                    f"Evento {OUTRO_EVENTO}", exact=True
                ).wait_for()
                page.get_by_role("heading", name=titulo).wait_for()
                assert "112" in page.locator(".kpi-card").first.inner_text()
                assert page.evaluate("window.location.hash") == hash_anterior
                if aba in ("Movimento", "Direções", "Forma"):
                    assert any(f"/api/events/{OUTRO_EVENTO}/analysis" in url for url in assets)
                # Testa também o campo de consulta manual e o retorno ao ID original.
                page.get_by_label("Consultar outro ID").fill(str(EVENTO))
                page.get_by_role("button", name="Consultar ID", exact=True).click()
                page.locator(".event-identifier").get_by_text(
                    f"Evento {EVENTO}", exact=True
                ).wait_for()
                page.get_by_role("heading", name=titulo).wait_for()
                assert "112" not in page.locator(".kpi-card").first.inner_text()
                assert page.evaluate("window.location.hash") == hash_anterior
            assert not errors, f"Falhas JavaScript nas novas abas: {errors}"
            # Uma exportação concluída entra no Atlas sem a análise legada.
            JOBS.insert(0, {"id":"3"*32,"incendio":PATCH_EVENTO,"origem":"auto",
                "ano":2020,"patches":True,"zip_disponivel":True,"status":"completed",
                "pid":None,"created_at":"2020-12-31T00:00:00Z","started_at":None,
                "finished_at":None,"heartbeat_at":None,"exit_code":0,"error":None})
            abrir_modulo("Processamento")
            page.get_by_role("button", name="Abrir no Atlas", exact=True).wait_for()
            assert page.locator(".job-logs").count() == 0
            page.get_by_role("button", name="Abrir no Atlas", exact=True).click()
            page.locator(".event-identifier").get_by_text(f"Evento {PATCH_EVENTO}",exact=True).wait_for()
            assert page.get_by_text("Metodologia atual",exact=True).count() == 0
            assert page.locator(".kpi-card").count() == 5
            assert "1 dia" in page.locator(".kpi-card").last.inner_text()
            assert "0,21" in page.locator(".kpi-card").first.inner_text()
            page.get_by_role("tab",name="Paisagem").click()
            page.get_by_role("heading",name="Paisagem e componentes").wait_for()
            page.get_by_text("Uma observação permite caracterizar",exact=False).wait_for()
            page.get_by_role("tab",name="Expansão").click()
            page.get_by_text("Sem transições: o incêndio possui uma única data.",exact=True).wait_for()
            page.get_by_role("tab",name="Forma").click()
            page.get_by_text("forma estática válida",exact=False).wait_for()
            page.get_by_role("tab",name="Movimento").click()
            page.get_by_text("Uma posição P2: não há transições observadas",exact=False).wait_for()
            assert any(f"/api/events/{PATCH_EVENTO}/analysis" in url for url in assets)
            assert not errors, errors
            page.get_by_role("tab",name="Forma").click()
            page.get_by_label("Incêndio ativo",exact=True).select_option(str(PATCH_MULTI))
            page.get_by_role("heading",name="Escala e razão de forma (atual/anterior)").wait_for()
            page.get_by_role("heading",name="Assimetria da variação dos eixos TR").wait_for()
            page.get_by_role("heading",name="Extensões projetadas dos descritores TR").wait_for()
            page.get_by_label("Incêndio ativo",exact=True).select_option(str(EVENTO))
            page.get_by_role("heading",name="Forma e deformação").wait_for()
            page.set_viewport_size({"width": 390, "height": 840})
            assert page.get_by_label("Incêndio ativo", exact=True).is_visible()
            assert page.get_by_label("Consultar outro ID").is_visible()
            assert page.locator(".sidebar").evaluate(
                "el => getComputedStyle(el).position"
            ) == "fixed", "No mobile o menu deve continuar sendo um drawer"
            page.get_by_role("button", name="Abrir menu").click()
            assert "sidebar-open" in (page.locator(".sidebar").get_attribute("class") or "")
            page.locator(".global-header").get_by_role("button", name="Fechar menu").click()
            page.wait_for_timeout(350)
            page.evaluate("window.scrollTo(0, 0)")
            assert "sidebar-open" not in (page.locator(".sidebar").get_attribute("class") or "")
            page.screenshot(path=str(evidencias / "03-forma-mobile.png"), full_page=True)
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)
    print("[OK] Browser: página leve, mapa sob demanda e sem pageerror")


if __name__ == "__main__":
    testar()
