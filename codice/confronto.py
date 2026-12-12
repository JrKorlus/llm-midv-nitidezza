import unicodedata

from cronometro import timer
from dataset import Documento
from llm import RispostaDocumento

ESITI: tuple[str, ...] = ("corretto", "astensione", "errore")  # i valori che può restituire esito


def valori_veri(documento: Documento) -> dict[str, str]:
    # i valori veri da confrontare, con gli stessi nomi dei campi della risposta del modello
    dati = documento.datidocumento
    surname = dati.surname
    if dati.surname_second is not None:  # esp_id: due cognomi, il modello li scrive uniti
        surname = f"{surname} {dati.surname_second}"
    veri = {"surname": surname, "name": dati.name, "number": dati.number, "birth_date": dati.birth_date}
    # un campo senza valore vero non si può valutare (number manca solo in lva_passport/92)
    return {campo: valore for campo, valore in veri.items() if valore is not None}


def normalizza(valore: str) -> str:
    # maiuscole, senza accenti, solo lettere e cifre: "15-03-1983" e "15.03.1983" diventano "15031983"
    # NFD separa la lettera dall'accento ("Ä" -> "A" + "¨"): isalnum scarta l'accento, gli spazi e i segni.
    # Ə (azero) è una lettera a sé, non una lettera accentata: resta Ə
    decomposto = unicodedata.normalize("NFD", valore.upper())
    return "".join(filter(str.isalnum, decomposto))


def esito(valore_vero: str, valore_letto: str | None) -> str:
    # astensione: null JSON, stringa vuota o la stringa "null" (il modello a volte la scrive tra virgolette)
    if valore_letto is None or valore_letto.strip().lower() in ("", "null"):
        return "astensione"
    return "corretto" if normalizza(valore_letto) == normalizza(valore_vero) else "errore"


@timer
def confronta(veri: dict[str, str], lettura: RispostaDocumento | None) -> dict[str, str]:
    # l'esito di ogni campo che ha un valore vero; vuoto se la chiamata è fallita (lettura None)
    esiti = {}
    if lettura is not None:
        for campo, valore_vero in veri.items():
            valore_letto = getattr(lettura, campo)  # come lettura.surname, con il nome del campo in una stringa
            esiti[campo] = esito(valore_vero, valore_letto)
    return esiti
