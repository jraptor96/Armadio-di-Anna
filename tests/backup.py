"""Verifica il ripristino su archivi temporanei. Non usa i dati del telefono."""
import json
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright
from oggi import Archivio


def verifica(browser, url):
    pagina = browser.new_page(viewport=dict(width=375, height=667), is_mobile=True, has_touch=True)
    pagina.route('https://**', lambda r: r.abort())
    pagina.set_default_timeout(6000)
    errori = []
    pagina.on('pageerror', lambda e: errori.append(str(e)))
    pagina.goto(url)
    pagina.wait_for_selector('#vArmadio')
    pagina.evaluate("""async()=>{
      await tx('readwrite',s=>s.put({id:'s',nome:'Scarpe',categoria:'Scarpe',stili:['Casual']}));
      stato.armadi=[{id:'roma',nome:'Roma',ids:['s']}];
      await salvaStato();
      await carica();
    }""")

    def archivio():
        return pagina.evaluate("""async()=>Promise.all(['capi','dati'].map(k=>
          tx('readonly',s=>s.getAll(),k)))""")

    def importa(dati, scelta='Importa'):
        pagina.evaluate('()=>{window.esitiBackupTest=[];window.alert=msg=>esitiBackupTest.push(msg)}')
        pagina.set_input_files('#importa', dict(name='prova.json', mimeType='application/json',
                                                buffer=json.dumps(dati).encode()))
        pagina.wait_for_function("esitiBackupTest.length || document.querySelector('#chiedi[open]')")
        if pagina.is_visible('#chiedi'):
            pagina.locator('#chiedi').get_by_text(scelta, exact=True).tap()
        pagina.wait_for_function("!document.getElementById('importa').value")
        if scelta == 'Importa':
            pagina.wait_for_function('esitiBackupTest.length>0')
        return pagina.evaluate("esitiBackupTest[0]")

    prima = archivio()
    capi = [dict(id='s', nome='Sandali', categoria='Scarpe', stile='Casual',
                 conTacco=True, stagione='Tutte', stagioneAutomatica=False),
            dict(id='a', nome='Abito', categoria='Abito', stili=['Casual'])]
    data = '2025-03-16'
    foto = dict(id='foto:1', immagine='data:image/png;base64,AAAA')
    stato = dict(diario={data: [['a', 's']]}, foto={data: ['foto:1']},
                 valigie=[dict(id='v1', nome='Roma', spunte=[], obbligati=[], inCalendario=[],
                               giorni=[dict(ids=['s','a'], stile='Casual')])],
                 armadi=[dict(id='ct', nome='Catania', ids=['a'])])
    backup = dict(capi=capi, stato=stato, foto=[foto])
    assert 'fallita' in importa({**backup, 'foto': 'invalida'})
    assert archivio() == prima, 'File danneggiato, ma i capi locali sono cambiati'
    assert 'fallita' in importa({**backup, 'stato': {**stato, 'armadi': [None]}})
    assert 'fallita' in importa({**backup, 'capi': capi+capi})
    assert 'fallita' in importa({**backup, 'capi': [dict(capi[0], conTacco='no'), capi[1]]})
    assert 'fallita' in importa({**backup, 'foto': []})
    assert not importa(backup, 'Annulla')
    assert archivio() == prima

    # Simula un errore dell'ultima scrittura dopo aver preparato capi e foto.
    pagina.evaluate("""()=>{
      const put=IDBObjectStore.prototype.put;
      IDBObjectStore.prototype.put=function(dato){
        if(dato.id==='stato'){
          IDBObjectStore.prototype.put=put;
          throw new DOMException('Spazio insufficiente','QuotaExceededError');
        }
        return put.call(this,dato);
      };
    }""")
    assert 'fallita' in importa(backup)
    assert archivio() == prima, 'Ripristino parziale dopo un errore di scrittura'
    assert 'Importati' in importa(backup)
    pagina.reload()
    pagina.wait_for_function('capi.length===2')
    assert pagina.evaluate("capi.find(c=>c.id==='s').stili[0]==='Casual'")
    assert pagina.evaluate("sedeCapo('a')==='ct'")
    with pagina.expect_download() as download:
        pagina.evaluate('esporta()')
    dati = json.loads(download.value.path().read_text())
    for k in stato:
        assert dati['stato'][k] == stato[k]
    assert dati['foto'] == [foto]
    scarpa = next(c for c in dati['capi'] if c['id'] == 's')
    assert scarpa['conTacco'] is True and scarpa['stagioneAutomatica'] is False
    assert 'Importato' in importa(dict(capi=[dict(id='t', nome='Maglia', categoria='Top')]))
    assert pagina.evaluate("capi.length===3&&stato.valigie[0].nome==='Roma'")
    assert 'Importati' in importa(dati)
    assert pagina.evaluate("stato.diario['2025-03-16'].length===1 && capi.length===3")
    # Un capo archiviato resta legato alla sede e al diario anche dopo un riavvio.
    for capo in dati['capi']:
        if capo['id'] == 'a':
            capo['archiviato'] = True
    assert 'Importati' in importa(dati)
    pagina.reload()
    pagina.wait_for_function("archiviati.has('a') && capi.length===2")
    assert pagina.evaluate("sedeCapo('a')==='ct' && !inSede('ct').length")
    assert pagina.evaluate("capiStorici(stato.diario['2025-03-16'][0]).some(c=>c.id==='a' && c.archiviato)")
    assert not errori, errori
    pagina.close()
    print('OK backup, annullamento, file danneggiati, errore di scrittura e riapertura')


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    handler = partial(Archivio, directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=which('chromium'))
        verifica(browser, f'http://127.0.0.1:{server.server_port}/')
        browser.close()
        server.shutdown()
