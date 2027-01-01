"""Crea i 10 look di prova con Oggi in un browser temporaneo.
Uso: python tests/campione.py percorso/prova/esempi.json
"""
import json
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from shutil import which
from sys import argv
from threading import Thread

from playwright.sync_api import sync_playwright
from oggi import Archivio

root = Path(__file__).resolve().parents[1]
scenari = [
    ('Ufficio', 12, 19), ('Casual', 20, 27), ('Elegante', 16, 23),
    ('Smart casual', 5, 12), ('Sport', 15, 21), ('Ufficio', 18, 26),
    ('Casual', 6, 13), ('Elegante', 10, 17), ('Sport', 11, 18),
    ('Smart casual', 17, 24),
]


def genera(browser, url, catalogo):
    p = browser.new_page(timezone_id='Europe/Rome')
    p.route('https://**', lambda r: r.abort())
    p.clock.set_fixed_time('2026-09-10T09:00:00+02:00')
    p.goto(url)
    p.wait_for_selector('#vArmadio')
    risultato = p.evaluate("""([catalogo,scenari])=>{
      // Tutto il catalogo dimostrativo in un'unica sede. Nessun gusto preimpostato.
      // Correzione del catalogo dopo la prova 0.54, circoscritta a quel pantalone.
      // Le occasioni dell'armadio reale restano quelle scelte da chi lo usa.
      const pantaloni=catalogo.find(c=>c.id==='demo35'&&c.nome==='Pantaloni antracite');
      if(pantaloni)pantaloni.stili=pantaloni.stili.filter(s=>s!=='Elegante');
      capi=catalogo;
      stato=vuotoStato();
      stato.casa={lat:45.46,lon:9.19,nome:'Milano'};
      $('fStagione').value='Auto';
      const scelti=new Set();
      const look=scenari.map(([stile,min,max])=>{
        $('fStile').value=stile;
        stato.meteo[kLuogo(stato.casa)]={quando:Date.now(),giorni:{[oggi()]:{min,max,codice:0}}};
        genera();
        const o=coda.find(x=>!scelti.has(chiave(x)));
        if(!o || !completoOggi(o) || !Object.values(o).every(c=>c.stili.includes(stile)))
          throw Error('Nessuna proposta valida per '+stile);
        scelti.add(chiave(o));
        return {stile,min,max,ids:idsDi(o)};
      });
      return {versione:VERSIONE,look};
    }""", [catalogo, scenari])
    p.close()
    usati = {x for look in risultato['look'] for x in look['ids']}
    risultato['capi'] = {c['id']: {k:c[k] for k in ('nome','categoria','immagine')}
                         for c in catalogo if c['id'] in usati}
    for l in risultato['look']:
        print(l['stile'], [risultato['capi'][i]['nome'] for i in l['ids']])
    return risultato


if __name__ == '__main__':
    catalogo = json.loads(Path(argv[1]).read_text())
    assert len(catalogo) == 55 and all(c['id'].startswith('demo') for c in catalogo)
    handler = partial(Archivio, directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1',0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=which('chromium'))
        dati = genera(browser, f'http://127.0.0.1:{server.server_port}/', catalogo)
        browser.close()
        server.shutdown()
    (root/'valuta'/'look.json').write_text(json.dumps(dati, ensure_ascii=False, indent=2)+'\n')
