"""Mede ida e volta nas oito cenas da apresentação compilada em Chromium."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import statistics
from threading import Thread

from playwright.sync_api import sync_playwright


def executar(executavel=None):
    pasta = Path(__file__).resolve().parents[1] / "frontend/dist"
    if not (pasta / "apresentacao/index.html").is_file():
        raise FileNotFoundError("Compile o frontend antes de medir.")
    servidor = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(pasta))
    )
    thread = Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=executavel)
            saida = []
            for w, h in [(1440, 900), (390, 844)]:
                page = browser.new_page(viewport=dict(width=w, height=h))
                page.goto(
                    f"http://127.0.0.1:{servidor.server_port}/apresentacao/",
                    wait_until="networkidle",
                )
                page.locator(".story-map-loading").wait_for(state="hidden")
                assert page.locator(".story-step").count() == 8
                assert not page.locator(".story-map-error").count()
                cdp = page.context.new_cdp_session(page)
                cdp.send("Performance.enable")

                def medidas():
                    return {
                        m["name"]: m["value"]
                        for m in cdp.send("Performance.getMetrics")["metrics"]
                    }

                antes = medidas()
                dados = page.evaluate("""async () => {
                    const passos = [...document.querySelectorAll(".story-step")];
                    const tempos = [], cenas = new Set();
                    const frame = () => new Promise(resolve => requestAnimationFrame(resolve));
                    let anterior = await frame();
                    const fim = passos.at(-1).getBoundingClientRect().top + scrollY;
                    for(let i=0;i<=240;i++) {
                      scrollTo(0, fim * (1-Math.abs(i-120)/120));
                      const t = await frame();
                      tempos.push(t-anterior); anterior=t;
                      cenas.add(document.querySelector(".story-visual").className);
                    }
                    return {tempos,cenas:[...cenas]};
                }""")
                depois = medidas()
                tempos = dados["tempos"]
                assert len(dados["cenas"]) == 8
                saida.append(
                    dict(
                        chromium=browser.version,
                        viewport=[w, h],
                        quadros=len(tempos),
                        cenas=len(dados["cenas"]),
                        fps_raf_medio=1000 / statistics.mean(tempos),
                        intervalo_p95_ms=statistics.quantiles(tempos, n=20)[18],
                        heap_js_final_mib=depois["JSHeapUsedSize"] / 2**20,
                        tempo_tarefas_renderer_s=depois["TaskDuration"]
                        - antes["TaskDuration"],
                    )
                )
                page.close()
            browser.close()
            return saida
    finally:
        servidor.shutdown()
        servidor.server_close()
        thread.join(timeout=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium")
    print(json.dumps(executar(parser.parse_args().chromium), indent=2))
