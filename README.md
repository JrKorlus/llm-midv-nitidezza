# Project work: un LLM vision legge il nome del titolare su documenti sfocati

Quanto la nitidezza di una foto di documento cambia il comportamento di un LLM
vision locale quando deve leggere il nome del titolare? Il modello può
rispondere correttamente, astenersi oppure sbagliare con sicurezza.

## Domanda e disegno sperimentale
- **Dati**: foto di documenti d'identità fittizi del dataset MIDV-2020 (10 tipi, 100 documenti
  per tipo; Bulatov et al., *Computer Optics* 46(2), 2022; licenza CC BY-SA 2.5).
  Il nome vero di ogni documento è nelle annotazioni dei template.
  Download, citazione, versione e struttura delle cartelle in [`dati/README.md`](dati/README.md).
- **Modello**: `qwen3.5:4b` in Ollama locale, con `num_ctx=8192` e `think=False`.
- **Trattamenti**:
  - sfocatura gaussiana a valori di σ noti;
  - indice di nitidezza calcolato in NumPy (varianza del Laplaciano);
  - foto grezza a confronto con il documento segmentato tramite OpenCV.
- **Esiti misurati**: risponde correttamente, si astiene, sbaglia sicuro.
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

## Scostamenti dal progetto d'esempio del docente
- Python 3.12 invece della 3.14: è la versione installata sul PC di sviluppo.
- Aggiunte la cartella `tests/` e le librerie NumPy, OpenCV, DuckDB e pytest,
  richieste dalla consegna d'esame.
- Niente LangChain, OpenRouter né `.env`: si usa solo Ollama locale.

## Riproducibilità
Versioni delle librerie fissate in `requirements.txt`, `temperature=0` e `seed`
fissato nelle chiamate al modello, split dev/test deterministico, configurazione
di ogni esecuzione registrata nel CSV di tracing.

## Uso di strumenti AI
Durante lo sviluppo ho usato un assistente AI (Claude, di Anthropic) per impostare la
struttura della repository, scrivere il codice di contorno e la documentazione, e consultare
la documentazione delle librerie. L'idea, la domanda di ricerca, il disegno sperimentale,
le scelte di metodo e l'interpretazione dei risultati sono miei. Ho rivisto e approvato ogni
passo e ogni file prima di inserirlo nella repository.
