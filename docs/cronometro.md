# `cronometro.py` — come funziona

Misura i tempi della pipeline con **un solo metodo**, il decoratore `@timer`, e li consegna al main
perché finiscano nella riga della chiamata giusta (colonne `*_s` della tabella `chiamate`).

---

## Diagrammi

### I due passi nel tempo, durante una chiamata

```mermaid
sequenceDiagram
    participant M as main.py
    participant F as funzione con @timer
    participant R as REGISTRO
    M->>F: sfoca(immagine, σ)
    F->>R: annota ("sfoca", 1.69)
    M->>F: varianza_laplaciano, interroga_llm, confronta
    F->>R: annota le loro durate
    M->>R: raccogli_durate()
    R-->>M: {"sfoca_s": 1.69, ..., "segmenta_s": NaN}
    Note over R: REGISTRO svuotato:<br/>la chiamata dopo riparte da zero
```

### Cosa fa il decoratore

```mermaid
flowchart TD
    A["Python legge @timer sopra def sfoca"] --> B["il nome 'sfoca' entra in CRONOMETRATE<br/>(una volta sola, all'import)"]
    C["qualcuno chiama sfoca(...)"] --> D["wrapper: parte il cronometro"]
    D --> E["esegue la vera sfoca"]
    E --> F["annota (nome, durata) in REGISTRO"]
    F --> G["restituisce il risultato invariato"]
```

---

## I due passi: misurare e assegnare

```
@timer (dentro ogni funzione misurata)          raccogli_durate() (nel main, a fine chiamata)
  MISURA: cronometra la funzione                  ASSEGNA: prende le durate annotate,
  e annota (nome, durata) in REGISTRO             le restituisce come colonne e svuota REGISTRO
```

Servono due passi perché il decoratore sa **quanto** è durata una funzione ma non **a quale chiamata
al modello** appartiene: quel confine lo conosce solo il main, che vede il ciclo su fonti e σ.

---

## Oggetti

| Nome | Cosa contiene | Quando si riempie |
|---|---|---|
| `CRONOMETRATE` | i nomi delle funzioni decorate: `leggi_immagine`, `segmenta`, `interroga_llm`, `confronta`, `sfoca`, `varianza_laplaciano` | una volta, all'import dei moduli (quando Python legge `@timer`) |
| `REGISTRO` | lista di `(funzione, durata_s)` | a ogni chiamata di una funzione decorata; si svuota a ogni `raccogli_durate` |

| Funzione | Cosa fa | Input → output | Note / concetti |
|---|---|---|---|
| `timer(func)` | decoratore: aggiunge il nome a `CRONOMETRATE`, poi a ogni chiamata misura la durata con `perf_counter` e la annota in `REGISTRO` | funzione → funzione con la stessa firma | `functools.wraps` (nome e docstring originali), closure, `*args/**kwargs`, `TypeVar F` |
| `raccogli_durate()` | le durate dall'ultima raccolta, una chiave per funzione cronometrata | → `{"sfoca_s": 1.69, "interroga_llm_s": 2.35, "segmenta_s": nan, ...}` | `dict(REGISTRO)`: se una funzione compare due volte vale l'ultima; NaN per le funzioni non chiamate, così le colonne sono sempre le stesse |

---

## Dove finisce ogni durata

| Colonna | Piena in | Perché |
|---|---|---|
| `sfoca_s`, `varianza_laplaciano_s`, `interroga_llm_s`, `confronta_s` | ogni chiamata | avvengono una volta per chiamata |
| `leggi_immagine_s` | prima chiamata di ogni fonte (σ = 0) | l'immagine si legge una volta e serve ai 3 σ |
| `segmenta_s` | prima chiamata del documento, **solo se il PNG non esisteva** | la segmentazione avviene alla creazione del `Documento` |

Le altre righe valgono NULL: così `SUM` e `AVG` in SQL e pandas contano ogni operazione **una volta sola**
(le funzioni di aggregazione ignorano i NULL) e `COUNT(segmenta_s)` dice quante segmentazioni sono state fatte.

**Lettura annidata**: `segmenta` legge la foto al suo interno (`leggi_immagine("foto")`); quella durata è
già compresa in `segmenta_s` e viene sostituita dalla lettura della prima fonte (vale l'ultima).

---

## Legame col corso
Il `timer` del Modulo 1 (decoratori, slide 54-56) con `functools.wraps`, `time.perf_counter`, closure e
`*args/**kwargs`; in più un **decoratore di registrazione** (`CRONOMETRATE.append` alla definizione della
funzione). È l'equivalente del tracing del progetto d'esempio (`millisecondi(inizio)`), ma i tempi sono in secondi.
