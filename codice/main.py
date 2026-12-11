# Fase 1: preparazione lettura dati
#   - apertura della cartella del progetto
#   - preparazione delle 3 fonti che esamineremo:
#       - foto template
#       - foto
#       - foto segmentate (andranno create)

from collections.abc import Iterable, Iterator
from pathlib import Path

import duckdb
import numpy as np

from dataset import TIPI, Documento

DATABASE = Path("dati/processed/esperimento2.duckdb")
SIGMI: tuple[float, ...] = (0, 3, 6, 12)  # in pixel; ogni livello raddoppia il precedente


def elenca_documenti_automatico() -> Iterator[Documento]:
    for tipo in TIPI:
        for numero in range(100):
            yield Documento(tipo, numero)


def scegli_documenti(scelti: Iterable[tuple[str, int]]) -> Iterator[Documento]:
    # solo i documenti indicati a mano come (tipo, numero), per le prove
    for tipo, numero in scelti:
        yield Documento(tipo, numero)


def tipologia_foto_automatiche(documento: Documento) -> Iterator[tuple[str, np.ndarray]]:
    # tutte e 3 le fonti, con l'iter del documento
    yield from documento


def scegli_tipologia_foto(documento: Documento, scelte: Iterable[str]) -> Iterator[tuple[str, np.ndarray]]:
    # solo le fonti indicate ("template", "foto", "segmentata"): le altre non vengono nemmeno lette
    for fonte in scelte:
        yield fonte, documento.leggi_immagine(fonte)


with duckdb.connect(DATABASE) as connessione:
    for documento in scegli_documenti([("alb_id", 8), ("alb_id", 12)]):
        print(documento.tipo, documento.numero, documento.condizione)
