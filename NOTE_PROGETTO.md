# L’Armadio di Anna · Note del progetto

## Riprendere il lavoro in una nuova sessione

1. Aprire il repository `jraptor96/Armadio-di-Anna` e selezionare il ramo [sviluppo](https://github.com/jraptor96/Armadio-di-Anna/tree/sviluppo). Il ramo `main` serve l’app pubblica e le prove condivise.
2. Leggere [PRODUCT.md](PRODUCT.md) e queste note. Per il design usare [Impeccable](.agents/skills/impeccable/SKILL.md). Chiedere conferma per le decisioni importanti.
3. Controllare la versione in `index.html`. Il motore condiviso è in `motore.js` e la pianificazione dei viaggi in `viaggi.js`. I test in `tests/` usano Playwright con profili temporanei.
4. Conservare il campione originale in `valuta/`. Il generatore `tests/campione.py` riscrive `valuta/look.json` quando viene eseguito come programma. Per confrontare una nuova prova, usare una copia separata.

## Stato alla versione 0.58

| Ambiente | Versione | Contenuto |
| --- | --- | --- |
| Ramo GitHub `sviluppo` | 0.58 · codice `23a45b5` | Motore aggiornato dopo la prova di Anna. Il salvataggio su questo ramo lascia invariata l’app pubblica. |
| [App pubblica](https://jraptor96.github.io/Armadio-di-Anna/) | 0.35 | Prima versione dell’app. |
| [Demo pubblica](https://jraptor96.github.io/Armadio-di-Anna/prova/) | 0.54 | Catalogo dimostrativo di 55 capi. |
| [Prova dei dieci look](https://jraptor96.github.io/Armadio-di-Anna/valuta/) | 0.54 | Campione originale, separato dall’armadio personale. Le risposte restano nel browser e il riepilogo è copiabile. |

La [scheda prodotto](PRODUCT.md) raccoglie i principi e i flussi principali. La [revisione della 0.35](REVISIONE.md) documenta il punto di partenza. I collegamenti pubblici sono rimasti invariati dopo la prova.

## Risposte di Anna alla prova 0.54

**7 «Lo indosserei», 1 «Cambierei qualcosa», 2 «Non fa per me».** Entrambi i rifiuti riguardano l’occasione Elegante. Le ballerine sono piaciute nei look 06 e 10, con temperature miti.

| Look | Occasione | Min–max | Capi | Valutazione |
| --- | --- | --- | --- | --- |
| 01 | Ufficio | 12–19 °C | Camicia bianca, giacca, gonna, décolleté | Lo indosserei |
| 02 | Casual | 20–27 °C | Maglietta a righe, jeans, sneakers | Lo indosserei |
| 03 | Elegante | 16–23 °C | Camicia bianca, pantaloni antracite, ballerine | Non fa per me |
| 04 | Smart casual | 5–12 °C | Marinara, blazer blu, piumino blu, jeans, ballerine | Cambierei qualcosa |
| 05 | Sport | 15–21 °C | T-shirt, leggings neri, sneakers | Lo indosserei |
| 06 | Ufficio | 18–26 °C | Camicia bianca, gonna plissé, ballerine | Lo indosserei |
| 07 | Casual | 6–13 °C | Canotta, maglione, cappotto, jeans dritti, sneakers | Lo indosserei |
| 08 | Elegante | 10–17 °C | Giacca, abito rosa, ballerine | Non fa per me |
| 09 | Sport | 11–18 °C | Canotta sportiva, felpa con zip, shorts da corsa, sneakers | Lo indosserei |
| 10 | Smart casual | 17–24 °C | Maglietta a righe, gonna avorio, ballerine | Lo indosserei |

### Osservazioni di Anna e decisioni

- **03 · Elegante.** Anna vede quei pantaloni antracite più adatti all’ufficio e preferisce il tacco quando si veste elegante. Nel generatore della prova è stata tolta l’occasione Elegante al solo pantalone dimostrativo `demo35`. Nell’armadio personale Anna continua ad assegnare le occasioni a ogni capo.
- **04 · Smart casual.** Anna cambierebbe solo le ballerine perché fa troppo freddo. La scelta concordata è classificarle come estive.
- **08 · Elegante.** La giacca è troppo scura rispetto all’abito rosa. La stessa giacca piace nel look 01. Anna vuole che la regola sul contrasto riguardi esclusivamente gli abiti interi.

## Regole attive in Oggi e Viaggi

### Scarpe e contrasto nella 0.58

- **Tacco.** Il nome è facoltativo. Il motore riconosce indizi come «décolleté», «con tacco» e «senza tacco». Se il nome è ambiguo la scarpa non riceve il vantaggio. In **Scarpe → Preferenze → Tacco** si può scegliere «Dal nome», «Con tacco» o «Senza tacco». La correzione manuale resta valida dopo una rinomina e nel backup. Il vantaggio vale solo quando si richiede **Elegante**. Le altre scarpe restano disponibili.
- **Ballerine.** Il nome suggerisce «Estive» anche per le ballerine già presenti con la vecchia impostazione generica «Tutte». Con meteo automatico e previsioni disponibili servono **minima ≥ 15 °C e massima ≥ 20 °C**, entrambe incluse. In assenza di previsioni il motore usa il mese. Anna può correggere la stagione, anche scegliendo esplicitamente «Tutte», o selezionare le scarpe a mano.
- **Contrasto solo sugli abiti.** Uno strato di maglieria o un soprabito nero o blu perde leggermente priorità su un abito bianco, rosa, beige, azzurro o giallo. La valutazione usa il colore registrato. Due strati scuri contano una volta sola. Top, pantaloni, gonne, scarpe e accessori restano fuori da questa regola. Una coppia amata o una preferenza esplicita a favore dei due colori annulla la penalità.

### Decisioni precedenti da conservare

- «Non abbinare» tra due capi specifici è sempre vincolante. Una coppia di colori segnata «Evita» è esclusa, salvo che Anna abbia salvato proprio quei due capi insieme o li abbia indossati insieme in almeno due date distinte. Pianificare un look non equivale a indossarlo.
- Evitare di riproporre top, abito o maglieria del giorno precedente se esiste un’alternativa adeguata. Pantaloni, gonne, scarpe e soprabiti possono ripetersi. Minima e massima orientano la scelta degli strati, sempre modificabili.
- Cambiando destinazione si ricalcolano le proposte con l’armadio locale. La valigia rimane modificabile, anche per i capi da portare comunque. Per un viaggio confermato, Oggi e Calendario mantengono il piano precedente fino alla nuova conferma. Uscendo prima, l’app chiede se scartare le modifiche.
- Un capo già indossato, salvato, pianificato o associato a un viaggio si archivia. Conserva foto, sede e storico ed esce dalle nuove proposte. Si recupera da **Armadio → Capi archiviati**. Un capo senza riferimenti può essere eliminato.

## Verifica locale della 0.58

Ripetendo i dieci scenari sul catalogo dimostrativo aggiornato, **tutti e sette i look approvati restano disponibili**. Sei compaiono per primi. Il look 06 passa al secondo posto e la prima proposta da ufficio usa i pantaloni antracite.

| Scenario | Nuova proposta del motore |
| --- | --- |
| 03 | Camicia bianca, gonna, décolleté |
| 04 | Abito a pois, blazer blu, cappotto, stivaletti |
| 08 | Tubino nero, giacca, décolleté |

Questi risultati provengono da una simulazione. Anna ha valutato soltanto i look della 0.54. Nel caso 04 il ricalcolo ha cambiato anche altri capi. Per un confronto mirato si può mantenere il look originale sostituendo solo le ballerine con gli stivaletti.

Sono stati verificati il motore condiviso, le soglie meteo, le correzioni manuali, il backup, il funzionamento offline e i flussi principali. Le prove su schermi simulati in Chromium e WebKit lasciano da verificare l’esperienza su telefoni fisici.

**Prossima verifica proposta, da concordare.** Provare nuovi look eleganti e di mezza stagione, includendo uno strato chiaro per l’abito rosa. Nel catalogo della prima prova gli unici strati intermedi eleganti erano la giacca nera e il blazer blu scuro. Conservare separatamente il campione originale per poter confrontare le risposte.
