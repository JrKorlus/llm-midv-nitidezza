# Struttura dei dati (MIDV-2020, in dati/raw/midv2020/)
#
# midv2020/
#   readme.txt, license.txt, md5.txt
#   templates/                         foto template (documento ideale)
#     images/<tipo>/00.jpg ... 99.jpg
#     annotations/<tipo>.json          valori veri dei campi (surname, name, number, birth_date, ...)
#   photo/                             foto del documento scattate con il telefono
#     images/<tipo>/00.jpg ... 99.jpg
#     annotations/<tipo>.json          4 angoli del documento nella foto (doc_quad)
#
# <tipo> = alb_id, aze_passport, esp_id, est_id, fin_id, grc_passport, lva_passport,
#          rus_internalpassport, srb_passport, svk_id   (10 tipi x 100 documenti)
#
# Template e foto con lo stesso tipo e numero sono lo stesso documento
# (es. templates/images/alb_id/05.jpg e photo/images/alb_id/05.jpg).
#
# Formato dei JSON (VIA): _via_img_metadata -> per ogni immagine
#   {"filename": "05.jpg",
#    "regions": [{"shape_attributes": {...},
#                 "region_attributes": {"field_name": "surname", "value": "..."}}, ...]}
#
# Foto segmentate: ancora da creare (andranno in dati/processed/segmentate/).

import json
from collections.abc import Iterator
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from cronometro import timer

RADICE_MIDV = Path("dati/raw/midv2020")
CARTELLA_FOTO = RADICE_MIDV / "photo" / "images"
CARTELLA_TEMPLATE = RADICE_MIDV / "templates" / "images"
CARTELLA_ANNOTAZIONI_FOTO = RADICE_MIDV / "photo" / "annotations"
CARTELLA_ANNOTAZIONI_TEMPLATE = RADICE_MIDV / "templates" / "annotations"
CARTELLA_SEGMENTATE = Path("dati/processed/segmentate")

TIPI: tuple[str, ...] = (
    "alb_id",
    "aze_passport",
    "esp_id",
    "est_id",
    "fin_id",
    # "grc_passport",          escluso: alfabeto non latino (greco)
    "lva_passport",
    # "rus_internalpassport",  escluso: alfabeto non latino (cirillico)
    "srb_passport",
    "svk_id",
)

# le 3 fonti di ogni documento, nell'ordine in cui le restituisce for fonte, immagine in documento
FONTI: tuple[str, ...] = ("template", "foto", "segmentata")

# condizione di scatto per numero della foto (tabella del readme di MIDV-2020, senza il telefono)
CONDIZIONI: tuple[tuple[range, str], ...] = (
    (range(0, 20), "distorsione prospettica"),
    (range(20, 30), "documenti di testo"),
    (range(30, 40), "tastiera"),
    (range(40, 50), "luce naturale"),
    (range(50, 60), "tavolo"),
    # 60-69 "riflesso" escluso: il riflesso copre il testo e si confonderebbe con la sfocatura
    (range(70, 90), "poca luce"),
    (range(90, 100), "stoffa"),
)


@dataclass
class DatiDocumento:
    name: str
    surname: str
    surname_second: str | None  # secondo cognome: c'è solo in esp_id
    number: str | None
    birth_date: str


class Documento:
    def __init__(self, tipo: str, numero: int) -> None:
        # identità del documento
        self.tipo = tipo
        self.numero = numero
        # le 3 fonti (la segmentata dopo: le serve doc_quad, che a sua volta usa path_foto)
        self.path_template = CARTELLA_TEMPLATE / tipo / f"{numero:02d}.jpg"
        self.path_foto = CARTELLA_FOTO / tipo / f"{numero:02d}.jpg"
        # informazioni sulla foto
        self.condizione = self.condizione_di_scatto()
        self.doc_quad = self.leggi_doc_quad()
        self.path_foto_segmentata = self.trova_o_crea_segmentata()
        # valori veri (dal template)
        self.datidocumento = self.leggi_dati()

    def condizione_di_scatto(self) -> str:
        for intervallo, condizione in CONDIZIONI:
            if self.numero in intervallo:
                return condizione
        raise ValueError(f"numero fuori dalla tabella delle condizioni: {self.numero}")

    def trova_o_crea_segmentata(self) -> Path:
        path_foto_segmentata = CARTELLA_SEGMENTATE / f"{self.tipo}_{self.numero:02d}.png"
        if not path_foto_segmentata.exists():
            segmenta(self)
        return path_foto_segmentata

    @staticmethod
    @lru_cache
    def leggi_annotazioni(cartella_annotazioni: Path, tipo: str) -> dict:
        # statico: senza self la cache vale per tutti i documenti (un'apertura per file)
        with open(cartella_annotazioni / f"{tipo}.json", encoding="utf-8") as file:
            return json.load(file)

    def leggi_doc_quad(self) -> tuple[tuple[int, int], ...]:
        annotazioni_foto = self.leggi_annotazioni(CARTELLA_ANNOTAZIONI_FOTO, self.tipo)
        for voce in annotazioni_foto["_via_img_metadata"].values():
            if voce["filename"] == self.path_foto.name:
                for regione in voce["regions"]:
                    if regione["region_attributes"]["field_name"] == "doc_quad":
                        forma = regione["shape_attributes"]
                        return tuple(zip(forma["all_points_x"], forma["all_points_y"], strict=True))
        raise ValueError(f"doc_quad non trovato per {self.path_foto}")

    def leggi_dati(self) -> DatiDocumento:
        annotazioni_template = self.leggi_annotazioni(CARTELLA_ANNOTAZIONI_TEMPLATE, self.tipo)
        for voce in annotazioni_template["_via_img_metadata"].values():
            if voce["filename"] == self.path_template.name:
                campi = {regione["region_attributes"]["field_name"]: regione["region_attributes"].get("value")
                         for regione in voce["regions"]}
                return DatiDocumento(name=campi["name"], surname=campi["surname"],
                                     surname_second=campi.get("surname_second"),
                                     number=campi.get("number"), birth_date=campi["birth_date"])
        raise ValueError(f"dati non trovati per {self.path_template}")

    @timer
    def leggi_immagine(self, fonte: str) -> np.ndarray:
        if fonte == "template":
            return plt.imread(self.path_template)[..., :3]  # 5 template sono JPG CMYK: imread li dà in RGBA
        if fonte == "foto":
            foto = plt.imread(self.path_foto)
            # metà delle foto (Samsung) è salvata in orizzontale con EXIF "ruota di 90°", che imread ignora:
            # doc_quad è annotato sulla foto ruotata, quindi la ruotiamo noi (k=-1: senso orario)
            if foto.shape[1] > foto.shape[0]:
                foto = np.rot90(foto, k=-1)
            return foto
        if fonte == "segmentata":
            # il PNG ha 4 canali (RGBA) e imread lo legge in float 0-1: lo riportiamo a uint8 0-255 come i JPG
            return (plt.imread(self.path_foto_segmentata)[..., :3] * 255).astype(np.uint8)
        raise ValueError(f"fonte sconosciuta: {fonte}")

    def __iter__(self) -> Iterator[tuple[str, np.ndarray]]:
        # for fonte, immagine in documento: una fonte alla volta, letta solo quando il ciclo la chiede
        for fonte in FONTI:
            yield fonte, self.leggi_immagine(fonte)


@timer
def segmenta(documento: Documento) -> None:
    """Ritaglia e raddrizza il documento nella foto con i 4 angoli di doc_quad e lo salva in PNG."""

    def dimensioni_template(path_template: Path) -> tuple[int, int]:
        altezza, larghezza = plt.imread(path_template).shape[:2]
        return altezza, larghezza

    def omografia(da: list[tuple[int, int]], a: tuple[tuple[int, int], ...]) -> np.ndarray:
        # matrice 3x3 che porta ogni punto di "da" nel punto corrispondente di "a":
        # 4 coppie di punti -> 8 equazioni lineari nelle 8 incognite h0..h7 (h8 = 1)
        righe_a, termini_b = [], []
        for (x, y), (x_a, y_a) in zip(da, a, strict=True):
            righe_a.append([x, y, 1, 0, 0, 0, -x * x_a, -y * x_a])
            righe_a.append([0, 0, 0, x, y, 1, -x * y_a, -y * y_a])
            termini_b += [x_a, y_a]
        h = np.linalg.solve(np.array(righe_a, dtype=float), np.array(termini_b, dtype=float))
        return np.append(h, 1).reshape(3, 3)

    def raddrizza(foto: np.ndarray, matrice: np.ndarray, altezza: int, larghezza: int) -> np.ndarray:
        # all'indietro: per ogni pixel del risultato, dove cade nella foto (tutti insieme, senza cicli)
        y, x = np.indices((altezza, larghezza))
        den = matrice[2, 0] * x + matrice[2, 1] * y + matrice[2, 2]
        x_foto = (matrice[0, 0] * x + matrice[0, 1] * y + matrice[0, 2]) / den
        y_foto = (matrice[1, 0] * x + matrice[1, 1] * y + matrice[1, 2]) / den
        # vicino più prossimo: arrotondo le coordinate al pixel intero più vicino
        colonne = np.rint(x_foto).astype(int)
        righe = np.rint(y_foto).astype(int)
        # maschera: i punti che cadono dentro la foto (gli altri restano neri)
        dentro = (righe >= 0) & (righe < foto.shape[0]) & (colonne >= 0) & (colonne < foto.shape[1])
        risultato = np.zeros((altezza, larghezza, 3), dtype=foto.dtype)
        risultato[dentro] = foto[righe[dentro], colonne[dentro]]
        return risultato

    foto = documento.leggi_immagine("foto")
    altezza, larghezza = dimensioni_template(documento.path_template)
    # angoli del rettangolo nello stesso ordine di doc_quad: alto-sx, alto-dx, basso-dx, basso-sx
    angoli_rettangolo = [(0, 0), (larghezza - 1, 0), (larghezza - 1, altezza - 1), (0, altezza - 1)]
    matrice = omografia(angoli_rettangolo, documento.doc_quad)
    segmentata = raddrizza(foto, matrice, altezza, larghezza)
    CARTELLA_SEGMENTATE.mkdir(parents=True, exist_ok=True)
    plt.imsave(CARTELLA_SEGMENTATE / f"{documento.tipo}_{documento.numero:02d}.png", segmentata)
