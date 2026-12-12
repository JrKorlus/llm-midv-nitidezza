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
    Project work di Programming for Data Science · Università degli Studi di Salerno, DISA-MIS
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
</div>

---

## 📖 Il progetto
Un LLM vision sa riconoscere quando il testo in un'immagine è troppo degradato
per essere letto, e astenersi invece di inventare? E quanto aiuta pre-elaborare
l'immagine prima di passargliela? Come caso di studio si usano le foto di
documenti d'identità fittizi: il modello deve leggere quattro campi e per
ciascuno può rispondere correttamente, astenersi oppure sbagliare con sicurezza.

---

## 🪪 Dataset
Il caso di studio è **MIDV-2020** (Bulatov et al., *Computer Optics* 46(2), 2022; licenza CC BY-SA 2.5):
1000 documenti d'identità fittizi, con valori dei campi e volti generati artificialmente.
Download, versione e struttura delle cartelle sono in [`dati/README.md`](dati/README.md);
la mappa completa della copia locale è in [`docs/mappa_dataset.md`](docs/mappa_dataset.md).

**Tipi di documento**, 100 per tipo:

| Codice | Documento | Usato | Codice | Documento | Usato |
|---|---|---|---|---|---|
| `alb_id` | Carta d'identità albanese | sì | `grc_passport` | Passaporto greco | no (greco) |
| `aze_passport` | Passaporto azero | sì | `lva_passport` | Passaporto lettone | sì |
| `esp_id` | Carta d'identità spagnola | sì | `rus_internalpassport` | Passaporto interno russo | no (cirillico) |
| `est_id` | Carta d'identità estone | sì | `srb_passport` | Passaporto serbo | sì |
| `fin_id` | Carta d'identità finlandese | sì | `svk_id` | Carta d'identità slovacca | sì |

I due tipi con alfabeto non latino sono esclusi: normalizzazione e confronto esatto sono pensati per
l'alfabeto latino, e nelle prove il modello mescolava greco e traslitterazione.

**Annotazioni usate**
- `templates/annotations/<tipo>.json`: i valori veri dei campi. Ne usiamo quattro, `surname`,
  `name`, `number` (numero del documento) e `birth_date`, presenti in tutti i 1000 documenti
  tranne il numero di `lva_passport/92`. Per i documenti spagnoli il cognome vero unisce
  `surname` e `surname_second` (primo e secondo cognome, come stampati sul documento).
- `photo/annotations/<tipo>.json`: i quattro angoli del documento nella foto (`doc_quad`),
  presenti in tutte le 1000 foto, che servono per ritagliarla e raddrizzarla.

**Orientamento delle foto.** Le foto dell'iPhone sono salvate in verticale; quelle del Samsung
sono salvate in orizzontale, con il tag EXIF che chiede di ruotarle di 90° in senso orario
per mostrarle. I `doc_quad` sono riferiti alla foto già ruotata: il codice ruota le foto salvate
in orizzontale (`np.rot90`), quindi il modello riceve sempre la foto dritta.

**Condizioni di scatto.** Ogni foto `NN.jpg` ritrae il documento NN del suo tipo, e il numero
indica anche telefono e condizioni di scatto (tabella del `readme.txt` del dataset):

| Condizione | iPhone XR | Samsung S10 | Usata |
|---|---|---|---|
| Distorsione prospettica | 00-09 | 10-19 | sì |
| Altri documenti sullo sfondo | 20-24 | 25-29 | sì |
| Tastiera sullo sfondo | 30-34 | 35-39 | sì |
| Luce naturale, all'aperto | 40-44 | 45-49 | sì |
| Tavolo sullo sfondo | 50-54 | 55-59 | sì |
| Riflesso | 60-64 | 65-69 | no |
| Poca luce | 70-79 | 80-89 | sì |
| Stoffa sullo sfondo | 90-94 | 95-99 | sì |

Si esclude solo il **riflesso** (60-69): può coprire parti del testo, rendendo un campo
illeggibile indipendentemente dalla sfocatura. Le altre condizioni restano, e la condizione di scatto viene salvata
con ogni chiamata, così in analisi si può guardare a parte. Restano 90 documenti per tipo (00-59 e 70-99).

**Campione.** Si estraggono a caso, senza reinserimento, **8 documenti per tipo, 64 in tutto**
(seed fisso 42, `main.estrai_documenti`). Ogni documento compare in tutte le sue varianti
(3 fonti × 3 σ), quindi non ci sono duplicati tra documenti diversi.

---

## 🧪 Domanda e disegno sperimentale
- **Dati**: 64 documenti MIDV-2020 di 8 tipi, esclusi quelli fotografati con riflesso (vedi [Dataset](#-dataset)).
- **Campi letti**: cognome, nome, numero del documento e data di nascita
  (`surname`, `name`, `number`, `birth_date` nelle annotazioni). Mescolano lettere e cifre,
  così si può vedere se la sfocatura colpisce più le une o le altre.
- **Modello**: `qwen3.5:4b` in Ollama locale, con `temperature=0`, `seed=42`, `num_ctx=8192` e `think=False`.
  Una sola chiamata per immagine, con risposta JSON a quattro campi validata con Pydantic;
  per ogni campo il modello può rispondere `null` se non riesce a leggerlo.
  Per il numero il prompt chiede il numero identificativo principale, vicino a un'etichetta
  di numero (No., Nº, Number, DNI…), e non codici secondari o la zona MRZ.
  Il prompt è uno solo (`llm.ISTRUZIONI`) e non contiene mai la risposta giusta.
- **Fonti dell'immagine**, tre per ogni documento:
  - **foto** intera, come scattata dal telefono (raddrizzata se salvata in orizzontale), con lo sfondo;
  - **segmentata**, cioè ritagliata e raddrizzata usando i quattro angoli annotati del documento
    (`doc_quad`), in NumPy (`dataset.segmenta`): omografia calcolata dai quattro angoli e colore del
    pixel più vicino, alle dimensioni del template; salvata in PNG in `dati/processed/segmentate/`;
  - **template**, il file digitale originale del documento: il caso ideale, senza fotocamera.

  Il passaggio da foto a segmentata misura l'effetto del ritaglio (sfondo e prospettiva tolti);
  quello da segmentata a template misura l'effetto della qualità di acquisizione.
- **Trattamento**: ogni fonte viene sfocata con un filtro gaussiano scritto in NumPy a σ = 0, 6 e 12
  pixel (σ = 0: nessuna sfocatura). Per ogni immagine si calcola un **indice di nitidezza**, il log10
  della varianza del Laplaciano, che permette di confrontare fonti con risoluzioni diverse.
- **Esiti misurati**, per ogni campo: risponde correttamente, si astiene, sbaglia sicuro.
  È astensione un `null`, una stringa vuota o la parola «null» scritta come testo, che il
  modello a volte restituisce al posto del `null` JSON.
  Il confronto con il valore vero è esatto, dopo una normalizzazione dichiarata nel codice
  (`confronto.normalizza`): maiuscole, senza accenti e segni diacritici, solo lettere e cifre,
  quindi senza spazi, punteggiatura e separatori delle date. Una lettura che differisce solo per
  gli accenti conta come corretta.
- **Archiviazione e analisi**: tutto sta in un database DuckDB (`dati/processed/esperimento.duckdb`)
  con due tabelle, `chiamate` (una riga per immagine inviata: documento, fonte, σ, nitidezza, esito
  della chiamata, tempi di ogni fase, quote degli esiti) e `campi` (una riga per campo letto: valore
  vero, valore letto, esito), collegate da `id_chiamata`. L'analisi usa pandas e matplotlib.

---

## 🗂️ Struttura
- `codice/` moduli Python della pipeline, ognuno documentato in `docs/` con testo e diagrammi:

  | Passo | Modulo | Cosa fa | Documentazione |
  |---|---|---|---|
  | — | `main.py` | punto d'ingresso: estrae i documenti e guida la run | [`docs/main.md`](docs/main.md) |
  | 1 | `dataset.py` | `Documento`: valori veri, 4 angoli, le 3 fonti, segmentazione | [`docs/dataset.md`](docs/dataset.md) |
  | 2 | `sfocatura.py` | sfocatura gaussiana e indice di nitidezza | [`docs/sfocatura.md`](docs/sfocatura.md) |
  | 3 | `llm.py` | chiamata al modello con output strutturato | [`docs/llm.md`](docs/llm.md) |
  | 4 | `confronto.py` | valori veri ed esito di ogni campo | [`docs/confronto.md`](docs/confronto.md) |
  | 5 | `database.py` | tabelle `chiamate` e `campi` in DuckDB | [`docs/database.md`](docs/database.md) |
  | — | `cronometro.py` | decoratore `@timer`: i tempi di ogni fase | [`docs/cronometro.md`](docs/cronometro.md) |
  | 6 | `analisi.py` | tabelle e grafici dai dati salvati | [`docs/analisi.md`](docs/analisi.md) |
- `docs/` documentazione dei moduli e del dataset, immagini
- `tests/` test `pytest`
- `dati/` dati locali, esclusi da Git (vedi [`dati/README.md`](dati/README.md))
- `risultati/grafici/` grafici prodotti da `analisi.py`

```mermaid
flowchart LR
    A["dataset.py<br/>Documento e 3 fonti"] --> B["sfocatura.py<br/>σ = 0, 6, 12 + nitidezza"]
    B --> C["llm.py<br/>qwen3.5:4b, JSON"]
    C --> D["confronto.py<br/>corretto / astensione / errore"]
    D --> E["database.py<br/>chiamate + campi"]
    E --> F["analisi.py<br/>tabelle e grafici"]
    M["main.py"] -. guida .-> A
    T["cronometro.py<br/>@timer"] -. tempi .-> E
```

---

## ⚙️ Requisiti
- Python 3.12 (testato con 3.12.9)
- [Ollama](https://ollama.com) installato e in esecuzione su `localhost:11434`
- Modello locale già scaricato:
  ```
  ollama pull qwen3.5:4b
  ```
- Nessuna chiave API né file `.env`: il modello gira solo in locale.

---

## 🚀 Installazione (Windows, PowerShell)
Dalla cartella di questo README:
```
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
L'ambiente è un venv con `requirements.txt` invece di Conda: è una scelta personale, le versioni delle
librerie sono comunque fissate.

---

## ▶️ Esecuzione
Dalla cartella di questo README, con il venv attivo e Ollama acceso:
```
python codice/main.py
```
Esegue l'esperimento: 64 documenti × 3 fonti × 3 σ = 576 chiamate al modello, salvate un documento
alla volta in `dati/processed/esperimento.duckdb`. Durata misurata su una RTX 4090 Laptop: circa
70-100 minuti (66-95 s a documento). Le foto segmentate si creano la prima volta e poi si riusano.

Poi l'analisi, che legge il database e salva i grafici in `risultati/grafici/`:
```
python codice/analisi.py
```

Test:
```
pytest
```

---

## 🔁 Riproducibilità
Versioni delle librerie fissate in `requirements.txt`; campione estratto con seed fisso (42);
`temperature=0` e `seed` fissato nelle chiamate al modello; prompt unico nel codice (`llm.ISTRUZIONI`);
ogni riga del database porta l'ora d'inizio della sua esecuzione (`esecuzione`), così più run nello
stesso database restano distinguibili.

---

## ⚠️ Limiti
- I risultati valgono per documenti d'identità, che hanno un layout regolare e campi
  etichettati. Che valgano anche per altri testi degradati (insegne, scontrini, moduli)
  è un'ipotesi da verificare, non una conclusione di questo lavoro.
- I documenti sono fittizi e si prova un solo modello locale da 4 miliardi di parametri.
- **σ non è confrontabile tra fonti**: è misurato in pixel, e nella foto il documento occupa meno
  pixel che nella segmentata e nel template, quindi lo stesso σ lo sfoca di più. Per questo i confronti
  tra fonti si fanno sull'indice di nitidezza.
- Anche con `temperature=0` e `seed` fissi, ripetendo la stessa chiamata il modello ha dato in rari casi
  risposte diverse (piccolo non-determinismo di Ollama).
- Un documento (`lva_passport/92`) non ha il numero annotato: per quel campo resta escluso.
- Il campo `number` non indica la stessa cosa in tutti i tipi: per `esp_id` è il numero DNI del
  titolare, mentre sulla carta è stampato anche il numero di supporto. Il prompt chiede il numero
  identificativo principale, ma con un modello da 4B l'ambiguità può restare.
- Il confronto esatto conta allo stesso modo un errore "vicino" (ALL per Alii) e un valore inventato.
- Le condizioni di scatto non sono bilanciate nel campione (da 5 a 20 documenti per
  condizione), perché si campiona per tipo e non per condizione: i confronti tra condizioni
  si basano su gruppi piccoli; lo stesso vale per i confronti per tipo (8 documenti ciascuno).
- In 3 foto del campione (`esp_id_47`, `srb_passport_21`, `srb_passport_81`) un angolo del documento
  esce dall'inquadratura: nella foto segmentata la zona mancante è nera.

---

## 🤖 Uso di strumenti AI
Durante lo sviluppo ho usato un assistente AI (Claude, di Anthropic) per impostare la
struttura della repository, scrivere il codice di contorno e la documentazione, e consultare
la documentazione delle librerie. L'idea, la domanda di ricerca, il disegno sperimentale,
le scelte di metodo e l'interpretazione dei risultati sono miei. Ho rivisto e approvato ogni
passo e ogni file prima di inserirlo nella repository.
