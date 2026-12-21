"""Smoke test da landing /apresentacao/ com dados históricos versionados.

Rodar após npm run build e instalar Playwright/Chromium:
    python scripts/smoke_story.py
Não chama Google Earth Engine e não modifica dados científicos.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "frontend" / "dist"


def testar() -> None:
    assert (DIST / "apresentacao" / "index.html").is_file(), (
        "A entrada multipagina da landing não foi compilada"
    )
    handler = partial(SimpleHTTPRequestHandler, directory=str(DIST))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=["--disable-dev-shm-usage"])
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/apresentacao/",
                      wait_until="networkidle", timeout=30000)
            page.get_by_role("heading", name="O território não permanece imóvel.").wait_for()
            page.locator(".story-map-loading").wait_for(state="hidden", timeout=30000)
            assert page.locator(".story-steps .story-step").count() == 8
            assert page.get_by_text("Áreas queimadas mapeadas.", exact=False).count() >= 1
            assert page.locator(".story-visual").evaluate(
                "e => getComputedStyle(e).position"
            ) == "sticky"
            pasta = ROOT / "artifacts" / "story"
            pasta.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(pasta / "01-hero-desktop.png"))
            assert page.get_by_role("heading", level=1).count() == 1
            assert page.locator("path.story-p1").count() == 0
            assert page.get_by_text("ÁREA P1", exact=True).count() == 0
            reproduzir = page.get_by_role("button", name="Reproduzir observações")
            for largura, altura in ((1440, 900), (390, 844)):
                teclado = browser.new_page(viewport={"width": largura, "height": altura})
                teclado.emulate_media(reduced_motion="reduce")
                teclado.goto(f"http://127.0.0.1:{server.server_port}/apresentacao/",
                             wait_until="networkidle")
                for link in (teclado.locator(".story-skip"), teclado.locator(".story-logo"),
                             teclado.get_by_role("link", name="Método", exact=True),
                             teclado.get_by_role("link", name="Dados e limites", exact=True),
                             teclado.get_by_role("link", name="Abrir atlas", exact=True)):
                    if link.is_visible():
                        teclado.keyboard.press("Tab")
                        expect(link).to_be_focused()
                teclado.keyboard.press("Tab")
                primeiro_controle = teclado.get_by_role("button", name="Próxima cena")
                expect(primeiro_controle).to_be_focused()
                expect(teclado.locator(".story-visual")).to_have_class("story-visual scene-0")
                teclado.keyboard.press("Shift+Tab")
                expect(teclado.get_by_role("link", name="Abrir atlas", exact=True)).to_be_focused()
                teclado.keyboard.press("Tab")
                teclado.keyboard.press("Enter")
                teclado.wait_for_function(
                    "() => document.querySelector('.story-visual').classList.contains('scene-1')"
                )
                teclado.close()
            reproduzir.evaluate("el => el.focus({preventScroll: true})")
            page.keyboard.press("Enter")
            page.wait_for_function(
                """() => {
                    const label = document.querySelector('.story-clock span').textContent;
                    return label.startsWith('OBSERVAÇÃO') && !label.includes('01 DE 57');
                }"""
            )
            assert page.get_by_role("button", name="Pausar reprodução temporal").count() == 1
            page.keyboard.press("Enter")
            quadro_pausado = page.locator(".story-clock span").inner_text()
            page.wait_for_timeout(250)
            assert page.locator(".story-clock span").inner_text() == quadro_pausado
            assert page.locator("path.story-p1").get_attribute("d")
            assert page.get_by_role("button", name="Cena anterior").is_disabled()
            page.get_by_role("button", name="Próxima cena").press("Enter")
            page.wait_for_function(
                "() => document.querySelector('.story-visual').classList.contains('scene-1')"
            )
            page.get_by_role("button", name="Cena anterior").click()
            page.wait_for_function(
                "() => document.querySelector('.story-visual').classList.contains('scene-0')"
            )
            assert page.locator("path.story-p1").count() == 0
            assert page.get_by_text("Versão dos quadros:", exact=False).count() >= 1
            page.evaluate("""() => {
              const el = document.querySelectorAll('.story-step')[2];
              window.scrollTo(0, scrollY + el.getBoundingClientRect().top + innerHeight * .6);
            }""")
            page.wait_for_timeout(200)
            assert "scene-2" in (page.locator(".story-visual").get_attribute("class") or "")
            assert page.locator("path.story-p1").get_attribute("d")
            page.evaluate("""() => {
              const el = document.querySelectorAll('.story-step')[5];
              window.scrollTo(0, scrollY + el.getBoundingClientRect().top + innerHeight * .7);
            }""")
            page.wait_for_timeout(250)
            assert "scene-5" in (page.locator(".story-visual").get_attribute("class") or "")
            assert page.locator(".story-visual svg g path").count() == 5
            page.screenshot(path=str(pasta / "02-trajetorias-desktop.png"))
            page.evaluate("""() => {
              const el = document.querySelectorAll('.story-step')[6];
              window.scrollTo(0, scrollY + el.getBoundingClientRect().top + innerHeight * .5);
            }""")
            page.wait_for_timeout(250)
            assert "scene-6" in (page.locator(".story-visual").get_attribute("class") or "")
            assert page.locator("path.story-igt").get_attribute("d")
            assert page.get_by_role("link", name="Explorar o BurnGeoFlow").get_attribute("href") == "/"
            assert not errors, f"Erros JavaScript: {errors}"
            page.set_viewport_size({"width": 390, "height": 844})
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(250)
            assert page.locator(".story-visual").evaluate(
                "e => getComputedStyle(e).position"
            ) == "sticky"
            assert page.locator(".story-visual").bounding_box()["height"] > 250
            page.screenshot(path=str(pasta / "03-mobile.png"))
            page.emulate_media(reduced_motion="reduce")
            page.wait_for_function("""
              () => {
                const botao = document.querySelector('button[aria-label="Reproduzir observações"]');
                return botao !== null && botao.disabled === true;
              }
            """, timeout=10000)
            for tipo, largura, altura in (("desktop", 1440, 900), ("mobile", 390, 844)):
                captura = browser.new_page(viewport={"width": largura, "height": altura},
                                          reduced_motion="reduce")
                captura.on("pageerror", lambda e: errors.append(str(e)))
                captura.goto(f"http://127.0.0.1:{server.server_port}/apresentacao/",
                             wait_until="networkidle")
                captura.locator(".story-map-loading").wait_for(state="hidden")
                captura.evaluate("document.fonts.ready")
                observacao_p1 = None
                for cena in range(8):
                    passo = captura.locator(".story-step").nth(cena)
                    passo.evaluate("el => el.scrollIntoView({block: 'start', behavior: 'instant'})")
                    captura.wait_for_function(
                        "cena => document.querySelector('.story-visual').classList.contains('scene-' + cena)",
                        arg=cena,
                    )
                    if tipo == "mobile":
                        topo_texto = passo.get_by_role("heading").bounding_box()["y"]
                        mapa = captura.locator(".story-visual").bounding_box()
                        assert mapa["y"] + mapa["height"] <= topo_texto < altura, (cena, mapa, topo_texto, altura)
                    assert captura.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if cena == 3:
                        observacao_p1 = captura.locator(".story-clock").inner_text()
                        assert captura.locator(".story-stats strong").nth(1).inner_text() == "16"
                    if cena == 4:
                        assert captura.locator(".story-clock").inner_text() == observacao_p1
                        assert captura.locator("path.story-p2").count() == 1
                    if cena == 5:
                        curvas = captura.locator(".story-visual svg g path")
                        assert curvas.count() == 5
                        assert all("L" in (curva.get_attribute("d") or "") for curva in curvas.all())
                    captura.screenshot(path=str(pasta / f"cena-{cena + 1:02d}-{tipo}.png"))
                for cena in reversed(range(7)):
                    captura.locator(".story-step").nth(cena).evaluate(
                        "el => el.scrollIntoView({block: 'start', behavior: 'instant'})")
                    captura.wait_for_function(
                        "n => document.querySelector('.story-visual').classList.contains('scene-'+n)",
                        arg=cena)
                assert captura.locator("path.story-p1").count() == 0
                captura.close()
            page.evaluate("window.scrollTo(0, 0)")
            page.get_by_role("button", name="Pular narrativa").press("Enter")
            page.wait_for_function(
                "() => document.querySelector('.story-visual').classList.contains('scene-7')"
            )
            assert not errors, f"Erros JavaScript em modos responsivos: {errors}"
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
    print("[OK] Landing: 8 cenas, SVG real, TR/IGT, desktop e mobile")


if __name__ == "__main__":
    testar()
