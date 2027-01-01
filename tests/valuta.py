"""Verifica la prova isolata, in locale o all'indirizzo passato come argomento."""
from collections import Counter
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from shutil import which
from sys import argv
from threading import Thread

from playwright.sync_api import sync_playwright
from oggi import Archivio


def verifica(browser, url, w, h):
    p = browser.new_page(viewport=dict(width=w, height=h), has_touch=True, is_mobile=True)
    p.set_default_timeout(10000)
    errori = []
    p.on('pageerror', lambda e: errori.append(str(e)))
    assert p.goto(url).ok
    p.wait_for_selector('#capi img')
    p.tap('#info')
    p.tap('#guida button')
    p.tap('#voti button:first-child')
    p.reload()
    p.wait_for_selector('#capi img')
    assert p.inner_text('#conta') == '02 / 10'
    p.tap('#prima')
    assert p.inner_text('#voti [aria-pressed=true]') == 'Lo indosserei'
    occasioni = Counter()
    for i in range(10):
        assert p.inner_text('#conta') == f'{i+1:02} / 10'
        occasioni[p.inner_text('#occasione')] += 1
        p.wait_for_function('Array.from(document.querySelectorAll("#capi img")).every(x=>x.naturalWidth>0)')
        assert p.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
          document.querySelector('#voti').getBoundingClientRect().bottom <= innerHeight &&
          Array.from(document.querySelectorAll('#capi img')).every(x=>x.height>40)"""), i
        p.locator('#voti button').nth(i % 3).tap()
    assert len(occasioni) == 5 and set(occasioni.values()) == {2}
    assert p.locator('#totali strong').all_text_contents() == ['4','3','3']
    nota = 'Cambierei le scarpe'
    p.locator('#elenco textarea').first.fill(nota)
    p.locator('#elenco button').first.tap()
    p.tap('#voti button:last-child')
    p.reload()
    p.wait_for_selector('#fine')
    assert p.locator('#totali strong').all_text_contents() == ['3','3','4']
    assert p.locator('#elenco textarea').first.input_value() == nota
    if w == 390:
        p.context.grant_permissions(['clipboard-write', 'clipboard-read'])
        p.tap('#copia')
        p.wait_for_selector('#esito:not(:empty)')
        testo = p.evaluate('navigator.clipboard.readText()')
    else:
        p.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined})")
        p.tap('#copia')
        p.wait_for_selector('#testo')
        testo = p.input_value('#testo')
    assert nota in testo and testo.count('°C') == 10
    assert p.evaluate('indexedDB.databases()') == []
    assert p.evaluate("Object.keys(localStorage)") == ['anna.valutazione.0.54']
    p.once('dialog', lambda d: d.accept())
    p.tap('#ripeti')
    assert p.inner_text('#conta') == '01 / 10'
    assert not p.locator('#voti [aria-pressed=true]').count()
    assert not errori, errori
    print('OK prova, ripresa, correzione, note e copia', url, w, h)
    p.close()


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    handler = partial(Archivio, directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        url = argv[1] if len(argv)>1 else f'http://127.0.0.1:{server.server_port}/valuta/'
        browser = pw.chromium.launch(executable_path=which('chromium'))
        for w, h in ((390, 844), (320, 568)):
            verifica(browser, url, w, h)
        browser.close()
        server.shutdown()
