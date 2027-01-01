"""Calendario e passaggio da pianificato a indossato, con dati locali temporanei."""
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
             s:'Scarpe',x:'Scarpe',z:'Accessori',v:'Accessori'}))
          s.put({id,categoria,nome:id,stagione:'Tutte',stili:['Casual'],colore:'Blu'});
      });
      stato.proposte={[oggi()]:{o:['t','b','s'],b:[]}};
      stato.piani[oggi()]=[['a','s','z'],['t','b','x']];
      stato.piani[sposta(oggi(),-1)]=[['a','x']];
      await salvaStato();
    }""")
    page.context.set_offline(True)
    page.reload()
    tap = page.tap
    js = page.evaluate

    def sezione(nome):
        tap(f'#barra [data-v="{nome}"]')
        page.wait_for_function('v=>!passo && vista===v', arg=nome)
        assert page.get_attribute('#barra [aria-current]', 'data-v') == nome

    page.wait_for_selector('#statoLook')
    assert page.inner_text('#statoLook').startswith('Pianificato')
    assert js("chiave(outfit)==='a+s' && !stato.diario[oggi()] && !stato.indossati.a")
    assert js("Array.from($('barra').children,b=>b.dataset.v).join()==='vOutfit,vCalendario,vArmadio,vValigia'")
    assert js("$('lometto').getBoundingClientRect().bottom<=$('barra').getBoundingClientRect().top+1")
    tap('#lometto')
    assert page.get_attribute('#accScorri [aria-label="z"]', 'aria-pressed') == 'true'
    tap('#chiudiAcc')
    assert js('!stato.diario[oggi()]')
    tap('#lometto')
    tap('#accScorri [aria-label="z"]')
    tap('#accScorri [aria-label="v"]')
    tap('#fattoAcc')
    page.wait_for_selector('#toast')
    assert js("firma(stato.diario[oggi()][0])==='a+s+v' && stato.piani[oggi()].length===1")
    assert page.inner_text('#statoLook').startswith('Indossato')
    # Il segnalibro aggiunto subito dopo la registrazione deve restare anche dopo Annulla.
    tap('#cuore')
    assert js("stato.preferiti.some(f=>f.id==='a+s')")
    assert js('''()=>{
      const b=$('toast').querySelector('button'),r=b.getBoundingClientRect();
      return b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
    }'''), 'Un avviso copre Annulla'
    tap('#toast button')
    page.wait_for_function("!stato.diario[oggi()] && stato.piani[oggi()].length===2 && pianoCaricato===stato.piani[oggi()][0]")
    assert page.get_attribute('#cuore', 'aria-pressed') == 'true'
    assert js("stato.preferiti.some(f=>f.id==='a+s') && !stato.indossati.v")
    assert js("tx('readonly',s=>s.get('stato'),'dati').then(d=>d.preferiti.length===1&&!d.diario[oggi()])")
    tap('#cuore')
    tap('#statoLook')
    page.wait_for_function("!passo && vista==='vCalendario'")
    assert page.locator('#mese [aria-current="date"] .extra').inner_text() == '2'
    assert page.locator('#vociGiorno article').count() == 2
    assert js('document.documentElement.scrollWidth<=innerWidth')
    # Un tocco su una data rende disponibili le azioni.
    ieri = js("sposta(oggi(),-1)")
    if not page.locator(f'[data-g="{ieri}"]').count():
        tap('#mesePrima')
    tap(f'[data-g="{ieri}"]')
    assert page.inner_text('.confermaCal') == 'L’ho indossato'
    tap('.confermaCal')
    assert page.inner_text('.statoCal strong') == 'Indossato'
    assert js("stato.indossati.a===sposta(oggi(),-1)")
    tap('#toast button')
    page.wait_for_selector('.confermaCal')
    assert js('!stato.indossati.a')
    tap('.capiCal')
    tap('#scelta [aria-label="Cambia x"]')
    page.locator('#grigliaScegli button').filter(has_text='s').tap()
    tap('#salvaComponi')
    assert js("firma(stato.piani[centro][0])==='a+s'")
    tap('.statoCal [aria-label="Salva outfit"]')
    assert js('stato.preferiti.length===1')
    page.set_input_files('#fotoAggiungi input', Path(__file__).resolve().parents[1] / 'icon.png')
    tap('#fotoGiorno button')
    tap('#eliminaFoto')
    page.wait_for_function('!stato.foto[centro]')
    tap('#toast button')
    page.wait_for_selector('#fotoGiorno img[src]')
    # Anno bisestile, mese di sei settimane, pianificazione e cancellazione.
    page.fill('#vaiData', '2028-01-31')
    tap('#meseDopo')
    assert js("centro==='2028-02-29'")
    page.fill('#vaiData', '2030-09-10')
    assert js("$('mese').children.length===42")
    assert page.is_hidden('#fotoAggiungi')
    tap('#nuovaVoce')
    tap('#scelta .scelte button')
    tap('#salvaComponi')
    assert js("stato.piani[centro].length===1 && !stato.diario[centro]")
    assert page.is_hidden('.confermaCal')
    tap('.statoCal [aria-label="Altre azioni"]')
    page.locator('#menu').get_by_text('Elimina', exact=True).tap()
    assert js("!stato.piani[centro]")
    tap('#toast button')
    page.wait_for_selector('.statoCal')
    tap('#vaiOggi')
    assert js("centro===oggi()")
    sezione('vArmadio')
    sezione('vCalendario')
    sezione('vOutfit')
    tap('#lometto')
    tap('#fattoAcc')
    assert js("firma(stato.diario[oggi()][0])==='a+s+z'")
    page.wait_for_function("!ignora && guardie===profondita()")
    page.reload()
    page.wait_for_selector('#statoLook')
    assert js("chiave(outfit)==='b+t+x' && stato.diario[oggi()].length===1")
    # La sincronizzazione del viaggio non duplica un piano completato con accessori.
    assert js("""()=>{
        const g=oggi(),v={inizio:g,giorni:[{ids:['a','s']}],inCalendario:[]};
        sincronizza(v);
        return stato.piani[g].length===1 && !v.inCalendario.length;
    }""")
    # Simula il ritorno alla PWA il giorno dopo e controlla cinque immagini reali.
    js("""()=>{
        stato.piani[sposta(oggi(),1)]=[['t','b','s','z','v']];
        for(const c of capi)c.immagine='icon.png';
    }""")
    page.clock.set_fixed_time("2026-09-11T09:00:00+02:00")
    js("document.dispatchEvent(new Event('visibilitychange'))")
    assert js("dataOutfit===oggi() && chiave(outfit)==='b+s+t' && !stato.diario[oggi()]")
    sezione('vCalendario')
    assert js("centro===oggi()")
    page.wait_for_function("""()=>[...document.querySelectorAll('.capiCal img')].every(i=>i.naturalWidth>0)""")
    assert js("""()=>{
      const immagini=document.querySelectorAll('.capiCal img');
      const area=document.querySelector('.capiCal').getBoundingClientRect();
      return immagini.length===5&&[...immagini].every(i=>{
        const r=i.getBoundingClientRect();return r.left>=area.left && r.right<=area.right;
      });
    }""")
    tap('.confermaCal')
    assert page.locator('#accScorri [aria-pressed=true]').count() == 2
    tap('#fattoAcc')
    assert js("!stato.piani[oggi()] && stato.diario[oggi()][0].length===5")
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
            print('OK calendario offline', size)
        browser.close()
        server.shutdown()
