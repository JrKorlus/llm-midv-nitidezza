import functools
import time
from typing import Any, Callable, TypeVar

F = TypeVar("F", bound=Callable[..., Any])

CRONOMETRATE: list[str] = []  # i nomi delle funzioni decorate con @timer (diventano colonne della tabella)
REGISTRO: list[tuple[str, float]] = []  # (funzione, durata in secondi), una voce per ogni chiamata


def timer(func: F) -> F:
    """Primo passo, MISURARE: cronometra ogni chiamata di func e annota la durata in REGISTRO."""
    # il timer del Modulo 1 (slide 54-56), con una differenza: invece di stampare la durata la annota.
    # Il decoratore sta "dentro" la funzione misurata (sfoca, leggi_immagine, ...): sa quanto è durata,
    # ma non sa per quale chiamata al modello sta lavorando, né in quale riga del DB andrà la durata.
    # Per questo si limita ad annotarla: ad assegnarla alla riga giusta ci pensa raccogli_durate.
    CRONOMETRATE.append(func.__name__)  # avviene una volta sola, quando si definisce la funzione

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        t0     = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - t0
        REGISTRO.append((func.__name__, round(elapsed, 3)))
        return result

    return wrapper  # type: ignore[return-value]


def raccogli_durate() -> dict[str, float]:
    """Secondo passo, ASSEGNARE: le durate annotate dall'ultima raccolta, pronte per la riga della chiamata."""
    # La chiama il main alla fine di ogni chiamata al modello, cioè nel momento in cui sa a quale
    # id_chiamata appartengono le durate annotate da timer: le prende tutte e svuota il registro,
    # così la chiamata successiva riparte da zero e ogni durata finisce in una sola riga.
    # Restituisce un dizionario {"sfoca_s": ..., "interroga_llm_s": ..., ...}, una chiave per colonna.
    # se una funzione compare più volte vale l'ultima: segmenta legge la foto al suo interno, ma quella
    # lettura è già compresa nella durata di segmenta e viene sostituita dalla lettura della prima fonte
    durate = dict(REGISTRO)
    REGISTRO.clear()
    # tutte le funzioni, anche quelle non chiamate (NaN, NULL nel DB): così le colonne sono sempre le stesse
    return {f"{nome}_s": durate.get(nome, float("nan")) for nome in CRONOMETRATE}
