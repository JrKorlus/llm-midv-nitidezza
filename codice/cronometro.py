import functools
import time
from typing import Any, Callable, TypeVar

F = TypeVar("F", bound=Callable[..., Any])

REGISTRO: list[dict[str, Any]] = []  # una voce per ogni chiamata cronometrata


def timer(func: F) -> F:
    """Misura il tempo di esecuzione di func e lo registra insieme al documento (il primo argomento)."""
    # il timer del Modulo 1 (slide 54-56), specializzato: invece di stampare, registra la durata
    # legata al documento elaborato, così si può salvare nel DB e analizzare per documento

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        t0     = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - t0
        documento = args[0]  # leggi_immagine: self; segmenta: documento
        REGISTRO.append({
            "funzione": func.__name__,
            "tipo": documento.tipo, "numero": documento.numero,
            "fonte": args[1] if len(args) > 1 else None,  # solo leggi_immagine riceve la fonte
            "durata_ms": round(elapsed * 1000, 3),
        })
        return result

    return wrapper  # type: ignore[return-value]
