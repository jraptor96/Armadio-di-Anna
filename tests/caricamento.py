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
    assert page.is_visible('#nome') and not page.is_visible('#campoCapo')
    assert page.get_attribute('#nome', 'placeholder') == 'Facoltativo'
    assert page.evaluate('''$('stagioniCapo').getBoundingClientRect().bottom <=
        document.querySelector('.salvaRiga').getBoundingClientRect().top''')
    tap('#salva')
    assert page.inner_text('#mancanti') == 'Scegli categoria, colore e stile.'
    assert not page.locator('#foto').is_visible()

    def scegli_tipo(k):
        tap(f'#tipiCapo [data-valore="{k}"]')

    def leggi():
        return page.evaluate("tx('readonly',s=>s.getAll())")

    def colore(nome):
        tap(f'#colori label[title="{nome}"]')

    def pronto():
        page.wait_for_function('!elaborazione && !salvataggio')

    # Un file locale del progetto è sufficiente per esercitare il percorso delle immagini.
    png = Path(__file__).resolve().parents[1] / 'icon.png'
    # Si verifica l'apertura del link senza inviare dati a Google.
    assert page.is_visible('#gemini') and not page.evaluate('immagine')
    page.context.grant_permissions(['clipboard-write', 'clipboard-read'])
    tap('#copia')
    page.wait_for_function("document.getElementById('copia').textContent==='Testo copiato'")
    assert page.evaluate('async()=>await navigator.clipboard.readText()===PROMPT')
    page.context.route('https://gemini.google.com/**', lambda route: route.fulfill(body='Test'))
    assert page.get_attribute('#apriGemini', 'href') == 'https://gemini.google.com/app'
    with page.expect_popup() as gemini:
        tap('#apriGemini')
    gemini.value.close()
    assert page.is_visible('#importaGem')
    # Se il browser scarica la pagina mentre Anna è in Gemini, il passo resta disponibile.
    page.reload()
    page.wait_for_selector('#importaGem')
    with page.expect_file_chooser() as risultato:
        tap('#importaGem')
    assert risultato.value.is_multiple()
    risultato.value.set_files([png, png, png])
    pronto()
    assert page.inner_text('#conta') == '1 di 3'
    assert 'suggerito' in page.inner_text('#nomeColore')
    scegli_tipo('Maglia')
    colore('Bordeaux')
    tap('#stili label:first-of-type')
    tap('#stili label:nth-of-type(2)')
    tap('#stagioniCapo button:last-child')
    assert page.get_attribute('#nome', 'placeholder') == 'Maglieria bordeaux'
    page.fill('#nome', 'Cardigan a righe')
    page.press('#nome', 'Enter')
    assert page.is_visible('#scheda') and not leggi()
    tap('#apriDettagli')
    tap('#preferito')
    tap('#fattoCampo')

    tap('#senzaSfondo')
    pronto()
    with page.expect_file_chooser() as nuovo:
        tap('#cambiaFoto')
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
    assert 'sottotipo' not in primo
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
    nome_auto = page.get_attribute('#nome', 'placeholder')
    assert nome_auto.startswith('Soprabito ')
    tap('#salva')
    page.wait_for_selector('#scheda', state='hidden')
    assert len(leggi()) == 2 and any(c["nome"] == nome_auto for c in leggi())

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
    page.evaluate("()=>{Object.defineProperty(navigator,'clipboard',{value:undefined})}")
    tap('#copia')
    assert page.is_visible('#testoPrompt')
    assert page.input_value('#testoPrompt') == page.evaluate('PROMPT')
    with page.expect_file_chooser() as diretto:
        tap('#libreria')
    assert diretto.value.is_multiple()
    diretto.value.set_files([])
    scegli_tipo('Top')
    colore('Bianco')
    tap('#stili label:first-of-type')
    assert page.evaluate('document.getElementById("scheda").scrollWidth <= innerWidth')
    tap('#salva')
    page.wait_for_selector('#scheda', state='hidden')
    page.wait_for_function('guardie===profondita() && !ignora')
    page.reload()
    page.wait_for_function('capi.length===3')
    assert any(c['categoria'] == 'Top' and not c['immagine'] for c in leggi())
    tap('[data-v="vArmadio"]')
    tap('#aggiungi')
    with page.expect_file_chooser() as foto:
        tap('#libreria')
    foto.value.set_files(png)
    pronto()
    assert page.is_visible('#anteprima') and not page.is_visible('#gemini')
    assert page.get_attribute('#scatto', 'capture') == 'environment'
    assert not errori, errori
    page.close()


def verifica_categorie(browser, url):
    page = browser.new_page(viewport=dict(width=320, height=568), has_touch=True, is_mobile=True)
    page.route('https://**', lambda route: route.abort())
    page.set_default_timeout(6000)
    page.goto(url)
    tap = page.tap

    def categoria(k):
        tap(f'#tipiCapo [data-valore="{k}"]')

    def salva():
        tap('#salva')
        page.wait_for_selector('#scheda', state='hidden')
        page.wait_for_function('!ignora && guardie===profondita()')

    tap('#aggiungi')
    for k in ('Top', 'Maglia', 'Giacca', 'Bottom'):
        categoria(k)
        assert page.input_value('#categoria') == k
        assert page.locator('#tipiCapo [aria-pressed=true]').count() == 1
        assert not page.locator('#sottotipi').count()
    tap('#colori label[title="Nero"]')
    assert page.get_attribute('#nome', 'placeholder') == 'Pantaloni e gonne · Nero'
    tap('#stili label:first-of-type')
    page.fill('#nome', 'La mia preferita')
    salva()
    # Simula un capo della prova 0.49 senza cambiare l'archivio dell'utente.
    page.evaluate("tx('readwrite',s=>s.put({...capi[0],sottotipo:'Gonna'}))")
    page.evaluate('navigator.serviceWorker.ready.then(()=>true)')
    page.context.set_offline(True)
    page.reload()
    page.wait_for_function('capi.length===1')
    tap('[data-v="vArmadio"]')
    tap('#filtri [data-tipo="Bottom"]')
    tap('#aggiungi')
    assert page.input_value('#categoria') == 'Bottom'
    tap('#chiudi')
    page.wait_for_selector('#scheda', state='hidden')
    page.evaluate('modifica(capi[0])')
    assert page.input_value('#nome') == 'La mia preferita'
    assert page.input_value('#categoria') == 'Bottom'
    assert not page.locator('#sottotipi').count()
    tap('#colori label[title="Blu"]')
    salva()
    assert page.evaluate("capi[0].colore==='Blu' && capi[0].nome==='La mia preferita'")
    tap('#filtri [data-tipo="Tutti"]')
    tap('#aggiungi')
    assert page.input_value('#categoria') == ''
    categoria('Scarpe')
    stagioni = page.locator('#stagioniCapo button')
    assert stagioni.all_text_contents() == ['Tutte', 'Estive', 'Invernali']
    stagioni.nth(1).tap()
    tap('#colori label[title="Beige"]')
    tap('#stili label:first-of-type')
    salva()
    page.evaluate("modifica(capi.find(c=>c.categoria==='Scarpe'))")
    assert page.input_value('#stagione') == 'Primavera/Estate'
    assert page.inner_text('#stagioniCapo [aria-pressed=true]') == 'Estive'
    stagioni.nth(2).tap()
    salva()
    assert page.evaluate("capi.find(c=>c.categoria==='Scarpe').stagione==='Autunno/Inverno'")
    tap('#aggiungi')
    categoria('Top')
    assert stagioni.nth(1).inner_text() == 'Primavera / Estate'
    assert not page.is_visible('#esitoTacco')
    page.fill('#nome', 'Ballerine nere')
    assert page.input_value('#stagione') == 'Tutte'
    categoria('Scarpe')
    assert page.input_value('#stagione') == 'Primavera/Estate'
    assert page.inner_text('#esitoTacco') == 'Senza tacco'
    page.fill('#nome', 'Décolleté')
    assert page.input_value('#stagione') == 'Tutte'
    assert page.inner_text('#esitoTacco') == 'Con tacco'
    tap('#apriDettagli')
    assert page.input_value('#tacco') == 'auto'
    assert page.evaluate("$('campoCapo').scrollWidth <= $('campoCapo').clientWidth")
    page.select_option('#tacco', 'no')
    tap('#fattoCampo')
    page.fill('#nome', 'Stivali con tacco')
    assert page.inner_text('#esitoTacco') == 'Senza tacco'
    tap('#colori label[title="Nero"]')
    tap('#stili label:first-of-type')
    salva()
    page.reload()
    page.wait_for_function('capi.length===3')
    page.evaluate("modifica(capi.find(c=>c.conTacco===false))")
    assert page.input_value('#tacco') == 'no'
    tap('#apriDettagli')
    page.select_option('#tacco', 'auto')
    tap('#fattoCampo')
    assert page.inner_text('#esitoTacco') == 'Con tacco'
    page.fill('#nome', 'Ballerine')
    assert page.input_value('#stagione') == 'Primavera/Estate'
    stagioni.first.tap()
    salva()
    page.evaluate("modifica(capi.find(c=>c.nome==='Ballerine'))")
    assert page.input_value('#stagione') == 'Tutte'
    assert page.input_value('#tacco') == 'auto'
    assert page.evaluate("!Object.hasOwn(corrente,'conTacco') && !corrente.stagioneAutomatica")
    page.close()


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    handler = partial(Archivio, directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=which('chromium'))
        verifica(browser, f'http://127.0.0.1:{server.server_port}/')
        verifica_categorie(browser, f'http://127.0.0.1:{server.server_port}/')
        print('OK caricamento e categorie')
        browser.close()
        server.shutdown()
