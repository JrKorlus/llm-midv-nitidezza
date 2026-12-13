<div align="center">
  <img src="docs/img/sigillo_unisa.png" alt="Sigillo dell'Università degli Studi di Salerno" height="70" />
  &nbsp;&nbsp;&nbsp;
  <img src="docs/img/logo_disa_mis.png#gh-light-mode-only" alt="Logo del DISA-MIS" height="70" />
  <img src="docs/img/logo_disa_mis_scuro.png#gh-dark-mode-only" alt="Logo del DISA-MIS" height="70" />
  <h1>Valutazione delle capacità epistemiche di un LLM vision su testo degradato</h1>
  <p>
    <b>Un LLM vision sa astenersi quando il testo in un'immagine è troppo degradato per essere letto?</b>
  </p>
  <p>
    Project work di Programming for Data Science · Prof. Francesco Orciuoli · A.A. 2026/2027<br />
    Università degli Studi di Salerno, DISA-MIS
  </p>
  <p>
    <b>Andrea Junior De Rosa</b> · Studente di Laurea Magistrale in Data Science e Gestione dell'Innovazione<br />
    Curriculum Data Science and Artificial Intelligence ·
    <a href="mailto:a.derosa145@studenti.unisa.it">a.derosa145@studenti.unisa.it</a>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.12-3776AB" alt="Python 3.12" />
    <img src="https://img.shields.io/badge/Ollama-qwen3.5%3A4b-black" alt="Ollama qwen3.5:4b" />
    <img src="https://img.shields.io/badge/NumPy-2.5-013243" alt="NumPy" />
    <img src="https://img.shields.io/badge/pandas-3.1-150458" alt="pandas" />
    <img src="https://img.shields.io/badge/DuckDB-2.0-FFF000" alt="DuckDB" />
    <img src="https://img.shields.io/badge/test-pytest-0A9EDC" alt="pytest" />
  </p>
  <p>
    <a href="https://jrkorlus.github.io/llm-midv-nitidezza/presentazione/"><img src="https://img.shields.io/badge/%E2%96%B6%20Apri%20la%20presentazione-F2B33D?style=for-the-badge" alt="Apri la presentazione" /></a>
    &nbsp;
    <a href="https://jrkorlus.github.io/llm-midv-nitidezza/documento/project_work_De_Rosa.pdf"><img src="https://img.shields.io/badge/%F0%9F%93%84%20Leggi%20il%20documento-2C2C2A?style=for-the-badge" alt="Leggi il documento" /></a>
  </p>
  <p>
    <sub>Presentazione: frecce o spazio per avanzare, <kbd>F</kbd> schermo intero, <kbd>N</kbd> note ·
    <a href="presentazione/presentazione_De_Rosa.pdf">versione PDF</a></sub>
  </p>
</div>

---

## 📌 In breve
- **Domanda.** Un LLM vision sa riconoscere quando il testo in un'immagine è troppo degradato per essere
  letto, e astenersi invece di inventare? Quanto aiuta ritagliare il documento?
- **Esperimento.** 64 documenti d'identità fittizi (MIDV-2020), ognuno in tre forme (**foto ideale**,
  **foto scattata**, **foto scattata segmentata**) e a tre livelli di sfocatura (σ = 0, 6, 12):
  576 chiamate a `qwen3.5:4b` in locale e 2295 campi valutati come *corretto*, *astensione* o *errore*.
- **Risultati.**
  - Sulle immagini nitide il modello legge circa l'**88%** dei campi; gli errori residui sono quasi tutti
    sistematici (doppia trascrizione nei passaporti azeri, codice personale letto al posto del numero).
  - **Non riconosce l'incertezza**: a σ = 6 sbaglia il 41% dei campi e si astiene in meno dell'1% dei
    fallimenti. Le astensioni arrivano solo quando l'immagine è quasi illeggibile, e anche a σ = 12 quasi
    metà dei fallimenti resta un valore inventato.
  - Il **ritaglio non conviene per la lettura** (a σ = 12 riduce le astensioni dal 62% al 49%, a favore
    degli errori), ma conviene sul piano pratico: circa 8 volte meno pixel, da 38 a 12 s per documento.
- **Conclusione.** L'astensione del modello non basta come controllo: serve una verifica a monte della
  nitidezza dell'immagine.

Il documento completo è in [`documento/project_work_De_Rosa.pdf`](documento/project_work_De_Rosa.pdf).

---

## 💡 Motivazione
Per l'albergo gestito da mio padre ho sviluppato un software che fotografa i documenti degli ospiti, ne fa
estrarre i campi a un LLM vision (Gemini 2.5, in versione business, conforme al GDPR) e li inserisce con
query SQL nel database del gestionale. Quando la fotocamera non metteva bene a fuoco, il sistema inseriva
nomi completamente diversi da quelli scritti sul documento, senza segnalare alcun dubbio. Questo progetto
misura in modo controllato proprio quel comportamento.

---

## 🎯 Capacità studiata
| | Definizione operativa |
|---|---|
| **Comportamento atteso** | trascrivere il campo se è leggibile, restituire `null` se non lo è |
| **Fallimento principale** | *errore sicuro*: un valore diverso da quello vero, indistinguibile da una lettura corretta |
| **Fallimento secondario** | *astensione superflua*: `null` su un campo leggibile |
| **Misura** | quote dei tre esiti, *astensioni sui fallimenti* = A / (A + E), *accuratezza quando risponde* = C / (C + E) |

---

## 🪪 Dataset
**MIDV-2020** (Bulatov et al., *Computer Optics* 46(2), 2022; licenza CC BY-SA 2.5): 1000 documenti
d'identità fittizi di 10 tipi. Si usano due parti **corrispondenti**, collegate dalla chiave (tipo, numero):
`templates` (immagine digitale e valori veri dei campi) e `photo` (foto con iPhone XR o Samsung S10 e i
quattro angoli del documento, `doc_quad`). Download, versione e struttura sono in
[`dati/README.md`](dati/README.md), la mappa della copia locale in [`docs/mappa_dataset.md`](docs/mappa_dataset.md).

| Codice | Documento | Usato | Codice | Documento | Usato |
|---|---|---|---|---|---|
| `alb_id` | Carta d'identità albanese | sì | `grc_passport` | Passaporto greco | no (greco) |
| `aze_passport` | Passaporto azero | sì | `lva_passport` | Passaporto lettone | sì |
| `esp_id` | Carta d'identità spagnola | sì | `rus_internalpassport` | Passaporto interno russo | no (cirillico) |
| `est_id` | Carta d'identità estone | sì | `srb_passport` | Passaporto serbo | sì |
| `fin_id` | Carta d'identità finlandese | sì | `svk_id` | Carta d'identità slovacca | sì |

- **Esclusioni**: i due tipi con alfabeto non latino e le foto con **riflesso** (60-69), che può coprire il
  testo indipendentemente dalla sfocatura.
- **Campione**: 8 documenti per tipo, **64 in tutto**, estratti senza reinserimento con seed 42.
- **Campi letti**: `surname`, `name`, `number`, `birth_date`. Per i documenti spagnoli il cognome vero unisce
  primo e secondo cognome; `lva_passport/92` non ha il numero annotato.
- **Foto Samsung**: salvate in orizzontale con il tag EXIF di rotazione, ma annotate sulla foto ruotata; il
  codice le ruota (`np.rot90`).

| Condizione di scatto | iPhone XR | Samsung S10 | Usata |
|---|---|---|---|
| Distorsione prospettica | 00-09 | 10-19 | sì |
| Altri documenti sullo sfondo | 20-24 | 25-29 | sì |
| Tastiera sullo sfondo | 30-34 | 35-39 | sì |
| Luce naturale, all'aperto | 40-44 | 45-49 | sì |
| Tavolo sullo sfondo | 50-54 | 55-59 | sì |
| Riflesso | 60-64 | 65-69 | no |
| Poca luce | 70-79 | 80-89 | sì |
| Stoffa sullo sfondo | 90-94 | 95-99 | sì |

---

## 🧪 Disegno sperimentale
- **Tre forme dell'immagine** per ogni documento:
  - **foto ideale** (`template` nel codice): il file digitale del documento, senza fotocamera;
  - **foto scattata segmentata** (`segmentata`): la foto ritagliata e raddrizzata con i quattro angoli
    annotati (omografia in NumPy, alle dimensioni del template);
  - **foto scattata** (`foto`): la foto intera, con lo sfondo.

  Dalla foto scattata alla segmentata si misura l'effetto del ritaglio, dalla segmentata alla foto ideale
  quello della qualità di acquisizione.
- **Sfocatura** gaussiana scritta in NumPy a σ = 0, 6, 12 pixel, con un **indice di nitidezza** (log10 della
  varianza del Laplaciano, da circa 4,1 a 0,15) per confrontare immagini di risoluzione diversa.
- **Modello**: `qwen3.5:4b` in Ollama locale, `temperature=0`, `seed=42`, `num_ctx=8192`, `think=False`; una
  chiamata per immagine con risposta JSON a quattro campi validata da Pydantic (strict). Il prompt
  (`llm.ISTRUZIONI`) permette `null` e **non contiene mai la risposta giusta**.
- **Prove e valutazione finale separate**: il prompt è stato messo a punto sui template n. 00, fuori dal
  campione; la pipeline è stata provata su 5 documenti senza modificare prompt e σ; poi tutto è stato
  congelato e la run finale eseguita **una sola volta**.
- **Esiti**: confronto esatto dopo una normalizzazione dichiarata (`confronto.normalizza`: maiuscole, senza
  accenti, solo lettere e cifre); `null`, stringa vuota o la parola «null» contano come astensione.

---

## 🔄 Pipeline
| Passo | Modulo | Cosa fa |
|---|---|---|
| 1 | `main.py` | estrae il campione |
| 2 | `dataset.py` | legge i dati grezzi e crea la segmentata |
| 3 | `confronto.py` | prepara i valori veri |
| 4 | `dataset.py`, `sfocatura.py` | prepara l'immagine di ogni fonte e la sfoca a ogni σ |
| 5 | `llm.py`, `confronto.py` | interroga il modello e valuta ogni campo |
| 6 | `database.py` | salva i risultati del documento |
| 7 | `analisi.py` | calcola metriche e grafici |

<p align="center">
  <img src="documento/img/pipeline.png" alt="Sequenza logica della pipeline" width="100%" />
</p>

La pipeline è **lazy** (generatori: un'immagine alla volta in memoria) e salva dopo ogni documento in
DuckDB, in due tabelle collegate da `id_chiamata` (uno a molti): `chiamate`, una riga per immagine (fonte, σ,
nitidezza, stato della chiamata, tempi di ogni fase, quote degli esiti), e `campi`, una riga per campo
(valore vero, valore letto, esito). Gli errori del modello sono **registrati senza fermare la run**.

---

## 📊 Risultati
Run finale: 576 chiamate (575 `ok`, 1 `llm_error`), 2291 campi valutati, circa 66 minuti.

| Fonte | σ = 0 | σ = 6 | σ = 12 |
|---|---|---|---|
| foto ideale | 87,1 / 0,0 / 12,9 | 60,8 / 0,0 / 39,2 | 10,6 / 38,4 / 51,0 |
| foto scattata segmentata | 88,2 / 0,4 / 11,4 | 55,3 / 0,4 / 44,3 | 5,5 / 48,6 / 45,9 |
| foto scattata | 87,8 / 0,0 / 12,2 | 59,6 / 0,4 / 40,0 | 2,0 / 62,2 / 35,9 |

*Percentuali di corretti / astensioni / errori.*

| σ | Accuratezza quando risponde | Astensioni sui fallimenti |
|---|---|---|
| 0 | 87,8% | 1,1% |
| 6 | 58,7% | 0,6% |
| 12 | 12,0% | 52,9% |

<p align="center">
  <img src="risultati/grafici/esiti_sigma.png" alt="Esiti per fonte e sigma" width="100%" />
  <img src="risultati/grafici/epistemico.png" alt="Metriche epistemiche per fascia di nitidezza" width="49%" />
  <img src="risultati/grafici/ritaglio.png" alt="Effetto del ritaglio" width="49%" />
</p>

**Analisi degli errori.**
- **σ = 0**: errori sistematici, uguali nelle tre forme: nei passaporti azeri il modello trascrive sia il nome
  in azero sia la traslitterazione; nelle carte slovacche e lettoni legge il codice personale al posto del
  numero; la `đ` di «Anđelka» non si scompone con NFD.
- **σ = 6**: prevalgono errori parziali (caratteri simili scambiati, «HP889026» → «HP809026»).
- **σ = 12**: il 62% degli errori è un valore completamente diverso, cioè inventato («Arbnora» → «ANTONIA»,
  «ROQUE BARROSO» → «GARCIA»).

**Tempi** per documento (tre σ): 12 s per la foto ideale, 12 s per la segmentata, 38 s per la foto scattata.
Sull'intera run il modello occupa circa il 60% del tempo e la sfocatura circa il 38%.

---

## 🏗️ Architettura del codice
Ogni modulo ha in `docs/` la spiegazione funzione per funzione, con diagrammi Mermaid.

| Modulo | Cosa fa | Documentazione |
|---|---|---|
| `main.py` | punto d'ingresso: cicli annidati su documento, fonte e σ | [`docs/main.md`](docs/main.md) |
| `dataset.py` | classe `Documento`: percorsi, valori veri, angoli, le tre fonti, segmentazione | [`docs/dataset.md`](docs/dataset.md) |
| `sfocatura.py` | sfocatura gaussiana separabile e indice di nitidezza | [`docs/sfocatura.md`](docs/sfocatura.md) |
| `llm.py` | chiamata al modello con output strutturato e stato della chiamata | [`docs/llm.md`](docs/llm.md) |
| `confronto.py` | valori veri, normalizzazione ed esito di ogni campo | [`docs/confronto.md`](docs/confronto.md) |
| `cronometro.py` | decoratore `@timer` (`functools.wraps`, `perf_counter`) | [`docs/cronometro.md`](docs/cronometro.md) |
| `database.py` | tabelle `chiamate` e `campi` in DuckDB | [`docs/database.md`](docs/database.md) |
| `analisi.py` | tabelle e grafici dai dati salvati (pandas, matplotlib) | [`docs/analisi.md`](docs/analisi.md) |

**NumPy dove serve davvero.**
- **Segmentazione**: omografia con `np.linalg.solve` (sistema 8 × 8), coordinate di tutti i pixel con
  `np.indices`, maschera booleana e fancy indexing per copiare i colori in un colpo solo. Su una carta
  spagnola richiede 0,13 s, circa 11 volte meno di un ciclo Python pixel per pixel.
- **Sfocatura**: filtro separabile (74 pesi per pixel invece di 1369 con σ = 6) e ciclo sui pesi, non sui
  pixel, con viste spostate dell'immagine (`np.pad`, slicing). Su una foto intera richiede 4,5 s contro circa
  11 minuti stimati con cicli Python (circa 150 volte di più).
- **Nitidezza**: grigio con un prodotto matrice-vettore (`@`) e Laplaciano come somma di quattro viste spostate.

**Cartelle**: `codice/` moduli della pipeline · `docs/` documentazione · `tests/` test pytest ·
`risultati/grafici/` grafici · `documento/` documento finale · `dati/` dati locali, esclusi da Git ·
`codice_vecchio/` prima versione del codice, conservata come riferimento.

---

## ⚙️ Requisiti e installazione
- Python 3.12 (testato con 3.12.9)
- [Ollama](https://ollama.com) in esecuzione su `localhost:11434`, con il modello già scaricato:
  ```
  ollama pull qwen3.5:4b
  ```
- Nessuna chiave API né file `.env`: il modello gira solo in locale.

Dalla cartella di questo README (Windows, PowerShell):
```
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
L'ambiente è un venv con `requirements.txt` invece di Conda, per scelta personale; le versioni delle
librerie sono fissate.

---

## ▶️ Esecuzione
Con il venv attivo e Ollama acceso:
```
python codice/main.py
```
Esegue l'esperimento (64 documenti × 3 fonti × 3 σ = 576 chiamate), salvando un documento alla volta in
`dati/processed/esperimento.duckdb`; su una RTX 4090 Laptop la run finale ha richiesto circa 66 minuti.
Le foto segmentate si creano la prima volta e poi si riusano.

Analisi (legge il database e salva i grafici in `risultati/grafici/`) e test. Il database della run finale
è incluso nella repository, quindi l'analisi funziona anche senza dataset né Ollama:
```
python codice/analisi.py
pytest
```

Prova veloce su un solo documento, senza scrivere nel database (stampa per ogni σ nitidezza, lettura ed esiti):
```
python codice/prova.py alb_id 7 --sigmi 0 12
```

---

## 🔁 Riproducibilità
Versioni delle librerie fissate in `requirements.txt`; campione estratto con seed 42; `temperature=0` e
`seed` fisso nelle chiamate; prompt unico e congelato nel codice (`llm.ISTRUZIONI`, versionato da Git);
dati grezzi invariati; ogni riga del database porta l'ora d'inizio della sua esecuzione, così più run nello
stesso database restano distinguibili.

---

## ⚠️ Limiti e sviluppi futuri
- **Un solo modello**, piccolo (4 miliardi di parametri), e **un solo prompt**. Sviluppo: altri modelli e
  varianti del prompt (invito esplicito ad astenersi, indice di nitidezza nel prompt).
- **Campione piccolo**: 8 documenti per tipo, condizioni di scatto non bilanciate. Sviluppo: tutti i 720
  documenti dei tipi latini senza riflesso.
- **σ non confrontabile tra fonti**: è in pixel e lo stesso σ degrada meno le immagini più grandi. Sviluppo:
  portare tutte le immagini alla stessa larghezza (circa 1000 px) prima di sfocare.
- **Confronto esatto**: penalizza letture corrette scritte diversamente (traslitterazioni azere, `đ`) e conta
  allo stesso modo un errore vicino e un valore inventato.
- **Documenti fittizi e sfocatura sintetica**: MIDV-2020 è un caso di studio; il mosso o la messa a fuoco
  reale sono diversi, e generalizzare ad altri testi richiede altri dati.
- Anche con `temperature=0` e `seed` fissi, Ollama ha dato in rari casi risposte diverse alla stessa chiamata.

---

## 🤖 Uso di strumenti AI
Durante il progetto ho usato un assistente AI (Claude, di Anthropic) per impostare la struttura della
repository, scrivere parte del codice di contorno, i test e la documentazione, rivedere il codice e redigere
e impaginare il documento a partire dalle mie indicazioni. Per le grafiche della presentazione ho usato anche
Gemini (Google). L'idea, la domanda di ricerca, il disegno sperimentale, **l'architettura della pipeline**,
le scelte di metodo e l'interpretazione dei risultati sono miei; ho **controllato e approvato ogni funzione**
e ogni file prima di inserirli nella repository.

Il codice è stato **riscritto** rispetto a una prima versione, conservata in `codice_vecchio/` come
riferimento, per ridurre le scelte architetturali lasciate all'AI e riportarle a me: struttura dei moduli,
flusso della pipeline e organizzazione dei dati sono quelli che ho progettato.
