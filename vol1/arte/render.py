"""Renderiza uma ou várias ilustrações do herbário.
Uso: python3 render.py saida.png '{"mode":"cap","seed":3,"topMin":0.55}' [escala]"""
import asyncio, json, pathlib, sys, urllib.parse
from playwright.async_api import async_playwright
HTML = (pathlib.Path(__file__).resolve().parent / "herbario.html").as_uri()
async def main(jobs, escala):
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1000, "height": 1414}, device_scale_factor=escala)
        for saida, params in jobs:
            await pg.goto(HTML + "#" + urllib.parse.quote(json.dumps(params)))
            await pg.reload()
            await pg.wait_for_function("window.__done === true", timeout=60000)
            r = await pg.evaluate("window.__resultado")
            await pg.screenshot(path=saida)
            print(saida, json.dumps(r))
        await b.close()
if __name__ == "__main__":
    if sys.argv[1] == "--lote":
        jobs = json.load(open(sys.argv[2])); escala = float(sys.argv[3])
        asyncio.run(main([(j["saida"], j["params"]) for j in jobs], escala))
    else:
        asyncio.run(main([(sys.argv[1], json.loads(sys.argv[2]))], float(sys.argv[3]) if len(sys.argv) > 3 else 0.6))
