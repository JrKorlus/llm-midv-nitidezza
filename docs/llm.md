# `llm.py` — come funziona

Interroga il modello vision in **Ollama locale**: gli passa un'immagine e riceve i 4 campi in JSON,
validati con Pydantic. Gli errori non fermano la run: restano scritti nel risultato.
Usato da `main.py`, a ogni chiamata, dopo `sfoca` e prima di `confronta`.

---

## Diagrammi

### `interroga_llm`: dalla foto alla lettura

```mermaid
flowchart TD
    A["immagine sfocata"] --> B["PNG in memoria<br/>io.BytesIO"]
    B --> C["messaggi: ISTRUZIONI (system)<br/>+ richiesta e immagine (user)"]
    C --> D["client.chat con lo schema JSON<br/>di RispostaDocumento"]
    D -->|eccezione: timeout, server spento| E1["status = llm_error<br/>lettura = None"]
    D --> F{"generazione completa?"}
    F -->|no, troncata| E2["status = validazione_error"]
    F -->|sì| G{"JSON valido per Pydantic?"}
    G -->|no| E2
    G -->|sì| OK["status = ok<br/>lettura = RispostaDocumento"]
```

### Cosa può rispondere il modello per ogni campo

```mermaid
flowchart LR
    A["campo"] --> B["testo<br/>es. 'ALII'"]
    A --> C["null<br/>si astiene"]
    B --> D["confronto.py decide:<br/>corretto o errore"]
    C --> E["astensione"]
```

---

## Costanti

| Nome | Valore | Ruolo |
|---|---|---|
| `OLLAMA_HOST` | `http://localhost:11434` | server Ollama locale |
| `MODELLO` | `qwen3.5:4b` | modello vision (deve essere già scaricato: `ollama pull qwen3.5:4b`) |
| `OPZIONI` | `temperature=0`, `seed=42`, `num_predict=512`, `num_ctx=8192` | risposte il più possibili ripetibili; limite di token in uscita e contesto |
| `ISTRUZIONI` | prompt di sistema | i 4 campi, trascrizione esatta (stesso alfabeto, niente traslitterazione), cognome e nome separati, quale numero leggere, **`null` se il campo non si legge con certezza** |

Il prompt **non contiene mai la risposta giusta** (traccia del project work). È uno solo e non è
versionato: è una scelta dichiarata (il progetto d'esempio del docente versiona i prompt).

---

## `RispostaDocumento` (Pydantic)

```python
class RispostaDocumento(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    surname: str | None      # None = il modello si astiene
    name: str | None
    number: str | None
    birth_date: str | None
```
- `RispostaDocumento.model_json_schema()` è passato a Ollama come `format`: il modello è vincolato
  a produrre un JSON con questi 4 campi (output strutturato).
- `extra="forbid"`: un campo in più rende la risposta non valida; `strict=True`: niente conversioni automatiche.

---

## `interroga_llm(client, immagine)`

| Input → output | `(Client, array (A, L, 3) uint8)` → `dict` |
|---|---|

```
interroga_llm(client, immagine)                          @timer: misura codifica PNG + chiamata
  1. immagine → PNG in memoria (io.BytesIO + plt.imsave)  niente scritture su disco
  2. messaggi: system = ISTRUZIONI, user = "Leggi i quattro campi..." + immagine
  3. client.chat(model, messages, think=False, format=schema JSON, options=OPZIONI)
  4. controlli: generazione completa? (done, done_reason != "length")
  5. RispostaDocumento.model_validate_json(testo)          → lettura
  errori → status e messaggio nel risultato, la run continua
```

Chiavi del dizionario restituito:

| Chiave | Contenuto |
|---|---|
| `status` | `"ok"`, `"llm_error"` (Ollama non ha risposto: timeout, server spento) o `"validazione_error"` (JSON non valido o risposta troncata) |
| `errore` | messaggio dell'eccezione, vuoto se `ok` |
| `lettura` | `RispostaDocumento` oppure `None` se la chiamata è fallita |
| `risposta_grezza` | il testo restituito dal modello |
| `token_input`, `token_output`, `done_reason` | metadati di Ollama |
| `messaggi` | ruolo e testo dei messaggi inviati, senza i byte dell'immagine |

**Nel database oggi finiscono solo `status`, `errore` e `lettura`** (tramite `confronta` e `righe_campi`):
risposta grezza e token restano nel dizionario ma non si salvano.

---

## Note
- `llm_error` è un guasto tecnico (chiamata da escludere dall'analisi); `validazione_error` è un
  **comportamento del modello** (risposta non valida, da contare).
- Il modello gira al 100% sulla GPU (RTX 4090 Laptop, 16 GB): 2-5 s a chiamata; la prima chiamata della
  run è più lenta (~10-13 s) perché carica il modello in memoria.
- La codifica PNG della foto intera (~9 megapixel) pesa qualche secondo ed è compresa in `interroga_llm_s`.

## Legame col corso
Slide sull'invocazione degli LLM: Ollama, output strutturato con Pydantic, errori registrati senza
fermare la run (come `esempio_con_log_tracing.py`), `temperature=0` e `seed`. `io.BytesIO`, `try/except`.
