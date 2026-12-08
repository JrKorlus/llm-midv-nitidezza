"""Punto d'ingresso della pipeline: prepara il campione, esegue l'esperimento e (più avanti) l'analisi."""

import sys
from pathlib import Path

import duckdb

from analisi import grafico_esiti, tabella_esiti, ultima_esecuzione
from dataset import campiona, iter_documenti, salva_documenti
from esperimento import esegui_esperimento
from llm import ISTRUZIONI

PROGETTO = Path(__file__).resolve().parent.parent
DATI = PROGETTO / "dati"
RADICE_MIDV = DATI / "raw" / "midv2020"
CARTELLA_SEGMENTATE = DATI / "processed" / "segmentate"
DATABASE = DATI / "processed" / "esperimento.duckdb"
CARTELLA_GRAFICI = DATI / "processed" / "grafici"


def documenti_presenti() -> bool:
    """True se il database ha già la tabella documenti."""
    if not DATABASE.exists():
        return False
    with duckdb.connect(str(DATABASE), read_only=True) as connessione:
        tabelle = connessione.execute(
            "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'documenti'").fetchall()
    return tabelle[0][0] > 0


def prepara_dataset() -> None:
    """Campiona i documenti, salva le foto segmentate e scrive la tabella documenti."""
    campione = campiona(seed=42, n_per_tipo=8, n_dev_per_tipo=1)
    documenti = iter_documenti(RADICE_MIDV, campione, CARTELLA_SEGMENTATE)
    salva_documenti(documenti, DATABASE)
    print("Documenti salvati in", DATABASE)


def calibra_sigmi() -> None:
    """Calibrazione sul dev: pochi sigma distanti, per vedere dove il modello comincia a cedere."""
    id_esecuzione = esegui_esperimento(
        DATABASE, RADICE_MIDV, CARTELLA_SEGMENTATE, split="dev", sigmi=(0, 6, 8, 12),
        modello="qwen3.5:4b", istruzioni=ISTRUZIONI, seed=42, limite=3,
    )
    print("Calibrazione salvata come esecuzione", id_esecuzione)


def analizza() -> None:
    """Tabelle degli esiti dell'ultima esecuzione (per condizione d'immagine e per campo) e grafico."""
    id_esecuzione = ultima_esecuzione(DATABASE)
    per_immagine = tabella_esiti(DATABASE, id_esecuzione, per="tipo_immagine")
    per_campo = tabella_esiti(DATABASE, id_esecuzione, per="campo")
    print(f"Esecuzione {id_esecuzione}, esiti per condizione d'immagine:")
    print(per_immagine.round(2).to_string(index=False))
    print(f"\nEsecuzione {id_esecuzione}, esiti per campo:")
    print(per_campo.round(2).to_string(index=False))
    percorso_png = CARTELLA_GRAFICI / f"esiti_esecuzione_{id_esecuzione}.png"
    grafico_esiti(per_immagine, percorso_png, f"Esiti per σ, esecuzione {id_esecuzione}")
    print("\nGrafico salvato in", percorso_png)


PASSI = {"calibra": calibra_sigmi, "analizza": analizza}


if __name__ == "__main__":
    # La tabella documenti si crea una volta sola: i risultati la citano e non va ricreata.
    if not documenti_presenti():
        prepara_dataset()
    passo = sys.argv[1] if len(sys.argv) > 1 else "analizza"
    PASSI[passo]()
