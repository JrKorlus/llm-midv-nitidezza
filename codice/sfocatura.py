"""Sfocatura delle immagini: filtro gaussiano a sigma noti e misura della nitidezza (varianza del Laplaciano), in NumPy."""

import math
from collections.abc import Iterable, Iterator

import numpy as np


def nucleo_gaussiano(sigma: float) -> np.ndarray:
    """Pesi del filtro gaussiano 1D, da -3σ a +3σ, normalizzati a somma 1."""
    raggio = math.ceil(3 * sigma)
    x = np.arange(-raggio, raggio + 1)
    pesi = np.exp(-(x ** 2) / (2 * sigma ** 2))
    return pesi / pesi.sum()


def convolvi_lungo_asse(immagine: np.ndarray, nucleo: np.ndarray, asse: int) -> np.ndarray:
    """Convoluzione 1D lungo un asse (0 = colonne, 1 = righe), con i bordi riflessi."""
    raggio = len(nucleo) // 2
    margini = [(0, 0)] * immagine.ndim
    margini[asse] = (raggio, raggio)
    estesa = np.pad(immagine, margini, mode="reflect")
    lunghezza = immagine.shape[asse]
    risultato = np.zeros(immagine.shape, dtype=np.float32)
    finestra = [slice(None)] * immagine.ndim
    for spostamento, peso in enumerate(nucleo):
        finestra[asse] = slice(spostamento, spostamento + lunghezza)
        risultato += np.float32(peso) * estesa[tuple(finestra)]
    return risultato


def sfoca(immagine: np.ndarray, sigma: float) -> np.ndarray:
    """Sfocatura gaussiana di un'immagine uint8; con sigma = 0 restituisce l'immagine così com'è."""
    if immagine.dtype != np.uint8:
        raise TypeError(f"serve un'immagine uint8, non {immagine.dtype}")
    if sigma == 0:
        return immagine
    nucleo = nucleo_gaussiano(sigma)
    righe = convolvi_lungo_asse(immagine.astype(np.float32), nucleo, asse=1)
    colonne = convolvi_lungo_asse(righe, nucleo, asse=0)
    return np.clip(np.round(colonne), 0, 255).astype(np.uint8)


def varianza_laplaciano(immagine: np.ndarray) -> float:
    """Indice di nitidezza: varianza del Laplaciano dell'immagine in scala di grigi (più alto = più nitida)."""
    if immagine.dtype != np.uint8:
        raise TypeError(f"serve un'immagine uint8, non {immagine.dtype}")
    grigio = immagine[..., :3].astype(np.float64) @ np.array([0.299, 0.587, 0.114])
    laplaciano = (grigio[:-2, 1:-1] + grigio[2:, 1:-1] + grigio[1:-1, :-2] + grigio[1:-1, 2:]
                  - 4 * grigio[1:-1, 1:-1])
    return float(laplaciano.var())


def iter_sfocature(immagine: np.ndarray, sigmi: Iterable[float]) -> Iterator[tuple[float, np.ndarray, float]]:
    """Per ogni sigma produce (sigma, immagine sfocata, varianza del Laplaciano), una variante alla volta."""
    for sigma in sigmi:
        sfocata = sfoca(immagine, sigma)
        yield sigma, sfocata, varianza_laplaciano(sfocata)
