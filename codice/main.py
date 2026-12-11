# Fase 1: preparazione lettura dati
#   - apertura della cartella del progetto
#   - preparazione delle 3 fonti che esamineremo:
#       - foto template
#       - foto
#       - foto segmentate (andranno create)

from collections.abc import Iterator

from dataset import TIPI, Documento


def elenca_documenti_automatico() -> Iterator[Documento]:
    for tipo in TIPI:
        for numero in range(100):
            yield Documento(tipo, numero)


def scegli_documenti() -> Iterator[Documento]:
    ...  # da implementare: solo i documenti scelti, stesso formato di elenca_documenti_automatico


for documento in elenca_documenti_automatico():
    print(documento.tipo, documento.numero, documento.condizione)
