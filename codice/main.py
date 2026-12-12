from collections.abc import Iterable, Iterator
from datetime import datetime

import duckdb
import numpy as np
from ollama import Client

from confronto import confronta, valori_veri
from cronometro import raccogli_durate
from database import DATABASE, riga_chiamata, righe_campi, salva_documento, ultimo_id_chiamata
from dataset import CONDIZIONI, TIPI, Documento
from llm import OLLAMA_HOST, interroga_llm
from sfocatura import sfoca, varianza_laplaciano

SIGMI: tuple[float, ...] = (0, 6, 12)  # in pixel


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
        id_chiamata = ultimo_id_chiamata(connessione)  # si continua dall'ultimo numero già salvato
        for documento in estrai_documenti():
            veri = valori_veri(documento)  # una volta per documento: uguali per tutte le sue varianti
            chiamate = []  # una riga per chiamata al modello (9 per documento)
            campi = []  # una riga per campo letto (4 per chiamata)
            for fonte, immagine in tipologia_foto_automatiche(documento):
                for sigma in SIGMI:
                    sfocata = sfoca(immagine, sigma)
                    nitidezza = varianza_laplaciano(sfocata)
                    risultato = interroga_llm(client, sfocata)
                    esiti = confronta(veri, risultato["lettura"])
                    # le durate di tutte le funzioni con @timer chiamate dalla raccolta precedente: oltre
                    # alle 4 qui sopra, nella prima chiamata di una fonte anche leggi_immagine e nella prima
                    # del documento anche segmenta (se il PNG non esisteva); NaN dove non c'è nulla
                    tempi = raccogli_durate()

                    id_chiamata += 1
                    chiamate.append(riga_chiamata(id_chiamata, inizio_esecuzione, documento, fonte, sigma,
                                                  nitidezza, risultato, tempi))
                    campi += righe_campi(id_chiamata, veri, risultato["lettura"], esiti)
                    print(documento.tipo, documento.numero, fonte, sigma, round(nitidezza, 2),
                          risultato["status"], esiti)
            # un documento alla volta: se la run si ferma, si perde solo quello in corso
            salva_documento(connessione, chiamate, campi)  # con le quote degli esiti per chiamata
