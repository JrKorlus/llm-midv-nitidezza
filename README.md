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
- **Trattamenti**:
  - sfocatura gaussiana a valori di σ noti;
  - indice di nitidezza calcolato in NumPy (varianza del Laplaciano);
  - foto grezza a confronto con il documento segmentato tramite OpenCV.
- **Esiti misurati**, per ogni campo: risponde correttamente, si astiene, sbaglia sicuro.
  Il confronto con il valore vero è esatto, dopo una normalizzazione dichiarata nel codice
  (maiuscole e minuscole, spazi, punteggiatura, formato delle date).
- **Valutazione**: almeno 60 documenti originali, divisi in split dev e test.
  Tutte le varianti dello stesso documento finiscono nello stesso split.
  I prompt si mettono a punto solo sul dev; il test si usa una volta sola, alla fine.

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
