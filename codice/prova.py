r"""Prova veloce della pipeline su un solo documento, senza scrivere nel database.

Per ogni σ: sfoca l'immagine, ne misura la nitidezza, la manda al modello e confronta ogni campo letto con
il valore vero. Serve per mostrare il funzionamento dal vivo: la run vera resta quella di main.py.

Eseguire dalla cartella project_work, con Ollama acceso e il venv attivo (PowerShell):
    cd "C:\Users\andre\Desktop\programming for data science\project_work"
    .venv\Scripts\Activate.ps1
    python codice/prova.py alb_id 7
    python codice/prova.py srb_passport 21 --fonte foto --sigmi 0 12
"""

import argparse

from ollama import Client

from confronto import confronta, valori_veri
from cronometro import raccogli_durate
from dataset import FONTI, TIPI, Documento
from llm import OLLAMA_HOST, interroga_llm
from sfocatura import sfoca, varianza_laplaciano


def leggi_argomenti() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prova su un documento, senza scrivere nel database.")
    parser.add_argument("tipo", choices=TIPI, help="tipo di documento, per esempio alb_id")
    parser.add_argument("numero", type=int, help="numero del documento, da 0 a 99")
    parser.add_argument("--fonte", choices=FONTI, default="template", help="forma dell'immagine (default: template)")
    parser.add_argument("--sigmi", type=float, nargs="+", default=[0, 6, 12], help="livelli di sfocatura (default: 0 6 12)")
    return parser.parse_args()


if __name__ == "__main__":
    argomenti = leggi_argomenti()
    documento = Documento(argomenti.tipo, argomenti.numero)
    veri = valori_veri(documento)
    print(f"{documento.tipo} {documento.numero:02d} · {argomenti.fonte} · valori veri: {veri}\n")

    client = Client(host=OLLAMA_HOST, timeout=180)
    immagine = documento.leggi_immagine(argomenti.fonte)  # letta una volta, sfocata a ogni σ
    for sigma in argomenti.sigmi:
        sfocata = sfoca(immagine, sigma)
        nitidezza = varianza_laplaciano(sfocata)
        risultato = interroga_llm(client, sfocata)
        esiti = confronta(veri, risultato["lettura"])
        durata_llm = raccogli_durate().get("interroga_llm_s", float("nan"))

        print(f"σ = {sigma:g} · nitidezza {nitidezza:.2f} · {risultato['status']} · modello {durata_llm:.1f} s")
        if risultato["lettura"] is None:  # chiamata fallita: l'errore è registrato, non ferma la prova
            print(f"   errore: {risultato['errore']}\n")
            continue
        for campo, esito in esiti.items():
            letto = getattr(risultato["lettura"], campo)
            print(f"   {campo:<11} vero {veri[campo]!r:<24} letto {letto!r:<24} → {esito}")
        print()
