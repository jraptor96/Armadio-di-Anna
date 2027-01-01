# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Anna è la destinataria principale. Potrà condividere l’app con singole persone interessate. Non è prevista una distribuzione commerciale su larga scala.

## Product Purpose

L’Armadio di Anna permette di catalogare i capi, decidere cosa indossare ogni giorno, ricordare gli outfit nel calendario e preparare con semplicità i viaggi.

## Positioning

Il criterio di successo è la qualità delle combinazioni per Anna. Tra le proposte adatte al meteo e all’occasione, contano soprattutto l’armonia dei capi e lo stile personale. In viaggio Anna vuole combinare ciò che porta con ciò che trova a destinazione, senza un obiettivo di minimizzazione del bagaglio.

## Operating Context

L’app è una PWA installabile dalla schermata Home, senza abbonamento sviluppatore. Il riferimento per le proporzioni è l’iPhone 14 standard, 390 × 844 punti. L’interfaccia si adatta a iPhone e Android, in verticale e in orizzontale, tenendo conto di margini di sicurezza, barre del browser e tastiera.

I dati restano sul dispositivo. Il trasferimento a un altro telefono avviene tramite esportazione e importazione di un backup. L’uso quotidiano deve rimanere possibile offline e senza modelli AI a pagamento. Gemini è un passaggio esterno facoltativo per preparare le foto da catalogo.

## Capabilities and Constraints

- **Oggi** mostra l’outfit completo e permette di sostituire i singoli capi. Abito e top con pantaloni o gonna partecipano alla stessa ricerca, senza modalità separate o alternanza fissa. Maglieria e soprabiti sono strati distinti. Dopo «Lo metto» Anna può aggiungere gli accessori o saltare il passaggio.
- **Calendario** distingue i piani dagli outfit indossati. Il piano della giornata appare subito in Oggi con l’indicazione «Pianificato». Anna lo registra con «Lo metto».
- **Armadio** offre ripiani per categoria, ricerca, filtri per occasione e sede, outfit salvati e recupero dei capi archiviati. Il nome è visibile e facoltativo. Chi usa Gemini prepara prima la foto e importa nell’app il risultato. Il prompt richiede la coppia di scarpe in vista di tre quarti.
- **Viaggi** combina i capi di partenza e quelli dell’armadio a destinazione. La lista distingue cosa portare da cosa è già sul posto. Con «Concludi viaggio» Anna sceglie quali capi lasciare e quali riportare. «Conferma rientro» aggiorna le sedi.

## Product Principles

- Dare precedenza ai gusti di Anna e chiedere conferma per le scelte importanti.
- Usare uno stile editoriale, lineare e pulito. Dare spazio alle foto e rendere immediato il cambio dei capi.
- Mantenere il caricamento rapido, senza sottotipi obbligatori. Rendere correggibili i suggerimenti automatici.
- Distinguere le scelte pianificate da ciò che Anna ha indossato. Conservare foto e storico quando un capo viene archiviato.
- Rispettare disponibilità, occasioni e abbinamenti esclusi anche in viaggio.

Le [note del progetto](NOTE_PROGETTO.md) raccolgono le decisioni sul motore, i risultati della prova di Anna e lo stato delle versioni.
