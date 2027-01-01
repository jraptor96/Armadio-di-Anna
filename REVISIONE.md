# L’Armadio di Anna · Revisione della versione 0.35

Obiettivo della revisione è ridurre il tempo che Anna passa a gestire l’app. Al mattino deve poter decidere cosa mettere, al rientro ritrovare cosa ha indossato e prima di partire capire cosa manca in valigia. La qualità va misurata su queste tre azioni. Questa è una proposta, senza migrazioni dei dati né modifiche all'app.

## Un catalogo personale per iPhone

Il gesto distintivo dell’app è vedere il look dalla giacca alle scarpe e dire «Lo metto». Terrei questo, i ripiani per categoria e la possibilità di impostare un’occasione comune a tutto il viaggio. La parte da ripensare è la concorrenza tra elementi. In Oggi, istruzioni, filtri, pulsanti e foto sono tutti in primo piano. Nel catalogo, la stessa immagine si ripete nel cerchio del filtro e nel ripiano sottostante. Una prima prova con capi veri è essenziale per giudicare colori e proporzioni.

**Proposta da discutere.** Un fondo uniforme e chiaro per giudicare i colori, una sola composizione del look al centro e un accento riservato alla scelta principale. Titoli curati, comandi nel carattere di sistema di iPhone, poche cornici, ombre solo dove aiutano a distinguere i livelli. Conservare il nome e il tono personale. Valutare il bordeaux attuale come accento. Evitare di scegliere ora una nuova identità definitiva.

| Schermata | Prima cosa visibile | Azione principale |
| --- | --- | --- |
| Oggi | Data, luogo, meteo e look completo. Se esiste già un piano per oggi, partire da quello. | «Lo metto». Un tocco su un capo apre Cambia e Tieni fisso. |
| Armadio | Capi per sede con foto uniformi, nome e ricerca. | «Aggiungi capo». Alla prima apertura spiegare che bastano un abito e le scarpe. |
| Calendario | Mese, giorno selezionato e look sotto il mese. Distinguere pianificato e indossato anche con testo. | Un tocco sul giorno mostra subito i dettagli modificabili, senza il secondo tocco richiesto oggi. |
| Viaggi | Destinazione, date, outfit per giorno e provenienza dei capi. | «Conferma e prepara». Prima della conferma mostrare quante cose portare e quante sono già sul posto. |

Proverei una barra con quattro voci, dando al calendario la stessa importanza di Oggi, Armadio e Viaggi. L’alternativa è mantenere tre voci se Anna consulta raramente lo storico. Il criterio è se Anna riesce a ritrovare cosa ha messo sabato senza cercare una piccola icona.

### Dove si perde fiducia

- «Lo metto», poi salvataggio tra i preferiti, poi «Annulla» può cancellare entrambe le operazioni. Il secondo avviso può anche coprire il pulsante. Annullare la sola registrazione e accodare gli avvisi.
- In Oggi, Modifica permette di aggiungere accessori ma li scarta al salvataggio. Anche aprire un look salvato li filtra. Conservare la selezione fino al diario.
- Senza foto tutti i capi mostrano lo stesso logo. Usare nome, colore e sagoma del tipo di capo per rendere possibile una scelta prima di completare il catalogo.
- L’importazione chiede conferma in base al numero di capi. Anche un armadio vuoto può avere uno storico da proteggere. Mostrare sempre che cosa cambia, dare errori comprensibili e persistenti, senza mostrare il contenuto del file, e rendere riprovabile una scrittura fallita.

### Dove si perde tempo

- In Nuovo capo si incontrano otto categorie, sedici colori e cinque stili. Su 390 × 844 lo stile obbligatorio è sotto la parte visibile, mentre Salva è già presente. Riunire gli essenziali, segnalare insieme i campi mancanti e proteggere la bozza e le foto in coda quando si torna indietro.
- Il tocco singolo oggi può sembrare un errore. Lasciare doppio tocco e pressione lunga come scorciatoie. Offrire un menu accessibile anche con Invio e rendere recuperabile la guida.
- Esporre a VoiceOver le selezioni di giorno, sezione e accessori. Rendere raggiungibile l’importazione anche da tastiera e ordinare i titoli nelle impostazioni. Rispettare Riduci movimento anche nelle animazioni JavaScript.
- In Chromium con caratteri di riserva, «Salvati» e «Domani» inattivi misurano circa 2,7:1 di contrasto, diverse etichette da 4 a 4,47:1. Puntare ad almeno 4,5:1 per il testo normale. L’azione meteo è alta 20 px, da portare a 44. Spostare la versione (9 px, 2,1:1) in Impostazioni e tenere il credito meteo vicino al link.
- A 320, 390 e 430 px non ho rilevato scorrimento orizzontale indesiderato dell’intera pagina nelle quattro viste principali. I controlli automatici di allineamento ottico non sono riusciti. Le misure manuali confermano la centratura della barra a 390 px.

### Valutazione complessiva

25/40 nella griglia di usabilità di Impeccable. È una valutazione esperta della prima versione, non un voto dato da Anna. Al primo uso serve un obiettivo concreto. Al mattino il punto forte è adattare la proposta. Quando si interrompe una compilazione o si annulla un’azione serve maggiore affidabilità. Le immagini usate per i test erano segnaposto.

## Che cosa sistemare prima

| Caso riprodotto in Chromium | Effetto per Anna | Comportamento atteso |
| --- | --- | --- |
| Viaggio con date correnti, capi selezionati e conferma ancora in sospeso | Una prova cambia già il guardaroba di Oggi | Il piano provvisorio resta nella sezione Viaggi fino alla conferma. In modifica continua a valere il piano confermato. |
| Ripristino della proposta dopo aver cambiato la valigia | Con tre capi disponibili, la proposta salvata ne mostrava due assenti | Verificare anche la disponibilità di proposte salvate, blocchi, cronologia e alternative quando cambia il contesto. |
| Look pianificato per oggi e registrato dalla schermata Oggi | Lo stesso look compare una volta come pianificato e una come indossato | Un solo gesto trasforma il piano in una voce del diario. Annulla ripristina il piano. Due look diversi nella stessa giornata restano distinti. |
| Giacca impostata su Sempre, nessuna giacca compatibile | Quattro proposte senza giacca nel campione | Spiegare il conflitto e offrire di cambiare il vincolo per quel giorno. |
| Estensione del viaggio dopo avere vietato una coppia | Mantieni gli outfit conserva la coppia vietata | Verificare prima gli outfit da mantenere, impegnare i giorni di utilizzo dei capi e ricalcolare solo i posti liberi. Segnalare le incompatibilità. |

Punti di intervento in [index.html](index.html) della versione esaminata: `viaggioIn` e `luogoIn` (1002, 1642), `riprendi` e `prepara` (1089, 1315), `mettoDavvero` e `voce` (1157, 1765), `enumera` (1038), `crea` (1518). Gli scenari sopra sono stati eseguiti invocando le funzioni dell’app con dati sintetici.

## Milano → Catania

Anna sceglie Catania. Se la città è già collegata a un armadio, la proposta include automaticamente i capi che vi si trovano. Il riepilogo mostra quali armadi partecipano. Quando manca la rete deve poter scegliere una sede già salvata. Associare l’armadio a un identificativo stabile della località, evitando confronti basati solo sul nome o sull’esatta posizione GPS. Chiedere di scegliere solo nei casi ambigui.

| Giorno | Da Milano | Già a Catania |
| --- | --- | --- |
| Venerdì | Camicia in lino, sandali | Gonna blu |
| Sabato | Sandali | Abito a fiori |
| Domenica | Jeans | Maglietta bianca, sneakers |

La lista ha tre spunte, una per camicia, sandali e jeans. I cinque capi locali utilizzati sono elencati a parte. Se Anna sostituisce i sandali del venerdì, rimangono in valigia perché servono sabato. Se li sostituisce anche sabato, escono dalla lista salvo richiesta esplicita di portarli.

1. **A casa** si propongono solo capi della sede di partenza. I dati precedenti rimangono nella sede abituale, senza dedurre ubicazioni da vecchi viaggi.
2. **Durante la preparazione** si considerano entrambe le sedi, compresi gli accessori, escludendo le altre città. La provenienza è visibile quando si sostituisce un capo. La scelta vale anche per modifiche manuali e look salvati.
3. **Per la valigia** si prendono i capi di partenza usati almeno una volta più quelli espressamente richiesti, senza duplicati. Le spunte servono a fare i bagagli. Un viaggio con tutti i capi già in loco è valido anche con zero spunte.
4. **In viaggio** sono disponibili i capi portati e l’intero armadio locale, inclusi i capi locali fuori dal piano. Prima di suggerire un capo rimasto a Milano serve un cambio esplicito di contesto. Il meteo e la disponibilità devono riferirsi allo stesso viaggio.
5. **Al ritorno** il diario conserva gli outfit realmente indossati. Anna può lasciare singoli capi a destinazione. Propongo una schermata «Cosa lasci a Catania?» con i soli capi portati da Milano, nessuno preselezionato. Se sceglie i jeans, il riepilogo indica «1 capo resta a Catania». Solo dopo conferma i jeans cambiano sede. Annulla ripristina la posizione. Chiudere la schermata o superare la data di ritorno non trasferisce nulla. Gli outfit passati rimangono invariati. Se un futuro viaggio usava quei jeans, evidenziare il conflitto senza rifare il piano in silenzio.

## Come scegliere un outfit

Fra due look compatibili con meteo e occasione, scegliere prima quello più coerente con lo stile di Anna. Le coppie che ha confermato o salvato pesano più della novità. La rotazione serve a sciogliere i pareggi. Evitare che la preferenza per un singolo capo basti a far vincere una combinazione poco armoniosa.

Il codice attuale penalizza espressamente i capi nuovi in valigia. In dieci prove di due giorni, con due paia di scarpe disponibili, il piano ha sempre riusato lo stesso paio. È un esempio del comportamento, non una stima statistica. Anche «Altra proposta» favorisce i capi già in lista. Togliere questo costo da entrambi i percorsi. Nessuna quota obbligatoria di capi locali.

- Prima verificare disponibilità nella data, completezza, esclusioni esplicite, occasione e limiti di riuso. Un abito con scarpe è una base completa come un sopra con un sotto e scarpe. Evitare di contare due volte lo stesso capo usato in due occasioni dello stesso giorno.
- Valutare poi temperature minima e massima, pioggia, abbinamenti, preferenze e ripetizioni. Oggi la massima determina la stagione e in viaggio la giacca facoltativa si decide al 50%. Nel periodo senza previsioni rendere esplicita la stima stagionale. Non dedurre impermeabilità e calore da una foto.
- Per un viaggio lungo dare precedenza ai giorni con meno alternative. Oggi si estraggono al massimo 3.000 combinazioni anche quando le possibili sono molte di più. Cercare per occasioni e scartare subito le incompatibilità. Prima di dichiarare che manca un capo, distinguere tra assenza reale, limite d'uso e ricerca incompleta.
- Generare alternative diverse a richiesta. Conservare il look scelto da Anna quando arriva il meteo aggiornato, segnalando un eventuale problema. Una motivazione breve può essere «Fresco al mattino, cardigan già a Catania».

## Foto, categorie e dati

**Caricamento.** Conservare selezione multipla, colore suggerito correggibile, ritaglio locale e recupero dell'originale. Dopo la foto chiedere tipo di capo e conferma del colore. Tenere stagione e occasioni modificabili e riapplicabili al lotto. Lasciare preferenze e divieti tra i dettagli. Se l'immagine è già buona, il percorso finisce qui. Per la rifinitura da catalogo mantenere Gemini facoltativo, con istruzioni copiabili e sostituzione della foto al ritorno. Avvisare che la foto scelta sarà condivisa con un servizio esterno quando Anna la allega. Nessuna API a pagamento.

**Categorie.** Separare il nome comune dal ruolo nell’outfit. Oggi una gonna può essere chiamata «Pantaloni» e una maglia può richiedere un top anche se si porta da sola. Proposta iniziale da confrontare con i capi reali di Anna.

| Anna sceglie | Ruolo nel look |
| --- | --- |
| T-shirt, camicia, blusa, canotta | Sopra |
| Pantaloni, jeans, gonna, shorts | Sotto |
| Abito, tuta intera | Pezzo unico |
| Pullover, cardigan, felpa | Sopra o strato aggiuntivo, secondo come si indossa |
| Blazer, giubbotto, cappotto | Strato esterno |
| Sneakers, sandali, stivali, altre scarpe | Calzature |
| Borsa, cintura, foulard, gioielli | Accessori combinabili |

Non richiedere una riclassificazione in blocco. Conservare i vecchi identificativi e lasciare il sottotipo non specificato dove è ambiguo. Per esempio, un vecchio Bottom resta «Pantaloni e gonne» fino alla scelta di Anna.

**Archivio.** Mantenere i dati sul dispositivo e il funzionamento offline. Il backup attuale unisce i capi per identificativo ma sostituisce calendario, preferiti e viaggi. Le scritture avvengono in transazioni separate, con rischio di ripristino parziale. Prima di introdurre le sedi, validare tutto il file, mostrare cosa verrà sostituito e applicare l'importazione in un'unica transazione. L'eliminazione di un capo può lasciare riferimenti senza immagine nel diario. Valutare l'archiviazione per preservare lo storico. Il codice salva la data del backup prima di sapere se il download è riuscito.

## Verifiche e limiti

- In un profilo temporaneo di Chromium ho caricato due immagini di prova in sequenza, verificato la persistenza alla riapertura, esportato e reimportato il backup. Ripristinati entrambi i record e sostituito il diario come indicato dall'app.
- Con 125 capi sintetici, sette giorni casual e nessuna esclusione, una prova ha impiegato circa 70 ms per generare i candidati e 423 ms per pianificare sulla macchina cloud. Il calcolo è sincrono. Verificare la reattività su telefono reale prima di aumentare il numero di combinazioni.
- Non sono stati usati dati personali, foto reali di Anna o un account Gemini. I test sintetici non misurano il gusto personale, la qualità di uno scontorno reale o la precisione delle previsioni.

## iPhone e distribuzione

**Raccomandazione: mantenere la PWA.** L’installazione dalla schermata Home di Safari soddisfa l’uso personale e la condivisione tramite link, senza abbonamento sviluppatore. Chi riceve il link ottiene una propria installazione. Foto e diario restano nell'archivio locale e non accompagnano il link. Mantenere lo stesso indirizzo di origine e verificare un backup prima di spostare o reinstallare l’app. Anche una richiesta di memoria persistente non sostituisce una copia dei dati.

Una build nativa su un iPhone personale con un account Apple gratuito richiederebbe un Mac con Xcode e il rinnovo periodico del provisioning. Per Anna complicherebbe la manutenzione e la condivisione. Riconsiderarla solo di fronte a un limite concreto della PWA.

L'app attuale gestisce già le aree sicure dello schermo, la modalità autonoma e le risorse offline. Prima di ogni rilascio, sul dispositivo di Anna:

1. Aprire dalla Home e da Safari. Verificare che siano chiari contesto e dati disponibili. Provare il ritorno dal bordo sinistro durante la modifica di un capo.
2. Caricare uno scatto dalla fotocamera e più foto dalla libreria, incluse HEIC. Controllare orientamento, colore, sfondo, testo ingrandito e tastiera aperta.
3. Tornare da Gemini dopo avere messo in pausa l’app. Verificare che la bozza sia recuperabile anche se iOS ha liberato memoria.
4. Provare il viaggio in modalità aereo dopo il primo caricamento. L'assenza del meteo non deve impedire di scegliere una sede già nota.
5. Condividere un look, salvare il backup in File e provarne il ripristino in un archivio separato. Aggiornare la PWA con dati di prova già presenti, verificando che versione, capi e diario siano coerenti.

Riferimenti Apple per [installare una web app su iPhone](https://support.apple.com/it-it/guide/iphone/iph42ab2f3a7/ios) e [confrontare gli account sviluppatore](https://developer.apple.com/support/compare-memberships/).

## Sequenza proposta per la seconda versione

1. **Proteggere lo storico.** Scrivere test ripetibili per i casi riprodotti, importare una copia di prova della 0.35 e verificare conteggi e collegamenti. Separare le regole del guardaroba dalla visualizzazione, continuando a distribuire file statici.
2. **Validare una mattina tipo.** Prima di estendere il nuovo stile, confrontare con Anna la schermata Oggi e il caricamento di un capo. Usare outfit di esempio che Anna sceglierebbe davvero. Verificare che riesca a cambiare un solo pezzo e registrare il look senza leggere istruzioni.
3. **Tarare le scelte.** Confrontare coppie di proposte a parità di meteo e occasione. Per ogni preferenza annotare se ha deciso il colore, il taglio, lo strato o un gusto personale. Evitare di trasformare una preferenza occasionale in un divieto permanente.
4. **Collegare Viaggi e Calendario.** Provare Milano–Catania con outfit misti, un capo obbligatorio, un giorno con due occasioni, modifica dopo conferma, trasferimento di un capo e secondo viaggio. Verificare anche la destinazione senza armadio e un viaggio che non richiede capi da portare.
5. **Verificare su iPhone** prima di sostituire la versione utilizzata da Anna. Mantenere separati i dati di prova.

Il download di WebKit nella macchina di prova è stato bloccato dalla rete (HTTP 403). La verifica del comportamento in Safari e nell'app installata resta aperta.
