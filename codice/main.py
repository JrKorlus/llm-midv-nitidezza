"""Punto d'ingresso della pipeline: prepara il campione, poi (più avanti) esperimento e analisi."""

from pathlib import Path

from dataset import campiona, iter_documenti, salva_documenti

PROGETTO = Path(__file__).resolve().parent.parent
DATI = PROGETTO / "dati"
RADICE_MIDV = DATI / "raw" / "midv2020"
CARTELLA_SEGMENTATE = DATI / "processed" / "segmentate"
DATABASE = DATI / "processed" / "esperimento.duckdb"


def prepara_dataset() -> None:
    """Campiona i documenti, salva le foto segmentate e scrive la tabella documenti."""
    campione = campiona(seed=42, n_per_tipo=8, n_dev_per_tipo=1)
    documenti = iter_documenti(RADICE_MIDV, campione, CARTELLA_SEGMENTATE)
    salva_documenti(documenti, DATABASE)
    print("Documenti salvati in", DATABASE)


if __name__ == "__main__":
    prepara_dataset()
