from datetime import datetime
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from confronto import ESITI
from dataset import Documento
from llm import RispostaDocumento

DATABASE = Path("dati/processed/esperimento.duckdb")


# Due tabelle, una per ogni "cosa" che succede, ognuna con una riga per ogni volta che succede:
#   chiamate - una riga per chiamata al modello (documento, fonte, σ, com'è andata, durata di ogni fase)
#   campi    - una riga per campo letto, collegata alla sua chiamata da id_chiamata


def ultimo_id_chiamata(connessione: duckdb.DuckDBPyConnection) -> int:
    # il numero più alto già usato, così una nuova run continua da lì; 0 se la tabella non esiste ancora
    esiste = connessione.execute(
        "SELECT COUNT(*) FROM duckdb_tables() WHERE table_name = 'chiamate'").fetchall()[0][0]
    if not esiste:
        return 0
    return connessione.execute("SELECT COALESCE(MAX(id_chiamata), 0) FROM chiamate").fetchall()[0][0]


def riga_chiamata(id_chiamata: int, esecuzione: datetime, documento: Documento, fonte: str,
                  sigma: float, nitidezza: float, risultato: dict[str, Any],
                  tempi: dict[str, float]) -> dict[str, Any]:
    # una riga per chiamata: chi, quale variante, com'è andata, quanto è durata
    riga = {
        "id_chiamata": id_chiamata, "esecuzione": esecuzione,
        "tipo": documento.tipo, "numero": documento.numero, "condizione": documento.condizione,
        "fonte": fonte, "sigma": sigma, "nitidezza": nitidezza,
        "status": risultato["status"], "errore": risultato["errore"],
    }
    riga.update(tempi)  # una colonna per funzione cronometrata: sfoca_s, interroga_llm_s, ...
    return riga


def righe_campi(id_chiamata: int, veri: dict[str, str], lettura: RispostaDocumento | None,
                esiti: dict[str, str]) -> list[dict[str, Any]]:
    # una riga per campo (anche se la chiamata è fallita: valore letto ed esito restano vuoti)
    righe = []
    for campo, valore_vero in veri.items():
        righe.append({
            "id_chiamata": id_chiamata, "campo": campo, "valore_vero": valore_vero,
            "valore_letto": getattr(lettura, campo) if lettura is not None else None,
            "esito": esiti.get(campo),  # None se la chiamata è fallita
        })
    return righe


def aggiungi_quote(chiamate: pd.DataFrame, campi: pd.DataFrame) -> pd.DataFrame:
    # a ogni chiamata aggiunge la percentuale dei suoi campi per esito: quota_corretto, quota_astensione, quota_errore
    # crosstab conta le combinazioni (id_chiamata, esito): una riga per chiamata, una colonna per esito;
    # normalize="index" divide ogni riga per il suo totale (i campi di quella chiamata: 4, o 3 in lva_passport/92)
    quote = pd.crosstab(campi["id_chiamata"], campi["esito"], normalize="index") * 100
    # reindex: sempre tutte e 3 le colonne, anche se un esito non compare mai in questo documento (0%)
    quote = quote.reindex(columns=list(ESITI), fill_value=0).add_prefix("quota_").round(1).astype(float)
    # merge "left": tutte le chiamate restano; una chiamata fallita non ha esiti, quindi le sue quote sono NaN (NULL)
    return chiamate.merge(quote, left_on="id_chiamata", right_index=True, how="left")


def salva_documento(connessione: duckdb.DuckDBPyConnection, chiamate: list[dict[str, Any]],
                    campi: list[dict[str, Any]]) -> None:
    # le righe di un documento -> DataFrame pandas (con le quote degli esiti) -> tabelle "chiamate" e "campi"
    tabella_campi = pd.DataFrame(campi)
    tabella_chiamate = aggiungi_quote(pd.DataFrame(chiamate), tabella_campi)
    salva_tabella(connessione, "chiamate", tabella_chiamate)
    salva_tabella(connessione, "campi", tabella_campi)


def salva_tabella(connessione: duckdb.DuckDBPyConnection, nome: str, tabella: pd.DataFrame) -> None:
    # DataFrame pandas -> tabella "nome" in DuckDB
    # il nome è nell'f-string perché in SQL un nome di tabella non può essere un parametro "?";
    # qui arriva solo dal nostro codice ("chiamate", "campi"), mai da fuori
    # la prima volta crea la tabella con le colonne del DataFrame (WHERE false: struttura senza righe)
    connessione.execute(f"CREATE TABLE IF NOT EXISTS {nome} AS SELECT * FROM tabella WHERE false")
    # BY NAME: le colonne si abbinano per nome, non per posizione (l'ordine delle colonne dei tempi
    # dipende dall'ordine in cui sono importati i moduli con @timer)
    connessione.execute(f"INSERT INTO {nome} BY NAME SELECT * FROM tabella")