/* Motore delle proposte giornaliere. Non accede al DOM o all'archivio. */
const MotoreOggi = (() => {
  const chiave = ids => [...ids].sort().join('+');
  const ruoli = ['Abito', 'Top', 'Bottom', 'Scarpe', 'Maglia', 'Giacca'];

  // L'ordine cambia tra giorni, ma non tra due aperture dello stesso giorno.
  function ordine(testo) {
    let n = 0;
    for (const c of testo) n = Math.imul(n ^ c.charCodeAt(0), 16777619);
    return Math.imul(n ^ (n >>> 16), 0x45d9f3b) >>> 0;
  }

  // Si percorrono solo rami che possono ancora completare l'outfit.
  // Una lista per ruolo, in ordine di disponibilità crescente.
  function* combina(liste, compatibili, scelti = []) {
    if (!liste.length) {
      yield scelti;
      return;
    }
    const [prima, ...altre] = liste;
    if (!altre.length) {
      for (const c of prima) yield [...scelti, c];
      return;
    }
    for (const c of prima) {
      const restanti = altre.map(l => l.filter(x => compatibili(c, x)));
      if (restanti.some(l => !l.length)) continue;
      yield* combina(restanti, compatibili, [...scelti, c]);
    }
  }

  // Preferenze di strato, mai requisiti. Con una stagione esplicita non
  // si applica il meteo della città. Nessuna ipotesi su tessuti o impermeabilità.
  function stratiPer(stagione, meteo) {
    if (Number.isFinite(meteo?.min) && Number.isFinite(meteo?.max)) {
      return {
        meteo: true,
        maglia: meteo.max < 20 || meteo.min < 14,
        giacca: meteo.max < 15 || meteo.min < 9
      };
    }
    const inverno = stagione === 'Autunno/Inverno';
    return {maglia: inverno, giacca: inverno};
  }

  const chiaveCoppia = (a,b) => a < b ? a+'|'+b : b+'|'+a;

  // L'assenza di indizi non equivale a una correzione esplicita di Anna.
  const nomeScarpa = nome => (nome || '').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const ballerine = nome => /\bballerin[ae]\b/.test(nome);
  function taccoDalNome(nome) {
    const n = nomeScarpa(nome);
    if (/\b(?:senza (?:il |i )?(?:tacco|tacchi)|rasoterra|tacco (?:zero|0)|flat|flats|basse)\b/.test(n)) return false;
    if (/\b(?:tacco|tacchi|stiletto|stiletti|decoll?ett?ee?|decolte|heels?)\b/.test(n)) return true;
    return ballerine(n) ? false : null;
  }
  const conTacco = c => c.categoria === 'Scarpe' &&
    (typeof c.conTacco === 'boolean' ? c.conTacco : taccoDalNome(c.nome) === true);

  // Le ballerine dei vecchi cataloghi erano spesso salvate col valore predefinito.
  // La stagione selezionata a mano, anche «Tutte», ha sempre la precedenza.
  function stagioneAutomatica(c) {
    return c.stagioneAutomatica ?? (!c.stagione || c.stagione === 'Tutte');
  }
  function stagioneCapo(c) {
    if (c.categoria === 'Scarpe' && stagioneAutomatica(c))
      return ballerine(nomeScarpa(c.nome)) ? 'Primavera/Estate' : 'Tutte';
    return c.stagione || 'Tutte';
  }

  // Il contrasto riguarda la superficie sopra l'abito, non scarpe, accessori
  // o una camicia chiara sotto un blazer. Due strati non raddoppiano il peso.
  function contrastoAbito(o, coppia, coloriScelti) {
    const a = o.Abito;
    if (!a || !['Bianco','Rosa','Beige','Azzurro','Giallo'].includes(a.colore)) return false;
    return [o.Maglia,o.Giacca].some(c => c && ['Nero','Blu'].includes(c.colore) &&
      !coppia(a,c).amata && coloriScelti?.[chiaveCoppia(a.colore,c.colore)] !== 1);
  }

  // Un colore ha significato nel suo ruolo. Top bianco + jeans non implica
  // jeans + scarpe bianche. Due fantasie possono essere del tutto diverse.
  function schema(a,b) {
    if (!a || !b || a.categoria===b.categoria ||
        !ruoli.includes(a.categoria) || !ruoli.includes(b.categoria) ||
        !a.colore || !b.colore || a.colore==='Fantasia' || b.colore==='Fantasia') return null;
    return chiaveCoppia(a.categoria+':'+a.colore,b.categoria+':'+b.colore);
  }

  // Ricostruire dai salvati e dal diario rende reversibile l'apprendimento.
  // Non si contano i piani o più registrazioni della stessa data.
  function abbinamenti(stato, colori, archivio = []) {
    const capi = new Map(archivio.map(c => [c.id,c]));
    const vietate = new Set(stato.vietate), cache = new Map();
    const amate = new Set(), viste = new Set(), modelli = new Set(), modelliVisti = new Set();
    function annota(ids, insieme, schemi) {
      for (let i=0; i<ids.length; i++) for (let j=0; j<i; j++) {
        const k = chiaveCoppia(ids[i],ids[j]);
        if (vietate.has(k)) continue;
        insieme.add(k);
        const modello = schema(capi.get(ids[i]),capi.get(ids[j]));
        if (modello) schemi.add(modello);
      }
    }
    for (const f of stato.preferiti) annota(f.ids,amate,modelli);
    for (const voci of Object.values(stato.diario)) {
      const inData = new Set(), schemi = new Set();
      for (const ids of voci) annota(ids,inData,schemi);
      for (const k of inData) {
        if (viste.has(k)) amate.add(k);
        viste.add(k);
      }
      for (const k of schemi) {
        if (modelliVisti.has(k)) modelli.add(k);
        modelliVisti.add(k);
      }
    }
    function coppia(a,b) {
      const k = chiaveCoppia(a.id,b.id);
      if (!cache.has(k)) {
        const colore = colori(a.colore,b.colore);
        const amata = amate.has(k);
        const modello = schema(a,b);
        const simile = modelli.has(modello);
        // Solo una coppia precisa può superare «Evita». La somiglianza
        // orienta l'ordine tra look ammessi, senza estendere l'eccezione.
        cache.set(k, {
          esclusa: vietate.has(k) || (colore < 0 && !amata),
          amata, colore: amata ? 1 : colore,
          gusto: amata ? 20 : simile ? 12 : viste.has(k) ? 5 : 0
        });
      }
      return cache.get(k);
    }
    const compatibili = (a,b) => !coppia(a,b).esclusa;
    const ammesso = capi => capi.every((a,i) => capi.slice(i+1).every(b => compatibili(a,b)));
    return {coppia,compatibili,ammesso};
  }

  function proponi({disponibili, archivio = disponibili, stili, fissi, stato, giorno, colori, strati, recenti = [], accessori = [], ieriInViaggio = [], conSoprabito = false, prioritaPiano}) {
    const perId = new Map(disponibili.map(c => [c.id, c]));
    const validi = disponibili.filter(c => ruoli.includes(c.categoria) &&
      (!fissi[c.categoria] || fissi[c.categoria].id === c.id));
    const obbligatori = Object.keys(fissi);
    if (conSoprabito) obbligatori.push('Giacca');
    const bocciati = new Set(stato.bocciati);
    const {coppia,compatibili} = abbinamenti(stato,colori,archivio);

    // Il cambio di borsa non rende nuovo un outfit.
    const ignora = new Set(accessori);
    const principali = ids => ids.filter(id => !ignora.has(id));
    const noti = new Map();
    function ricorda(ids) {
      const base = principali(ids), id = chiave(base);
      noti.set(id, base);
      return id;
    }
    const salvati = new Set(stato.preferiti.map(f => ricorda(f.ids)));
    const ieri = new Date(Date.parse(giorno) - 86400000).toISOString().slice(0,10);
    const indossati = new Set([...(stato.diario[ieri] || []).flat(), ...ieriInViaggio]);
    // Lascia spazio alle varianti di un look appena indossato. La riduzione
    // riguarda solo l'intero look e svanisce dopo pochi giorni.
    const ripetizioni = new Map(), data = Date.parse(giorno);
    for (const [g,voci] of Object.entries(stato.diario)) {
      const giorni = (data-Date.parse(g))/86400000;
      for (const ids of voci) {
        const id = ricorda(ids);
        if (giorni>=0 && giorni<6)
          ripetizioni.set(id,Math.max(ripetizioni.get(id)||0, (6-giorni)*4));
      }
    }
    const daCambiare = c => ['Top','Abito','Maglia'].includes(c.categoria) &&
      !fissi[c.categoria] && (indossati.has(c.id) || stato.indossati[c.id] === ieri);
    const ultimi = new Set(recenti.flat());
    const elegante = stili.length === 1 && stili[0] === 'Elegante';
    const tacchi = new Set(elegante ? validi.filter(conTacco) : []);
    const priorita = new Map(validi.map(c => [c, ordine(giorno+'|'+c.id)]));
    validi.sort((a,b) => priorita.get(a)-priorita.get(b));

    // Un percorso per stile, base e combinazione di strati. Anche un solo
    // abito partecipa alla ricerca quando i top e i bottom sono migliaia.
    const percorsi = [];
    const distanza = tipi => Number(tipi.includes('Giacca') !== strati.giacca) +
      Number(tipi.includes('Maglia') !== strati.maglia);
    for (const stile of stili) {
      const gruppi = Object.fromEntries(ruoli.map(k => [k, validi.filter(c =>
        c.categoria === k && c.stili.includes(stile))]));
      for (const base of [['Abito','Scarpe'], ['Top','Bottom','Scarpe']]) {
        for (const extra of [[], ['Maglia'], ['Giacca'], ['Maglia','Giacca']]) {
          const tipi = [...base,...extra];
          if (obbligatori.some(k => !tipi.includes(k)) || tipi.some(k => !gruppi[k].length)) continue;
          const liste = tipi.map(k => gruppi[k]).sort((a,b) => a.length-b.length);
          percorsi.push({liste,clima:distanza(tipi)});
        }
      }
    }

    // Valori medi per coppia: un abito e uno spezzato hanno la stessa scala.
    const risultati = new Map();
    function valuta(capi) {
      const ids = capi.map(c => c.id), id = chiave(ids);
      if (bocciati.has(id) || risultati.has(id)) return;
      let armonia = 0, gusto = 0, n = 0;
      for (let i=0; i<capi.length; i++) for (let j=0; j<i; j++) {
        const p = coppia(capi[i],capi[j]);
        if (p.esclusa) return;
        armonia += p.colore;
        gusto += p.gusto;
        n++;
      }
      const o = Object.fromEntries(capi.map(c => [c.categoria,c]));
      const clima = distanza(Object.keys(o));
      // Evita di premiare cinque tinte diverse solo perché ciascuna
      // coppia è accettabile. Non si introduce alcun divieto di palette.
      const tinte = new Set(capi.map(c => c.colore).filter(Boolean));
      const dispersione = 6 * Math.max(0,tinte.size-3);
      // Correzioni più leggere di un look salvato. Nessun obbligo di tacco
      // e nessun vantaggio quando si cerca tra tutte le occasioni.
      const stile = (tacchi.has(o.Scarpe) ? 6 : 0) - (contrastoAbito(o,coppia,stato.colori) ? 6 : 0);
      const qualita = Math.round((100 * armonia + gusto) / n) - dispersione + stile
        + (salvati.has(id) ? 8 : 0) - (ripetizioni.get(id) || 0);
      const preferiti = capi.filter(c => c.preferito).length / capi.length;
      const ripetuti = ids.filter(x => ultimi.has(x)).length / ids.length;
      risultati.set(id, {o,clima,qualita,preferiti,ripetuti, piano:prioritaPiano?.(ids,id) ?? 0,
        riprese: capi.filter(daCambiare).length, ordine: ordine(giorno+'|'+id)});
    }

    // I look salvati o già indossati vanno valutati anche in un armadio grande.
    for (const ids of noti.values()) {
      const capi = ids.map(x => perId.get(x));
      if (capi.some(c => !c) || new Set(capi.map(c => c.categoria)).size !== capi.length) continue;
      if (percorsi.some(({liste}) => liste.length === capi.length && liste.every(l => capi.some(c => l.includes(c)))))
        valuta(capi);
    }

    // Il limite si applica ai risultati validi, mai ai tentativi a vuoto.
    // Alterniamo i percorsi di ricerca, non le proposte mostrate ad Anna.
    function cerca(gruppo, riuso) {
      // Avanza una combinazione per ciascun primo capo, così il limite
      // non concentra le proposte sulle stesse scarpe o sullo stesso abito.
      let attivi = [];
      for (const {liste:percorso} of gruppo) {
        const liste = percorso.map(l => l.filter(c => !daCambiare(c) || riuso.includes(c.categoria)));
        if (liste.some(l => !l.length)) continue;
        const [prima,...altre] = liste;
        for (const c of prima) attivi.push(combina([[c],...altre],compatibili));
      }
      const limite = risultati.size + 1800;
      while (attivi.length && risultati.size < limite) {
        attivi = attivi.filter(it => {
          const {value,done} = it.next();
          if (!done) valuta(value);
          return !done;
        });
      }
    }
    // Con il freddo, togliere l'unica maglia disponibile non è un'alternativa.
    // A parità di strati si cerca prima senza ripetizioni, poi con una sola.
    let lista = [];
    const base = ['Top','Abito'], maglia = ['Maglia'];
    const ripetibili = validi.some(daCambiare);
    for (const livello of strati.meteo ? [0,1,2] : [null]) {
      const adatto = x => livello === null || x.clima === livello;
      const gruppo = percorsi.filter(adatto);
      if (!gruppo.length) continue;
      cerca(gruppo, []);
      const trova = n => [...risultati.values()].filter(x => adatto(x) && x.riprese === n);
      lista = trova(0);
      if (!lista.length && ripetibili) {
        cerca(gruppo, base);
        cerca(gruppo, maglia);
        lista = trova(1);
        if (!lista.length) {
          cerca(gruppo, [...base,...maglia]);
          lista = trova(2);
        }
      }
      if (lista.length) break;
    }
    // Valuta le alternative di viaggio prima di ridurre l'elenco a 60.
    // Nessuna preferenza di viaggio può scavalcare clima o rotazione.
    lista.sort((a,b) => a.clima-b.clima || b.piano-a.piano || b.qualita-a.qualita ||
      b.preferiti-a.preferiti || a.ripetuti-b.ripetuti || a.ordine-b.ordine);

    // Per «Un altro outfit» privilegia una base ancora da vedere.
    const basi = new Set(), prime = [], varianti = [];
    for (const x of lista) {
      const base = x.o.Abito?.id || x.o.Top.id+'+'+x.o.Bottom.id;
      (basi.has(base) ? varianti : prime).push(x.o);
      basi.add(base);
    }
    return prime.concat(varianti).slice(0,60);
  }
  return {proponi, stratiPer, abbinamenti, taccoDalNome, conTacco, stagioneCapo, stagioneAutomatica};
})();
