import math

import numpy as np

from cronometro import timer


@timer
def sfoca(immagine: np.ndarray, sigma: float) -> np.ndarray:
    """Sfoca un'immagine uint8 con un filtro gaussiano di deviazione standard sigma (in pixel); con sigma = 0 la restituisce così com'è."""

    def nucleo_gaussiano(sigma: float) -> np.ndarray:
        # pesi della campana di Gauss da -3σ a +3σ, normalizzati a somma 1 (l'immagine non schiarisce né scurisce)
        raggio = math.ceil(3 * sigma)
        x = np.arange(-raggio, raggio + 1)
        pesi = np.exp(-(x ** 2) / (2 * sigma ** 2))
        return pesi / pesi.sum()

    def convolvi_lungo_asse(immagine: np.ndarray, nucleo: np.ndarray, asse: int) -> np.ndarray:
        # media pesata dei vicini lungo un solo asse (0 = verticale, 1 = orizzontale), bordi specchiati
        raggio = len(nucleo) // 2
        margini = [(0, 0)] * immagine.ndim
        margini[asse] = (raggio, raggio)
        estesa = np.pad(immagine, margini, mode="reflect")
        lunghezza = immagine.shape[asse]
        risultato = np.zeros(immagine.shape, dtype=np.float32)
        finestra = [slice(None)] * immagine.ndim
        # il ciclo è sui pesi (una ventina), non sui pixel: ogni giro somma tutta l'immagine spostata di un passo
        for spostamento, peso in enumerate(nucleo):
            finestra[asse] = slice(spostamento, spostamento + lunghezza)
            risultato += np.float32(peso) * estesa[tuple(finestra)]
        return risultato

    if sigma == 0:
        return immagine
    # filtro separabile: prima le righe, poi le colonne (74 operazioni per pixel invece di 1369 con σ = 6)
    nucleo = nucleo_gaussiano(sigma)
    righe = convolvi_lungo_asse(immagine.astype(np.float32), nucleo, asse=1)
    colonne = convolvi_lungo_asse(righe, nucleo, asse=0)
    return np.clip(np.round(colonne), 0, 255).astype(np.uint8)


@timer
def varianza_laplaciano(immagine: np.ndarray, passo: int = 4) -> float:
    """Indice di nitidezza: log10 della varianza del Laplaciano dell'immagine in grigio (più alto = più nitida)."""
    # grigio: media pesata dei 3 canali (pesi della luminosità percepita), prodotto matrice-vettore con @
    grigio = immagine.astype(np.float64) @ np.array([0.299, 0.587, 0.114])
    # Laplaciano: i 4 vicini (sopra, sotto, sinistra, destra) a distanza "passo" meno 4 volte il pixel centrale,
    # tutto con lo slicing (viste spostate di passo pixel), senza cicli; i bordi dell'immagine restano fuori.
    # passo 4 e non 1: con i vicini adiacenti l'indice crolla già a σ = 3 (misura il rumore tra pixel,
    # non le lettere); a distanza 4 scende di circa 1 (in log10) a ogni raddoppio di σ
    p = passo
    laplaciano = (grigio[:-2 * p, p:-p] + grigio[2 * p:, p:-p] + grigio[p:-p, :-2 * p] + grigio[p:-p, 2 * p:]
                  - 4 * grigio[p:-p, p:-p])
    # log10: i valori vanno da ~10 000 a ~1, in scala logaritmica diventano ~4 ... ~0
    return float(np.log10(laplaciano.var()))
