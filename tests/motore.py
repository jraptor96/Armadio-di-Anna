"""Verifica il motore nel browser con archivio, date e meteo controllati."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright
from oggi import Archivio


def verifica(browser, url):
    page = browser.new_page(viewport=dict(width=390, height=844), has_touch=True, is_mobile=True)
    errori = []
    page.on('pageerror', lambda e: errori.append(str(e)))
    page.route('https://**', lambda route: route.abort())
    page.set_default_timeout(6000)
    page.goto(url)
    page.wait_for_selector('#vArmadio')
    page.evaluate("""() => {
      const verifica=(ok,t)=>{if(!ok)throw Error(t)};
      const c=(id,categoria,colore='Blu',stile='Casual')=>({
        id,categoria,colore,nome:id,stagione:'Tutte',stili:[stile]
      });
      const gruppo=(n,cat,stile)=>Array.from({length:n},(_,i)=>c(cat+i,cat,'Nero',stile));
      const t=c('t','Top','Rosso'),b=c('b','Bottom','Jeans'),s=c('s','Scarpe','Bianco'),
            x=c('x','Top','Verde'),a=c('a','Abito','Blu'),m=c('m','Maglia','Bianco'),
            j=c('j','Giacca','Nero'),z=c('z','Accessori','Beige');
      const inizia=lista=>{
        $('fStagione').value='Tutte';$('fStile').value='Qualsiasi';
        capi=lista;stato=vuotoStato();blocchi={};outfit=null;coda=[];storia=[];
      };
      const proposte=()=>{genera();return coda};
      const prima=()=>proposte()[0];
      const rara=c('a1','Abito','Blu','Ufficio'),scarpe=c('s1','Scarpe','Nero','Ufficio');
      inizia([...gruppo(40,'Top','Sport'),...gruppo(40,'Bottom','Elegante'),
              ...gruppo(20,'Scarpe','Casual'),rara,scarpe]);
      for(let i=0;i<20;i++)verifica(chiave(prima())==='a1+s1','Unica combinazione valida');
      inizia([a,t,b,s,x,m,j,z]);
      const tutte=proposte();
      verifica(tutte.some(o=>o.Abito)&&tutte.some(o=>o.Top&&o.Bottom),'Entrambe le basi');
      verifica(tutte.every(o=>completoOggi(o)&&!o.Accessori&&coerente(o)),'Struttura');
      verifica(new Set(tutte.map(chiave)).size===tutte.length,'Nessun doppione');
      blocchi={Top:t,Giacca:j};
      verifica(proposte().length&&coda.every(o=>o.Top===t&&o.Giacca===j&&!o.Abito),'Capi fissi');
      stato.vietate=['j|t'];
      verifica(!proposte().length,'Divieto fra capi fissi');
      inizia([t,b,s,x]);
      stato.colori[coppiaColori('Verde','Jeans')]=-1;
      x.preferito=true;
      verifica(proposte().length===1&&coda[0].Top===t,'Evita con alternativa');
      stato.vietate=['b|t'];
      verifica(!proposte().length,'Nessuna deroga al colore senza una coppia amata');
      verifica(!proposteViaggio({inizio:oggi(),stagione:'Tutte',giacca:'no'},'Casual',0).length,'Evita anche per le nuove proposte di viaggio');
      stato.preferiti=[{ids:['x','b','s']}];
      verifica(prima().Top===x,'La coppia salvata prevale sul colore');
      const scarpe2=c('s2','Scarpe','Blu'),simile=c('simile','Top','Verde');
      capi.push(scarpe2,simile);
      verifica(proposte().length===2&&coda.every(o=>o.Top===x),'Solo quella coppia, anche con scarpe diverse');
      stato.vietate.push('b|x');
      verifica(!proposte().length,'Non abbinare prevale sul salvataggio');
      stato.vietate=['b|t'];stato.preferiti=[];
      registra(sposta(oggi(),-5),['x','b','s']);
      registra(sposta(oggi(),-5),['x','b','s2']);
      verifica(!proposte().length,'Una data non basta anche con due registrazioni');
      registra(sposta(oggi(),-3),['x','b','s']);
      verifica(prima().Top===x,'Coppia indossata due volte in date diverse');
      togli(stato.diario,sposta(oggi(),-3),0);
      verifica(!proposte().length,'Una registrazione eliminata non conta più');
      inizia([t,b,s,x,z]);
      x.preferito=false;
      stato.preferiti=[{ids:['t','b','s','z']}];
      registra(sposta(oggi(),-2),['t','b','s']);
      verifica(prima().Top===t,'Il gusto prevale dopo un giorno di pausa');
      registra(sposta(oggi(),-1),['t','b','s']);
      verifica(proposte().length===1&&coda[0].Top===x,'Rotazione prima del gusto per il top di ieri');
      blocchi={Top:t};
      verifica(prima().Top===t,'Un capo fissato prevale sulla rotazione');
      blocchi={};capi=[t,b,s];
      verifica(prima().Top===t,'Riuso se manca una base alternativa');
      capi=[t,b,s,x];
      stato.bocciati=['b+s+x'];
      verifica(prima().Top===t,'Look rifiutato');
      stato.proposte={[oggi()]:{o:['b','s','x']}};
      verifica(!riprendi(),'Niente ripristino di un look rifiutato');
      inizia([a,t,b,s,m,j]);
      const m2=c('m2','Maglia','Bianco');
      capi.push(m2);
      registra(sposta(oggi(),-1),['a','s','m','j']);
      $('fStagione').value='Autunno/Inverno';
      verifica(prima().Top===t&&coda[0].Maglia===m2&&coda[0].Giacca===j,'Ruotano abito e maglia, restano scarpe e soprabito');
      verifica(coda.every(o=>!o.Abito&&o.Maglia!==m),'Niente ripetizioni nelle alternative');
      const giornoDopo=sposta(oggi(),1);
      stato.proposte={[giornoDopo]:{o:['t','b','s'],manuale:false}};
      registra(oggi(),['t','b','s']);
      verifica(!stato.proposte[giornoDopo],'Ricalcola la proposta di domani dopo la conferma');
      domani=true;
      verifica(prima().Abito===a,'Domani usa oggi come giorno precedente');
      stato.proposte[giornoDopo]={o:['t','b','s'],manuale:true};
      registra(oggi(),['t','b','s','m']);
      verifica(stato.proposte[giornoDopo]?.manuale,'Nessuna cancellazione di una scelta esplicita');
      domani=false;
      inizia([a,t,b,s,m,j]);
      const luogo={nome:'Milano',lat:45,lon:9};
      stato.casa=luogo;$('fStagione').value='Auto';
      function meteo(min,max){
        stato.meteo[kLuogo(luogo)]={giorni:{[oggi()]:{min,max,codice:0}}};
        return prima();
      }
      verifica(meteo(23,31)&&coda.every(o=>!o.Maglia&&!o.Giacca),'Caldo');
      verifica(meteo(11,24).Maglia&&!coda[0].Giacca,'Mattina fresca');
      verifica(meteo(1,7).Maglia&&coda[0].Giacca,'Freddo');
      const primaVista=vista;
      vista='vOutfit';sceltaManuale=false;outfit=meteo(23,31);disegnaOutfit();
      meteo(1,7);meteoArrivato();
      verifica(outfit.Maglia&&outfit.Giacca,'Previsione arrivata dopo la proposta');
      sceltaManuale=true;disegnaOutfit();
      meteo(23,31);meteoArrivato();
      verifica(outfit.Maglia&&outfit.Giacca,'Il meteo non modifica il look manuale');
      vista=primaVista;sceltaManuale=false;outfit=null;
      registra(sposta(oggi(),-1),['t','b','s','m','j']);
      verifica(meteo(1,7).Maglia===m&&coda.every(o=>o.Abito===a&&o.Giacca===j),'Al freddo si riusa solo lo strato necessario');
      capi.push(m2);
      verifica(meteo(1,7).Maglia===m2&&coda.every(o=>o.Maglia===m2),'Con una seconda maglia si cambia');
      blocchi={Giacca:j};
      verifica(meteo(23,31).Giacca===j,'Scelta esplicita di Anna');
      blocchi={};$('fStagione').value='Autunno/Inverno';
      verifica(prima().Giacca,'Stagione manuale');
      stato.valigie=[{inizio:oggi(),giorni:[{ids:['a','s']}],obbligati:[]}];
      stato.proposte={[oggi()]:{o:['t','b','s']}};
      verifica(!riprendi()&&chiave(prima())==='a+s','Capi a casa esclusi durante il viaggio');
      stato.vietate=['a|s'];
      verifica(!proposte().length,'Divieti anche in viaggio');
      const sandali={...c('sandali','Scarpe'),stagione:'Primavera/Estate'};
      const stivali={...c('stivali','Scarpe'),stagione:'Autunno/Inverno'};
      inizia([a,sandali,stivali]);
      stato.casa=luogo;$('fStagione').value='Auto';
      verifica(meteo(6,13).Scarpe===stivali&&coda.length===1,'Niente sandali con il freddo');
      verifica(meteo(14.9,25).Scarpe===stivali&&!adatti('Scarpe').includes(sandali),'Minima sotto soglia');
      verifica(meteo(16,19.9).Scarpe===stivali,'Massima sotto soglia');
      const freddo=firmaClima(oggi());
      verifica(meteo(15,20).Scarpe===sandali&&coda.length===1,'Soglie inclusive');
      verifica(freddo!==firmaClima(oggi()),'Aggiornamento meteo per le sole scarpe');
      const estivo=coda[0];
      meteo(8,16);
      verifica(!recuperaLook(estivo)&&recuperaLook(estivo,true),'Si preservano solo le scelte esplicite');
      blocchi={Scarpe:sandali};
      verifica(prima().Scarpe===sandali,'Scelta manuale delle scarpe');
      blocchi={};
      $('fStagione').value='Primavera/Estate';
      verifica(prima().Scarpe===sandali,'Stagione forzata');
      $('fStagione').value='Tutte';
      verifica(proposte().length===2,'Tutte le stagioni manuali');
      $('fStagione').value='Auto';
      verifica(!stagioneOk(sandali,climaGiorno(null,'2030-01-15','Auto'))&&
        stagioneOk(sandali,climaGiorno(null,'2030-07-15','Auto')),'Senza meteo si usa il mese');
      const trasferta={luogo,inizio:oggi(),giorni:[{ids:['a','stivali']}],obbligati:['sandali']};
      stato.valigie=[trasferta];
      const inGita=()=>proposteViaggio(trasferta,'Casual',0);
      verifica(inGita().length===1&&inGita()[0].includes('stivali')&&
        prima().Scarpe===stivali&&coda.length===1,'Sandali in valigia esclusi da Viaggi e Oggi');
      verifica(meteo(15,20).Scarpe===sandali&&inGita()[0].includes('sandali'),'Soglie in viaggio');
      // Ballerine già in archivio, prima del riconoscimento dal nome.
      const estive={...c('estive','Scarpe'),nome:'Ballerine nere'};
      inizia([a,estive,stivali]);
      stato.casa=luogo;$('fStagione').value='Auto';
      verifica(meteo(5,12).Scarpe===stivali&&!inGita().some(ids=>ids.includes('estive')),'Ballerine col freddo');
      verifica(meteo(14.9,24).Scarpe===stivali&&meteo(17,19.9).Scarpe===stivali,'Servono entrambe le temperature');
      verifica(meteo(15,20).Scarpe===estive&&inGita()[0].includes('estive'),'Ballerine in Oggi e Viaggi');
      estive.stagioneAutomatica=false;
      meteo(5,12);
      verifica(coda.some(o=>o.Scarpe===estive),'Tutte esplicito supera il suggerimento');
      verifica(MotoreOggi.stagioneCapo({...estive,stagioneAutomatica:undefined,stagione:'Autunno/Inverno'})==='Autunno/Inverno','Rispetta Invernali');
      verifica(MotoreOggi.taccoDalNome('DÉCOLLETÉ')&&MotoreOggi.taccoDalNome('Sandali con tacco')&&
        MotoreOggi.taccoDalNome('Stivaletti senza tacco')===false&&MotoreOggi.taccoDalNome('Stivaletti')===null,'Indizi dal nome');
      const scarpa={...c('alta','Scarpe','Nero'),nome:'Décolleté'},bassa={...c('bassa','Scarpe','Nero'),preferito:true};
      const abito=c('seta','Abito','Rosa'),camicia=c('rosa','Top','Rosa'),gonnaBianca=c('gonnaBianca','Bottom','Bianco');
      const chiaro=c('chiaro','Maglia','Bianco'),scuro={...c('scuro','Maglia','Nero'),preferito:true};
      for(const capo of [scarpa,bassa,abito,camicia,gonnaBianca,chiaro,scuro])capo.stili=['Ufficio','Elegante'];
      inizia([scarpa,bassa,abito]);
      const inViaggio=()=>proposteViaggio({luogo,inizio:oggi(),stagione:'Auto'},$('fStile').value,0);
      stato.casa=luogo;$('fStagione').value='Auto';
      verifica(meteo(16,23).Scarpe===bassa,'Nessuna spinta al tacco con Qualsiasi');
      $('fStile').value='Ufficio';
      verifica(prima().Scarpe===bassa&&inViaggio()[0].includes('bassa'),'Nessuna spinta al tacco in ufficio');
      $('fStile').value='Elegante';
      verifica(prima().Scarpe===scarpa&&coda.length===2&&inViaggio()[0].includes('alta'),'Tacco preferito ma facoltativo');
      scarpa.conTacco=false;
      verifica(prima().Scarpe===bassa,'Correzione manuale del tacco');
      delete scarpa.conTacco;
      stato.vietate=['alta|seta'];
      verifica(prima().Scarpe===bassa&&coda.length===1,'Il tacco non supera Non abbinare');
      stato.vietate=[];capi=[abito,scarpa,chiaro,scuro];
      verifica(meteo(10,17).Maglia===chiaro&&coda.length===2&&inViaggio()[0].includes('chiaro'),'Strato chiaro su abito rosa');
      stato.colori['Nero|Rosa']=1;
      verifica(prima().Maglia===scuro,'Scelta esplicita sul colore');
      stato.colori={};stato.preferiti=[{ids:['seta','scuro','alta']}];
      verifica(prima().Maglia===scuro&&inViaggio()[0].includes('scuro'),'Coppia amata prevale sul contrasto');
      stato.preferiti=[];
      stato.diario={[sposta(oggi(),-8)]:[['seta','scuro']],[sposta(oggi(),-12)]:[['seta','scuro']]};
      verifica(prima().Maglia===scuro,'Anche il diario può confermare il contrasto');
      stato.diario={};capi=[camicia,gonnaBianca,scarpa,chiaro,scuro];
      verifica(prima().Maglia===scuro&&inViaggio()[0].includes('scuro'),'Su un top rosa nessuna penalità per la giacca');
      capi=[bassa,abito];
      verifica(prima().Scarpe===bassa,'Anche senza tacchi resta un outfit elegante');
      const sport=c('sport','Abito','Blu','Sport'), corsa=c('corsa','Scarpe','Blu','Sport');
      inizia([sport,corsa,{...sandali,stili:['Sport']}]);
      stato.casa=luogo;$('fStagione').value='Auto';$('fStile').value='Sport';
      verifica(meteo(6,13).Scarpe===corsa&&coda.length===1,'Sport rispetta la stagione delle scarpe');
      verifica(meteo(20,29)&&coda.some(o=>o.Scarpe===corsa),'Le scarpe per tutte le stagioni restano disponibili');
      // Segnali personali ricavati solo dai salvati e dalle date del diario.
      const canotta=c('canotta','Top','Bianco'), maglietta=c('maglietta','Top','Bianco'),
            polo=c('polo','Top','Bordeaux'), jeans=c('denim','Bottom','Jeans'),
            ballerine=c('nere','Scarpe','Nero'), altriJeans=c('altri','Bottom','Jeans');
      inizia([canotta,maglietta,polo,jeans,ballerine,altriJeans,z]);
      const esempio=['canotta','denim','nere','z'];
      const conStoria=()=>MotoreOggi.abbinamenti(stato,coloriOggi,capi);
      const gusto=()=>conStoria().coppia(maglietta,altriJeans).gusto;
      stato.piani[oggi()]=[esempio];
      stato.coppie={'altri|maglietta':3};
      verifica(!gusto(),'Una pianificazione o un vecchio contatore non insegnano una preferenza');
      stato.preferiti=[{ids:esempio}];
      verifica(gusto()>0 && gusto()<conStoria().coppia(canotta,jeans).gusto,'Somiglianza più debole di una scelta esplicita');
      verifica(!conStoria().coppia(s,jeans).gusto,'Una scarpa bianca non è un top bianco');
      verifica(prima().Top===canotta,'Il look salvato è riconosciuto anche con la borsa');
      // Lo stesso abbinamento con capi nuovi può essere suggerito in un altro armadio.
      stato.armadi=[{id:'ct',nome:'Catania',ids:['canotta','denim']}];
      verifica(prima().Top===maglietta && coda[0].Bottom===altriJeans,'Impara anche da un capo rimasto a Catania');
      const viaggio={inizio:oggi(),stagione:'Tutte',giacca:'no',partenza:'casa',destinazione:'altra'};
      verifica(proposteViaggio(viaggio,'Casual',0)[0].includes('maglietta'),'Gusto personale anche in valigia');
      stato.colori[coppiaColori('Bianco','Jeans')]=-1;
      verifica(prima().Top===polo,'Somiglianza senza deroga a Evita');
      stato.colori={};stato.preferiti=[];stato.armadi=[];
      verifica(!gusto(),'Rimuovere il salvataggio elimina il segnale');
      const d1=sposta(oggi(),-8),d2=sposta(oggi(),-7);
      registra(d1,esempio);registra(d1,['canotta','denim']);
      verifica(!gusto(),'Una sola data non insegna il colore');
      registra(d2,['canotta','denim']);
      verifica(gusto()>0,'Due date insegnano il colore');
      togli(stato.diario,d2,0);
      verifica(!gusto(),'Correggere il diario corregge il gusto');
      inizia([canotta,maglietta,jeans,ballerine,z]);
      stato.preferiti=[{ids:esempio}];
      registra(sposta(oggi(),-2),esempio);
      verifica(prima().Top===maglietta && coda.some(o=>o.Top===canotta),'Variante simile dopo un uso recente');
      stato.diario={[d1]:[esempio]};
      verifica(prima().Top===canotta,'Col tempo torna il look salvato');
      const nero=c('nero','Top','Nero'), gonna=c('gonna','Bottom','Nero');
      inizia([nero,gonna,ballerine,polo]);
      nero.preferito=true;
      verifica(prima().Top===nero,'Il tono su tono neutro è armonioso');
      stato.colori[coppiaColori('Nero','Nero')]=0;
      verifica(prima().Top===polo,'Prevale la tabella colori modificata da Anna');
      stato.colori={};stato.bocciati=[firma([nero.id,gonna.id,ballerine.id])];
      verifica(prima().Top===polo&&!conStoria().coppia(gonna,ballerine).gusto,'Rifiuto del singolo look');
      const giacca=c('blazer','Maglia','Nero'), cardigan=c('cardigan','Maglia','Bordeaux');
      inizia([maglietta,jeans,ballerine,giacca,cardigan]);
      $('fStagione').value='Autunno/Inverno';
      verifica(prima().Maglia===giacca && coda.some(o=>o.Maglia===cardigan),'Palette raccolta senza esclusioni');
      inizia(['Top','Bottom','Abito','Scarpe','Maglia','Giacca'].flatMap(k=>gruppo(21,k,'Casual')));
      const ids=['Top20','Bottom20','Scarpe20'];
      stato.preferiti=[{ids}];
      verifica(chiave(prima())===firma(ids),'Look salvato in armadio grande');
      verifica(coda.length===60&&coda.some(o=>o.Abito),'Alternative in armadio grande');
    }""")
    # Prova anche salvataggio, ripristino e funzionamento offline della PWA.
    page.evaluate("""async () => {
      await navigator.serviceWorker.ready;
      await tx('readwrite',s=>s.put(vuotoStato()),'dati');
      await tx('readwrite',s=>{
        for(const [id,categoria] of [['a','Abito'],['s','Scarpe']])
          s.put({id,categoria,nome:id,stili:['Casual'],stagione:'Tutte',colore:'Blu'});
      });
    }""")
    page.context.set_offline(True)
    page.reload()
    page.wait_for_selector('#righe')
    page.tap('#altra')
    assert page.evaluate('chiave(outfit)') == 'a+s'
    assert page.evaluate('storia.length') == 0
    page.evaluate('nonMiPiace()')
    page.wait_for_selector('#righe', state='hidden')
    page.wait_for_function('!outfit && stato.bocciati.includes("a+s")')
    page.reload()
    page.wait_for_function('capi.length===2 && stato.bocciati.includes("a+s")')
    assert page.evaluate('outfit===null')
    page.get_by_role('button', name='Componi a mano').tap()
    for capo in ['Abito', 'Scarpe']:
        page.locator('#scelta button.nuovo').filter(has_text=capo).tap()
        page.locator('#grigliaScegli button').tap()
    page.tap('#salvaComponi')
    page.wait_for_selector('#righe')
    # Attendi il ritorno dalla scheda prima di avviare un'altra navigazione.
    page.wait_for_function('!ignora && guardie===profondita()')
    page.reload()
    page.wait_for_selector('#righe')
    assert page.evaluate('sceltaManuale && chiave(outfit)==="a+s"')
    page.evaluate('nonMiPiace()')
    page.wait_for_selector('#righe', state='hidden')
    page.reload()
    page.wait_for_selector('#outfit button')
    assert page.evaluate('!outfit && stato.bocciati.length===1')
    assert not errori, errori
    page.close()


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    handler = partial(Archivio, directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=which('chromium'))
        verifica(browser, f'http://127.0.0.1:{server.server_port}/')
        print('OK motore e PWA offline')
        browser.close()
        server.shutdown()
