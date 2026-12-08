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
Download, versione e struttura delle cartelle sono in [`dati/README.md`](dati/README.md).

**Tipi di documento**, 100 per tipo:

| Codice | Documento | Codice | Documento |
|---|---|---|---|
| `alb_id` | Carta d'identità albanese | `grc_passport` | Passaporto greco |
| `aze_passport` | Passaporto azero | `lva_passport` | Passaporto lettone |
| `esp_id` | Carta d'identità spagnola | `rus_internalpassport` | Passaporto interno russo |
| `est_id` | Carta d'identità estone | `srb_passport` | Passaporto serbo |
| `fin_id` | Carta d'identità finlandese | `svk_id` | Carta d'identità slovacca |

**Annotazioni usate**
- `templates/annotations/<tipo>.json`: i valori veri dei campi. Ne usiamo quattro, `surname`,
  `name`, `number` (numero del documento) e `birth_date`, presenti in tutti i 1000 documenti
  tranne il numero di `lva_passport/92`. Per i documenti spagnoli il cognome vero unisce
  `surname` e `surname_second` (primo e secondo cognome, come stampati sul documento).
- `photo/annotations/<tipo>.json`: i quattro angoli del documento nella foto (`doc_quad`),
  presenti in tutte le 1000 foto, che servono per ritagliarla e raddrizzarla.

**Orientamento delle foto.** Le foto dell'iPhone sono salvate in verticale; quelle del Samsung
sono salvate in orizzontale, con il tag EXIF che chiede di ruotarle di 90° in senso orario
per mostrarle. I `doc_quad` sono riferiti alla foto già ruotata: per le foto Samsung il codice
converte gli angoli nel riferimento del file, senza ruotare l'immagine.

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
con ogni documento, così in analisi si può guardare a parte:
- la **distorsione prospettica** (00-19) è il caso in cui il ritaglio con `doc_quad` dovrebbe aiutare di più;
- la **poca luce** (70-89) è un degrado naturale che si somma alla sfocatura controllata, quindi i suoi
  risultati vanno separati da quelli delle altre condizioni.

Restano 90 documenti per tipo (00-59 e 70-99), metà per telefono.

**Campione.** Da questi si estraggono **8 documenti per tipo, 80 in tutto**, con seed fisso 42:
1 per tipo va nello split **dev** (10 documenti, per mettere a punto il prompt) e 7 nello split
**test** (70 documenti, usati una volta sola alla fine). Lo split è per documento: tutte le
varianti di un documento (3 condizioni × σ) restano nello stesso split.

---

## 🧪 Domanda e disegno sperimentale
- **Dati**: 80 documenti MIDV-2020, esclusi quelli fotografati con riflesso (vedi [Dataset](#-dataset)).
- **Campi letti**: cognome, nome, numero del documento e data di nascita
  (`surname`, `name`, `number`, `birth_date` nelle annotazioni). Mescolano lettere e cifre,
  così si può vedere se la sfocatura colpisce più le une o le altre.
- **Modello**: `qwen3.5:4b` in Ollama locale, con `num_ctx=8192` e `think=False`.
  Una sola chiamata per foto, con risposta JSON a quattro campi validata con Pydantic;
  per ogni campo il modello può dichiarare di non riuscire a leggerlo.
  Per il numero il prompt chiede il numero identificativo principale, vicino a un'etichetta
  di numero (No., Nº, Number, DNI…), e non codici secondari come il numero di supporto,
  i codici di serie o la zona MRZ.
- **Condizioni d'immagine**, tre per ogni documento:
  - foto grezza, così come salvata dal telefono, senza applicare la rotazione EXIF:
    le foto Samsung arrivano al modello ruotate di 90°;
  - foto segmentata, cioè ritagliata e raddrizzata usando i quattro angoli annotati del
    documento (`doc_quad`), in NumPy (`segmentazione.py`): omografia calcolata dai quattro
    angoli e interpolazione bilineare, alla risoluzione nativa della foto con le proporzioni
    del template; salvata in PNG in `dati/processed/segmentate/`;
  - template, il file digitale originale del documento: il caso ideale, senza fotocamera.

  Il passaggio da grezza a segmentata misura l'effetto del ritaglio (sfondo e prospettiva tolti);
  quello da segmentata a template misura l'effetto della qualità di acquisizione.
- **Trattamenti**: ogni condizione viene sfocata con un filtro gaussiano a più valori di σ noti,
  compreso σ = 0 (nessuna sfocatura). Per ogni immagine si calcola un indice di nitidezza
  in NumPy, la varianza del Laplaciano.
- **Esiti misurati**, per ogni campo: risponde correttamente, si astiene, sbaglia sicuro.
  È astensione un `null`, una stringa vuota o la parola «null» scritta come testo, che il
  modello a volte restituisce al posto del `null` JSON.
  Il confronto con il valore vero è esatto, dopo una normalizzazione dichiarata nel codice
  (`esperimento.normalizza`): maiuscole, senza accenti e segni diacritici (Ğ → G, Ć → C; la Ə
  azera, che non si scompone, diventa A), solo lettere e cifre, quindi senza spazi, punteggiatura
  e separatori delle date. Una lettura che differisce solo per gli accenti conta come corretta.
- **Valutazione**: 80 documenti originali, 10 in dev e 70 in test.
  Tutte le varianti dello stesso documento finiscono nello stesso split.
  I prompt si mettono a punto solo sul dev; il test si usa una volta sola, alla fine.
- **Archiviazione e analisi**: tutto sta in un database DuckDB (`dati/processed/esperimento.duckdb`)
  e si interroga in SQL: la tabella `documenti` (campione, valori veri, percorsi delle immagini),
  la tabella `esecuzioni` (configurazione di ogni esecuzione) e la tabella `risultati`
  (risposte del modello ed esiti). L'analisi e i grafici usano pandas e matplotlib.

---

## 🗂️ Struttura
- `codice/` moduli Python della pipeline: `dataset.py`, `segmentazione.py`, `sfocatura.py`,
  `llm.py`, `esperimento.py`, `analisi.py`, e `main.py`, il punto d'ingresso. Percorsi e
  parametri (seed, campione, σ, modello…) stanno in `main.py` e si passano alle funzioni
  come argomenti.
- `tests/` test `pytest`
- `dati/` dati locali, esclusi da Git (vedi [`dati/README.md`](dati/README.md))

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

---

## ▶️ Esecuzione
Dalla cartella di questo README, con il venv attivo:
```
python codice/main.py
```
Per ora prepara il campione: estrae gli 80 documenti, salva le foto segmentate in
`dati/processed/segmentate/` e scrive la tabella `documenti` in `dati/processed/esperimento.duckdb`
(circa 4 minuti la prima volta; le volte successive le foto già segmentate si saltano).
Esperimento e analisi si aggiungeranno man mano che i moduli vengono scritti.

Test:
```
pytest
```

---

## 🔁 Riproducibilità
Versioni delle librerie fissate in `requirements.txt`, `temperature=0` e `seed`
fissato nelle chiamate al modello, split dev/test deterministico, configurazione
di ogni esecuzione registrata nella tabella `esecuzioni` del database DuckDB.

---

## ⚠️ Limiti
- I risultati valgono per documenti d'identità, che hanno un layout regolare e campi
  etichettati. Che valgano anche per altri testi degradati (insegne, scontrini, moduli)
  è un'ipotesi da verificare, non una conclusione di questo lavoro.
- I documenti sono fittizi e si prova un solo modello locale da 4 miliardi di parametri.
- Un documento (`lva_passport/92`) non ha il numero annotato: per quel campo resta escluso.
- Rotazione e telefono coincidono: sono ruotate tutte e sole le foto Samsung, quindi nella
  foto grezza i due effetti non si possono separare. Sulla foto ruotata il modello può anche
  attribuire una riga al campo sbagliato (in calibrazione il secondo cognome spagnolo letto
  come parte del nome): lo stesso sbaglio conta come errore su due campi.
- Il campo `number` non indica la stessa cosa in tutti i tipi: per `esp_id` è il numero DNI del
  titolare, mentre sulla carta è stampato anche il numero di supporto. Il prompt chiede il numero
  identificativo principale, ma con un modello da 4B l'ambiguità può restare.
- Le condizioni di scatto non sono bilanciate nel campione (da 7 a 22 documenti per
  condizione), perché si campiona per tipo e non per condizione: i confronti tra condizioni
  si basano su gruppi piccoli.
- In 5 foto del campione (`esp_id_47`, `grc_passport_19`, `lva_passport_88`, `srb_passport_56`,
  `srb_passport_84`) un angolo del documento esce dall'inquadratura: nella foto segmentata la
  zona mancante è nera.

---

## 🤖 Uso di strumenti AI
Durante lo sviluppo ho usato un assistente AI (Claude, di Anthropic) per impostare la
struttura della repository, scrivere il codice di contorno e la documentazione, e consultare
la documentazione delle librerie. L'idea, la domanda di ricerca, il disegno sperimentale,
le scelte di metodo e l'interpretazione dei risultati sono miei. Ho rivisto e approvato ogni
passo e ogni file prima di inserirlo nella repository.
