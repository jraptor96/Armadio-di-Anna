// Un solo riferimento a ciascun capo. I capi senza assegnazione sono a casa,
// anche negli archivi precedenti alla gestione degli armadi in altre città.
const CASA='casa';
const idViaggio=()=>'v'+(crypto.randomUUID?.()||Date.now());
const sedi=()=>[{id:CASA,nome:stato.casa?.nome||'Casa',luogo:stato.casa},...stato.armadi];
const nomeSede=id=>sedi().find(a=>a.id===id)?.nome||'Casa';
const sedeCapo=id=>stato.armadi.find(a=>a.ids.includes(id))?.id||CASA;
const inSede=sede=>sede?capi.filter(c=>sedeCapo(c.id)===sede):[];
const partenzaDi=v=>v.partenza||CASA;
const normalizzaCitta=s=>(s||'').trim().replace(/\s+/g,' ').toLocaleLowerCase('it');
const aCitta=nome=>nome==='Casa'||nome==='La mia posizione'?'a casa':'a '+nome;
const nomeLocalita=l=>[l.nome,l.regione,l.paese].filter(Boolean).join(', ');
async function cercaLocalita(nome){
  const r=await fetch('https://geocoding-api.open-meteo.com/v1/search?count=5&language=it&format=json&name='+encodeURIComponent(nome),
    {signal:AbortSignal.timeout(4500)});
  if(!r.ok)throw new Error('Ricerca città non disponibile');
  const j=await r.json();
  return (j.results||[]).map(x=>({nome:x.name,lat:+x.latitude.toFixed(2),lon:+x.longitude.toFixed(2),
    regione:x.admin1,paese:x.country,codice:x.country_code}));
}
// Non usare il primo suggerimento parziale. Tra omonimi privilegia
// una sola corrispondenza italiana. La scelta esplicita ha sempre precedenza.
async function cercaCittaEsatta(nome){
  nome=nome.trim().replace(/\s+/g,' ');
  if(nome.length<2||!navigator.onLine)return [];
  try{
    const esatte=(await cercaLocalita(nome)).filter(x=>normalizzaCitta(x.nome)===normalizzaCitta(nome));
    const italiane=esatte.filter(x=>x.codice==='IT');
    return italiane.length===1?italiane:esatte;
  }catch{return []}
}
function luogoMeta(v){
  return v.luogo||sedi().find(a=>a.id===destinazioneDi(v))?.luogo||null;
}
function sedePer(nome,luogo){
  const elenco=sedi();
  const trovata=luogo&&elenco.find(a=>a.luogo&&kLuogo(a.luogo)===kLuogo(luogo));
  return trovata||elenco.find(a=>normalizzaCitta(a.nome)===normalizzaCitta(nome)&&
    (!luogo||!a.luogo||kLuogo(a.luogo)===kLuogo(luogo)));
}
function destinazioneDi(v){
  const id=v.destinazione||sedePer(v.citta||v.luogo?.nome,v.luogo)?.id;
  return id&&id!==partenzaDi(v)?id:null;
}
const disponibiliPer=v=>[...inSede(partenzaDi(v)),...inSede(destinazioneDi(v))];
const usatiNelViaggio=v=>[...new Set([...v.giorni.flatMap(g=>g.ids),...(v.obbligati||[])])];
function capiValigia(v){
  const ids=v.chiuso?v.chiuso.valigia:usatiNelViaggio(v).filter(id=>sedeCapo(id)===partenzaDi(v));
  return v.chiuso?capiStorici(ids):capiDi(ids);
}
function sulPosto(v){
  if(v.chiuso)return capiStorici(v.chiuso.locali);
  const sede=destinazioneDi(v);
  return sede?capiDi(usatiNelViaggio(v).filter(id=>sedeCapo(id)===sede)):[];
}
const disponibiliInViaggio=v=>[...capiValigia(v),...inSede(destinazioneDi(v))];
const quantiCapi=n=>n===1?'1 capo':n+' capi';
const nomeMeta=v=>v.citta||v.luogo?.nome||(destinazioneDi(v)?nomeSede(destinazioneDi(v)):'Destinazione');

function conTrasferimenti(armadi,trasferimenti){
  return armadi.map(a=>{
    const ids=a.ids.filter(id=>!trasferimenti.has(id));
    for(const [id,dove] of trasferimenti)if(dove===a.id)ids.push(id);
    return {...a,ids};
  });
}
async function aggiornaSedi(armadi,valigie=stato.valigie){
  // Spostamenti e stato del viaggio sono una singola scrittura IndexedDB.
  const nuovo={...stato,armadi,valigie};
  try{await tx('readwrite',s=>s.put(nuovo),'dati')}
  catch{avvisa('Salvataggio non riuscito. Riprova.');return false}
  stato.armadi=armadi;stato.valigie=valigie;revisione++;coda=[];storia=[];
  tuttoArmadio=false;
  disegna();
  if(vista==='vValigia')disegnaValigia();
  return true;
}
async function spostaCapi(ids,dove){
  if(!sedi().some(a=>a.id===dove))return false;
  return aggiornaSedi(conTrasferimenti(stato.armadi,new Map(ids.map(id=>[id,dove]))));
}

// Lo stesso motore di Oggi, con i giorni già pianificati come contesto.
// Il numero di capi da portare non influisce sulla scelta.
function proposteViaggio(v,stile,n,altre=[],escludi=[],prioritaPiano){
  const o=v.opzioni||v,giorno=sposta(v.inizio||oggi(),n);
  const clima=climaGiorno(luogoMeta(v),giorno,o.stagione||'Auto'),{stagione}=clima;
  const meteo=!o.stagione||o.stagione==='Auto'?previsione(luogoMeta(v),giorno):null;
  const strati=MotoreOggi.stratiPer(stagione,meteo);
  const giacca=modoGiacca(o.giacca);
  if(giacca!=='auto')strati.giacca=giacca==='si';
  const max={Top:+o.maxTop,Abito:+o.maxTop,Bottom:+o.maxBottom};
  const usi=new Map(),ieri=[],recenti=[];
  for(const x of altre){
    if(x.n===n-1)ieri.push(...x.ids);
    if(x.n===n||x.n===n-1)recenti.push(x.ids);
    for(const id of x.ids){
      if(!usi.has(id))usi.set(id,new Set());
      usi.get(id).add(x.n);
    }
  }
  const disponibili=disponibiliPer(v).filter(c=>{
    const giorni=usi.get(c.id);
    if(max[c.categoria]&&giorni&&!giorni.has(n)&&giorni.size>=max[c.categoria])return false;
    if(c.categoria==='Giacca'&&!strati.giacca&&(giacca==='no'||stagione==='Primavera/Estate'))return false;
    if(c.categoria==='Maglia'&&!strati.maglia&&stagione==='Primavera/Estate')return false;
    return stagioneOk(c,clima,stile,v.obbligati?.includes(c.id));
  });
  const accessori=capi.filter(c=>c.categoria==='Accessori').map(c=>c.id);
  const esclusi=escludi.filter(id=>!accessori.includes(id));
  const dati=esclusi.length?{...stato,bocciati:[...stato.bocciati,firma(esclusi)]}:stato;
  const lista=MotoreOggi.proponi({disponibili,archivio:capi,stili:[stile],fissi:{},stato:dati,giorno,
    colori:coloriOggi,strati,recenti,accessori,ieriInViaggio:ieri,conSoprabito:giacca==='si',prioritaPiano});
  return lista.map(idsDi);
}
function altraProposta(v,x,n){
  const altre=v.giorni.map((y,i)=>y===x?null:{...y,n:nGiorno(y,i)}).filter(Boolean);
  const accessori=capiDi(x.ids).filter(c=>c.categoria==='Accessori').map(c=>c.id);
  return proposteViaggio(v,x.stile,n,altre,x.ids).find(ids=>!coppieVietate([...ids,...accessori]).length);
}
// Un giorno con le stesse occasioni può avere un guardaroba diverso.
// La scelta esplicita vale solo per la tratta su cui è stata fatta.
function mantieniOutfit(w,prima){
  if(!prima)return false;
  if(w.mantieni!=null)return w.mantieni;
  const meta=Object.hasOwn(prima,'destinazione')?prima.destinazione:destinazioneDi(prima);
  return partenzaDi(w)===partenzaDi(prima)&&destinazioneDi(w)===meta;
}
function pianoViaggio(w,prima){
  const disponibili=new Set(disponibiliPer(w).map(c=>c.id));
  const mantieni=mantieniOutfit(w,prima);
  const precedenti=prima?.inizio?prima.giorni.map((x,i)=>({
    ...x,ids:[...x.ids],n:giorniTra(w.inizio,sposta(prima.inizio,nGiorno(x,i)))-1
  })).filter(x=>x.n>=0&&x.n<w.stili.length&&x.ids.length):[];
  // Un outfit extra è stato composto a mano e non ha un'occasione da rigenerare.
  const giorni=precedenti.filter(x=>(x.stile==='Extra'||(mantieni&&w.stili[x.n].includes(x.stile)))&&
    x.ids.every(id=>disponibili.has(id))&&!coppieVietate(x.ids).length);
  const locali=new Set(inSede(destinazioneDi(w)).map(c=>c.id));
  const misto=ids=>ids.some(id=>locali.has(id))&&ids.some(id=>!locali.has(id));
  const base=ids=>firma(senzaAcc(capiDi(ids)).map(c=>c.id));
  const usati=new Set(giorni.map(g=>base(g.ids)));
  let cercaMisto=locali.size>0&&!giorni.some(g=>misto(g.ids));
  for(const [n,stili] of w.stili.entries())for(const stile of stili){
    if(giorni.some(g=>g.n===n&&g.stile===stile))continue;
    const primaVoce=precedenti.find(g=>g.n===n&&g.stile===stile);
    const vecchio=primaVoce&&base(primaVoce.ids);
    // Il vecchio look resta un ripiego se non esistono alternative valide.
    // Basta una combinazione mista per viaggio, senza vincoli sulla valigia.
    const priorita=(ids,id)=>{
      if(id===vecchio)return -1;
      if(cercaMisto&&misto(ids))return 2;
      return usati.has(id)?0:1;
    };
    const ids=proposteViaggio(w,stile,n,giorni,[],priorita)[0]||[];
    if(misto(ids))cercaMisto=false;
    usati.add(firma(ids));
    giorni.push({n,stile,ids});
  }
  return giorni.sort((a,b)=>a.n-b.n);
}

function pulsanteViaggio(testo,azione,classe=''){
  const b=bottone(testo,azione);b.className=classe;return b;
}
function rigaSede(a){
  const lista=inSede(a.id);
  const b=pulsanteViaggio('',()=>scegli({
    titolo:'Sposta '+aCitta(a.nome),multiplo:true,mostraSedi:true,
    ammessi:new Set(capi.filter(c=>sedeCapo(c.id)!==a.id).map(c=>c.id)),
    fatto:async ids=>{
      if(!ids.length)return;
      if(!await chiedi('Spostare '+quantiCapi(ids.length)+' nell’armadio '+aCitta(a.nome)+'?','Sposta'))return;
      if(await spostaCapi(ids,a.id))apriArmadi();
    }
  }),'rigaSede');
  b.dataset.sede=a.id;
  b.append(elemento('b',a.nome),elemento('span',quantiCapi(lista.length)),elemento('strong','Sposta qui'));
  return b;
}
function apriArmadi(){
  const d=$('armadiDlg');
  const nodi=[testaPagina('Armadi',()=>d.close()),elemento('p','Scegli dove si trovano i capi. In viaggio potrai usare anche quelli già a destinazione.')];
  for(const a of sedi()){
    nodi.push(rigaSede(a));
    const capiQui=inSede(a.id);
    if(capiQui.length){
      const foto=document.createElement('div');foto.className='scelte elencoSede';
      for(const c of capiQui){
        const b=bottone('',()=>apriCapo(c));b.append(miniatura(c));foto.append(b);
      }
      nodi.push(foto);
    }else if(a.id!==CASA&&!stato.valigie.some(v=>partenzaDi(v)===a.id||destinazioneDi(v)===a.id)){
      nodi.push(bottone('Elimina armadio vuoto',async()=>{
        if(await chiedi('Eliminare l’armadio '+aCitta(a.nome)+'?','Elimina')&&
           await aggiornaSedi(stato.armadi.filter(x=>x.id!==a.id)))apriArmadi();
      }));
    }
  }
  let luogo=null;
  const campo=campoCitta('Nuovo armadio',null,l=>{luogo=l;input.value=l.nome;campo.querySelector('.chips').replaceChildren()});
  const input=campo.querySelector('input');input.placeholder='Es. Catania';input.id='nuovaSede';input.oninput=()=>{luogo=null;campo.querySelector('.chips').replaceChildren()};
  const aggiungi=pulsanteViaggio('Crea armadio',async()=>{
    const nome=input.value.trim();
    if(!nome){input.focus();return}
    if(sedePer(nome,luogo)||sedi().some(a=>normalizzaCitta(a.nome)===normalizzaCitta(nome))){
      avvisa('Esiste già un armadio in questa città.');return;
    }
    aggiungi.disabled=true;aggiungi.textContent='Verifico la città…';
    try{
      const esiti=luogo?[luogo]:await cercaCittaEsatta(nome);
      if(!d.open||!input.isConnected||nome!==input.value.trim())return;
      if(esiti.length>1){
        apriMenu([...esiti.map(l=>[nomeLocalita(l),()=>salva(l)]),['Crea senza meteo',()=>salva(null)]]);
        return;
      }
      await salva(esiti[0]||null);
    }finally{aggiungi.disabled=false;aggiungi.textContent='Crea armadio'}
    async function salva(posizione){
      if(posizione&&sedePer(nome,posizione)){avvisa('Esiste già un armadio in questa città.');return}
      const a={id:'s'+(crypto.randomUUID?.()||Date.now()),nome,luogo:posizione,ids:[]};
      if(await aggiornaSedi([...stato.armadi,a])){
        apriArmadi();
        avvisa(posizione?'Meteo collegato · '+nomeLocalita(posizione):'Armadio creato. Riproverò a collegare il meteo quando pianifichi il viaggio.');
      }
    }
  },'primary azione');
  aggiungi.id='creaSede';
  d.replaceChildren(...nodi,campo,aggiungi);
  if(!d.open)d.showModal();
  d.scrollTop=0;
}
function elencoSedi(titolo,id,elenco,valore,cambia){
  const l=elemento('label',titolo),s=document.createElement('select');s.id=id;
  s.append(...elenco.map(a=>new Option(a.nome,a.id)));s.value=valore;
  s.onchange=()=>cambia(s.value);l.append(s);return l;
}
function itinerario(w){
  const d=document.createElement('div');d.className='itinerario';
  const cambio=a=>{
    w.destinazione=a?.id||null;w.luogo=a?.luogo||null;w.citta=a?.nome||'';
    w.obbligati=w.obbligati.filter(id=>sedeCapo(id)===w.partenza);
    disegnaValigia();
  };
  if(stato.armadi.length){
    d.append(elencoSedi('Partenza','partenza',sedi(),w.partenza,id=>{
      w.partenza=id;cambio(null);
    }));
    d.append(elencoSedi('Destinazione','meta',[{id:'',nome:'Altra città'},...sedi().filter(a=>a.id!==w.partenza)],
      w.destinazione||'',id=>cambio(sedi().find(a=>a.id===id))));
  }
  if(!w.destinazione){
    const c=campoCitta(stato.armadi.length?'Città':'Destinazione',w.luogo,l=>{
      const a=sedePer(l.nome,l);
      if(a&&a.id!==w.partenza)cambio({...a,luogo:l});
      else{w.citta=l.nome;w.luogo=l;disegnaValigia()}
    });
    const input=c.querySelector('input');input.value=w.citta;input.placeholder='Es. Catania';input.id='cittaViaggio';
    input.oninput=()=>{w.citta=input.value;w.luogo=null;c.querySelector('p')?.remove();c.querySelector('.chips').replaceChildren()};
    d.append(c);
  }else{
    const n=inSede(w.destinazione).length;
    const nota=elemento('p',quantiCapi(n)+' già '+aCitta(nomeMeta(w)));nota.className='locale';d.append(nota);
  }
  return d;
}

// Anche gli armadi creati senza la lente nelle versioni precedenti
// acquisiscono le coordinate al primo viaggio con una città riconoscibile.
async function preparaDestinazione(w,bottoneAvanti,continua){
  const richiesta=w.citta,nome=richiesta.trim();
  const sede=sedePer(nome,w.luogo);
  const luogoNoto=w.luogo||sede?.luogo;
  const attuale=()=>bozza===w&&w.passo===1&&bottoneAvanti.isConnected&&w.citta===richiesta;
  function procedi(luogo){
    if(!attuale())return;
    const a=sedePer(nome,luogo);
    w.luogo=luogo;w.citta=nome;w.destinazione=null;
    if(a&&a.id!==w.partenza){
      w.destinazione=a.id;w.citta=a.nome;
      if(luogo&&!a.luogo&&a.id!==CASA){a.luogo=luogo;salvaStato()}
    }
    const tratta=JSON.stringify([w.partenza,w.destinazione]);
    if(w.tratta!==tratta)delete w.mantieni;
    w.tratta=tratta;
    continua();
    if(luogo&&w.inizio<=sposta(oggi(),7)&&w.fine>=oggi())aggiornaMeteo(luogo);
  }
  if(luogoNoto||!nome)return procedi(luogoNoto||null);
  bottoneAvanti.disabled=true;bottoneAvanti.textContent='Verifico la città…';
  const esiti=await cercaCittaEsatta(nome);
  bottoneAvanti.disabled=false;bottoneAvanti.textContent='Avanti';
  if(!attuale())return;
  if(esiti.length>1){
    apriMenu([...esiti.map(l=>[nomeLocalita(l),()=>procedi(l)]),['Usa solo la stagione',()=>procedi(null)]]);
    return;
  }
  procedi(esiti[0]||null);
}
function statoMeteoViaggio(w){
  if(w.stagione!=='Auto')return 'Stagione scelta manualmente per tutto il viaggio.';
  if(!w.luogo)return 'Meteo non disponibile. La stagione dipende dal mese.';
  const date=w.stili.map((_,n)=>sposta(w.inizio,n)).filter(g=>previsione(w.luogo,g));
  if(!date.length){
    if(meteoInCorso.has(kLuogo(w.luogo)))return 'Cerco le previsioni per '+w.luogo.nome+'…';
    return w.inizio>sposta(oggi(),7)?'Date oltre le previsioni. La stagione dipende dal mese.':
      'Previsioni non disponibili. La stagione dipende dal mese.';
  }
  if(date.length===w.stili.length)return 'Previsioni per '+w.luogo.nome+' su tutto il viaggio.';
  return 'Previsioni fino al '+dataLunga(date.at(-1),{day:'numeric',month:'short'})+'. Per gli altri giorni conta il mese.';
}
function notaMeteoViaggio(w){
  const p=elemento('p',statoMeteoViaggio(w));p.id='meteoViaggio';p.className='meteoViaggio';p.setAttribute('role','status');return p;
}

function firmaModifica(w){
  // Scorrere il calendario e aprire i dettagli non modifica il viaggio.
  return JSON.stringify([w.nome,w.partenza,w.destinazione,w.citta,w.luogo,w.inizio,w.fine,
    w.stili,w.stagione||'Auto',w.maxTop,w.maxBottom,w.giacca,w.mantieni,w.obbligati]);
}
const datiViaggioCambiati=()=>bozza?.iniziale&&firmaModifica(bozza)!==bozza.iniziale;
const modificheInCorso=()=>propostaModificata||datiViaggioCambiati();
async function scartaModifiche(){
  if(!await chiedi('Scartare le modifiche? Resteranno gli outfit e la valigia del viaggio confermato.','Scarta','Continua a modificare'))return false;
  bozza=null;propostaModificata=null;giornoViaggio=0;
  return true;
}
async function indietroViaggio(){
  if(bozza?.passo===2){bozza.passo=1;disegnaValigia();scrollTo(0,0);return}
  const nelModulo=!!bozza;
  if(nelModulo?datiViaggioCambiati():propostaModificata){
    if(!await scartaModifiche())return;
  }
  if(nelModulo)bozza=null;
  else{stato.aperta=null;salvaStato()}
  disegnaValigia();scrollTo(0,0);
}
function avvisoModifiche(){
  const box=document.createElement('div');box.className='avvisoModifiche';
  const testo=elemento('p','');
  testo.append(elemento('strong','Modifiche da confermare'),'Resta attivo il viaggio confermato.');
  const scarta=bottone('Scarta',async()=>{
    if(await scartaModifiche()){disegnaValigia();scrollTo(0,0)}
  });
  scarta.id='scartaModifiche';
  box.append(testo,scarta);
  return box;
}

function rigaBagaglio(c,spunta){
  const r=document.createElement(spunta?'label':'div');r.className='rigaBagaglio';
  r.append(miniatura(c),elemento('span',c.nome));
  if(spunta)r.append(spunta);
  return r;
}
function scegliSempre(v,fatto){
  const ammessi=new Set(inSede(partenzaDi(v)).map(c=>c.id));
  const scelti=(v.obbligati||[]).filter(id=>ammessi.has(id));
  scegli({titolo:'Sempre in valigia',ammessi,scelti,multiplo:true,
    negliOutfit:new Set(v.giorni?.flatMap(g=>g.ids)),fatto});
}
function modificaSempre(v){
  if(v.chiuso)return;
  scegliSempre(v,obbligati=>{
    if(inUso()!==v||v.chiuso)return;
    // Si aggiornano solo i capi da portare e le relative spunte.
    // Un capo tolto da «Sempre» resta in lista se è usato da un outfit.
    v.obbligati=obbligati;
    const presenti=new Set(capiValigia(v).map(c=>c.id));
    v.spunte=v.spunte.filter(id=>presenti.has(id));
    coda=[];storia=[];
    salvaStato();disegnaValigia();
  });
}
function listaViaggio(v,lista){
  const nodi=[],locali=sulPosto(v);
  const sempre=new Set(v.obbligati||[]);
  const fissi=lista.filter(c=>sempre.has(c.id)),altri=lista.filter(c=>!sempre.has(c.id));
  function riga(c){
    const i=document.createElement('input');i.type='checkbox';i.checked=v.spunte.includes(c.id);
    i.disabled=!!v.chiuso;
    i.onchange=()=>{
      v.spunte=i.checked?[...v.spunte,c.id]:v.spunte.filter(x=>x!==c.id);
      salvaStato();disegnaValigia();
    };
    return rigaBagaglio(c,i);
  }
  if(!v.chiuso||fissi.length){
    const testa=elemento('h2','Sempre in valigia');testa.className='titoloBagaglio';
    if(!v.chiuso){
      const scegli=pulsanteViaggio(sempre.size?'Modifica':'Aggiungi',()=>modificaSempre(v));
      scegli.id='modificaSempre';
      if(!sempre.size)scegli.insertAdjacentHTML('afterbegin',icona('<path d="M12 5v14M5 12h14"/>'));
      testa.append(scegli);
    }
    nodi.push(testa,...fissi.map(riga));
    if(!sempre.size)nodi.push(elemento('p','Scegli cosa portare anche se cambi gli outfit.'));
  }
  if(altri.length){
    const titolo=elemento('h2','Per gli outfit');titolo.className='titoloBagaglio';
    nodi.push(titolo,...altri.map(riga));
  }else if(!lista.length&&v.chiuso)nodi.push(elemento('p','Nessun capo in valigia.'));
  if(locali.length)nodi.push(elemento('h2','Già '+aCitta(nomeMeta(v))),...locali.map(c=>rigaBagaglio(c)));
  if(v.chiuso){
    const {lasciati,ripresi}=v.chiuso;
    nodi.push(elemento('h2','Rientro'),elemento('p',quantiCapi(lasciati.length)+' lasciati · '+quantiCapi(ripresi.length)+' riportati'));
  }else if(v.confermato!==false){
    const fine=pulsanteViaggio('Concludi viaggio',()=>apriRientro(v),'azione');fine.id='concludiViaggio';
    nodi.push(fine);
  }
  return nodi;
}
function apriRientro(v){
  const d=$('rientroDlg'),origine=partenzaDi(v),meta=destinazioneDi(v);
  const valigia=capiValigia(v),locali=sulPosto(v);
  const nodi=[testaPagina('Rientro',()=>d.close())];
  const lasciati=new Set(),ripresi=new Set();
  function gruppo(titolo,lista,scelti){
    if(!lista.length)return;
    nodi.push(elemento('h2',titolo));
    for(const c of lista){
      const i=document.createElement('input');i.type='checkbox';i.dataset.id=c.id;
      i.onchange=()=>{if(i.checked)scelti.add(c.id);else scelti.delete(c.id);riepilogo()};
      nodi.push(rigaBagaglio(c,i));
    }
  }
  const nome=v.citta||v.luogo?.nome;
  if(meta||nome&&normalizzaCitta(nome)!==normalizzaCitta(nomeSede(origine))){
    nodi.push(elemento('p','Seleziona solo i capi che cambiano armadio. Gli altri restano dove erano prima del viaggio.'));
    gruppo('Lascio '+aCitta(nomeMeta(v)),valigia,lasciati);
    gruppo('Porto '+aCitta(nomeSede(origine)),inSede(meta),ripresi);
  }else nodi.push(elemento('p','Per lasciare dei capi sul posto, indica prima la destinazione in Modifica viaggio.'));
  const totale=elemento('p','');
  function riepilogo(){
    totale.textContent=lasciati.size||ripresi.size?quantiCapi(lasciati.size+ripresi.size)+(lasciati.size+ripresi.size===1?' cambia':' cambiano')+' armadio.':'Nessuno spostamento.';
  }
  riepilogo();
  const salva=pulsanteViaggio('Conferma rientro',async()=>{
    if(v.chiuso||salva.disabled)return;
    salva.disabled=true;
    const spostamenti=new Map(),armadi=[...stato.armadi];
    let destinazione=meta;
    if(lasciati.size&&!destinazione){
      destinazione='s'+(crypto.randomUUID?.()||Date.now());
      armadi.push({id:destinazione,nome,luogo:v.luogo,ids:[]});
    }
    for(const id of lasciati)spostamenti.set(id,destinazione);
    for(const id of ripresi)spostamenti.set(id,origine);
    const chiuso={valigia:valigia.map(c=>c.id),locali:locali.map(c=>c.id),lasciati:[...lasciati],ripresi:[...ripresi]};
    const viaggi=stato.valigie.map(x=>x===v?{...x,destinazione,chiuso}:x);
    if(await aggiornaSedi(conTrasferimenti(armadi,spostamenti),viaggi)){
      d.close();scrollTo(0,0);avvisa('Viaggio concluso');
    }else salva.disabled=false;
  },'primary azione');
  salva.id='confermaRientro';
  d.replaceChildren(...nodi,totale,salva);d.showModal();d.scrollTop=0;
}

function lookViaggio(v,g,n,metti,modifica){
  const d=document.createElement('article');d.className='lookViaggio';
  const capiLook=v.chiuso?capiStorici(g.ids):capiDi(g.ids),ammessi=new Set(disponibiliPer(v).map(c=>c.id));
  const titolo=elemento('div','');titolo.className='testaLook';titolo.append(elemento('b',g.stile));
  if(!v.chiuso&&g.stile!=='Extra'&&capiLook.length){
    const cambia=bottone('Altra proposta',()=>{
      const ids=altraProposta(v,g,n);
      if(!ids){avvisa('Nessuna altra combinazione disponibile.');return}
      metti([...ids,...capiLook.filter(c=>c.categoria==='Accessori'&&ammessi.has(c.id)).map(c=>c.id)]);
    });
    cambia.insertAdjacentHTML('afterbegin',icona('<path d="M20 11a8 8 0 1 0-2 6M20 4v7h-7"/>'));titolo.append(cambia);
  }
  const azioni=[];
  if(!v.chiuso)azioni.push(['Modifica',modifica]);
  if(capiLook.length){
    const data=v.inizio?sposta(v.inizio,n):oggi();
    azioni.push(['Condividi',()=>condividi(nomeQuando(data),g.ids,data,luogoMeta(v))]);
    if(!v.chiuso&&capiLook.length>1)azioni.push(['Non abbinare due capi…',()=>escludiDa(g.ids)]);
  }
  if(azioni.length){
    const menu=bottone('',()=>apriMenu(azioni));
    menu.innerHTML=icona('<path d="M5 12h.01M12 12h.01M19 12h.01" stroke-width="3"/>');
    menu.setAttribute('aria-label','Azioni outfit');titolo.append(menu);
  }
  d.append(titolo);
  if(!capiLook.length){
    d.append(v.chiuso?elemento('p','Nessun outfit'):bottone('Scegli outfit',modifica));return d;
  }
  const griglia=document.createElement('div');griglia.className='grigliaViaggio';
  const locali=new Set(sulPosto(v).map(c=>c.id));
  for(const c of capiLook){
    const b=bottone('',()=>scegli({titolo:'Cambia '+NOME(c.categoria).toLowerCase(),categorie:[c.categoria],
      ammessi,mostraSedi:true,scelti:[c.id],con:g.ids,fatto:id=>{
        const nuovi=g.ids.map(y=>y===c.id?id:y);
        if(coppieVietate(nuovi).length){avvisa('Hai escluso questo abbinamento.');return}
        metti(nuovi);
      }}));
    b.disabled=!!v.chiuso;b.dataset.id=c.id;
    b.append(miniatura(c),elemento('span',c.nome),elemento('small',locali.has(c.id)?aCitta(nomeMeta(v)).replace(/^a /,'A '):
      v.chiuso||ammessi.has(c.id)?'In valigia':'Non disponibile'));
    griglia.append(b);
  }
  d.append(griglia);
  if(coppieVietate(g.ids).length)d.append(elemento('p','Hai escluso due capi di questo outfit.'));
  return d;
}

// Una riga per scelta. Il selettore nativo copre tutta la riga, anche su iPhone.
function opzioniViaggio(w){
  const d=document.createElement('details');d.className='altre';d.open=!!w.altre;
  d.ontoggle=()=>{if(d.isConnected)w.altre=d.open};
  function opzione(titolo,chiave,voci){
    const l=elemento('label',titolo),s=document.createElement('select'),valore=elemento('span','');
    l.className='opzioneViaggio';s.id='opzione-'+chiave;valore.setAttribute('aria-hidden','true');
    s.append(...voci.map(([k,t])=>new Option(t,k)));
    s.value=chiave==='giacca'?modoGiacca(w.giacca):String(w[chiave]);
    if(s.selectedIndex<0)s.selectedIndex=0;
    const mostra=()=>valore.textContent=s.selectedOptions[0].textContent;
    mostra();s.onchange=()=>{w[chiave]=s.value;mostra();if(chiave==='stagione')$('meteoViaggio').textContent=statoMeteoViaggio(w)};
    l.append(valore,s);return l;
  }
  const giorni=n=>[String(n),n===1?'1 giorno':n+' giorni'];
  const limiti=elemento('p','Giorni massimi per capo');limiti.className='limiti';
  d.append(elemento('summary','Altre opzioni'),
    opzione('Stagione','stagione',[['Auto','Automatica'],['Tutte','Tutte'],['Primavera/Estate','Primavera / estate'],['Autunno/Inverno','Autunno / inverno']]),
    notaMeteoViaggio(w),
    opzione('Soprabito','giacca',[['auto','Automatico'],['si','Sempre'],['no','Mai']]),
    limiti,
    opzione('Top e abiti','maxTop',[['0','Auto'],...[1,2].map(giorni)]),
    opzione('Pantaloni e gonne','maxBottom',[['0','Auto'],...[1,2,3,5].map(giorni)]));
  if(w.id)d.append(ingresso('Ricalcola anche i giorni invariati','checkbox',!mantieniOutfit(w,inUso()),x=>{
    delete w.mantieni;
    if(x===mantieniOutfit(w,inUso()))w.mantieni=!x;
  }));
  return d;
}
