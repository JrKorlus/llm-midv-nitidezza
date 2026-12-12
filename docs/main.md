# `main.py` — come funziona

Punto d'ingresso dell'esperimento: estrae i documenti, prepara ogni variante d'immagine, interroga
il modello, confronta la risposta con i valori veri e salva tutto in DuckDB.
Si lancia dalla cartella `project_work`, con il venv attivo e Ollama acceso:

```
python codice/main.py
```

Durata misurata: 66-95 s a documento → **70-100 minuti** per i 64 documenti (576 chiamate al modello).

---

## Diagrammi

### La run, dall'inizio alla fine

```mermaid
flowchart TD
    A["avvio: client Ollama, ora d'inizio della run,<br/>connessione a esperimento.duckdb"] --> B["id_chiamata = ultimo già salvato"]
    B --> C{"c'è un altro documento?<br/>estrai_documenti: 64, seed 42"}
    C -->|no| Z["fine: connessione chiusa"]
    C -->|sì| D["valori veri del documento"]
    D --> E{"c'è un'altra fonte?<br/>template, foto, segmentata"}
    E -->|no| S["salva_documento:<br/>9 righe in chiamate, 36 in campi"]
    S --> C
    E -->|sì| F{"c'è un altro σ?<br/>0, 6, 12"}
    F -->|no| E
    F -->|sì| G["una chiamata<br/>(diagramma sotto)"]
    G --> F
```

### Una chiamata (fonte e σ fissati)

```mermaid
flowchart LR
    A["immagine della fonte"] --> B["sfoca<br/>(σ)"]
    B --> C["varianza_laplaciano<br/>nitidezza"]
    B --> D["interroga_llm<br/>risposta JSON"]
    D --> E["confronta<br/>esito per campo"]
    E --> F["raccogli_durate<br/>tempi delle funzioni"]
    C --> G["riga_chiamata + righe_campi<br/>con id_chiamata"]
    F --> G
```

### Da dove arriva ogni cosa (moduli)

```mermaid
flowchart LR
    M["main.py"] --> DS["dataset.py<br/>Documento e immagini"]
    M --> SF["sfocatura.py<br/>sfoca e nitidezza"]
    M --> L["llm.py<br/>chiamata al modello"]
    M --> CF["confronto.py<br/>valori veri ed esiti"]
    M --> CR["cronometro.py<br/>tempi"]
    M --> DB["database.py<br/>tabelle DuckDB"]
    DB --> A["analisi.py<br/>tabelle e grafici"]
```

---

## Sequenza della pipeline

```
main.py
  estrai_documenti()                       64 documenti (8 per tipo, seed 42)
  │   └─ Documento(tipo, numero)           dataset.py   valori veri, doc_quad, segmentazione (se manca il PNG)
  │
  per ogni documento:
  │   valori_veri(documento)               confronto.py i 4 valori veri (cognome spagnolo unito)
  │   per ogni fonte (template, foto, segmentata):     dataset.py  Documento.__iter__ → leggi_immagine
  │       per ogni σ in SIGMI (0, 6, 12):
  │           sfoca(immagine, σ)           sfocatura.py
  │           varianza_laplaciano(sfocata) sfocatura.py indice di nitidezza
  │           interroga_llm(client, sfocata)   llm.py   risposta JSON validata con Pydantic
  │           confronta(veri, lettura)     confronto.py esito per campo
  │           raccogli_durate()            cronometro.py durate misurate da @timer
  │           riga_chiamata / righe_campi  database.py  1 riga per chiamata, 1 per campo
  │   salva_documento(...)                 database.py  quote degli esiti (pandas) → tabelle DuckDB
  │
analisi.py (a parte, dopo la run)          tabelle e grafici dai dati salvati
```

Ogni documento produce **9 chiamate** (3 fonti × 3 σ) e **36 righe di campi** (27 per `lva_passport/92`,
che non ha `number`).

---

## Costanti

| Nome | Valore | Ruolo |
|---|---|---|
| `SIGMI` | `(0, 6, 12)` | deviazioni standard della sfocatura, in pixel; σ = 0 = immagine originale |

Le altre costanti stanno nel modulo che le usa: `DATABASE` in `database.py`, `OLLAMA_HOST` e il modello
in `llm.py`, percorsi e `TIPI` in `dataset.py`.

---

## Funzioni

| Funzione | Cosa fa | Input → output | Note / concetti |
|---|---|---|---|
| `estrai_documenti(n_per_tipo=8, seed=42)` | estrazione casuale senza reinserimento, per tipo | → generatore di `Documento` | `np.random.default_rng(seed).choice(..., replace=False)`; numeri validi da `CONDIZIONI` (riflesso già escluso) con una comprehension a due `for`; `sorted` per l'ordine; **generatore**: ogni documento si crea solo quando il ciclo lo chiede |
| `scegli_documenti(scelti)` | solo i documenti indicati a mano, per le prove | `[("alb_id", 7)]` → generatore | stesso tipo di uscita di `estrai_documenti`: si scambiano senza cambiare il ciclo |
| `tipologia_foto_automatiche(documento)` | tutte e 3 le fonti | → generatore di `(fonte, immagine)` | `yield from documento` usa `Documento.__iter__` |
| `scegli_tipologia_foto(documento, scelte)` | solo le fonti indicate | `["foto"]` → generatore | le fonti non scelte non vengono nemmeno lette |

### Il blocco `if __name__ == "__main__":`
1. `Client(host=OLLAMA_HOST, timeout=180)`: un solo client per tutta la run.
2. `inizio_esecuzione = datetime.now()`: identifica la run, uguale in tutte le sue righe.
3. `with duckdb.connect(DATABASE)`: una connessione per tutta la run, chiusa anche se la run si interrompe.
4. `id_chiamata = ultimo_id_chiamata(connessione)`: la numerazione continua dalle run precedenti.
5. Tre cicli annidati (documento → fonte → σ); a ogni chiamata si raccolgono le durate e si
   preparano le righe.
6. `salva_documento` **alla fine di ogni documento**: se la run si ferma, si perde solo il documento in corso.

---

## Note
- **Pipeline lazy**: documenti e immagini sono prodotti da generatori; in memoria c'è un documento
  e una fonte alla volta (le foto sono ~9 megapixel).
- Le **immagini sfocate non si salvano**: si ricalcolano dalla fonte e da σ.
- Le **segmentate si salvano** in `dati/processed/segmentate/` (cache su disco): una run successiva
  non le rifà, e quindi non ne misura il tempo (`segmenta_s` resta vuoto). Per misurarle tutte,
  cancellare i PNG prima della run.
- Non c'è ancora una **ripresa automatica**: una run interrotta e rilanciata riparte dal primo documento
  (con una nuova `esecuzione`).
- `print` a ogni chiamata mostra l'avanzamento: tipo, numero, fonte, σ, nitidezza, status ed esiti.

## Legame col corso
Generatori e `yield from` (Modulo 1), `np.random.default_rng` (Modulo 2, NumPy), comprehension annidata,
`with` per le risorse, `if __name__ == "__main__"`.
