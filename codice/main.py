# Fase 1: preparazione lettura dati
#   - apertura della cartella del progetto
#   - preparazione delle 3 fonti che esamineremo:
#       - foto template
#       - foto
#       - foto segmentate (andranno create)

from collections.abc import Iterable, Iterator
from pathlib import Path

import duckdb

from dataset import TIPI, Documento

DATABASE = Path("dati/processed/esperimento2.duckdb")


def elenca_documenti_automatico() -> Iterator[Documento]:
    for tipo in TIPI:
        for numero in range(100):
            yield Documento(tipo, numero)


def scegli_documenti(scelti: Iterable[tuple[str, int]]) -> Iterator[Documento]:
    # solo i documenti indicati a mano come (tipo, numero), per le prove
    for tipo, numero in scelti:
        yield Documento(tipo, numero)


with duckdb.connect(DATABASE) as connessione:
    for documento in scegli_documenti([("alb_id", 8), ("alb_id", 12)]):
        print(documento.tipo, documento.numero, documento.condizione)
