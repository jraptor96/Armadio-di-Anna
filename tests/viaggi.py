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
    # Fissare un capo già usato non deve duplicarlo o cancellarne la spunta.
    spuntato = js("inUso().spunte[0]")
    tap('#modificaSempre')
    assert page.locator('#grigliaScegli button').count() == 2
    assert page.locator('#grigliaScegli small').all_inner_texts() == ['Negli outfit'] * 2
    tap(f'#grigliaScegli img[alt="{spuntato}"]')
    tap('#fattoScegli')
    assert js("inUso().obbligati[0]===inUso().spunte[0] && capiValigia(inUso()).length===2")
    tap('#modificaSempre')
    tap('#presi button')
    tap('#fattoScegli')
    assert js("inUso().spunte.length===1 && !inUso().obbligati.length && capiValigia(inUso()).length===2")
    assert js("inUso().confermato && firma(stato.piani[oggi()][0])==='b+s+t'")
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
    assert page.is_hidden('#modificaSempre')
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
    # Anche una valigia vuota si può integrare dopo aver confermato il viaggio.
    prima = js("[inUso().giorni,stato.piani]")
    tap('#modificaSempre')
    assert page.locator('#grigliaScegli button').count() == 1
    tap('#grigliaScegli img[alt="x"]')
    tap('#chiudiScegli')
    assert js("!capiValigia(inUso()).length")
    tap('#modificaSempre')
    tap('#grigliaScegli img[alt="x"]')
    tap('#fattoScegli')
    assert js("inUso().confermato && capiValigia(inUso())[0].id==='x'")
    assert js("[inUso().giorni,stato.piani]") == prima
    tap('#valigia .rigaBagaglio input')
    page.wait_for_function("!ignora && guardie===profondita() && inUso()?.spunte.includes('x')")
    # La lettura attende il completamento della scrittura prima del ricaricamento.
    assert js("""async () => {
      const dati=await tx('readonly',s=>s.get('stato'),'dati');
      return dati.valigie.find(v=>v.id===dati.aperta)?.spunte.includes('x');
    }""")
    page.reload()
    page.wait_for_function("inUso()?.spunte.includes('x')")
    sezione('vValigia')
    tap('.viaggioTab button:nth-child(2)')
    assert page.is_checked('#valigia .rigaBagaglio input')
    tap('#modificaSempre')
    tap('#presi button')
    tap('#fattoScegli')
    assert js("!inUso().spunte.length && !capiValigia(inUso()).length")
    assert js("[inUso().giorni,stato.piani]") == prima
    tap('#valigia .indietroPagina')
    tap('#gestisciArmadi')
    page.fill('#nuovaSede', 'Roma')
    tap('#creaSede')
    page.locator('#armadiDlg [data-sede]').filter(has_text='Roma').tap()
    assert page.inner_text('#titoloScegli') == 'Sposta a Roma'
    page.locator('#grigliaScegli button').filter(has_text='Milano').tap()
    tap('#fattoScegli')
    assert 'nell’armadio a Roma' in page.inner_text('#chiedi')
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


def verifica_cambio_armadio(browser, url):
    """Un viaggio nato senza città deve poter utilizzare i capi dell'armadio aggiunto."""
    page = browser.new_page(viewport=dict(width=390, height=844),
                            has_touch=True, is_mobile=True, timezone_id='Europe/Rome')
    page.clock.set_fixed_time('2026-09-10T09:00:00+02:00')
    page.set_default_timeout(7000)
    errori = []
    page.on('pageerror', lambda e: errori.append(str(e)))
    page.route('https://**', lambda route: route.abort())
    page.goto(url)
    page.wait_for_selector('#vArmadio')
    js, tap = page.evaluate, page.tap
    js("""async () => {
      await navigator.serviceWorker.ready;
      await tx('readwrite',s=>{
        for(const [id,categoria] of Object.entries({t:'Top',b:'Bottom',s:'Scarpe',ct:'Top',x:'Accessori'}))
          s.put({id,categoria,nome:id,stagione:'Tutte',stili:['Casual'],colore:'Blu'});
      });
      stato.preferiti=[{ids:['t','b','s']}];
      stato.armadi=[{id:'ct',nome:'Catania',ids:['ct']},{id:'rm',nome:'Roma',ids:['x']}];
      await salvaStato();await carica();mostraVista('vValigia');
    }""")
    page.context.set_offline(True)
    tap('#nuovoViaggio')
    for _ in range(2):
        tap('.griglia7 [data-g="2026-09-16"]')
    tap('#valigia>.azione')
    tap('#valigia>.azione')
    tap('#confermaViaggio')
    originale = js("JSON.stringify([viaggioAperto(),stato.piani])")
    assert js("!destinazioneDi(inUso()) && firma(inUso().giorni[0].ids)==='b+s+t'")

    def modifica():
        tap('.altroViaggio')
        page.get_by_text('Modifica viaggio', exact=True).tap()

    for scritta in (False, True):
        modifica()
        if scritta:
            page.fill('#cittaViaggio', ' caTANia ')
        else:
            page.select_option('#meta', 'ct')
        tap('#valigia>.azione')
        tap('.altre summary')
        assert page.is_checked('.altre input[type=checkbox]')
        tap('#valigia>.azione')
        assert js("firma(inUso().giorni[0].ids)==='b+ct+s' && sulPosto(inUso()).length===1")
        assert page.inner_text('.grigliaViaggio [data-id="ct"] small') == 'A Catania'
        assert js("JSON.stringify([viaggioAperto(),stato.piani])") == originale
        if not scritta:
            tap('#scartaModifiche')
            tap('#chiedi .primary')
            page.wait_for_selector('#scartaModifiche', state='hidden')
            assert js("JSON.stringify([viaggioAperto(),stato.piani])") == originale
    tap('#confermaViaggio')
    assert js("""firma(stato.piani['2026-09-16'][0])==='b+ct+s' &&
      firma(capiValigia(inUso()).map(c=>c.id))==='b+s'""")

    # Con la stessa destinazione è possibile chiedere un'altra proposta.
    modifica()
    tap('#valigia>.azione')
    tap('.altre summary')
    assert not page.is_checked('.altre input[type=checkbox]')
    tap('.altre input[type=checkbox]')
    tap('#valigia>.azione')
    assert js("firma(inUso().giorni[0].ids)==='b+s+t'")
    assert js("""() => {
      const w={inizio:'2026-09-16',stili:[['Casual']],destinazione:'ct',mantieni:false};
      const prima={inizio:w.inizio, giorni:[{n:0,stile:'Casual',ids:['b','s','t']}]};
      stato.vietate=['b|ct'];
      if(firma(pianoViaggio(w,prima)[0].ids)!=='b+s+t')return false;
      stato.vietate=[];
      w.destinazione='rm';
      return firma(pianoViaggio(w,prima)[0].ids)==='b+s+t';
    }""")
    assert not errori, errori
    page.close()


def verifica_modifiche(browser, url):
    """Una modifica in sospeso deve convivere con l'originale anche offline."""
    page = browser.new_page(viewport=dict(width=390, height=844),
                            has_touch=True, is_mobile=True, timezone_id='Europe/Rome')
    page.clock.set_fixed_time('2026-09-10T09:00:00+02:00')
    page.set_default_timeout(7000)
    errori = []
    page.on('pageerror', lambda e: errori.append(str(e)))
    page.route('https://**', lambda route: route.abort())
    page.goto(url)
    page.wait_for_selector('#vArmadio')
    js, tap = page.evaluate, page.tap
    js("""async () => {
      await navigator.serviceWorker.ready;
      await tx('readwrite',s=>{
        for(const [id,categoria] of Object.entries({a:'Abito',t:'Top',b:'Bottom',
             s:'Scarpe',x:'Accessori'}))
          s.put({id,categoria,nome:id,stagione:'Tutte',stili:['Casual'],colore:'Blu'});
      });
      await carica();
      stato.armadi=[{id:'ct',nome:'Catania',ids:['b']}];
      stato.valigie=[{id:'v',inizio:oggi(),nome:'Catania',citta:'Catania',destinazione:'ct',
        spunte:['t'],confermato:true,obbligati:['x'],durata:1,
        giorni:[{n:0,stile:'Casual',ids:['b','t','s']}]}];
      sincronizza(stato.valigie[0]);
      stato.piani[sposta(oggi(),1)]=[['a','s']];
      await salvaStato();
    }""")
    page.context.set_offline(True)

    def apri():
        page.reload()
        page.wait_for_selector('#statoLook')
        assert js("chiave(outfit)==='b+s+t' && viaggioIn(oggi()).nome==='Catania'")
        tap('#barra [data-v=vValigia]')
        page.wait_for_function("!passo && vista==='vValigia'")

    def modifica(nome, estendi=False):
        tap('.altroViaggio')
        page.get_by_text('Modifica viaggio', exact=True).tap()
        if estendi:
            for giorno in ('10','11'):
                tap(f'.griglia7 [data-g="2026-09-{giorno}"]')
        page.fill('#valigia>label input',nome)
        tap('#valigia>.azione')
        tap('#valigia>.azione')
        page.wait_for_selector('#scartaModifiche')

    apri()
    tap('.viaggio-card')
    originale = js("JSON.stringify([viaggioAperto(),stato.piani])")
    modifica('Nuovo nome')
    tap('.viaggioTab button:nth-child(2)')
    page.locator('#valigia .rigaBagaglio input').first.tap()
    assert js("viaggioIn(oggi()).spunte.length===1 && inUso().spunte.length===2")
    tap('#valigia .indietroPagina')
    page.get_by_text('Continua a modificare', exact=True).tap()
    assert js("inUso().nome==='Nuovo nome' && inUso().spunte.length===2")
    tap('#barra [data-v=vOutfit]')
    tap('#chiedi .primary')
    page.wait_for_function("!passo && vista==='vOutfit'")
    assert js("chiave(outfit)==='b+s+t' && !propostaModificata")
    assert js("JSON.stringify([viaggioAperto(),stato.piani])") == originale
    tap('#barra [data-v=vValigia]')
    page.wait_for_function("!passo && vista==='vValigia'")
    tap('.altroViaggio')
    page.get_by_text('Modifica viaggio', exact=True).tap()
    page.fill('#valigia>label input','Solo una prova')
    page.wait_for_function("!ignora && guardie===profondita()")
    js('history.back()')
    tap('#chiedi .primary')
    page.wait_for_function("!bozza && !ignora && guardie===profondita()")
    assert js("JSON.stringify([viaggioAperto(),stato.piani])") == originale
    modifica('Da scartare')
    tap('#scartaModifiche')
    tap('#chiedi .primary')
    page.wait_for_selector('#scartaModifiche', state='hidden')
    assert js("JSON.stringify([viaggioAperto(),stato.piani])") == originale
    modifica('Catania esteso', estendi=True)
    modifica('Due giorni')
    assert js("durata(inUso())===2 && !viaggioIn('2026-09-11') && stato.piani[oggi()].length===1")
    tap('#confermaViaggio')
    assert js("""stato.valigie.length===1 && !propostaModificata &&
      viaggioIn('2026-09-11').nome==='Due giorni' && stato.piani[oggi()].length===1 &&
      stato.piani['2026-09-11'].filter(ids=>firma(ids)==='a+s').length===1 &&
      inUso().spunte[0]==='t' && inUso().obbligati[0]==='x'""")
    # Un outfit registrato nel frattempo non deve essere ripianificato.
    js("registra(oggi(),['b','t','s','x'])")
    modifica('Cambio nome')
    tap('#confermaViaggio')
    assert js("!stato.piani[oggi()] && stato.diario[oggi()].length===1")
    modifica('Senza calendario')
    tap('#valigia>.interruttore input')
    assert js("nelCal(viaggioAperto()) && !stato.piani[oggi()]")
    tap('#confermaViaggio')
    assert js("!stato.piani[oggi()] && firma(stato.piani['2026-09-11'][0])==='a+s'")
    assert not errori, errori
    page.close()


def verifica_destinazione(browser, url):
    page = browser.new_page(viewport=dict(width=414, height=896), has_touch=True,
                            is_mobile=True, timezone_id='Europe/Rome')
    page.clock.set_fixed_time("2027-01-02T18:21:00+01:00")
    page.set_default_timeout(6000)
    errori, richieste = [], []
    page.on('pageerror', lambda e: errori.append(str(e)))
    page.route('https://**', lambda route: route.abort())

    def geocodifica(route):
        richieste.append(route.request.url)
        route.fulfill(json={'results':[
            dict(name='Roma', country_code='RO', latitude=47.83, longitude=26.6),
            dict(name='Roma', country_code='IT', latitude=41.8919, longitude=12.511),
            dict(name='Romania', country_code='RO', latitude=45.66, longitude=24.99)]})

    def meteo(route):
        richieste.append(route.request.url)
        route.fulfill(json={'daily':dict(time=[f'2027-01-{i:02}' for i in range(2,10)],
                       weather_code=[1]*8,temperature_2m_min=[6]*8,temperature_2m_max=[14]*8)})

    page.route('https://geocoding-api.open-meteo.com/**', geocodifica)
    page.route('https://api.open-meteo.com/**', meteo)
    page.goto(url)
    page.wait_for_selector('#vArmadio')
    js, tap = page.evaluate, page.tap
    js("""async () => {
      stato.armadi=[{id:'rm',nome:'Roma',ids:[]}];
      await salvaStato();
      mostraVista('vValigia');
    }""")
    tap('#nuovoViaggio')
    page.fill('#cittaViaggio',' rOMa  ')
    for giorno in ('04','14'):
        tap(f'.griglia7 [data-g="2027-01-{giorno}"]')
    assert page.locator('.griglia7 [aria-pressed=true]').count() == 11
    for width in (320,390,414,430):
        page.set_viewport_size(dict(width=width,height=844))
        assert js("""[...document.querySelectorAll('.griglia7 button')].every(b=>{
           const r=b.getBoundingClientRect();
           return Math.abs(r.width-r.height)<1 && r.width>=40;
        })""")
    tap('#valigia>.azione')
    page.wait_for_function("bozza.passo===2 && !meteoInCorso.size")
    assert js("bozza.destinazione==='rm' && kLuogo(bozza.luogo)==='41.89,12.51'")
    assert any('latitude=41.89&longitude=12.51' in u for u in richieste)
    tap('details.altre summary')
    assert '9 gen' in page.inner_text('#meteoViaggio')
    page.select_option('#opzione-maxBottom','5')
    page.select_option('#opzione-stagione','Autunno/Inverno')
    assert 'manualmente' in page.inner_text('#meteoViaggio')
    assert js("bozza.maxBottom==='5' && bozza.stagione==='Autunno/Inverno'")
    tap('#valigia .indietroPagina')
    tap('#valigia>.azione')
    assert page.input_value('#opzione-maxBottom') == '5'
    assert sum('geocoding' in u for u in richieste)==1
    assert js("async () => (await tx('readonly',s=>s.get('stato'),'dati')).armadi[0].luogo.lat===41.89")
    assert not errori, errori
    page.close()


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    handler = partial(Archivio, directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=which('chromium'))
        verifica_cambio_armadio(browser, f'http://127.0.0.1:{server.server_port}/')
        print('OK cambio destinazione e ricalcolo offline')
        verifica_modifiche(browser, f'http://127.0.0.1:{server.server_port}/')
        print('OK modifiche, ripristino e conferma del viaggio')
        for size in [(390, 844), (320, 568)]:
            verifica(browser, f'http://127.0.0.1:{server.server_port}/', *size)
            print('OK viaggi offline', size)
        verifica_destinazione(browser, f'http://127.0.0.1:{server.server_port}/')
        print('OK date, opzioni e meteo di Roma')
        browser.close()
        server.shutdown()
