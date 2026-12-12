from collections.abc import Iterable, Iterator
from datetime import datetime
from time import perf_counter

import duckdb
import numpy as np
from ollama import Client

from confronto import confronta, valori_veri
from database import DATABASE, righe_risultato, salva_righe, salva_tempi
from dataset import CONDIZIONI, TIPI, Documento
from llm import OLLAMA_HOST, interroga_llm
from sfocatura import sfoca, varianza_laplaciano

SIGMI: tuple[float, ...] = (0, 6, 12)  # in pixel


def millisecondi(inizio: float) -> float:
    # tempo trascorso da "inizio" (preso con perf_counter), in millisecondi: come nel progetto d'esempio
    return round((perf_counter() - inizio) * 1000, 3)


def estrai_documenti(n_per_tipo: int = 8, seed: int = 42) -> Iterator[Documento]:
    # estrazione casuale senza reinserimento, riproducibile (stesso seed -> stessi documenti);
    # i numeri validi vengono da CONDIZIONI, che esclude già le foto con il riflesso
    generatore = np.random.default_rng(seed)
    numeri_validi = [numero for intervallo, _ in CONDIZIONI for numero in intervallo]
    for tipo in TIPI:
        estratti = generatore.choice(numeri_validi, size=n_per_tipo, replace=False)
        for numero in sorted(estratti):
            yield Documento(tipo, int(numero))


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


if __name__ == "__main__":
    client = Client(host=OLLAMA_HOST, timeout=180)  # una volta sola, prima dei cicli
    inizio_esecuzione = datetime.now()  # identifica la run: uguale in tutte le sue righe
    with duckdb.connect(DATABASE) as connessione:  # aperto una volta per tutta la run, chiuso anche se si interrompe
        for documento in estrai_documenti():
            veri = valori_veri(documento)  # una volta per documento: uguali per tutte le sue varianti
            righe = []  # le righe di questo documento: una per campo, per ogni fonte e σ
            for fonte, immagine in tipologia_foto_automatiche(documento):
                for sigma in SIGMI:
                    tempi = {}  # durata di ogni fase di questa variante, in millisecondi

                    inizio = perf_counter()
                    sfocata = sfoca(immagine, sigma)
                    tempi["sfocatura_ms"] = millisecondi(inizio)

                    inizio = perf_counter()
                    nitidezza = varianza_laplaciano(sfocata)
                    tempi["nitidezza_ms"] = millisecondi(inizio)

                    risultato = interroga_llm(client, sfocata)  # la sua durata è già in risultato["latenza_ms"]

                    inizio = perf_counter()
                    esiti = confronta(veri, risultato["lettura"])
                    tempi["confronto_ms"] = millisecondi(inizio)

                    righe += righe_risultato(inizio_esecuzione, documento, fonte, sigma, nitidezza,
                                             veri, risultato, esiti, tempi)
                    print(documento.tipo, documento.numero, fonte, sigma, round(nitidezza, 2),
                          risultato["status"], esiti)
            salva_righe(connessione, righe)  # un documento alla volta: se la run si ferma, si perde solo quello in corso
            salva_tempi(connessione, inizio_esecuzione)  # letture e segmentazione di questo documento
