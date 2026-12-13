# Raccolta di messaggi EDDN per test dei serializer

## Obiettivo

Raccogliere esempi reali dei messaggi ricevuti da EDDN, salvarli in file JSON
e riutilizzarli in seguito per i test di validazione dei serializer.

## Flusso attuale

1. [`eddn.py`](eddai_EliteDangerousApiInterface/eddn.py) inizializza Django e
   avvia `EDDNClient`.
2. [`EDDNClient`](eddai_EliteDangerousApiInterface/ed_dbsync/connectors/eddn/client.py)
   riceve messaggi compressi dal relay, li decomprime, li decodifica come JSON
   e crea `IncomingData(data=dataJson, source="eddn")`.
3. Solo i messaggi provenienti dai software autorizzati vengono inviati al
   task Celery `AnalystTasck`, sulla coda `ed_dbsync`.
4. Il task seleziona l'analyst in base a `$schemaRef`. L'analyst seleziona il
   serializer e gli passa `istance.data["message"]`; poi lo valida e lo salva.

`IncomingData` contiene `guid`, `source` e `data`, ed espone `to_dict()`.
Il payload `data` conserva il messaggio EDDN completo, inclusi `$schemaRef`,
`header` e `message`.

Riferimenti:

- [IncomingData](eddai_EliteDangerousApiInterface/ed_dbsync/dataclass.py)
- [Task analyst](eddai_EliteDangerousApiInterface/ed_dbsync/tasks/analyst.py)
- [BaseDataAnalyst](eddai_EliteDangerousApiInterface/ed_dbsync/analysts/base.py)
- [JournalAnalyst](eddai_EliteDangerousApiInterface/ed_dbsync/analysts/journal/analyst.py)
- [Test dei serializer](eddai_EliteDangerousApiInterface/ed_dbsync/test/test_serializers.py)

## Proposta da approfondire

Creare un comando separato dal servizio di produzione che:

- si collega a EDDN e raccoglie un numero limitato di messaggi;
- salva ogni istanza tramite `IncomingData.to_dict()` in un file JSON;
- organizza gli esempi per schema ed evento, considerando anche le distinzioni
  tra serializer già presenti negli analyst;
- non invia i messaggi a Celery e non li salva nel database;
- permette ai test di leggere `data.message` dal file e passarlo al serializer.

Conservare il messaggio completo aiuta a ricostruire il contesto e a scegliere
il serializer corretto. I test possono poi usare `serializer.is_valid()`, come
quelli esistenti. Alcuni serializer potrebbero comunque richiedere fixture di
database per la validazione.

## Decisioni da prendere prima dell'implementazione

- Raccogliere soltanto i software autorizzati dal servizio oppure tutti i messaggi?
- Quanti esempi salvare per schema, evento o variante di serializer?
- Dove salvare i file e se mantenerli fuori dal repository finché non vengono
  selezionati per i test?
- Come gestire eventuali duplicati e dati identificativi presenti negli header
  prima di condividere gli esempi?
- Quali eventi e casi limite coprire per primi?

## Implementazione disponibile

È disponibile il comando Django di raccolta:

```bash
python manage.py collect_eddn_samples --limit 100 --per-key 10
```

Il comando salva esempi unici sotto
`eddai_EliteDangerousApiInterface/ed_dbsync/testdata/eddn_samples/`, raggruppati
per schema ed evento. Per default raccoglie solo software autorizzati e
anonimizza `uploaderID`. Non invia dati a Celery, non salva nel database e non
avvia test o replay automatici.

Il raccolto può essere selezionato in seguito e trasformato manualmente in dati
di test per i serializer già esistenti.
