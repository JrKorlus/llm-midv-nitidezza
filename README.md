<p align="center">
  <img src="docs/img/sigillo_unisa.png" alt="Sigillo dell'Università degli Studi di Salerno" height="90">
  &nbsp;&nbsp;&nbsp;
  <img src="docs/img/logo_disa_mis.png" alt="Logo del DISA-MIS" height="90">
</p>

# Project work: un LLM vision sa astenersi davanti a un testo troppo degradato?

Un LLM vision sa riconoscere quando il testo in un'immagine è troppo degradato
per essere letto, e astenersi invece di inventare? E quanto aiuta pre-elaborare
l'immagine prima di passargliela? Come caso di studio si usano le foto di
documenti d'identità fittizi: il modello deve leggere quattro campi e per
ciascuno può rispondere correttamente, astenersi oppure sbagliare con sicurezza.

## Domanda e disegno sperimentale
- **Dati**: foto di documenti d'identità fittizi del dataset MIDV-2020 (10 tipi, 100 documenti
  per tipo; Bulatov et al., *Computer Optics* 46(2), 2022; licenza CC BY-SA 2.5).
  I valori veri dei campi sono nelle annotazioni dei template.
  Download, citazione, versione e struttura delle cartelle in [`dati/README.md`](dati/README.md).
- **Campi letti**: cognome, nome, numero del documento e data di nascita
  (`surname`, `name`, `number`, `birth_date` nelle annotazioni). Mescolano lettere e cifre,
  così si può vedere se la sfocatura colpisce più le une o le altre.
- **Modello**: `qwen3.5:4b` in Ollama locale, con `num_ctx=8192` e `think=False`.
  Una sola chiamata per foto, con risposta JSON a quattro campi validata con Pydantic;
  per ogni campo il modello può dichiarare di non riuscire a leggerlo.
- **Condizioni d'immagine**, tre per ogni documento:
  - foto grezza, così come scattata dal telefono;
  - foto ritagliata e raddrizzata usando i quattro angoli annotati del documento (`doc_quad`),
    con `cv2.getPerspectiveTransform` e `cv2.warpPerspective`;
  - template, il file digitale originale del documento: il caso ideale, senza fotocamera.

  Il passaggio da grezza a ritagliata misura l'effetto del ritaglio (sfondo e prospettiva tolti);
  quello da ritagliata a template misura l'effetto della qualità di acquisizione.
- **Trattamenti**: ogni condizione viene sfocata con un filtro gaussiano a più valori di σ noti,
  compreso σ = 0 (nessuna sfocatura). Per ogni immagine si calcola un indice di nitidezza
  in NumPy, la varianza del Laplaciano.
- **Esiti misurati**, per ogni campo: risponde correttamente, si astiene, sbaglia sicuro.
  Il confronto con il valore vero è esatto, dopo una normalizzazione dichiarata nel codice
  (maiuscole e minuscole, spazi, punteggiatura, formato delle date).
- **Valutazione**: almeno 60 documenti originali, divisi in split dev e test.
  Tutte le varianti dello stesso documento finiscono nello stesso split.
  I prompt si mettono a punto solo sul dev; il test si usa una volta sola, alla fine.
- **Archiviazione e analisi**: annotazioni, risposte del modello e metriche stanno in un
  database DuckDB e si interrogano in SQL; l'analisi e i grafici usano pandas e matplotlib.

## Schema della pipeline
```mermaid
flowchart TD
    A["MIDV-2020<br/>foto, template, annotazioni"] --> B["dataset.py<br/>valori veri dei 4 campi<br/>split dev/test per documento"]
    B --> C1["foto grezza"]
    B --> C2["foto ritagliata<br/>doc_quad + warpPerspective"]
    B --> C3["template<br/>caso ideale"]
    C1 --> D["trattamenti.py<br/>sfocatura gaussiana a σ noti"]
    C2 --> D
    C3 --> D
    D --> E["indice di nitidezza<br/>varianza del Laplaciano in NumPy"]
    D --> F["llm.py<br/>qwen3.5:4b in Ollama<br/>JSON a 4 campi validato con Pydantic"]
    F --> G["esperimento.py<br/>CSV di tracing con csv-logger"]
    B --> H[("DuckDB<br/>annotazioni, risposte, metriche")]
    E --> H
    F --> H
    H --> I["analisi.py<br/>SQL, pandas, matplotlib<br/>esiti per σ, condizione e campo"]
```

## Struttura
- `codice/` moduli Python della pipeline
- `tests/` test `pytest`
- `dati/` dati locali, esclusi da Git (vedi [`dati/README.md`](dati/README.md))
- `logs/` CSV di tracing e risultati prodotti dagli esperimenti, esclusi da Git

## Requisiti
- Python 3.12 (testato con 3.12.9)
- [Ollama](https://ollama.com) installato e in esecuzione su `localhost:11434`
- Modello locale già scaricato:
  ```
  ollama pull qwen3.5:4b
  ```
- Nessuna chiave API né file `.env`: il modello gira solo in locale.

## Installazione (Windows, PowerShell)
Dalla cartella di questo README:
```
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Esecuzione
Da completare man mano che i moduli vengono scritti.
```
pytest
```

## Riproducibilità
Versioni delle librerie fissate in `requirements.txt`, `temperature=0` e `seed`
fissato nelle chiamate al modello, split dev/test deterministico, configurazione
di ogni esecuzione registrata nel CSV di tracing.

## Limiti
- I risultati valgono per documenti d'identità, che hanno un layout regolare e campi
  etichettati. Che valgano anche per altri testi degradati (insegne, scontrini, moduli)
  è un'ipotesi da verificare, non una conclusione di questo lavoro.
- I documenti sono fittizi e si prova un solo modello locale da 4 miliardi di parametri.
- Un documento (`lva_passport/92`) non ha il numero annotato: per quel campo resta escluso.

## Uso di strumenti AI
Durante lo sviluppo ho usato un assistente AI (Claude, di Anthropic) per impostare la
struttura della repository, scrivere il codice di contorno e la documentazione, e consultare
la documentazione delle librerie. L'idea, la domanda di ricerca, il disegno sperimentale,
le scelte di metodo e l'interpretazione dei risultati sono miei. Ho rivisto e approvato ogni
passo e ogni file prima di inserirlo nella repository.
