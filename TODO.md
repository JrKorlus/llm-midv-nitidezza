# Da fare

## Principali
- [ ] Rivedere il codice.
- [ ] Scrivere i test `pytest` (requisito d'esame: la cartella `tests/` è ancora vuota).
      - `pytest.ini` nella radice con `pythonpath = codice` e `testpaths = tests` (come `06_packaging`).
      - `tests/conftest.py` con una fixture: piccola immagine sintetica (bordo nero/bianco).
      - `nucleo_gaussiano`: somma ≈ 1 (`math.isclose`), simmetria, lunghezza 2·⌈3σ⌉+1.
      - `sfoca`: σ=0 restituisce l'immagine identica; immagine uniforme resta uniforme;
        `pytest.raises(TypeError)` se non uint8.
      - `varianza_laplaciano`: decresce al crescere di σ (`@pytest.mark.parametrize`).
      - `esito` e `normalizza` parametrizzati: maiuscole/minuscole, accenti, `Ə`, `None` e
        `"null"` come astensione, valore sbagliato come errore.
      - `condizione_di_scatto` parametrizzato + `pytest.raises(ValueError)` con 100.
      - `omografia`: i 4 angoli finiscono nei 4 punti di arrivo (`np.allclose`).
      - `campiona`: 80 documenti, nessun riflesso, 1 dev per tipo, stesso seed = stesso risultato.
- [ ] Controllo statico con `mypy` (Modulo 1, lezioni 01 e 08): aggiungerlo a `requirements.txt`,
      lanciare `python -m mypy codice/` e correggere i 2 errori in `dataset.py` (~163 e ~165:
      `name` e `birth_date` sono `str | None` ma il dataclass vuole `str`).
- [ ] Stile con `ruff` (riepilogo Modulo 1, slide 93; "styling" è un criterio di intro.pdf):
      aggiungerlo a `requirements.txt` e lanciare `ruff check codice/ tests/`.
- [ ] Prima di ogni commit: `python -m mypy codice/` e `python -m pytest` (supplemento Git, slide 14).
- [ ] Ambiente: resta `venv` + `requirements.txt` (scelta di Andrea, come il progetto d'esempio
      del docente). Nel README menzionare Conda (strumento indicato nella lezione 08, `venv` è
      l'alternativa ammessa dalla slide 84) e motivare la scelta; dichiarare la versione di Python (3.12).
- [ ] Aggiungere regole contro gli errori di interpretazione nella lettura dei campi.
- [ ] Prompt come variabile: tre prompt congelati (base, con istruzioni sull'astensione, con
      indice di nitidezza) provati sulle stesse immagini e agli stessi σ.
- [ ] Mettere nel prompt l'indice di nitidezza (varianza del Laplaciano) e confrontare i risultati
      con e senza.
- [ ] Confrontare altri modelli AI.
- [ ] Ridurre i tempi di calcolo.
- [ ] Decoratore `@timer` (`functools.wraps` + `time.perf_counter`, Modulo 1 slide 54-56) su `sfoca`
      e `leggi_documento`, per misurare dove va il tempo prima di ottimizzare.
      Ricordarsi `@functools.wraps(func)` sulla wrapper: senza, `__name__` diventa `'wrapper'`,
      si perde la docstring e il timer stamperebbe il nome sbagliato.
- [ ] Vedere le decorator factory (decoratori con parametri, Modulo 1 slide 57-58: factory ->
      decoratore -> wrapper) e dove usarle nel progetto, per esempio
      `@retry(max_tentativi=3, eccezioni=(ConnectionError, TimeoutError))` su `leggi_documento`, così
      un errore di Ollama non ferma la run. Esempio già presente: `@dataclass(frozen=True)` in `dataset.py`.
- [ ] Valutare multithreading o multiprocessing (produttore/consumatore, `ProcessPoolExecutor`),
      misurando i tempi, dopo aver verificato se la concorrenza rientra nei moduli del corso.
- [ ] Front-end HTML/CSS come presentazione del progetto.

## Minori
- [ ] `dataset.py:112`: `next(filter(...))` senza default dentro un generatore -> uno
      `StopIteration` diventa `RuntimeError`; usare `next(..., None)` + `ValueError` esplicito.
- [ ] `dataset.py:129`: `zip(..., strict=True)` per gli angoli del documento.
- [ ] Annotare `PASSI` in `main.py` come `dict[str, Callable[[], None]]`.
- [ ] Valutare il salvataggio di una griglia di immagini per documento, con le 3 condizioni ai vari σ.
- [x] Committare `docs/mappa_dataset.md`.
