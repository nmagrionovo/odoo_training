# Presales per Odoo 19.0

L’addon `presale` dipende direttamente da `sale` e `mail`. La prevendita ha testata e righe proprie. Con **Validate** genera un preventivo Vendite in bozza, registra il collegamento al documento di origine e accoda la notifica al creatore.

## Decisioni del pilota

- `ir.sequence` assegna un numero globale `PS` con almeno tre cifre. La sequenza standard può lasciare salti dopo annullamenti di transazione. La numerazione e il cron sono dati `noupdate`, così un aggiornamento dell’addon conserva le impostazioni operative.
- Le righe usano l’unità di misura predefinita del prodotto. Il prezzo unitario è copiato come valore numerico nella valuta del preventivo, determinata dal listino standard. Zero è un prezzo valido. L’ordine appartiene alla società della prevendita e viene assegnato al validatore.
- Il lock ORM sulla testata precede la creazione del preventivo. Una seconda richiesta già concorrente riceve l’errore standard di lock. Una nuova richiesta su una prevendita già confermata termina senza effetti. Il vincolo univoco su `sale.order.presale_id` protegge il collegamento anche a livello di database. Odoo gestisce la transazione che comprende preventivo, cambio di stato e inserimento in coda.
- Il destinatario è l’indirizzo del `create_uid`. Se manca o non è valido, Odoo mostra un errore e la prevendita resta in bozza. Il template viene accodato con `force_send=False` e l’indirizzo del creatore come unico destinatario.
- Il cron archivia le sole confermate attive con `active=False` e lascia intatto il preventivo. Il filtro **Archived** rende la testata nuovamente consultabile. Il cron è pianificato alle **00:00 UTC**, usa l’utente tecnico `base.user_root` per coprire tutte le società e presuppone che il suo fuso sia UTC o vuoto. In `Europe/Rome` la scadenza corrisponde alle 01:00 con ora solare e alle 02:00 con ora legale. Il server può eseguire il job dopo la scadenza in funzione della disponibilità dei worker.
- **Presale users** abilita menu e modelli nelle società consentite. Per convalidare, assegnare separatamente almeno **Vendite → Utente: solo documenti propri** (`sales_team.group_sale_salesman`). Il gruppo è sufficiente nelle regole Vendite standard perché il validatore è il commerciale dell’ordine creato. Il riferimento Presale nella form Vendite è visibile agli stessi membri. Le due varianti normali di **Send** mantengono le proprie condizioni dinamiche e richiedono il gruppo. La pro forma e gli altri canali continuano a seguire le regole standard.

## Convenzioni Odoo riutilizzabili

- Accertare versione, percorsi effettivi e addon installati prima di scegliere un punto di estensione. Usare `_inherit` e XPath sugli ID tecnici delle viste standard esaminate.
- Usare manifest con dipendenze dirette, `@api.model_create_multi`, `fields` e `Command.create` per righe relazionali. Lasciare la transazione alle entry point Odoo. Dichiarare `description` nel manifest se il README operativo è in Markdown, perché il fallback della scheda App interpreta la descrizione come reStructuredText.
- Applicare ACL e regole record sui modelli. Usare `groups` nelle viste per la presentazione e verificare separatamente il metodo pubblico richiamato da un pulsante.
- Collaudare dal registry Odoo con `TransactionCase`, `Form`, viste risolte per utente e più cursori PostgreSQL quando il comportamento dipende dalla concorrenza. Usare `mail.template` con invio differito se la notifica fa parte della transazione.

## Collaudo riproducibile

Usare una configurazione dedicata, un database PostgreSQL isolato e una directory dati separata. Includere il percorso `community/addons` e la radice `training` in `addons_path`. Nei comandi seguenti, `presale-test.conf` punta alla sola istanza PostgreSQL di prova. `--test-tags` avvia il servizio HTTP di test, qui limitato al loopback e a una porta dedicata.

```sh
python /percorso/community/odoo-bin -c presale-test.conf -d presale_test \
  --without-demo=True --http-interface=127.0.0.1 --http-port=18069 \
  --max-cron-threads=0 --stop-after-init \
  --test-tags=/presale -i presale
python /percorso/community/odoo-bin -c presale-test.conf -d presale_test \
  --without-demo=True --http-interface=127.0.0.1 --http-port=18069 \
  --max-cron-threads=0 --stop-after-init \
  --test-tags=/presale -u presale
```

1. Su un DB nuovo, installato senza consumare numeri con i test, creare due prevendite e verificare `PS001` e `PS002`. Controllare numero, cliente, stato e righe in form. La lista ha solo numero e cliente.
2. Eseguire i test con un creatore Presales, un validatore Presales con Vendite e un utente Vendite senza Presales. Verificare accesso al menu e ai modelli, convalida senza righe, prezzo base e prezzo zero, destinatario, oggetto e corpo della mail e un solo preventivo in bozza. Gli utenti di test hanno indirizzi `.invalid` e l’invito automatico disabilitato.
3. Da due sessioni Odoo shell sul DB isolato, chiamare `action_validate()` sulla stessa testata con il validatore. Tenere aperta la prima transazione durante la chiamata nella seconda. La seconda riceve `LockError`. Chiudere la prima con commit nella shell di prova e riprovare con un cursore nuovo. Deve risultare un solo ordine collegato e una sola mail `outgoing`.
4. Con i worker della posta fermi, eseguire dal pannello tecnico la sola azione **Presales: Archive confirmed orders (00:00 UTC)** su un insieme con bozze e confermate. Verificare che il filtro **Archived** mostri le confermate archiviate e che i preventivi restino in bozza. Per provare anche il ripianificatore in una shell di test, impostare `nextcall` alle `00:00 UTC` del 29 marzo e del 25 ottobre 2026. Per ciascuna data eseguire `_process_jobs_loop` con il solo ID del cron e il tempo del cursore simulato pari a `nextcall`. Verificare `nextcall` alle `00:00 UTC` del giorno seguente.
5. Aprire il preventivo con i due utenti Vendite e confrontare il pulsante **Send** in bozza e negli stati inviato/confermato. Dare a entrambi il gruppo pro forma, se si vuole verificare anche la sua visibilità nelle stesse condizioni standard. Controllare la posizione del riferimento Presale sopra la data con l’utente autorizzato.

## Riscontri e punti da validare prima di aggiornare la skill

- Installazione pulita e aggiornamento eseguiti con Python 3.12.10, PostgreSQL 17 isolato e `C:\Repos\Odoo19-WSL\community\odoo-bin` 19.0. Entrambi hanno superato i nove test dell’addon. Un’installazione separata priva di dati demo ha generato `PS001` e `PS002` ai primi due inserimenti. Form e lista sono state verificate attraverso `Form` e le architetture delle viste risolte, senza sessione browser.
- Il test `Form` ha rilevato che il campo numero, obbligatorio e in sola lettura, richiedeva un valore iniziale prima del primo salvataggio. La form mostra `New` fino al salvataggio, quando `create()` assegna il numero effettivo.
- In shell, due transazioni sovrapposte hanno prodotto un solo preventivo e una sola mail anche dopo il retry. Un errore simulato della coda ha fatto annullare la transazione. Il motore del cron ha archiviato la confermata e ripianificato correttamente a mezzanotte UTC nei due cambi d’ora simulati.
- Prima di generalizzare, verificare gli XPath sulla combinazione di addon in uso, le regole Vendite effettive e gli eventuali override di prezzo o unità di misura. Per i cron verificare fuso funzionale, utente tecnico, volume e worker dell’ambiente di destinazione. La pianificazione del servizio WSL del corso e la composizione delle sue viste Enterprise restano da verificare.
- Il repository non adotta il Project Change Tracking. Non è presente `docs/changes/README.md`.
