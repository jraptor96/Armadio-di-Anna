"""Verifica archivio, diario, recupero e varianti salvate in profili temporanei."""
import json
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright
from oggi import Archivio


def verifica(browser, url, w, h):
    p = browser.new_page(viewport=dict(width=w, height=h), has_touch=True, is_mobile=True,
                         timezone_id='Europe/Rome', reduced_motion='reduce')
    p.clock.set_fixed_time('2026-09-10T09:00:00+02:00')
    p.set_default_timeout(6000)
    errori = []
    p.on('pageerror', lambda e: errori.append(str(e)))
    p.route('https://**', lambda r: r.abort())
    p.goto(url)
    p.wait_for_selector('#vArmadio')
    js, tap = p.evaluate, p.tap
    js("""async()=>{
      await navigator.serviceWorker.ready;
      await tx('readwrite',s=>{
        for(const [id,nome,categoria] of [['a','Abito di seta','Abito'],['b','Tubino','Abito'],
          ['s','Sneakers','Scarpe'],['x','Borsa','Accessori'],['y','Foulard','Accessori']])
          s.put({id,nome,categoria,colore:'Blu',immagine:'icon.png',forma:1,stili:['Casual'],stagione:'Tutte'});
      });
      stato.preferiti=[{id:'a+s+x',ids:['a','s','x']},{id:'a+s+y',ids:['a','s','y']}];
      await salvaStato();await carica();
    }""")
    p.context.set_offline(True)

    def vai(v):
        tap(f'#barra [data-v="{v}"]')
        p.wait_for_function('v=>!passo && vista===v', arg=v)

    # La variante scelta resta distinguibile con la stessa base anche dopo il riavvio.
    tap('#cambiaRaccolta')
    tap('#salvati .scheda-outfit:nth-child(2) .pezzi button')
    p.wait_for_selector('#righe')
    p.wait_for_function('!ignora && guardie===profondita()')
    p.reload()
    p.wait_for_selector('#righe')
    assert js("chiave(outfit)==='a+s' && $('cuore').getAttribute('aria-pressed')==='true'")
    tap('#lometto')
    assert p.locator('#accScorri .preso').all_inner_texts() == ['Foulard']
    tap('#fattoAcc')
    assert js("firma(stato.diario[oggi()][0])==='a+s+y'")
    vai('vArmadio')
    if p.is_visible('#salvati'):
        tap('#cambiaRaccolta')

    def archivia():
        tap('#ripiani [data-id="a"]')
        p.locator('.capo-piede').get_by_text('Archivia', exact=True).tap()
        p.wait_for_selector('#apriArchivio')
        p.wait_for_selector('#toast')
        assert js("archiviati.has('a') && !capi.some(c=>c.id==='a')")

    archivia()
    tap('#toast button')
    p.wait_for_selector('#ripiani [data-id="a"]')
    archivia()
    p.reload()
    p.wait_for_selector('#righe')
    assert js("outfit.Abito.id==='b' && !disponibiliOggi().some(c=>c.id==='a')")
    assert js("""()=>{
        const v={inizio:oggi(),giorni:[{ids:['a','s']}],obbligati:[]};
        return proposteViaggio(v,'Casual',0).every(ids=>!ids.includes('a')) &&
          !capiValigia(v).some(c=>c.id==='a') &&
          capiValigia({...v,chiuso:{valigia:['a']}})[0].id==='a';
    }""")
    vai('vCalendario')
    p.wait_for_selector('.capiCal img[alt="Abito di seta"]')
    assert p.locator('.capiCal img').count() == 3
    assert js("document.querySelector('#mese [aria-current] img').alt==='Abito di seta'")
    tap('.capiCal')
    assert p.is_visible('#scelta [aria-label="Cambia Abito di seta"]')
    tap('#annullaComponi')
    with p.expect_download() as attesa:
        js('esporta()')
    dati = json.loads(attesa.value.path().read_text())
    assert len(dati['capi']) == 5
    assert [c['id'] for c in dati['capi'] if c.get('archiviato')] == ['a']
    vai('vArmadio')
    tap('#apriArchivio')
    assert js("$('archivioDlg').scrollWidth <= $('archivioDlg').clientWidth")
    tap('#archivioDlg [aria-label="Ripristina Abito di seta"]')
    p.wait_for_selector('#ripiani [data-id="a"]')
    assert js("!archiviati.size && stato.preferiti.length===2 && stato.indossati.a===oggi()")
    tap('#cambiaRaccolta')
    assert p.locator('#salvati .scheda-outfit').count() == 2
    tap('#salvati .scheda-outfit:first-child .primary')
    assert p.locator('#accScorri .preso').all_inner_texts() == ['Borsa']
    tap('#accScorri .preso')
    tap('#fattoAcc')
    assert js("stato.diario[oggi()].some(ids=>firma(ids)==='a+s')")
    assert not errori, errori
    p.close()
    print('OK archivio e accessori offline', w, h)


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    handler = partial(Archivio, directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=which('chromium'))
        for w, h in ((390,844), (320,568)):
            verifica(browser, f'http://127.0.0.1:{server.server_port}/', w, h)
        browser.close()
        server.shutdown()
