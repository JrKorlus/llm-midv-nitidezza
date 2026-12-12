# `confronto.py` — come funziona

Confronta la risposta del modello con i valori veri del documento e assegna un **esito** a ogni campo:
`corretto`, `astensione` o `errore`.
Usato da `main.py`: `valori_veri` una volta per documento, `confronta` a ogni chiamata dopo `interroga_llm`.

---

## Diagrammi

### `esito`: come si decide l'esito di un campo

```mermaid
flowchart TD
    A["valore vero, valore letto"] --> B{"letto è None, vuoto<br/>o la parola 'null'?"}
    B -->|sì| AS["astensione"]
    B -->|no| C["normalizza entrambi:<br/>maiuscole, senza accenti,<br/>solo lettere e cifre"]
    C --> D{"uguali?"}
    D -->|sì| CO["corretto"]
    D -->|no| ER["errore"]
```

### `confronta`: tutti i campi di una risposta

```mermaid
flowchart LR
    A["lettura del modello"] --> B{"la chiamata<br/>è riuscita?"}
    B -->|no, lettura None| V["nessun esito: {}"]
    B -->|sì| C["per ogni campo con un valore vero:<br/>esito(vero, getattr(lettura, campo))"]
    C --> D["{surname: corretto, name: errore, ...}"]
```

### `valori_veri`: da dove vengono i valori veri

```mermaid
flowchart LR
    A["Documento.datidocumento"] --> B{"c'è un secondo cognome?<br/>(esp_id)"}
    B -->|sì| C["surname = primo + ' ' + secondo"]
    B -->|no| D["surname"]
    C --> E["togli i campi senza valore<br/>(number di lva_passport/92)"]
    D --> E
```

---

## Costanti

| Nome | Valore | Ruolo |
|---|---|---|
| `ESITI` | `("corretto", "astensione", "errore")` | i valori possibili di `esito`; usato da `database.py` (quote) e `analisi.py` (ordine e colori) |

---

## Funzioni

| Funzione | Cosa fa | Input → output | Note / concetti |
|---|---|---|---|
| `valori_veri(documento)` | i valori veri con gli stessi nomi dei campi della risposta | `Documento` → `{"surname": "Alii", "name": "Afrodita", "number": "652529902", "birth_date": "26-02-1991"}` | per `esp_id` unisce i due cognomi (`"CALERO CONDE"`); toglie i campi senza valore (`number` di `lva_passport/92`) con una dict comprehension |
| `normalizza(valore)` | forma confrontabile di un valore | `"15.03.1983"` → `"15031983"`, `"Çelik"` → `"CELIK"` | maiuscole; `unicodedata.normalize("NFD")` separa lettera e accento; `filter(str.isalnum, ...)` tiene solo lettere e cifre (via accenti, spazi, punteggiatura) |
| `esito(valore_vero, valore_letto)` | l'esito di un campo | `("Alii", None)` → `"astensione"`, `("Alii", "ALII")` → `"corretto"`, `("Alii", "ALL")` → `"errore"` | astensione = `None`, stringa vuota o la parola `"null"` scritta come testo; funzione pura, facile da testare |
| `confronta(veri, lettura)` | gli esiti di tutti i campi di una risposta | → `{"surname": "corretto", ...}`; `{}` se `lettura` è `None` | `@timer`; `getattr(lettura, campo)` legge l'attributo con il nome in una stringa |

---

## Note
- Il confronto è **esatto dopo la normalizzazione**: una lettura che differisce solo per accenti,
  maiuscole o separatori conta come corretta; "ALL" per "Alii" è un errore come un nome inventato.
- La Ə azera non si scompone con NFD: resta una lettera a sé.
- Una chiamata fallita (`lettura = None`) non ha esiti: in `campi` l'esito resta vuoto (NULL).

## Legame col corso
Funzioni pure, `filter` e `str.isalnum` (programmazione funzionale, Modulo 1), dict comprehension,
`getattr`, type hints (`str | None`), decoratore `@timer`.
