"""Viaggi, valigia e rientro offline in un archivio temporaneo."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright
from oggi import Archivio


def verifica(browser, url, width, height):
    page = browser.new_page(viewport=dict(width=width, height=height),
                            has_touch=True, is_mobile=True, timezone_id='Europe/Rome')
    page.clock.set_fixed_time("2026-09-10T09:00:00+02:00")
    page.set_default_timeout(7000)
    errori = []
    page.on('pageerror', lambda e: errori.append(str(e)))
    page.on('dialog', lambda d: (errori.append(d.message), d.dismiss()))
    page.route('https://**', lambda route: route.abort())
    page.goto(url)
    page.wait_for_selector('#vArmadio')
    page.evaluate("""async () => {
      await navigator.serviceWorker.ready;
      await tx('readwrite',s=>{
        for(const [id,categoria] of Object.entries({a:'Abito',t:'Top',b:'Bottom',
             s:'Scarpe',x:'Accessori',z:'Scarpe'}))
          s.put({id,categoria,nome:id,stagione:'Tutte',stili:['Casual'],colore:'Blu'});
      });
      stato.casa={nome:'Milano',lat:45.46,lon:9.19};
      stato.armadi=[{id:'ct',nome:'Catania',ids:['b','x']},{id:'fi',nome:'Firenze',ids:['a','z']}];
      await salvaStato();
    }""")
    page.context.set_offline(True)
    page.reload()
    tap = page.tap
    js = page.evaluate

    def sezione(nome):
        tap(f'#barra [data-v="{nome}"]')
        page.wait_for_function('v=>!passo && vista===v', arg=nome)

    page.wait_for_function('capi.length===6')
    assert js("firma(disponibiliOggi().map(c=>c.id))==='s+t'")
    sezione('vValigia')
    tap('#nuovoViaggio')
    assert page.input_value('#partenza') == 'casa'
    page.select_option('#meta', 'ct')
    assert page.inner_text('.locale') == '2 capi già a Catania'
    for _ in range(2):
        tap('.griglia7 [data-g="2026-09-10"]')
    tap('#valigia>.azione')
    tap('#valigia>.azione')
    page.wait_for_selector('#confermaViaggio')
    assert js("!viaggioIn(oggi()) && !stato.piani[oggi()] && firma(inUso().giorni[0].ids)==='b+s+t'")
    assert page.inner_text('.grigliaViaggio [data-id="b"] small') == 'A Catania'
    tap('.grigliaViaggio [data-id="s"]')
    assert page.locator('#grigliaScegli button').count() == 1
    tap('#grigliaScegli button')
    tap('#confermaViaggio')
    assert js("firma(stato.piani[oggi()][0])==='b+s+t' && !stato.diario[oggi()]")
    assert js("firma(disponibiliOggi().map(c=>c.id))==='b+s+t+x'")
    assert page.locator('#valigia .rigaBagaglio input').count() == 2
    assert page.locator('#valigia .rigaBagaglio').count() == 3
    page.locator('#valigia .rigaBagaglio input').first.tap()
    assert js("inUso().spunte.length===1 && document.documentElement.scrollWidth<=innerWidth")
    sezione('vOutfit')
    assert page.inner_text('#statoLook').startswith('Pianificato')
    assert js("chiave(outfit)==='b+s+t'")
    sezione('vValigia')
    tap('.viaggioTab button:nth-child(2)')
    tap('#concludiViaggio')
    tap('#rientroDlg [data-id="t"]')
    tap('#rientroDlg .indietroPagina')
    assert js("!inUso().chiuso && sedeCapo('t')===CASA")
    tap('#concludiViaggio')
    for capo in ['t','s','x']:
        tap(f'#rientroDlg [data-id="{capo}"]')
    tap('#confermaRientro')
    page.wait_for_function('!!inUso().chiuso')
    page.wait_for_function('!ignora && guardie===profondita()')
    assert js("!viaggioIn(oggi()) && sedeCapo('x')===CASA && sedeCapo('t')==='ct'")
    assert js("capiValigia(inUso()).length===2 && sulPosto(inUso()).length===1")
    page.reload()
    page.wait_for_function('capi.length===6')
    assert js("sedeCapo('s')==='ct' && stato.valigie[0].chiuso.lasciati.length===2")
    sezione('vValigia')
    tap('#valigia .indietroPagina')
    tap('#nuovoViaggio')
    page.fill('#cittaViaggio',' cATania ')
    for _ in range(2):
        tap('.griglia7 [data-g="2026-09-11"]')
    tap('#valigia>.azione')
    assert js("bozza.destinazione==='ct'")
    tap('#valigia>.azione')
    tap('#valigia>.interruttore input')
    tap('#confermaViaggio')
    assert js("!stato.piani['2026-09-11'] && !capiValigia(inUso()).length && sulPosto(inUso()).length===3")
    assert page.locator('#valigia .rigaBagaglio input').count() == 0
    tap('#valigia .indietroPagina')
    tap('#gestisciArmadi')
    page.fill('#nuovaSede', 'Roma')
    tap('#creaSede')
    page.locator('#armadiDlg [data-sede]').filter(has_text='Roma').tap()
    page.locator('#grigliaScegli button').filter(has_text='Milano').tap()
    tap('#fattoScegli')
    tap('#chiedi .primary')
    page.wait_for_function("nomeSede(sedeCapo('x'))==='Roma'")
    tap('#armadiDlg .indietroPagina')
    sezione('vArmadio')
    tap('#apriFiltriArm')
    page.locator('#menu button').filter(has_text='Roma').tap()
    assert page.inner_text('#filtri small') == '1'
    tap('#aggiungi')
    assert 'Roma' in page.inner_text('#titoloScheda')
    tap('#tipiCapo [data-valore="Scarpe"]')
    tap('#colori label[title="Rosso"]')
    tap('#stili label:first-of-type')
    tap('#salva')
    page.wait_for_selector('#scheda', state='hidden')
    assert page.inner_text('#filtri small') == '2'
    assert js("inSede(stato.armadi.at(-1).id).length===2")
    # La preferenza di Anna prevale anche quando comporta più capi in valigia.
    # A parità di disponibilità, invertire le sedi non cambia la classifica.
    assert js("""() => {
      stato.armadi=[{id:'ct',nome:'Catania',ids:['a','z','b']}];
      stato.preferiti=[{ids:['t','s','b']}];
      const v={partenza:CASA,destinazione:'ct',inizio:oggi(),stili:[['Casual'],['Casual']]};
      const piano=pianoViaggio(v);
      if(firma(piano[0].ids)!=='b+s+t'||!piano[1].ids.includes('a'))return false;
      const prima=proposteViaggio(v,'Casual',0).map(firma);
      const ritorno={...v,partenza:'ct',destinazione:CASA};
      return prima.join()===proposteViaggio(ritorno,'Casual',0).map(firma).join()
        && capiValigia({...v,giorni:[piano[0]]}).length===2
        && capiValigia({...ritorno,giorni:[piano[0]]}).length===1;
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
            print('OK viaggi offline', size)
        browser.close()
        server.shutdown()
