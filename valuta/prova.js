'use strict';
const $=id=>document.getElementById(id);
const pulsanti=Array.from($('voti').children);
const risposte=pulsanti.map(b=>b.textContent);
const freccia=$('prima').innerHTML;
let catalogo,look,versione,chiave,voti,note,indice,correzione=false;

function elemento(tag,testo){
  const el=document.createElement(tag);
  if(testo!==undefined)el.textContent=testo;
  return el;
}
function salva(){
  try{
    localStorage.setItem(chiave,JSON.stringify({voti,note}));
  }catch{
    $('avviso').textContent='Il browser non salva le risposte. Copia il riepilogo prima di uscire.';
  }
}
function foto(c){
  const img=new Image();
  img.alt='';img.src=c.immagine;
  return img;
}
function ordine(i){
  const capi=look[i].ids.map(id=>catalogo[id]);
  const ruoli=capi.length===3?['Top','Maglia','Giacca','Bottom','Abito','Scarpe']:
    ['Top','Abito','Maglia','Giacca','Bottom','Scarpe'];
  return capi.sort((a,b)=>ruoli.indexOf(a.categoria)-ruoli.indexOf(b.categoria));
}
const clima=l=>l.min+'–'+l.max+' °C';
const numero=i=>String(i+1).padStart(2,'0');
function mostra(i){
  indice=i;
  const fine=i===look.length;
  $('prova').hidden=fine;
  $('fine').hidden=!fine;
  $('prima').disabled=i===0&&!correzione;
  $('prima').setAttribute('aria-label',correzione?'Torna al riepilogo':'Look precedente');
  $('conta').textContent=numero(Math.min(i,look.length-1))+' / '+look.length;
  $('avanzamento').replaceChildren(...look.map((_,j)=>{
    const segmento=elemento('i');
    segmento.classList.toggle('pieno',j<=i);
    return segmento;
  }));
  if(fine)riepilogo();
  else{
    const l=look[i],capi=ordine(i);
    $('occasione').textContent=l.stile;
    $('occasione').setAttribute('aria-label','Look '+(i+1)+' di '+look.length+', '+l.stile+', '+clima(l));
    $('gradi').textContent=clima(l);
    $('capi').dataset.n=capi.length;
    $('capi').replaceChildren(...capi.map(c=>{
      const f=elemento('figure');
      f.append(foto(c),elemento('figcaption',c.nome));
      return f;
    }));
    pulsanti.forEach((b,j)=>b.setAttribute('aria-pressed',String(voti[i]===j)));
  }
  $(fine?'risultati':'occasione').focus({preventScroll:true});
  window.scrollTo(0,0);
}
function torna(){
  const prossimo=correzione?look.length:indice-1;
  correzione=false;
  mostra(prossimo);
}
$('prima').onclick=torna;
$('info').onclick=()=>$('guida').showModal();
pulsanti.forEach((b,j)=>b.onclick=()=>{
  voti[indice]=j;
  salva();
  const prossimo=correzione?look.length:indice+1;
  correzione=false;
  mostra(prossimo);
});
const conta=j=>voti.filter(v=>v===j).length;
function riepilogo(){
  $('testo').hidden=true;$('esito').textContent='';
  $('totali').replaceChildren(...risposte.map((nome,j)=>{
    const r=elemento('div',nome);
    r.append(elemento('strong',conta(j)));
    return r;
  }));
  $('elenco').replaceChildren(...look.map((l,i)=>{
    const riga=elemento('article'), b=elemento('button');
    const capi=ordine(i);
    const titolo=numero(i)+' · '+l.stile;
    const testo=elemento('span');
    testo.append(elemento('b',titolo),elemento('small',risposte[voti[i]]));
    b.append(foto(capi[0]),testo);
    b.insertAdjacentHTML('beforeend',freccia);
    b.lastChild.style.transform='rotate(180deg)';
    b.setAttribute('aria-label','Rivedi '+titolo+', '+risposte[voti[i]]);
    b.onclick=()=>{correzione=true;mostra(i)};
    const nota=elemento('textarea');
    nota.setAttribute('aria-label','Nota sul look '+(i+1));
    nota.placeholder='Aggiungi una nota (facoltativa)';
    nota.rows=1;nota.maxLength=280;nota.value=note[i];
    nota.oninput=()=>{
      note[i]=nota.value;salva();
      $('testo').hidden=true;$('esito').textContent='';
    };
    riga.append(b,nota);
    return riga;
  }));
}
function testoRiepilogo(){
  return ['L’armadio di Anna · Prova '+versione,...risposte.map((t,j)=>t+' · '+conta(j)+' su '+look.length),'',
    ...look.map((l,i)=>[numero(i)+' · '+l.stile+' · '+clima(l)+' · '+risposte[voti[i]],
      ordine(i).map(c=>c.nome).join(', '),note[i].trim()].filter(Boolean).join('\n'))].join('\n');
}
$('copia').onclick=async()=>{
  const testo=testoRiepilogo();
  try{
    await navigator.clipboard.writeText(testo);
    $('testo').hidden=true;
    $('esito').textContent='Riepilogo copiato. Puoi incollarlo in un messaggio.';
  }catch{
    $('testo').hidden=false;$('testo').value=testo;
    $('testo').focus();$('testo').select();$('testo').setSelectionRange(0,testo.length);
    $('esito').textContent='Copia il testo selezionato qui sotto.';
  }
};
$('ripeti').onclick=()=>{
  if(!confirm('Eliminare i voti e le note per rivedere gli stessi dieci look?'))return;
  voti.fill(null);note.fill('');salva();mostra(0);
};
async function avvia(){
  const r=await fetch('look.json');
  if(!r.ok)throw Error();
  ({look,capi:catalogo,versione}=await r.json());
  chiave='anna.valutazione.'+versione;
  let dati;
  try{dati=JSON.parse(localStorage.getItem(chiave))}catch{}
  voti=look.map((_,i)=>[0,1,2].includes(dati?.voti?.[i])?dati.voti[i]:null);
  note=look.map((_,i)=>typeof dati?.note?.[i]==='string'?dati.note[i]:'');
  const primo=voti.indexOf(null);
  $('caricamento').hidden=true;
  mostra(primo<0?look.length:primo);
}
avvia().catch(()=>{
  $('caricamento').textContent='Impossibile caricare i look. Controlla la connessione e ricarica la pagina.';
});
