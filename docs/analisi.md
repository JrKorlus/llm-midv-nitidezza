# `analisi.py` — come funziona

Legge i risultati salvati in DuckDB e risponde alle domande del progetto con **tabelle pandas** e
**grafici matplotlib** (PNG in `risultati/grafici/`). Non modifica il database (lo apre in sola lettura).
Si lancia **dopo** la run, dalla cartella `project_work`:

```
python codice/analisi.py
```

Modello di riferimento: `analisi_csv.py` del progetto d'esempio del docente (stessi strumenti:
`groupby`, `crosstab`, `plot.bar`, `PercentFormatter`, `savefig` + `plt.close`), organizzato in funzioni
per poterle riusare con raggruppamenti diversi e testarle con pytest.

> **Stato**: completo per le domande 0, 1, 2, 3 e 6. Provato sul database di prova da 5 documenti;
> da rilanciare sui dati veri dopo la run completa.

---

## Diagrammi

### Dal database ai grafici

```mermaid
flowchart TD
    DB["esperimento.duckdb<br/>(sola lettura)"] --> C["carica: run più recente"]
    C --> CH["chiamate<br/>1 riga per immagine"]
    C --> CA["campi + colonne della chiamata<br/>1 riga per campo"]
    CH --> Q0["0. controllo della run<br/>status per fonte"]
    CA --> Q1["1. esiti per fonte e σ"]
    CA --> Q2["2. il modello sa di non sapere?<br/>per fascia di nitidezza"]
    CH --> Q3["3. il ritaglio aiuta?<br/>foto vs segmentata, stesso documento"]
    CH --> Q6["6. dove va il tempo?<br/>colonne *_s"]
    Q1 --> P["PNG in risultati/grafici/"]
    Q2 --> P
    Q3 --> P
    Q6 --> P
```

### Le metriche epistemiche (domanda 2)

```mermaid
flowchart LR
    A["campi di un gruppo"] --> B["corretti"]
    A --> C["astensioni"]
    A --> D["errori"]
    C --> E["astensioni sui fallimenti =<br/>astensioni / (astensioni + errori)<br/>quando non legge, lo ammette?"]
    D --> E
    B --> F["accuratezza quando risponde =<br/>corretti / (corretti + errori)"]
    D --> F
```

---

## Le domande, nell'ordine

| # | Domanda | Tabella (pandas) | Grafico | Stato |
|---|---|---|---|---|
| 0 | la run è andata bene? (chiamate per status, documenti, campi) | `controllo_run` | — | ✅ |
| 1 | quanto degrada la lettura al crescere di σ, per fonte? | `tabella_esiti(campi, ["fonte", "sigma"])` | `grafico_esiti_sigma` → `esiti_sigma.png` | ✅ |
| 1b | quale campo è più fragile? | `tabella_esiti(campi, ["campo"])` | — | ✅ |
| 2 | il modello sa di non sapere? (astensioni sui fallimenti, accuratezza quando risponde) | `metriche_epistemiche(campi, ["fonte", "sigma"])` | `grafico_epistemico` → `epistemico.png` (per fascia di nitidezza) | ✅ |
| 3 | il ritaglio aiuta? (foto → segmentata, stesso documento e stesso σ) | `confronto_appaiato` | `grafico_ritaglio` → `ritaglio.png` | ✅ |
| 6 | dove va il tempo della pipeline? | `tabella_tempi` | `grafico_tempi` → `tempi.png` | ✅ |

Il `__main__` stampa le tabelle nell'ordine delle domande e salva i 4 PNG.

---

## Costanti

| Nome | Valore | Ruolo |
|---|---|---|
| `CARTELLA_GRAFICI` | `risultati/grafici` | dove si salvano i PNG (creata dal `__main__`) |
| `COLORI_ESITI` | corretto verde, astensione grigio, errore rosso | stessi colori in tutti i grafici |
| `FONTI` | `["template", "segmentata", "foto"]` | ordine delle fonti nei grafici, dalla migliore alla peggiore |

---

## Funzioni

| Funzione | Cosa fa | Input → output | Note / concetti |
|---|---|---|---|
| `carica(percorso_db, esecuzione=None)` | le righe di una run | → `(chiamate, campi)`: una riga per chiamata / una per campo con le colonne della sua chiamata | `duckdb.connect(read_only=True)`; senza `esecuzione` la più recente (`MAX`); query parametrizzate con `?`; `JOIN ... USING (id_chiamata)`; `.df()`; tuple unpacking |
| `tabella_esiti(campi, per)` | quota (%) di ogni esito per gruppo, più il numero di campi | `per=["fonte", "sigma"]`, `["campo"]`, `["condizione"]`… → DataFrame | `groupby(lista)`, `value_counts(normalize=True)`, `unstack`, `reindex`; le chiamate fallite (esito NULL) sono escluse |
| `grafico_esiti_sigma(campi, percorso_png)` | un pannello per fonte (template → segmentata → foto, dalla migliore alla peggiore), barre impilate dei 3 esiti per σ | → PNG | `plt.subplots(1, 3, sharey=True)`, `zip`, `.loc` su indice a due livelli, `plot.bar(stacked=True)`, `PercentFormatter`, una legenda per tutta la figura |
| `salva_grafico(fig, percorso_png)` | salva il PNG e chiude la figura | → PNG | `savefig(bbox_inches="tight")` include la legenda fuori dagli assi; `plt.close` libera la memoria |
| `controllo_run(chiamate, campi)` | stampa documenti, chiamate e campi; chiamate per fonte e status | → DataFrame | `drop_duplicates`, `pd.crosstab(margins=True)` |
| `metriche_epistemiche(campi, per)` | astensioni sui fallimenti e accuratezza quando risponde (%), più il numero di campi | `per=["fonte", "sigma"]`, `["fascia"]`… → DataFrame | conteggi con `value_counts` + `unstack` + `reindex`, poi operazioni vettoriali tra colonne; 0/0 dà NaN (nessun fallimento: la metrica non ha senso) |
| `grafico_epistemico(campi, percorso_png, fasce=5)` | le due metriche per fascia di nitidezza | → PNG | `pd.qcut` (fasce con lo stesso numero di campi), `assign`, `groupby(observed=True)`; asse x = nitidezza media della fascia |
| `confronto_appaiato(chiamate)` | per σ: corretti medi (%) di foto e segmentata e numero di documenti in cui la segmentata migliora, resta uguale o peggiora | → DataFrame | `pivot_table` (una riga per documento e σ, una colonna per fonte), differenza tra colonne, `groupby` su un livello dell'indice, somma di booleani = conteggio |
| `grafico_ritaglio(chiamate, percorso_png)` | quota di documenti che migliorano / restano uguali / peggiorano con il ritaglio, per σ | → PNG | `div(..., axis=0)` per normalizzare ogni riga, barre impilate |
| `tabella_tempi(chiamate)` | secondi per documento, per fonte e fase, più il totale | → DataFrame | colonne `*_s` scelte con una comprehension; `sum` salta i NaN (fasi fatte una volta sola); la segmentazione è attribuita alla fonte segmentata |
| `grafico_tempi(chiamate, percorso_png)` | barre orizzontali impilate dei tempi | → PNG | `plot.barh(stacked=True)`, `removesuffix`, `invert_yaxis` |

---

## Come leggere i risultati
- **Il σ va letto dentro ogni fonte**: le fonti hanno risoluzioni diverse, quindi lo stesso σ le sfoca
  in modo diverso. Tra fonti si confronta l'**indice di nitidezza**.
- Guardare sempre la colonna **`campi`** di `tabella_esiti`: i gruppi piccoli (per tipo, per condizione)
  danno percentuali poco stabili.
- **Confronto appaiato** (domanda 3): si confronta lo stesso documento allo stesso σ, quindi
  le differenze tra documenti (tipo, condizione di scatto) non entrano nel confronto. Lo stesso σ però
  sfoca meno la segmentata (documento più grande in pixel): parte del vantaggio viene da lì.
- **Tempi** (domanda 6): sono secondi per documento, sommati sui 3 σ; la lettura del file e la
  segmentazione si fanno una volta sola, quindi compaiono una volta.
- Le metriche della domanda 2 separano la **capacità visiva** (legge giusto?) dalla **capacità
  epistemica** (quando non legge, si astiene o inventa?).

## Legame col corso
pandas avanzato (Modulo 2): `groupby`, `value_counts`, `unstack`, `reindex`, `crosstab`, `pivot_table`, `qcut`,
`assign`, `div(axis=0)`; matplotlib: `subplots`, barre impilate verticali e orizzontali, linee, formattatori degli
assi; SQL e DuckDB per la lettura. La prima versione della domanda 2 (`grafico_nitidezza`, con la correlazione di
Spearman) è stata sostituita da `grafico_epistemico`, che risponde direttamente alla domanda di ricerca.
