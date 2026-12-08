"""Analisi dei risultati in DuckDB con SQL e pandas: esiti per sigma, nitidezza e condizione d'immagine; grafici con matplotlib."""

from pathlib import Path

import duckdb
import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

matplotlib.use("Agg")  # disegna su file, senza aprire finestre

# Colori, marcatori ed etichette dei tre esiti: sempre gli stessi, nello stesso ordine.
ESITI = {
    "corretto": ("#257de0", "o"),
    "astensione": ("#f47230", "s"),
    "errore": ("#00b894", "^"),
}


def ultima_esecuzione(percorso_db: Path) -> int:
    """Id dell'esecuzione più recente."""
    with duckdb.connect(str(percorso_db), read_only=True) as connessione:
        return connessione.execute("SELECT MAX(id_esecuzione) FROM esecuzioni").fetchall()[0][0]


def tabella_esiti(percorso_db: Path, id_esecuzione: int, per: str = "tipo_immagine") -> pd.DataFrame:
    """Quota di campi corretti, astenuti e sbagliati per (per, sigma), con la nitidezza media.

    per: la colonna con cui raggruppare oltre a sigma, per esempio tipo_immagine o campo.
    """
    if per not in ("tipo_immagine", "campo"):
        raise ValueError(f"raggruppamento non previsto: {per}")
    with duckdb.connect(str(percorso_db), read_only=True) as connessione:
        return connessione.execute(f"""
            SELECT {per},
                   sigma,
                   COUNT(*)                                                AS n_campi,
                   AVG(CASE WHEN esito = 'corretto'   THEN 1 ELSE 0 END)   AS corretto,
                   AVG(CASE WHEN esito = 'astensione' THEN 1 ELSE 0 END)   AS astensione,
                   AVG(CASE WHEN esito = 'errore'     THEN 1 ELSE 0 END)   AS errore,
                   AVG(nitidezza)                                          AS nitidezza_media
            FROM risultati
            WHERE id_esecuzione = ?
            GROUP BY {per}, sigma
            ORDER BY {per}, sigma
        """, [id_esecuzione]).df()


def grafico_esiti(tabella: pd.DataFrame, percorso_png: Path, titolo: str) -> None:
    """Un pannello per condizione d'immagine: quota dei tre esiti al crescere di sigma."""
    gruppi = list(tabella.groupby("tipo_immagine"))
    figura, assi = plt.subplots(1, len(gruppi), figsize=(4 * len(gruppi), 3.6), sharey=True, squeeze=False)
    for asse, (tipo_immagine, gruppo) in zip(assi[0], gruppi):
        for esito, (colore, marcatore) in ESITI.items():
            asse.plot(gruppo["sigma"], gruppo[esito], color=colore, marker=marcatore,
                      linewidth=2, markersize=7, label=esito)
            asse.annotate(esito, (gruppo["sigma"].iloc[-1], gruppo[esito].iloc[-1]),
                          xytext=(6, 0), textcoords="offset points", va="center",
                          fontsize=8, color="#666666")
        asse.set_title(tipo_immagine, fontsize=10)
        asse.set_xlabel("σ della sfocatura (pixel)", color="#666666")
        asse.set_ylim(-0.05, 1.05)
        asse.grid(color="#e7e7e7", linewidth=0.8)
        asse.spines[["top", "right"]].set_visible(False)
    assi[0][0].set_ylabel("quota dei campi", color="#666666")
    assi[0][0].legend(frameon=False, fontsize=8, loc="center left")
    figura.suptitle(titolo, fontsize=11)
    figura.tight_layout()
    percorso_png.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(percorso_png, dpi=150)
    plt.close(figura)
