"""Verifica il caricamento sul solo archivio temporaneo. Eseguire con python tests/caricamento.py."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

from oggi import Archivio


def verifica(browser, url):
    page = browser.new_page(viewport=dict(width=390, height=844),
                            has_touch=True, is_mobile=True)
    errori, esterne = [], []
    page.on('pageerror', lambda e: errori.append(str(e)))
    page.route('https://**', lambda route: (esterne.append(route.request.url), route.abort()))
    page.set_default_timeout(6000)
    page.goto(url)
    tap = page.tap
    tap('#aggiungi')
    tap('#salva')
    assert page.inner_text('#mancanti') == 'Scegli tipo, colore e stile.'
    assert not page.locator('#foto').is_visible()

    def campo(k):
        tap(f'[data-campo="{k}"]')

    def scegli_tipo(k):
        campo('categoria')
        tap(f'#tipiCapo [data-valore="{k}"]')

    def leggi():
        return page.evaluate("tx('readonly',s=>s.getAll())")

    def colore(nome):
        campo('colori')
        page.locator('#colori label').get_by_text(nome, exact=True).tap()

    def pronto():
        page.wait_for_function('!elaborazione && !salvataggio')

    # Un file locale del progetto è sufficiente per esercitare il percorso delle immagini.
    png = Path(__file__).resolve().parents[1] / 'icon.png'
    page.set_input_files('#foto', [png, png, png])
    pronto()
    assert page.inner_text('#conta') == '1 di 3'
    assert 'suggerito' in page.inner_text('[data-campo=colori]')
    scegli_tipo('Maglia')
    colore('Bordeaux')
    campo('stili')
    tap('#stili label:first-of-type')
    tap('#stili label:nth-of-type(2)')
    tap('#fattoCampo')
    campo('stagione')
    tap('#stagioniCapo button:last-child')
    campo('dettagli')
    page.fill('#nome', 'Cardigan a righe')
    tap('#preferito')
    tap('#fattoCampo')

    tap('#strumentiFoto')
    tap('#senzaSfondo')
    pronto()
    tap('#apriGem')
    assert 'Google' in page.inner_text('#gemini')
    with page.expect_file_chooser() as nuovo:
        tap('#sostituisciFoto')
    assert not nuovo.value.is_multiple()
    nuovo.value.set_files(png)
    pronto()
    assert page.evaluate('coloreScelto()') == 'Bordeaux'
    assert not any('gemini.google' in u for u in esterne)
    tap('#chiudi')
    page.locator('#chiedi').get_by_text('Resta').tap()
    assert page.is_visible('#scheda')
    tap('#salva')
    page.wait_for_function('document.getElementById("conta").textContent === "2 di 3"')
    pronto()
    primo, = leggi()
    assert primo['nome'] == 'Cardigan a righe' and primo['preferito']
    assert primo['colore'] == 'Bordeaux' and primo['categoria'] == 'Maglia'
    assert primo['immagine'].startswith('data:image/')
    assert page.input_value('#categoria') == ''
    assert page.input_value('#nome') == '' and not page.is_checked('#preferito')
    assert page.input_value('#stagione') == 'Autunno/Inverno'
    assert page.evaluate('stileScelto()') == ['Casual', 'Smart casual']
    tap('#salta')
    pronto()
    assert page.inner_text('#conta') == '3 di 3'
    assert page.inner_text('#salva') == 'Salva capo'
    scegli_tipo('Giacca')
    tap('#salva')
    page.wait_for_selector('#scheda', state='hidden')
    assert len(leggi()) == 2

    # Una sostituzione fallita deve lasciare intatti lo scatto e i dettagli.
    page.evaluate("modifica(capi.find(c=>c.categoria==='Maglia'))")
    page.set_input_files('#foto', dict(name='errore.png', mimeType='image/png', buffer=b'x'))
    page.wait_for_selector('#statoFoto:not(:empty)')
    assert page.evaluate('immagine') == primo['immagine']
    assert page.input_value('#nome') == primo['nome']
    tap('#chiudi')
    page.wait_for_selector('#scheda', state='hidden')

    page.set_viewport_size(dict(width=320, height=568))
    tap('#aggiungi')
    scegli_tipo('Top')
    colore('Bianco')
    campo('stili')
    tap('#stili label:first-of-type')
    tap('#fattoCampo')
    assert page.evaluate('document.getElementById("scheda").scrollWidth <= innerWidth')
    tap('#salva')
    page.wait_for_selector('#scheda', state='hidden')
    page.wait_for_function('guardie===profondita() && !ignora')
    page.reload()
    page.wait_for_function('capi.length===3')
    assert any(c['categoria'] == 'Top' and not c['immagine'] for c in leggi())
    assert not errori, errori
    page.close()


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    handler = partial(Archivio, directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=which('chromium'))
        verifica(browser, f'http://127.0.0.1:{server.server_port}/')
        print('OK caricamento')
        browser.close()
        server.shutdown()
