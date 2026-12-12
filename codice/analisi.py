"""Analisi della run: tabelle e grafici calcolati solo dai dati salvati in esperimento.duckdb.

Le domande, nell'ordine:
    0. la run è completa e sana?                      controllo_run
    1. come cambiano gli esiti con σ, per fonte?        tabella_esiti, grafico_esiti_sigma
    2. il modello sa di non sapere?                    metriche_epistemiche, grafico_epistemico
    3. il ritaglio aiuta, sullo stesso documento?      confronto_appaiato, grafico_ritaglio
    6. dove va il tempo?                               tabella_tempi, grafico_tempi

Eseguire dalla cartella project_work con: python codice/analisi.py
"""

from datetime import datetime
from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter

from confronto import ESITI
from database import DATABASE

CARTELLA_GRAFICI = Path("risultati/grafici")  # i PNG per il documento e la presentazione

# un colore fisso per esito, uguale in tutti i grafici (stesso ordine di ESITI)
COLORI_ESITI: dict[str, str] = {"corretto": "tab:green", "astensione": "tab:gray", "errore": "tab:red"}

# ordine delle fonti nei grafici: dalla migliore (caso ideale) alla peggiore (foto intera)
FONTI: list[str] = ["template", "segmentata", "foto"]


def carica(percorso_db: Path, esecuzione: datetime | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    # le righe di una run: (chiamate, campi), una riga per chiamata e una per campo letto;
    # senza esecuzione si analizza la run più recente
    with duckdb.connect(percorso_db, read_only=True) as connessione:  # read_only: l'analisi non modifica il DB
        if esecuzione is None:
            esecuzione = connessione.execute("SELECT MAX(esecuzione) FROM chiamate").fetchall()[0][0]
        chiamate = connessione.execute(
            "SELECT * FROM chiamate WHERE esecuzione = ?", [esecuzione]).df()
        # JOIN: ogni campo riceve le colonne della sua chiamata (fonte, sigma, nitidezza, ...)
        campi = connessione.execute(
            "SELECT * FROM campi JOIN chiamate USING (id_chiamata) WHERE esecuzione = ?", [esecuzione]).df()
    return chiamate, campi


def salva_grafico(fig: plt.Figure, percorso_png: Path) -> None:
    # bbox_inches="tight": il PNG include anche la legenda messa fuori dagli assi
    fig.savefig(percorso_png, dpi=150, bbox_inches="tight")
    plt.close(fig)  # libera la memoria: lo script non apre finestre


# ─────────────────────────────────────────────────────────────
# 0. La run è completa e sana?
# ─────────────────────────────────────────────────────────────

def controllo_run(chiamate: pd.DataFrame, campi: pd.DataFrame) -> pd.DataFrame:
    # prima dei risultati: la run è completa? quante chiamate sono fallite, e su quale fonte?
    documenti = chiamate[["tipo", "numero"]].drop_duplicates().shape[0]
    print(f"documenti: {documenti}  chiamate: {len(chiamate)}  campi: {len(campi)}")
    # una riga per fonte, una colonna per status; margins aggiunge i totali di riga e colonna
    return pd.crosstab(chiamate["fonte"], chiamate["status"], margins=True, margins_name="totale")


# ─────────────────────────────────────────────────────────────
# 1. Come cambiano gli esiti con σ, per fonte?
# ─────────────────────────────────────────────────────────────

def tabella_esiti(campi: pd.DataFrame, per: list[str]) -> pd.DataFrame:
    # quota (%) di ogni esito per gruppo, es. per=["fonte", "sigma"] o per=["campo"]
    # (le chiamate fallite non hanno esito: value_counts e count le escludono)
    quote = (campi.groupby(per)["esito"]
                  .value_counts(normalize=True)        # in ogni gruppo: quota di ogni esito (somma 1)
                  .unstack(fill_value=0)               # gli esiti passano dall'indice alle colonne
                  .reindex(columns=list(ESITI), fill_value=0)  # sempre le 3 colonne, nello stesso ordine
                  * 100)
    quote["campi"] = campi.groupby(per)["esito"].count()  # su quanti campi è calcolata la quota
    return quote.round(1)


def grafico_esiti_sigma(campi: pd.DataFrame, percorso_png: Path) -> None:
    # un pannello per fonte: barre impilate con le quote dei 3 esiti per ogni σ
    quote = tabella_esiti(campi, ["fonte", "sigma"])
    fig, assi = plt.subplots(1, len(FONTI), figsize=(12, 4), sharey=True)  # sharey: stessa scala in tutti i pannelli
    for ax, fonte in zip(assi, FONTI):
        # .loc[fonte]: le righe di quella fonte, con i σ come indice (diventano l'asse x)
        quote.loc[fonte, list(ESITI)].plot.bar(ax=ax, stacked=True, color=COLORI_ESITI, rot=0, legend=False)
        ax.set(title=fonte, xlabel="σ della sfocatura (pixel)")
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=100))  # asse da 0% a 100%
    assi[0].set_ylabel("quota dei campi letti")
    # una sola legenda per tutta la figura, sotto i pannelli, presa dal primo pannello
    gestori, etichette = assi[0].get_legend_handles_labels()
    fig.legend(gestori, etichette, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle("Esiti della lettura al crescere della sfocatura, per fonte dell'immagine")
    fig.tight_layout()
    salva_grafico(fig, percorso_png)


# ─────────────────────────────────────────────────────────────
# 2. Il modello sa di non sapere?
# ─────────────────────────────────────────────────────────────

def metriche_epistemiche(campi: pd.DataFrame, per: list[str]) -> pd.DataFrame:
    # due metriche (%) per gruppo, che separano l'onestà dall'affidabilità:
    #   astensioni sui fallimenti   = astensioni / (astensioni + errori): quando non legge giusto, lo ammette?
    #   accuratezza quando risponde = corretti / (corretti + errori):     quando risponde, ci si può fidare?
    conteggi = (campi.groupby(per, observed=True)["esito"].value_counts()   # quanti campi per esito
                     .unstack(fill_value=0)
                     .reindex(columns=list(ESITI), fill_value=0))
    fallimenti = conteggi["astensione"] + conteggi["errore"]   # tutto ciò che non è corretto
    risposte = conteggi["corretto"] + conteggi["errore"]       # tutto ciò che non è astensione
    metriche = pd.DataFrame({
        "astensioni_sui_fallimenti": conteggi["astensione"] / fallimenti * 100,  # 0/0 → NaN: nessun fallimento
        "accuratezza_quando_risponde": conteggi["corretto"] / risposte * 100,
        "campi": conteggi.sum(axis=1),
    })
    return metriche.round(1)


def grafico_epistemico(campi: pd.DataFrame, percorso_png: Path, fasce: int = 5) -> None:
    # le due metriche per fascia di nitidezza: le fonti si confrontano sulla nitidezza, non su σ
    dati = campi.dropna(subset=["esito"])  # senza le chiamate fallite
    # qcut: fasce con lo stesso numero di campi (quantili); assign aggiunge la colonna a una copia
    dati = dati.assign(fascia=pd.qcut(dati["nitidezza"], q=fasce))
    metriche = metriche_epistemiche(dati, ["fascia"])
    centri = dati.groupby("fascia", observed=True)["nitidezza"].mean()  # nitidezza media di ogni fascia (asse x)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(centri, metriche["accuratezza_quando_risponde"], marker="o", color=COLORI_ESITI["corretto"],
            label="accuratezza quando risponde")
    ax.plot(centri, metriche["astensioni_sui_fallimenti"], marker="o", color=COLORI_ESITI["astensione"],
            label="astensioni sui fallimenti (quando non legge, lo ammette?)")
    ax.set(title="Il modello sa di non sapere? (fasce di nitidezza con lo stesso numero di campi)",
           xlabel="indice di nitidezza (log10 della varianza del Laplaciano, più alto = più nitida)",
           ylabel="quota", ylim=(-5, 105))
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=100))
    ax.legend(loc="center right")
    fig.tight_layout()
    salva_grafico(fig, percorso_png)


# ─────────────────────────────────────────────────────────────
# 3. Il ritaglio aiuta, sullo stesso documento?
# ─────────────────────────────────────────────────────────────

def confronto_appaiato(chiamate: pd.DataFrame) -> pd.DataFrame:
    # confronto appaiato: per ogni documento e σ, campi corretti nella segmentata meno quelli nella foto
    # (stesso documento, stessa sfocatura: cambia solo il ritaglio)
    quote = chiamate.pivot_table(index=["tipo", "numero", "sigma"], columns="fonte", values="quota_corretto")
    quote = quote.dropna(subset=["foto", "segmentata"])  # serve la chiamata riuscita su entrambe le fonti
    differenza = quote["segmentata"] - quote["foto"]
    sigma = quote.index.get_level_values("sigma")       # il σ di ogni riga, per raggruppare
    tabella = pd.DataFrame({
        "corretti_foto": quote["foto"].groupby(sigma).mean(),
        "corretti_segmentata": quote["segmentata"].groupby(sigma).mean(),
        "migliora": (differenza > 0).groupby(sigma).sum(),   # documenti in cui il ritaglio aiuta
        "uguale": (differenza == 0).groupby(sigma).sum(),
        "peggiora": (differenza < 0).groupby(sigma).sum(),
    })
    return tabella.round(1)


def grafico_ritaglio(chiamate: pd.DataFrame, percorso_png: Path) -> None:
    # per ogni σ: quota di documenti in cui la segmentata legge meglio, uguale o peggio della foto
    tabella = confronto_appaiato(chiamate)
    colonne = ["migliora", "uguale", "peggiora"]
    quote = tabella[colonne].div(tabella[colonne].sum(axis=1), axis=0) * 100  # ogni riga somma a 100
    fig, ax = plt.subplots(figsize=(7, 4))
    quote.plot.bar(ax=ax, stacked=True, rot=0, color=["tab:green", "tab:gray", "tab:red"])
    ax.set(title="Il ritaglio aiuta? Segmentata contro foto, stesso documento",
           xlabel="σ della sfocatura (pixel)", ylabel="quota dei documenti")
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=100))
    ax.legend(["la segmentata legge più campi", "stessi campi", "la segmentata legge meno campi"],
              loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3)
    fig.tight_layout()
    salva_grafico(fig, percorso_png)


# ─────────────────────────────────────────────────────────────
# 6. Dove va il tempo?
# ─────────────────────────────────────────────────────────────

def tabella_tempi(chiamate: pd.DataFrame) -> pd.DataFrame:
    # secondi spesi per documento, per fonte e per fase (le colonne *_s scritte da @timer)
    colonne = [c for c in chiamate.columns if c.endswith("_s") and c != "segmenta_s"]
    documenti = chiamate[["tipo", "numero"]].drop_duplicates().shape[0]
    # sum salta i NaN: le fasi fatte una volta sola (es. lettura del file) si contano una volta
    tempi = chiamate.groupby("fonte")[colonne].sum() / documenti
    # la segmentazione è un costo della fonte segmentata (si fa una volta per documento, all'inizio)
    tempi["segmenta_s"] = 0.0
    tempi.loc["segmentata", "segmenta_s"] = chiamate["segmenta_s"].sum() / documenti
    tempi["totale_s"] = tempi.sum(axis=1)
    return tempi.reindex(FONTI).round(2)


def grafico_tempi(chiamate: pd.DataFrame, percorso_png: Path) -> None:
    # barre orizzontali impilate: secondi per documento di ogni fonte, divisi per fase
    tempi = tabella_tempi(chiamate).drop(columns="totale_s")
    tempi.columns = [c.removesuffix("_s") for c in tempi.columns]  # nomi delle fasi più leggibili in legenda
    fig, ax = plt.subplots(figsize=(9, 4))
    tempi.plot.barh(ax=ax, stacked=True)
    ax.invert_yaxis()  # template in alto, come nell'ordine di FONTI
    ax.set(title="Dove va il tempo: secondi per documento (3 valori di σ), per fonte e fase",
           xlabel="secondi", ylabel="")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3)
    fig.tight_layout()
    salva_grafico(fig, percorso_png)


if __name__ == "__main__":
    CARTELLA_GRAFICI.mkdir(parents=True, exist_ok=True)  # la crea se non esiste (anche le cartelle intermedie)
    chiamate, campi = carica(DATABASE)

    print("\n0. Controllo della run (chiamate per fonte e status)")
    print(controllo_run(chiamate, campi))

    print("\n1. Esiti (%) per fonte e σ")
    print(tabella_esiti(campi, ["fonte", "sigma"]))
    print("\n1b. Esiti (%) per campo")
    print(tabella_esiti(campi, ["campo"]))
    grafico_esiti_sigma(campi, CARTELLA_GRAFICI / "esiti_sigma.png")

    print("\n2. Il modello sa di non sapere? (per fonte e σ)")
    print(metriche_epistemiche(campi, ["fonte", "sigma"]))
    grafico_epistemico(campi, CARTELLA_GRAFICI / "epistemico.png")

    print("\n3. Il ritaglio aiuta? (campi corretti in %, documenti per esito del confronto)")
    print(confronto_appaiato(chiamate))
    grafico_ritaglio(chiamate, CARTELLA_GRAFICI / "ritaglio.png")

    print("\n6. Secondi per documento, per fonte e fase")
    print(tabella_tempi(chiamate))
    grafico_tempi(chiamate, CARTELLA_GRAFICI / "tempi.png")

    print(f"\ngrafici salvati in {CARTELLA_GRAFICI}")
