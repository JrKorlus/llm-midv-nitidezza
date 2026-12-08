"""Segmentazione della foto: ritaglio e raddrizzamento del documento con i 4 angoli annotati.

Solo NumPy per i calcoli; matplotlib solo per leggere i JPG e scrivere i PNG.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def leggi_immagine(percorso: Path) -> np.ndarray:
    """Carica un JPG o un PNG come array (altezza, larghezza, 3) uint8 RGB, così come è salvato (senza rotazione EXIF).

    plt.imread legge i PNG come float32 da 0 a 1 con 4 canali (RGBA): li riporta a uint8 RGB.
    """
    immagine = plt.imread(percorso)
    if immagine.dtype != np.uint8:
        immagine = np.round(immagine * 255).astype(np.uint8)
    return immagine[..., :3]


def quad_nel_file(doc_quad: tuple[tuple[int, int], ...], altezza_file: int, ruotata: bool) -> tuple[tuple[int, int], ...]:
    """Porta gli angoli annotati nel sistema di riferimento del file salvato.

    Le annotazioni delle foto Samsung sono riferite alla foto ruotata di 90° in senso orario
    (EXIF orientation 6); il file è salvato senza rotazione.
    """
    if not ruotata:
        return doc_quad
    return tuple((y, altezza_file - 1 - x) for x, y in doc_quad)


def dimensioni_segmentata(doc_quad: tuple[tuple[int, int], ...], proporzione: float) -> tuple[int, int]:
    """Larghezza e altezza del ritaglio: lato lungo medio nella foto, altezza dalla proporzione del template."""
    angoli = np.array(doc_quad, dtype=np.float64)
    lato_alto = np.linalg.norm(angoli[1] - angoli[0])
    lato_basso = np.linalg.norm(angoli[2] - angoli[3])
    larghezza = round(float(lato_alto + lato_basso) / 2)
    altezza = round(larghezza / proporzione)
    return larghezza, altezza


def omografia(da: np.ndarray, a: np.ndarray) -> np.ndarray:
    """Matrice 3×3 della trasformazione prospettica che porta i 4 punti `da` nei 4 punti `a`."""
    righe = []
    termini_noti = []
    for (x, y), (u, v) in zip(da, a):
        righe.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        righe.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        termini_noti.extend([u, v])
    h = np.linalg.solve(np.array(righe, dtype=np.float64), np.array(termini_noti, dtype=np.float64))
    return np.append(h, 1.0).reshape(3, 3)


def interpola(immagine: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Colore dell'immagine nei punti (x, y) non interi, interpolando i 4 pixel vicini; nero fuori dall'immagine."""
    altezza, larghezza = immagine.shape[:2]
    dentro = (x >= 0) & (x <= larghezza - 1) & (y >= 0) & (y <= altezza - 1)
    x = np.clip(x, 0, larghezza - 1)
    y = np.clip(y, 0, altezza - 1)
    x0 = np.minimum(np.floor(x).astype(np.int64), larghezza - 2)
    y0 = np.minimum(np.floor(y).astype(np.int64), altezza - 2)
    dx = (x - x0)[:, np.newaxis]
    dy = (y - y0)[:, np.newaxis]
    alto_sx = immagine[y0, x0].astype(np.float32)
    alto_dx = immagine[y0, x0 + 1].astype(np.float32)
    basso_sx = immagine[y0 + 1, x0].astype(np.float32)
    basso_dx = immagine[y0 + 1, x0 + 1].astype(np.float32)
    colore = (alto_sx * (1 - dx) * (1 - dy) + alto_dx * dx * (1 - dy)
              + basso_sx * (1 - dx) * dy + basso_dx * dx * dy)
    colore[~dentro] = 0
    return np.round(colore).astype(np.uint8)


def segmenta(foto: np.ndarray, doc_quad: tuple[tuple[int, int], ...], larghezza: int, altezza: int) -> np.ndarray:
    """Ritaglia e raddrizza il documento in un'immagine larghezza × altezza.

    Per ogni pixel del ritaglio si calcola da quale punto della foto prendere il colore
    (trasformazione all'indietro: così non restano buchi).
    """
    rettangolo = np.array([[0, 0], [larghezza - 1, 0], [larghezza - 1, altezza - 1], [0, altezza - 1]],
                          dtype=np.float64)
    matrice = omografia(rettangolo, np.array(doc_quad, dtype=np.float64))
    righe, colonne = np.indices((altezza, larghezza))
    punti = np.stack([colonne.ravel(), righe.ravel(), np.ones(altezza * larghezza)])
    x, y, w = matrice @ punti
    return interpola(foto, x / w, y / w).reshape(altezza, larghezza, foto.shape[2])


def salva_segmentata(percorso_foto: Path, percorso_template: Path, doc_quad: tuple[tuple[int, int], ...],
                     ruotata: bool, percorso_png: Path) -> None:
    """Segmenta la foto e la salva in PNG; se il PNG esiste già non fa niente."""
    if percorso_png.exists():
        return
    altezza_t, larghezza_t = leggi_immagine(percorso_template).shape[:2]
    foto = leggi_immagine(percorso_foto)
    quad = quad_nel_file(doc_quad, foto.shape[0], ruotata)
    larghezza, altezza = dimensioni_segmentata(quad, larghezza_t / altezza_t)
    segmentata = segmenta(foto, quad, larghezza, altezza)
    percorso_png.parent.mkdir(parents=True, exist_ok=True)
    plt.imsave(percorso_png, segmentata)
