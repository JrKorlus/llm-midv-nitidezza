"""Indice dei documenti MIDV-2020 con il nome vero e split dev/test per documento (le varianti restano insieme)."""

import json
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass
from enum import StrEnum
from itertools import groupby
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from segmentazione import salva_segmentata


class Tipo(StrEnum):
    """I 10 tipi di documento di MIDV-2020; il valore è il nome usato nelle cartelle e nei JSON."""

    ALB_ID = "alb_id"
    AZE_PASSPORT = "aze_passport"
    ESP_ID = "esp_id"
    EST_ID = "est_id"
    FIN_ID = "fin_id"
    GRC_PASSPORT = "grc_passport"
    LVA_PASSPORT = "lva_passport"
    RUS_INTERNALPASSPORT = "rus_internalpassport"
    SRB_PASSPORT = "srb_passport"
    SVK_ID = "svk_id"


@dataclass(frozen=True)
class Documento:
    """Un documento del campione: identità, condizione di scatto, valori veri e percorsi delle tre immagini.

    I percorsi sono relativi: foto e template alla radice del dataset, la foto segmentata alla
    cartella in cui viene salvata.
    """

    id: str
    tipo: Tipo
    numero: int
    split: str
    telefono: str
    condizione: str
    surname: str
    name: str
    number: str | None
    birth_date: str
    template: Path
    foto: Path
    foto_segmentata: Path


def condizione_di_scatto(numero: int) -> tuple[str, str]:
    """Telefono e condizione di scatto della foto NN, dalla tabella del readme di MIDV-2020."""
    tabella = (
        (range(0, 10), "iPhone XR", "distorsione prospettica"),
        (range(10, 20), "Samsung S10", "distorsione prospettica"),
        (range(20, 25), "iPhone XR", "altri documenti"),
        (range(25, 30), "Samsung S10", "altri documenti"),
        (range(30, 35), "iPhone XR", "tastiera"),
        (range(35, 40), "Samsung S10", "tastiera"),
        (range(40, 45), "iPhone XR", "luce naturale"),
        (range(45, 50), "Samsung S10", "luce naturale"),
        (range(50, 55), "iPhone XR", "tavolo"),
        (range(55, 60), "Samsung S10", "tavolo"),
        (range(60, 65), "iPhone XR", "riflesso"),
        (range(65, 70), "Samsung S10", "riflesso"),
        (range(70, 80), "iPhone XR", "poca luce"),
        (range(80, 90), "Samsung S10", "poca luce"),
        (range(90, 95), "iPhone XR", "stoffa"),
        (range(95, 100), "Samsung S10", "stoffa"),
    )
    for numeri, telefono, condizione in tabella:
        if numero in numeri:
            return telefono, condizione
    raise ValueError(f"numero fuori da 0-99: {numero}")


def campiona(seed: int, n_per_tipo: int, n_dev_per_tipo: int) -> Iterator[tuple[Tipo, int, str]]:
    """Estrae n_per_tipo documenti per tipo, escluso il riflesso: i primi n_dev_per_tipo in dev, gli altri in test."""
    numeri_validi = []
    for numero in range(100):
        _, condizione = condizione_di_scatto(numero)
        if condizione == "riflesso":
            continue
        numeri_validi.append(numero)

    rng = np.random.default_rng(seed)
    for tipo in Tipo:
        estratti = rng.choice(numeri_validi, size=n_per_tipo, replace=False)
        for posizione, numero in enumerate(estratti):
            split = "dev" if posizione < n_dev_per_tipo else "test"
            yield tipo, int(numero), split


def leggi_annotazioni(radice: Path, tipo: Tipo) -> tuple[dict, dict]:
    """Legge i JSON di annotazione di un tipo: (template, foto)."""
    percorso_template = radice / "templates" / "annotations" / f"{tipo}.json"
    percorso_foto = radice / "photo" / "annotations" / f"{tipo}.json"
    with (
        open(percorso_template, encoding="utf-8") as f_template,
        open(percorso_foto, encoding="utf-8") as f_foto,
    ):
        return json.load(f_template), json.load(f_foto)


def voce_immagine(annotazioni: dict, numero: int) -> dict:
    """Restituisce la voce di _via_img_metadata dell'immagine NN.jpg."""
    nome = f"{numero:02d}.jpg"
    return next(filter(lambda voce: voce["filename"] == nome,
                       annotazioni["_via_img_metadata"].values()))


def valore_campo(voce: dict, campo: str) -> str | None:
    """Valore di un campo del template, o None se il campo non è annotato."""
    for regione in voce["regions"]:
        if regione["region_attributes"]["field_name"] == campo:
            return regione["region_attributes"]["value"]
    return None


def leggi_doc_quad(voce: dict) -> tuple[tuple[int, int], ...]:
    """I 4 angoli del documento nella foto, in senso orario dall'alto a sinistra."""
    for regione in voce["regions"]:
        if regione["region_attributes"]["field_name"] == "doc_quad":
            forma = regione["shape_attributes"]
            return tuple(zip(forma["all_points_x"], forma["all_points_y"]))
    raise ValueError(f"doc_quad assente in {voce['filename']}")


def iter_documenti(radice: Path, campione: Iterable[tuple[Tipo, int, str]],
                   cartella_segmentate: Path) -> Iterator[Documento]:
    """Costruisce un Documento per ogni (tipo, numero, split) del campione, leggendo le annotazioni una volta per tipo.

    Salva anche la foto segmentata in cartella_segmentate, se non esiste già.
    """
    for tipo, terne in groupby(campione, key=lambda terna: terna[0]):
        template_json, foto_json = leggi_annotazioni(radice, tipo)
        for _, numero, split in terne:
            voce_template = voce_immagine(template_json, numero)
            voce_foto = voce_immagine(foto_json, numero)
            telefono, condizione = condizione_di_scatto(numero)
            id_documento = f"{tipo}_{numero:02d}"
            nome_file = f"{numero:02d}.jpg"
            template = Path("templates", "images", tipo, nome_file)
            foto = Path("photo", "images", tipo, nome_file)
            foto_segmentata = Path(f"{id_documento}.png")
            salva_segmentata(radice / foto, radice / template, leggi_doc_quad(voce_foto),
                             telefono == "Samsung S10", cartella_segmentate / foto_segmentata)
            yield Documento(
                id=id_documento,
                tipo=tipo,
                numero=numero,
                split=split,
                telefono=telefono,
                condizione=condizione,
                # Il secondo cognome (surname_second) c'è solo nei documenti spagnoli: il cognome vero è
                # "primo secondo", come stampato; filter(None, ...) scarta il None degli altri tipi.
                surname=" ".join(filter(None, [valore_campo(voce_template, "surname"),
                                               valore_campo(voce_template, "surname_second")])),
                name=valore_campo(voce_template, "name"),
                number=valore_campo(voce_template, "number"),
                birth_date=valore_campo(voce_template, "birth_date"),
                template=template,
                foto=foto,
                foto_segmentata=foto_segmentata,
            )


def riga_documento(documento: Documento) -> dict:
    """Il Documento come dizionario di valori semplici (stringhe e numeri), pronto per DuckDB."""
    riga = asdict(documento)
    riga["tipo"] = str(documento.tipo)
    for campo in ("template", "foto", "foto_segmentata"):
        riga[campo] = riga[campo].as_posix()
    return riga


def salva_documenti(documenti: Iterable[Documento], percorso_db: Path) -> None:
    """Scrive i Documenti nella tabella documenti del database DuckDB, sostituendola se esiste."""
    tabella = pd.DataFrame(map(riga_documento, documenti))
    percorso_db.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(percorso_db)) as connessione:
        connessione.begin()
        connessione.execute("""
            CREATE OR REPLACE TABLE documenti (
                id              VARCHAR PRIMARY KEY,
                tipo            VARCHAR NOT NULL,
                numero          INTEGER NOT NULL,
                split           VARCHAR NOT NULL,
                telefono        VARCHAR NOT NULL,
                condizione      VARCHAR NOT NULL,
                surname         VARCHAR NOT NULL,
                name            VARCHAR NOT NULL,
                number          VARCHAR,
                birth_date      VARCHAR NOT NULL,
                template        VARCHAR NOT NULL,
                foto            VARCHAR NOT NULL,
                foto_segmentata VARCHAR NOT NULL
            )
        """)
        connessione.register("tabella_documenti", tabella)
        connessione.execute("INSERT INTO documenti BY NAME SELECT * FROM tabella_documenti")
        connessione.commit()
