"""Verifica ricerca, dettaglio e ritorno al capo salvato in un archivio temporaneo."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

from oggi import Archivio


def verifica(browser, url, larghezza, altezza):
    page = browser.new_page(viewport=dict(width=larghezza, height=altezza),
                            has_touch=True, is_mobile=True)
    errori = []
    page.on('pageerror', lambda e: errori.append(str(e)))
    page.route('https://**', lambda route: route.abort())
    page.set_default_timeout(6000)
    page.goto(url)
    page.wait_for_selector('#vuoto')
    page.evaluate("""async () => {
      const prova = (id, nome, categoria) => ({id, nome, categoria, stili:['Casual'],
                               colore:'Blu', stagione:'Tutte', immagine:'', forma:1});
      await tx('readwrite', s => {
        for(let i=0;i<8;i++)s.put(prova('t'+i, 'Camicia '+i, 'Top'));
        s.put({...prova('t0','Camicia 0','Top'),stili:['Casual','Ufficio']});
        s.put({...prova('t1','Camicia 1','Top'),stili:['Smart casual','Ufficio']});
        s.put({...prova('a', 'Abito lungo', 'Abito'),stili:['Ufficio','Elegante']});
        s.put(prova('b', 'Gonna', 'Bottom'));
        s.put(prova('c', 'Trench', 'Giacca'));
      });
      stato.preferiti=[{ids:['t1','b']}];
      await salvaStato();
      await carica();
    }""")
    tap = page.tap
    assert page.inner_text('#conteggioArmadio') == '11 capi'
    assert page.evaluate("""$('titoloArmadio').scrollWidth <= $('titoloArmadio').clientWidth
        && $('aggiungi').getBoundingClientRect().right<=innerWidth""")
    assert page.inner_text('#filtri small') == '11'
    assert page.inner_text('#titoloArmadio h1') == 'Armadio'
    assert page.inner_text('#cambiaRaccolta') == 'Salvati'
    # Variante A. Salvati tra gli strumenti, Aggiungi accanto al titolo.
    assert page.evaluate('''() => {
        const centro = id => {const r=$(id).getBoundingClientRect();return r.top+r.height/2};
        return Math.abs(centro('cambiaRaccolta')-centro('apriCerca'))<2 &&
          Math.abs(centro('aggiungi')-centro('titoloArmadio'))<2 &&
          $('cambiaRaccolta').getBoundingClientRect().bottom <= $('titoloArmadio').getBoundingClientRect().top;
    }''')
    tap('#cambiaRaccolta')
    assert page.inner_text('#titoloArmadio h1') == 'Salvati'
    assert page.inner_text('#cambiaRaccolta') == 'Armadio'
    assert page.is_visible('#salvati .scheda-outfit') and page.is_hidden('#aggiungi')
    tap('#cambiaRaccolta')
    tap('#apriCerca')
    page.fill('#cercaArmadio', 'blu soprabito')
    assert page.inner_text('#griglia') == 'Trench'
    tap('#cambiaRaccolta')
    tap('#cambiaRaccolta')
    assert page.input_value('#cercaArmadio') == 'blu soprabito'
    assert page.inner_text('#griglia') == 'Trench'
    page.fill('#cercaArmadio', 'nessun risultato')
    tap('#griglia .nessunRisultato button')
    assert page.is_visible('#ripiani') and page.is_hidden('#cercaArmadio')
    tap('#filtri [data-tipo="Top"]')
    tap('#cambiaRaccolta')
    page.wait_for_function('guardie===profondita() && !ignora')
    page.evaluate('history.back()')
    page.wait_for_selector('#griglia [data-id="t0"]')
    assert page.get_attribute('#filtri [data-tipo="Top"]','aria-pressed') == 'true'
    tap('#griglia [data-id="t0"]')
    tap('#capoDlg [aria-label="Preferito"]')
    page.wait_for_selector('#capoDlg [aria-pressed=true]')
    tap('#capoDlg .modificaCapo')
    page.fill('#nome', 'Camicia nuova')
    tap('#salva')
    page.wait_for_selector('#scheda', state='hidden')
    assert page.is_visible('#griglia [data-id="t0"] i')
    assert page.inner_text('#griglia [data-id="t0"]') == 'Camicia nuova'
    assert page.get_attribute('#filtri [data-tipo="Top"]','aria-pressed') == 'true'

    # Il filtro Top escluderebbe il nuovo paio di scarpe.
    tap('#aggiungi')
    assert page.input_value('#categoria') == 'Top'
    tap('#tipiCapo [data-valore="Scarpe"]')
    tap('#colori label[title="Rosso"]')
    tap('#stili label:first-of-type')
    tap('#salva')
    page.wait_for_selector('#scheda', state='hidden')
    page.wait_for_function('guardie===profondita() && !ignora')
    page.wait_for_function("""() => {
      const b=document.querySelector('#ripiani [data-tipo="Scarpe"] .tessera');
      if(!b)return false;
      const r=b.getBoundingClientRect();
      return r.top>=0 && r.bottom<=$('barra').getBoundingClientRect().top && r.height>0;
    }""")
    assert page.inner_text('#conteggioArmadio') == '12 capi'
    assert page.inner_text('#filtri small') == '12'
    # L'occasione usa i valori esatti. Un capo può comparire in più occasioni.
    def filtra(nome):
        tap('#apriFiltriArm')
        page.locator('#menu').get_by_role('button', name=nome, exact=True).tap()
        page.wait_for_selector('#menu', state='hidden')

    page.evaluate('navigator.serviceWorker.ready.then(()=>true)')
    page.context.set_offline(True)
    filtra('Ufficio')
    assert page.inner_text('#filtri small') == '3'
    assert page.locator('#griglia .tessera').count() == 3
    tap('#filtri [data-tipo="Top"]')
    assert page.inner_text('#conteggioArmadio') == '2 capi'
    tap('#apriCerca')
    page.fill('#cercaArmadio', 'nuova')
    assert page.inner_text('#griglia') == 'Camicia nuova'
    tap('#apriCerca')
    filtra('Solo preferiti')
    assert page.inner_text('#griglia') == 'Camicia nuova'
    assert page.inner_text('#filtri small') == '1'
    tap('#cambiaRaccolta')
    tap('#cambiaRaccolta')
    page.get_by_role('button', name='Rimuovi filtro Ufficio').tap()
    assert page.is_visible('#filtriArm button') and page.inner_text('#griglia') == 'Camicia nuova'
    page.get_by_role('button', name='Rimuovi filtro Preferiti').tap()
    tap('#filtri [data-tipo="Tutti"]')
    filtra('Smart casual')
    assert page.inner_text('#griglia') == 'Camicia 1'
    filtra('Casual')
    assert not page.locator('#griglia [data-id="t1"]').count()
    filtra('Elegante')
    assert page.inner_text('#griglia') == 'Abito lungo'
    filtra('Tutte')
    assert page.is_visible('#ripiani') and page.is_hidden('#filtriArm')
    filtra('Sport')
    assert page.is_visible('#griglia .nessunRisultato')
    tap('#griglia .nessunRisultato button')
    assert page.inner_text('#filtri small') == '12' and page.is_hidden('#filtriArm')
    filtra('Ufficio')
    page.wait_for_function('guardie===profondita() && !ignora')
    page.evaluate('history.back()')
    page.wait_for_selector('#ripiani')
    assert page.is_hidden('#filtriArm') and page.is_visible('#vArmadio')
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
            print('OK armadio', size)
        browser.close()
        server.shutdown()
