"""Test di Oggi con Chromium e Playwright. Eseguire con python tests/oggi.py."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright


class Archivio(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def verifica(browser, url, width, height):
    page = browser.new_page(viewport=dict(width=width, height=height),
                            has_touch=True, is_mobile=True)
    errori = []
    page.on('pageerror', lambda e: errori.append(str(e)))
    page.on('dialog', lambda d: (errori.append(d.message), d.dismiss()))
    page.route('https://**', lambda route: route.abort())
    page.set_default_timeout(5000)
    page.goto(url)
    page.wait_for_selector('#vArmadio')

    # Archivio locale nel solo profilo temporaneo di Chromium, proposta 0.35.
    page.evaluate("""async () => {
      const voci={t:'Top', b:'Bottom', g:'Bottom', a:'Abito', x:'Abito',
                  s:'Scarpe', m:'Maglia', j:'Giacca', z:'Accessori'};
      await tx('readwrite',s=>{
        for(const [id,categoria] of Object.entries(voci))
          s.put({id,categoria,nome:id,stili:['Casual'],stagione:'Tutte',colore:'Blu'});
      });
      stato.proposte={[oggi()]:{o:['t','b','s','m','j'],b:[['Scarpe','s']],base:'Pezzi',gi:'si',mm:'si'}};
      stato.vietate=['s|x','g|t'];
      await salvaStato();
    }""")
    page.reload()
    page.wait_for_selector('#righe')
    tap = page.tap

    def capo(cat):
        tap('#righe [data-cat="' + cat + '"]')

    def scegli(nome):
        page.locator('#opzioniCambio button').get_by_text(nome, exact=True).tap()

    def ids():
        return page.evaluate('idsDi(outfit).sort().join("")')

    assert ids() == 'bjmst'
    assert page.evaluate('document.body.scrollWidth <= innerWidth && document.body.scrollHeight <= innerHeight')
    capo('Bottom')
    tap('#passa')
    assert page.locator('#opzioniCambio button').count() == 1
    scegli('a')
    assert ids() == 'ajms'
    assert page.evaluate('blocchi.Scarpe.id') == 's'
    capo('Abito')
    tap('#passa')
    scegli('t')
    assert page.locator('#opzioniCambio button').count() == 1
    tap('#annullaCambio')
    page.wait_for_function('guardie === 0 && !ignora')
    assert ids() == 'ajms'
    page.reload()
    page.wait_for_selector('#righe')
    assert ids() == 'ajms'
    capo('Abito')
    tap('#passa')
    scegli('t')
    tap('#passa')
    scegli('t')
    scegli('b')
    assert ids() == 'bjmst'
    capo('Top')
    tap('#passa')
    scegli('a')
    for cat in ['Giacca', 'Maglia']:
        capo(cat)
        assert not page.is_visible('#passa')
        tap('#azioniCambio button:first-child')
    assert ids() == 'as'
    tap('#livelli [data-cat="Maglia"]')
    scegli('m')
    tap('#altro')
    page.locator('#menu').get_by_text('Modifica', exact=True).tap()
    page.wait_for_selector('#componi')
    assert 'Accessori' not in page.inner_text('#scelta')
    tap('#annullaComponi')
    tap('#cuore')
    tap('#lometto')
    tap('#fattoAcc')
    assert page.evaluate("stato.diario[oggi()][0].sort().join('')") == 'ams'
    tap('#quandoBox [data-d="1"]')
    tap('#lometto')
    tap('#accScorri button')
    tap('#fattoAcc')
    assert page.evaluate("stato.piani[quando()][0].includes('z')")
    tap('#quandoBox [data-d=""]')
    assert ids() == 'ams'
    assert page.get_attribute('#cuore', 'aria-pressed') == 'true'
    # Con questo piccolo catalogo la coda include entrambe le composizioni.
    assert page.evaluate("""() => {
      genera();
      return coda.some(o=>o.Abito) && coda.some(o=>o.Top&&o.Bottom) &&
        coda.every(o=>!o.Accessori && ammesso(o) && !!o.Abito !== !!o.Top);
    }""")
    assert not errori, errori
    page.close()


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    handler = partial(Archivio, directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=which('chromium'))
        for size in [(390, 844), (320, 568)]:
            verifica(browser, f'http://127.0.0.1:{server.server_port}/', *size)
            print('OK', size)
        browser.close()
        server.shutdown()
