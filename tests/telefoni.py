"""Esegui python tests/telefoni.py e, con WebKit installato, aggiungi --webkit."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from shutil import which
from sys import argv
from threading import Thread

from playwright.sync_api import sync_playwright
from oggi import Archivio


# Dimensioni CSS, densità, spazio riservato in alto, in basso e sui lati.
SCHERMI = [
    (390, 844, 3, 47, 34, 0), (390, 664, 3, 0, 0, 0), (844, 390, 3, 0, 21, 47),
    (320, 568, 2, 0, 0, 0), (568, 320, 2, 0, 0, 0), (360, 740, 3, 24, 16, 0),
    (412, 915, 2.625, 0, 0, 0), (430, 932, 3, 59, 34, 0), (915, 412, 3, 0, 12, 32),
    (375, 600, 2, 0, 0, 0), (360, 800, 3, 0, 0, 0), (768, 884, 2, 0, 0, 0),
    (320, 480, 2, 0, 0, 0), (740, 284, 3, 0, 0, 24)
]


def verifica(browser, url, w, h, densita, alto, basso, lato):
    print(w, h, flush=True)
    p = browser.new_page(viewport=dict(width=w, height=h), has_touch=True, is_mobile=True,
                         device_scale_factor=densita, reduced_motion='reduce')
    p.set_default_timeout(5000)
    errori = []
    p.on('pageerror', lambda e: errori.append(str(e)))
    p.route('https://**', lambda r: r.abort())
    p.goto(url)
    p.wait_for_selector('#vArmadio')
    js = p.evaluate
    js("""([alto,basso,lato])=>{
      for(const [nome,valore] of Object.entries({alto,basso,lato}))
        document.documentElement.style.setProperty('--'+nome,valore+'px');
      capi=['Top','Bottom','Scarpe','Giacca','Maglia'].map(categoria=>({
        id:categoria,categoria,nome:categoria+' dal nome molto lungo',immagine:'icon.png',forma:1,
        stili:['Casual'],colore:'Blu',stagione:'Tutte'}));
      stato.casa={nome:'Milano',lat:45,lon:9};
      stato.piani[oggi()]=[capi.map(c=>c.id)];
      revisione++;mostraVista('vOutfit');
    }""", [alto, basso, lato])

    def rect(sel):
        return p.locator(sel).first.evaluate('el=>el.getBoundingClientRect().toJSON()')

    def entro(sel, fondo=h-basso):
        box = rect(sel)
        assert lato-1 <= box['left'] < box['right'] <= w-lato+1, (sel, box)
        assert alto-1 <= box['top'] < box['bottom'] <= fondo+1, (sel, box, fondo)

    def larghezza(sel, margine=0):
        misure = p.locator(sel).evaluate('el=>[el.scrollWidth,el.clientWidth,innerWidth]')
        assert misure[0] <= misure[1]+margine+1 and misure[2] == w, (sel, misure)

    barra = rect('#barra')['top']
    entro('#barra button')
    entro('#barra button:last-child')
    entro('#strumenti', barra)
    if h < 300 or (w < 540 and h < 560):
        js("scrollTo(0,document.documentElement.scrollHeight)")
        entro('#lometto', barra)
        js("scrollTo(0,0)")
    else:
        entro('#lometto', barra)
        entro('#righe', barra)
    larghezza('#vOutfit')
    assert js("""()=>{const foto=document.querySelectorAll('#righe img');
      return foto.length===5&&Array.from(foto).every(i=>i.width>=32&&i.height>=32)}""")
    js("mostraVista('vCalendario')")
    larghezza('#vCalendario', 8)
    larghezza('#mese')
    js("mostraVista('vArmadio')")
    larghezza('#vArmadio', 16)
    entro('#aggiungi', barra)
    p.tap('#apriFiltriArm')
    entro('#menu')
    js("$('menu').close()")
    p.tap('#aggiungi')
    larghezza('#scheda')
    entro('#scheda header')
    if (w, h) == (390, 844):
        entro('#stagioniCapo', rect('.salvaRiga')['top'])
    # Simula la sola riduzione della visual viewport, come con la tastiera sovrapposta.
    if w == 390:
        js("""()=>{
          $('nome').focus();
          Object.defineProperty(visualViewport,'height',{configurable:true,value:300});
          visualViewport.dispatchEvent(new Event('resize'));
        }""")
        entro('#nome', 300)
        js("""()=>{
          delete visualViewport.height;
          visualViewport.dispatchEvent(new Event('resize'));
          $('nome').blur();
        }""")
    js("$('scheda').scrollTop=$('scheda').scrollHeight")
    entro('#salva')
    entro('#stagioniCapo', rect('.salvaRiga')['top'])
    js("$('scheda').close();mostraVista('vValigia');nuovoViaggio()")
    larghezza('#vValigia', 8)
    larghezza('#valigia .griglia7')
    js("scrollTo(0,document.documentElement.scrollHeight)")
    entro('#valigia>.azione', barra)
    assert not errori, errori
    p.close()


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Archivio, directory=str(root))) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = (pw.webkit.launch(executable_path=pw.webkit.executable_path) if '--webkit' in argv else
                   pw.chromium.launch(executable_path=which('chromium')))
        for schermo in SCHERMI:
            verifica(browser, f'http://127.0.0.1:{server.server_port}/', *schermo)
        browser.close()
        server.shutdown()
        print('OK telefoni')
