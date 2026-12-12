"""Test delle funzioni che decidono i risultati (stile del Modulo 1, lezione 05_testing).

Eseguire dalla cartella project_work con: pytest -v
Non usano Ollama né il database dell'esperimento.
"""

import numpy as np
import pytest

from confronto import esito
from dataset import Documento
from sfocatura import sfoca, varianza_laplaciano


@pytest.fixture
def scacchiera() -> np.ndarray:
    """Immagine finta 64×64: quadrati bianchi e neri di 8 pixel, piena di bordi netti."""
    righe, colonne = np.indices((64, 64))
    bianco = (righe // 8 + colonne // 8) % 2 == 0
    immagine = np.zeros((64, 64, 3), dtype=np.uint8)
    immagine[bianco] = 255
    return immagine


@pytest.mark.parametrize("letto, atteso", [
    ("ALII", "corretto"),      # maiuscole diverse: dopo normalizza è uguale
    (None, "astensione"),      # null JSON
    ("null", "astensione"),    # il modello scrive null come testo
    ("ALL", "errore"),         # risponde, ma sbaglia
])
def test_esito(letto: str | None, atteso: str) -> None:
    assert esito("Alii", letto) == atteso


def test_sigma_zero_restituisce_l_originale(scacchiera: np.ndarray) -> None:
    assert sfoca(scacchiera, 0) is scacchiera


def test_nitidezza_cala_al_crescere_di_sigma(scacchiera: np.ndarray) -> None:
    nitidezze = [varianza_laplaciano(sfoca(scacchiera, s)) for s in (0, 2, 4)]
    assert nitidezze[0] > nitidezze[1] > nitidezze[2]


def test_riflesso_escluso() -> None:
    with pytest.raises(ValueError):
        Documento("alb_id", 65)
