from datetime import datetime
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from cronometro import REGISTRO
from dataset import Documento

DATABASE = Path("dati/processed/esperimento.duckdb")


def righe_risultato(esecuzione: datetime, documento: Documento, fonte: str, sigma: float,
                    nitidezza: float, veri: dict[str, str], risultato: dict[str, Any],
                    esiti: dict[str, str], tempi: dict[str, float]) -> list[dict[str, Any]]:
    # una riga per campo (anche se la chiamata è fallita: così l'errore resta registrato)
    lettura = risultato["lettura"]
    righe = []
    for campo, valore_vero in veri.items():
        riga = {
            "esecuzione": esecuzione,
            "tipo": documento.tipo, "numero": documento.numero,
            "condizione": documento.condizione,
            "fonte": fonte, "sigma": sigma, "nitidezza": nitidezza,
            "campo": campo, "valore_vero": valore_vero,
            "valore_letto": getattr(lettura, campo) if lettura is not None else None,
            "esito": esiti.get(campo),  # None se la chiamata è fallita
            "status": risultato["status"], "errore": risultato["errore"],
            "latenza_ms": risultato["latenza_ms"],
        }
        riga.update(tempi)  # una colonna per fase: sfocatura_ms, nitidezza_ms, confronto_ms
        righe.append(riga)
    return righe


def salva_righe(connessione: duckdb.DuckDBPyConnection, righe: list[dict]) -> None:
    # righe (dizionari) -> DataFrame pandas -> tabella "risultati" in DuckDB
    tabella = pd.DataFrame(righe)
    # la prima volta crea la tabella con le colonne del DataFrame (WHERE false: struttura senza righe)
    connessione.execute("CREATE TABLE IF NOT EXISTS risultati AS SELECT * FROM tabella WHERE false")
    connessione.execute("INSERT INTO risultati SELECT * FROM tabella")


def salva_tempi(connessione: duckdb.DuckDBPyConnection, esecuzione: datetime) -> None:
    # le durate registrate dal decoratore timer -> DataFrame pandas -> tabella "tempi"; poi svuota il registro
    if not REGISTRO:  # nessuna funzione cronometrata da salvare
        return
    # il DataFrame non si chiama "tempi": nell'SQL il nome indicherebbe la tabella, non la variabile
    tabella = pd.DataFrame(REGISTRO)
    tabella.insert(0, "esecuzione", esecuzione)  # colonna in prima posizione, uguale in tutte le righe
    connessione.execute("CREATE TABLE IF NOT EXISTS tempi AS SELECT * FROM tabella WHERE false")
    connessione.execute("INSERT INTO tempi SELECT * FROM tabella")
    REGISTRO.clear()  # le voci salvate non vanno salvate di nuovo con il documento successivo
