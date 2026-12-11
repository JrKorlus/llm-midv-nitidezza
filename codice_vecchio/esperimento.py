"""Esegue l'esperimento e scrive in DuckDB la configurazione dell'esecuzione (tabella esecuzioni) e le risposte del modello (tabella risultati)."""

import unicodedata
from collections.abc import Iterable, Iterator
from itertools import islice
from pathlib import Path

import duckdb
import numpy as np

from llm import LetturaDocumento, leggi_documento
from segmentazione import leggi_immagine
from sfocatura import iter_sfocature


def normalizza(valore: str) -> str:
    """Forma usata nel confronto: maiuscole, senza accenti, solo lettere e cifre.

    NFD separa ogni lettera accentata dal suo segno (Ğ -> G + breve), e filter(str.isalnum, ...)
    toglie i segni insieme a spazi e punteggiatura (i separatori delle date spariscono).
    La Ə azera non ha forma scomposta: si sostituisce con A, come la trascrive il modello.
    """
    scomposto = unicodedata.normalize("NFD", valore.upper().replace("Ə", "A"))
    return "".join(filter(str.isalnum, scomposto))


def esito(valore_vero: str, valore_letto: str | None) -> str:
    """corretto, astensione (null, stringa vuota o la parola "null" scritta come testo)
    oppure errore (risposta sicura ma sbagliata)."""
    if valore_letto is None or valore_letto.strip().lower() in ("", "null"):
        return "astensione"
    if normalizza(valore_letto) == normalizza(valore_vero):
        return "corretto"
    return "errore"


def iter_documenti_salvati(connessione: duckdb.DuckDBPyConnection, split: str) -> Iterator[dict]:
    """Le righe della tabella documenti di uno split, come dizionari, in ordine di id."""
    cursore = connessione.execute("SELECT * FROM documenti WHERE split = ? ORDER BY id", [split])
    colonne = [descrizione[0] for descrizione in cursore.description]
    for riga in cursore.fetchall():
        yield dict(zip(colonne, riga))


def iter_immagini(documento: dict, radice: Path, cartella_segmentate: Path) -> Iterator[tuple[str, np.ndarray]]:
    """Le tre condizioni d'immagine di un documento, caricate una alla volta."""
    yield "foto", leggi_immagine(radice / documento["foto"])
    yield "segmentata", leggi_immagine(cartella_segmentate / documento["foto_segmentata"])
    yield "template", leggi_immagine(radice / documento["template"])


def iter_varianti(documenti: Iterable[dict], radice: Path, cartella_segmentate: Path,
                  sigmi: tuple[float, ...]) -> Iterator[tuple[dict, str, float, np.ndarray, float]]:
    """Ogni (documento, condizione d'immagine, sigma) con l'immagine sfocata e la sua nitidezza, una alla volta."""
    for documento in documenti:
        for tipo_immagine, immagine in iter_immagini(documento, radice, cartella_segmentate):
            for sigma, sfocata, nitidezza in iter_sfocature(immagine, sigmi):
                yield documento, tipo_immagine, sigma, sfocata, nitidezza


def righe_risultato(id_esecuzione: int, documento: dict, tipo_immagine: str, sigma: float, nitidezza: float,
                    lettura: LetturaDocumento | None, testo: str, metadati: dict) -> Iterator[tuple]:
    """Una riga per campo da inserire in risultati; i campi senza valore vero si saltano."""
    for campo in LetturaDocumento.model_fields:
        valore_vero = documento[campo]
        if valore_vero is None:
            continue
        if lettura is None:
            valore_letto, esito_campo = None, "json_non_valido"
        else:
            valore_letto = getattr(lettura, campo)
            esito_campo = esito(valore_vero, valore_letto)
        yield (id_esecuzione, documento["id"], tipo_immagine, sigma, nitidezza, campo,
               valore_vero, valore_letto, esito_campo,
               metadati["token_input"], metadati["token_output"], metadati["durata_s"], testo)


def crea_tabelle(connessione: duckdb.DuckDBPyConnection) -> None:
    """Crea le tabelle esecuzioni e risultati, se non esistono già (i risultati precedenti restano)."""
    connessione.execute("""
        CREATE TABLE IF NOT EXISTS esecuzioni (
            id_esecuzione INTEGER PRIMARY KEY,
            inizio        TIMESTAMP NOT NULL,
            fine          TIMESTAMP,
            split         VARCHAR NOT NULL,
            sigmi         DOUBLE[] NOT NULL,
            modello       VARCHAR NOT NULL,
            istruzioni    VARCHAR NOT NULL,
            seed          INTEGER NOT NULL
        )
    """)
    connessione.execute("""
        CREATE TABLE IF NOT EXISTS risultati (
            id_esecuzione   INTEGER NOT NULL REFERENCES esecuzioni (id_esecuzione),
            id_documento    VARCHAR NOT NULL REFERENCES documenti (id),
            tipo_immagine   VARCHAR NOT NULL,
            sigma           DOUBLE NOT NULL,
            nitidezza       DOUBLE NOT NULL,
            campo           VARCHAR NOT NULL,
            valore_vero     VARCHAR NOT NULL,
            valore_letto    VARCHAR,
            esito           VARCHAR NOT NULL,
            token_input     INTEGER,
            token_output    INTEGER,
            durata_s        DOUBLE,
            risposta_grezza VARCHAR,
            PRIMARY KEY (id_esecuzione, id_documento, tipo_immagine, sigma, campo)
        )
    """)


def esegui_esperimento(percorso_db: Path, radice: Path, cartella_segmentate: Path, split: str,
                       sigmi: tuple[float, ...], modello: str, istruzioni: str, seed: int,
                       limite: int | None = None) -> int:
    """Esegue l'esperimento su uno split e salva ogni risposta appena arriva; restituisce l'id dell'esecuzione.

    limite: se dato, usa solo i primi `limite` documenti dello split (per una prova veloce).
    """
    with duckdb.connect(str(percorso_db)) as connessione:
        crea_tabelle(connessione)
        id_esecuzione = connessione.execute(
            "SELECT COALESCE(MAX(id_esecuzione), 0) + 1 FROM esecuzioni").fetchall()[0][0]
        connessione.execute(
            "INSERT INTO esecuzioni VALUES (?, current_timestamp, NULL, ?, ?, ?, ?, ?)",
            [id_esecuzione, split, list(sigmi), modello, istruzioni, seed])
        documenti = islice(iter_documenti_salvati(connessione, split), limite)
        for documento, tipo_immagine, sigma, sfocata, nitidezza in iter_varianti(
                documenti, radice, cartella_segmentate, sigmi):
            lettura, testo, metadati = leggi_documento(sfocata, modello, istruzioni, seed)
            righe = list(righe_risultato(id_esecuzione, documento, tipo_immagine, sigma, nitidezza,
                                         lettura, testo, metadati))
            connessione.begin()
            connessione.executemany(
                "INSERT INTO risultati VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", righe)
            connessione.commit()
            esiti = [riga[8] for riga in righe]
            print(f"{documento['id']:<24} {tipo_immagine:<10} sigma={sigma:<4} "
                  f"nitidezza={nitidezza:8.2f}  {esiti}", flush=True)
        connessione.execute(
            "UPDATE esecuzioni SET fine = current_timestamp WHERE id_esecuzione = ?", [id_esecuzione])
    return id_esecuzione
