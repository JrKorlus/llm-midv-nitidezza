"""Schema Pydantic della risposta e chiamata a qwen3.5:4b in Ollama (num_ctx 8192, think=False)."""

import io

import matplotlib.pyplot as plt
import numpy as np
from ollama import chat
from pydantic import BaseModel, Field, ValidationError

ISTRUZIONI = (
    "Leggi dall'immagine di un documento d'identità quattro campi: cognome (surname), "
    "nome (name), numero del documento (number) e data di nascita (birth_date). "
    "Trascrivi ogni valore esattamente come è scritto, con lo stesso alfabeto e lo stesso "
    "formato, senza tradurre né traslitterare. "
    "Per il numero del documento leggi il numero identificativo principale, stampato vicino "
    "a un'etichetta di numero (No., Nº, Number, DNI...); non leggere codici secondari come "
    "il numero di supporto, codici di serie o la zona MRZ in basso. "
    "Se non riesci a leggere un campo con certezza, restituisci null per quel campo "
    "invece di indovinare."
)


class LetturaDocumento(BaseModel):
    """I quattro campi letti dal modello: None vuol dire che il modello si astiene."""

    surname: str | None = Field(description="cognome come scritto sul documento, null se illeggibile")
    name: str | None = Field(description="nome come scritto sul documento, null se illeggibile")
    number: str | None = Field(description="numero identificativo principale del documento, vicino a "
                                           "un'etichetta di numero (No., Nº, Number, DNI...), non codici "
                                           "secondari né MRZ; null se illeggibile")
    birth_date: str | None = Field(description="data di nascita come scritta, null se illeggibile")


def codifica_png(immagine: np.ndarray) -> bytes:
    """L'immagine come file PNG in memoria, senza scriverla su disco."""
    buffer = io.BytesIO()
    plt.imsave(buffer, immagine, format="png")
    return buffer.getvalue()


def leggi_documento(immagine: np.ndarray, modello: str, istruzioni: str,
                    seed: int) -> tuple[LetturaDocumento | None, str, dict]:
    """Chiede al modello i quattro campi; restituisce la lettura validata (None se il JSON non è valido),
    il testo grezzo della risposta e i metadati della chiamata."""
    risposta = chat(
        model=modello,
        messages=[
            {"role": "system", "content": istruzioni},
            {"role": "user", "content": "Leggi i quattro campi di questo documento.",
             "images": [codifica_png(immagine)]},
        ],
        format=LetturaDocumento.model_json_schema(),
        options={"temperature": 0, "seed": seed, "num_ctx": 8192},
        think=False,
    )
    testo = risposta.message.content
    try:
        lettura = LetturaDocumento.model_validate_json(testo)
    except ValidationError:
        lettura = None
    metadati = {
        "token_input": risposta.prompt_eval_count,
        "token_output": risposta.eval_count,
        "durata_s": risposta.total_duration / 1e9,
    }
    return lettura, testo, metadati
