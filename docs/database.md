# `database.py` — come funziona

Trasforma le righe preparate dal main in **DataFrame pandas** e le salva in **DuckDB**
(`dati/processed/esperimento.duckdb`), un documento alla volta. Calcola anche, con pandas, le quote
degli esiti di ogni chiamata.
Usato da `main.py`: `ultimo_id_chiamata` all'inizio, `riga_chiamata` e `righe_campi` a ogni chiamata,
`salva_documento` alla fine di ogni documento. Letto da `analisi.py`.

---

## Diagrammi

### Le due tabelle e il loro collegamento

```mermaid
erDiagram
    CHIAMATE ||--|{ CAMPI : "id_chiamata"
    CHIAMATE {
        int id_chiamata PK
        timestamp esecuzione
        string tipo
        int numero
        string condizione
        string fonte
        float sigma
        float nitidezza
        string status
        string errore
        float tempi_s "6 colonne"
        float quote "3 colonne"
    }
    CAMPI {
        int id_chiamata FK
        string campo
        string valore_vero
        string valore_letto
        string esito
    }
```

### Dal main al database, per ogni documento

```mermaid
flowchart TD
    A["9 dizionari di chiamate<br/>36 dizionari di campi"] --> B["salva_documento"]
    B --> C["DataFrame pandas"]
    C --> D["aggiungi_quote:<br/>crosstab dei campi per chiamata ed esito<br/>→ merge in chiamate"]
    D --> E{"la tabella esiste?"}
    E -->|no| F["CREATE TABLE ... WHERE false<br/>struttura senza righe"]
    E -->|sì| G["INSERT ... BY NAME"]
    F --> G
```

---

## Le tabelle

Due tabelle, una per ogni "cosa" che succede, con una riga per ogni volta che succede.
Si collegano con `id_chiamata`.

```
chiamate (1 riga per chiamata al modello)  ──id_chiamata──<  campi (1 riga per campo letto)
576 righe nella run completa                                 2295 righe (576 × 4 − 9 number mancanti)
```

### `chiamate`

| Gruppo | Colonne |
|---|---|
| identità | `id_chiamata` (progressivo, continua tra le run), `esecuzione` (data e ora d'inizio della run) |
| documento | `tipo`, `numero`, `condizione` (di scatto) |
| variante | `fonte` (`template` / `foto` / `segmentata`), `sigma`, `nitidezza` |
| esito della chiamata | `status` (`ok` / `llm_error` / `validazione_error`), `errore` (messaggio) |
| tempi in secondi | `leggi_immagine_s`, `segmenta_s`, `interroga_llm_s`, `confronta_s`, `sfoca_s`, `varianza_laplaciano_s` (vedi `cronometro.md`) |
| quote degli esiti (%) | `quota_corretto`, `quota_astensione`, `quota_errore` (NULL se la chiamata è fallita) |

### `campi`

| Colonna | Contenuto |
|---|---|
| `id_chiamata` | la chiamata da cui viene il campo |
| `campo` | `surname`, `name`, `number`, `birth_date` |
| `valore_vero`, `valore_letto` | dal template / dalla risposta (NULL se astensione o chiamata fallita) |
| `esito` | `corretto` / `astensione` / `errore` (NULL se la chiamata è fallita) |

Per avere fonte, σ e nitidezza di ogni campo: `SELECT * FROM campi JOIN chiamate USING (id_chiamata)`.

---

## Funzioni

| Funzione | Cosa fa | Input → output | Note / concetti |
|---|---|---|---|
| `ultimo_id_chiamata(connessione)` | il numero più alto già usato | → `int` (0 se la tabella non esiste) | `duckdb_tables()` per sapere se la tabella c'è; `COALESCE(MAX(...), 0)` |
| `riga_chiamata(id, esecuzione, documento, fonte, sigma, nitidezza, risultato, tempi)` | la riga di una chiamata | → `dict` | `riga.update(tempi)` aggiunge le colonne `*_s` |
| `righe_campi(id, veri, lettura, esiti)` | le righe dei campi di una chiamata | → `list[dict]` (4, o 3) | anche se la chiamata è fallita (valore ed esito vuoti); `getattr` |
| `aggiungi_quote(chiamate, campi)` | aggiunge a ogni chiamata la quota (%) di ogni esito | 2 DataFrame → DataFrame | `pd.crosstab(..., normalize="index")`, `reindex` (sempre 3 colonne), `add_prefix`, `merge(how="left")` |
| `salva_documento(connessione, chiamate, campi)` | DataFrame + quote → le due tabelle | → nulla | chiamata una volta per documento |
| `salva_tabella(connessione, nome, tabella)` | un DataFrame in una tabella DuckDB | → nulla | la prima volta `CREATE TABLE IF NOT EXISTS ... AS SELECT * FROM tabella WHERE false` (struttura senza righe); poi `INSERT ... BY NAME` |

---

## Note
- **DataFrame → DuckDB senza `register`**: nell'SQL `FROM tabella` indica la variabile pandas `tabella`
  (replacement scan di DuckDB). Per questo la variabile non deve avere il nome di una tabella del DB:
  il nome della tabella vincerebbe.
- **`BY NAME`**: le colonne si abbinano per nome e non per posizione (l'ordine delle colonne dei tempi
  dipende dall'ordine di import dei moduli).
- Il **nome della tabella** è in un'f-string perché in SQL non può essere un parametro `?`;
  arriva solo dal codice (`"chiamate"`, `"campi"`), mai da fuori.
- Le quote sono **ricavabili** da `campi` con un `GROUP BY`: salvarle in `chiamate` è una piccola
  ripetizione voluta, comoda per l'analisi per chiamata (nitidezza contro errore).
- Il DB si apre in scrittura dal main per tutta la run: mentre gira, `analisi.py` non può aprirlo.

## Legame col corso
pandas (Modulo 2): DataFrame da lista di dizionari, `crosstab`, `reindex`, `merge`; DuckDB e SQL
(`CREATE TABLE AS`, `INSERT`, `COALESCE`, `MAX`, `JOIN`); DuckDB al posto dei CSV del progetto d'esempio
è una scelta dichiarata.
