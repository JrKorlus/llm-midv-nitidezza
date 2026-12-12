import io
from time import perf_counter
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from ollama import Client
from pydantic import BaseModel, ConfigDict

OLLAMA_HOST = "http://localhost:11434"
MODELLO = "qwen3.5:4b"  # deve essere già scaricato in Ollama locale
OPZIONI = {"temperature": 0, "seed": 42, "num_predict": 512, "num_ctx": 8192}

# prompt di sistema (contiene l'istruzione sull'astensione)
ISTRUZIONI = (
    "Leggi dall'immagine di un documento d'identità quattro campi: cognome (surname), "
    "nome (name), numero del documento (number) e data di nascita (birth_date). "
    "Trascrivi ogni valore esattamente come è scritto, con lo stesso alfabeto e lo stesso "
    "formato, senza tradurre né traslitterare. "
    "Cognome (surname) e nome (name) sono campi separati: nel cognome scrivi solo ciò che il "
    "documento indica come cognome, nel nome solo ciò che indica come nome. Se nello spazio del "
    "cognome compaiono due cognomi, scrivili entrambi nell'ordine in cui compaiono, separati da uno spazio. "
    "Per il numero del documento leggi il numero identificativo principale, vicino "
    "a un'etichetta di numero (No., Nº, Number, DNI...); non leggere codici secondari "
    "né la zona MRZ in basso. "
    "Se non riesci a leggere un campo con certezza, restituisci null per quel campo "
    "invece di indovinare."
)


class RispostaDocumento(BaseModel):
    # extra="forbid" — vieta campi aggiuntivi, strict=True — impedisce conversioni automatiche
    model_config = ConfigDict(extra="forbid", strict=True)
    surname: str | None  # None = il modello si astiene
    name: str | None
    number: str | None
    birth_date: str | None


def interroga_llm(client: Client, immagine: np.ndarray) -> dict[str, Any]:
    # l'immagine come file PNG in memoria: BytesIO è un file finto, niente scritture su disco
    buffer = io.BytesIO()
    plt.imsave(buffer, immagine, format="png")
    messaggi = [
        {"role": "system", "content": ISTRUZIONI},
        {"role": "user", "content": "Leggi i quattro campi di questo documento.",
         "images": [buffer.getvalue()]},
    ]
    # i messaggi da salvare, senza i bytes dell'immagine (qualche MB): solo ruolo e testo
    testi = [{"role": m["role"], "content": m["content"]} for m in messaggi]
    risultato = {"messaggi": testi, "status": "", "errore": "",
                 "risposta_grezza": "", "lettura": None, "token_input": None, "token_output": None,
                 "latenza_ms": None, "done_reason": None}
    fase = "llm"
    inizio = perf_counter()
    try:
        risposta = client.chat(model=MODELLO, messages=messaggi, stream=False, think=False,
                               format=RispostaDocumento.model_json_schema(), options=OPZIONI)
        risultato.update(latenza_ms=round((perf_counter() - inizio) * 1000, 3),
                         risposta_grezza=risposta.message.content,
                         token_input=risposta.prompt_eval_count, token_output=risposta.eval_count,
                         done_reason=risposta.done_reason)
        fase = "validazione"
        # una generazione interrotta per limite di token non è una risposta completa
        if risposta.done is not True or risposta.done_reason == "length":
            raise ValueError("Generazione incompleta o interrotta per limite di token")
        risultato.update(lettura=RispostaDocumento.model_validate_json(risposta.message.content),
                         status="ok")
    except Exception as exc:
        # l'errore resta nel risultato: la run continua con l'immagine successiva
        risultato.update(status=f"{fase}_error", errore=f"{type(exc).__name__}: {exc}")
    return risultato
