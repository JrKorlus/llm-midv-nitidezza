from datetime import datetime
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from dataset import Documento

DATABASE = Path("dati/processed/esperimento.duckdb")


def righe_risultato(esecuzione: datetime, documento: Documento, fonte: str, sigma: float,
                    nitidezza: float, veri: dict[str, str], risultato: dict[str, Any],
                    esiti: dict[str, str]) -> list[dict[str, Any]]:
    # una riga per campo (anche se la chiamata è fallita: così l'errore resta registrato)
    lettura = risultato["lettura"]
    righe = []
    for campo, valore_vero in veri.items():
        righe.append({
            "esecuzione": esecuzione,
            "tipo": documento.tipo, "numero": documento.numero,
            "condizione": documento.condizione,
            "fonte": fonte, "sigma": sigma, "nitidezza": nitidezza,
            "campo": campo, "valore_vero": valore_vero,
            "valore_letto": getattr(lettura, campo) if lettura is not None else None,
            "esito": esiti.get(campo),  # None se la chiamata è fallita
            "status": risultato["status"], "errore": risultato["errore"],
            "latenza_ms": risultato["latenza_ms"],
        })
    return righe


def salva_righe(connessione: duckdb.DuckDBPyConnection, righe: list[dict]) -> None:
    # righe (dizionari) -> DataFrame pandas -> tabella "risultati" in DuckDB
    tabella = pd.DataFrame(righe)
    # la prima volta crea la tabella con le colonne del DataFrame (WHERE false: struttura senza righe)
    connessione.execute("CREATE TABLE IF NOT EXISTS risultati AS SELECT * FROM tabella WHERE false")
    connessione.execute("INSERT INTO risultati SELECT * FROM tabella")
