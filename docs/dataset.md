# `dataset.py` — come funziona

Primo passo della pipeline: dato un documento di MIDV-2020 (tipo + numero), raccoglie in un oggetto
`Documento` tutto quello che serve dopo: le 3 fonti (template, foto, foto segmentata), le
informazioni sulla foto (condizione di scatto, 4 angoli del documento) e i valori veri dei campi.

Uso: `Documento("alb_id", 5)` → oggetto completo.
Chi crea i documenti: `main.py` (`estrai_documenti`, `scegli_documenti`).

---

## Diagrammi

### Cosa succede quando si crea un `Documento`

```mermaid
flowchart TD
    A["Documento(tipo, numero)"] --> B["percorsi di template e foto"]
    B --> C["condizione_di_scatto()<br/>dal numero, tabella CONDIZIONI"]
    C -->|numero 60-69, riflesso| X["ValueError: documento escluso"]
    C --> D["leggi_doc_quad()<br/>4 angoli dal JSON delle foto"]
    D --> E{"il PNG segmentato<br/>esiste già?"}
    E -->|sì| F["usa il PNG salvato"]
    E -->|no| G["segmenta(documento)<br/>e salva il PNG"]
    F --> H["leggi_dati()<br/>valori veri dal JSON dei template"]
    G --> H
    H --> I["Documento pronto"]
```

### Come si leggono le immagini: `for fonte, immagine in documento`

```mermaid
flowchart LR
    A["for fonte, immagine in documento"] --> B["__iter__: una fonte alla volta"]
    B --> T["template<br/>JPG, tolto il 4° canale se CMYK"]
    B --> F["foto<br/>JPG, ruotata se salvata in orizzontale"]
    B --> S["segmentata<br/>PNG riportato a uint8 0-255"]
    T --> U["array (A, L, 3) uint8"]
    F --> U
    S --> U
```

### Come funziona `segmenta`

```mermaid
flowchart TD
    A["foto dritta<br/>leggi_immagine('foto')"] --> C
    B["dimensioni del template<br/>altezza, larghezza"] --> C["omografia(angoli del rettangolo, doc_quad)<br/>sistema 8×8 → matrice 3×3"]
    C --> D["raddrizza: per ogni pixel del risultato<br/>dove cade nella foto? (all'indietro)"]
    D --> E["colore del pixel più vicino<br/>nero se fuori dalla foto"]
    E --> F["PNG in dati/processed/segmentate/tipo_NN.png"]
```

---

## Flusso

```
main.py                                    dataset.py
─────────                                  ──────────
estrai_documenti()
  for tipo in TIPI:
    numeri estratti a caso (seed 42)
      yield Documento(tipo, numero) ──────► Documento.__init__(tipo, numero)
                                             1. tipo, numero
                                             2. path_template, path_foto   (dalle costanti)
                                             3. condizione  ← condizione_di_scatto()   (da CONDIZIONI)
                                             4. doc_quad    ← leggi_doc_quad()         (JSON foto)
                                             5. path_foto_segmentata ← trova_o_crea_segmentata()
                                                                         └─ se manca: segmenta(self)
                                             6. datidocumento ← leggi_dati()           (JSON template)

leggi_doc_quad / leggi_dati ──► leggi_annotazioni(cartella, tipo)   @staticmethod + @lru_cache
                                 (ogni JSON aperto una volta sola: 16 file = 8 tipi × 2 cartelle)
```

**L'ordine nell'`__init__` conta**: `path_foto` serve a `leggi_doc_quad`, `doc_quad` serve alla
segmentazione. Spostare le righe può rompere la catena.

---

## Costanti

| Nome | Valore | Ruolo |
|---|---|---|
| `RADICE_MIDV` | `dati/raw/midv2020` | radice del dataset (percorso relativo: lanciare da `project_work`) |
| `CARTELLA_FOTO` | `…/photo/images` | foto scattate col telefono |
| `CARTELLA_TEMPLATE` | `…/templates/images` | template (documento ideale) |
| `CARTELLA_ANNOTAZIONI_FOTO` | `…/photo/annotations` | JSON con `doc_quad` |
| `CARTELLA_ANNOTAZIONI_TEMPLATE` | `…/templates/annotations` | JSON con i valori veri |
| `CARTELLA_SEGMENTATE` | `dati/processed/segmentate` | dove vanno le foto segmentate |
| `TIPI` | tupla degli 8 tipi usati (dei 10 del dataset) | ordine fisso (alfabetico) → riproducibilità; esclusi `grc_passport` e `rus_internalpassport` (alfabeti non latini, vedi sotto) |
| `FONTI` | `("template", "foto", "segmentata")` | le 3 fonti, nell'ordine in cui le dà `for fonte, immagine in documento` |
| `CONDIZIONI` | tupla di `(range, condizione)` | condizione di scatto dal numero (readme MIDV-2020, senza telefono); **il riflesso non c'è** |

`CONDIZIONI`: 00-19 distorsione prospettica, 20-29 documenti di testo, 30-39 tastiera,
40-49 luce naturale, 50-59 tavolo, 70-89 poca luce, 90-99 stoffa.
**60-69 riflesso è escluso** togliendolo dalla tabella: `Documento("alb_id", 65)` solleva `ValueError`, e
`estrai_documenti` prende i numeri validi da `CONDIZIONI`, quindi non lo estrae mai.

---

## Classi e metodi

### `DatiDocumento` (`@dataclass`)
I valori veri di un documento: `name`, `surname`, `surname_second` (`str | None`: secondo cognome,
solo in `esp_id`), `number` (`str | None`), `birth_date`.
La `@dataclass` genera da sola `__init__`, la stampa leggibile (`__repr__`) e il confronto `==`.

### `Documento`
| Membro | Cosa fa | Input → output | Note / concetti |
|---|---|---|---|
| `__init__(tipo, numero)` | costruisce l'oggetto completo | `("alb_id", 5)` → `Documento` | ordine delle righe obbligato (vedi flusso) |
| `condizione_di_scatto()` | condizione dal numero | `72` → `"poca luce"`; `64` → `ValueError` | unpacking nel `for`, `in range` (O(1)) |
| `trova_o_crea_segmentata()` | percorso della segmentata; la crea se non esiste | → `…/segmentate/alb_id_05.png` | cache su disco: `Path.exists()` |
| `leggi_annotazioni(cartella, tipo)` | legge un JSON di annotazioni | → `dict` (tutto il file) | `@staticmethod` + `@lru_cache`: senza `self` la cache vale per tutti i documenti; `with open` |
| `leggi_doc_quad()` | i 4 angoli del documento nella foto | → `((298,1038), (1757,1145), …)` | cerca per `filename`, `zip(..., strict=True)` |
| `leggi_dati()` | i valori veri dal template | → `DatiDocumento(...)` | dict comprehension `{field_name: value}`, `.get` per `number` mancante |
| `leggi_immagine(fonte)` | l'immagine di una delle 3 fonti come array, sempre nella stessa forma | `"template"` / `"foto"` / `"segmentata"` → array `(A, L, 3)` `uint8` 0-255 | `@timer` (colonna `leggi_immagine_s`); `ValueError` se la fonte è sconosciuta |
| `__iter__()` | rende il documento iterabile: `for fonte, immagine in documento` | → generatore di `(fonte, array)` per le 3 `FONTI` | `yield` → ogni immagine è letta solo quando il ciclo la chiede (in memoria una alla volta) |

**`leggi_immagine`: perché ogni fonte ha il suo ramo**

| Fonte | Problema del file | Soluzione |
|---|---|---|
| `"template"` | 5 tipi su 10 (`alb_id`, `aze_passport`, `esp_id`, `est_id`, `fin_id`) sono JPG **CMYK**: `plt.imread` li converte in RGBA (4 canali, alpha sempre 255) | `[..., :3]`: solo i primi 3 canali (slicing di base → **vista**) |
| `"foto"` | le Samsung sono salvate in orizzontale con EXIF 6, che `plt.imread` ignora | se larghezza > altezza, `np.rot90(foto, k=-1)` (**vista**): il modello riceve sempre la foto dritta |
| `"segmentata"` | PNG salvato da `plt.imsave` in RGBA; `plt.imread` legge i PNG in `float32` 0-1 | `[..., :3]` e `(* 255).astype(np.uint8)` (broadcasting; `astype` → **copia**) |

Stessa forma e stesso tipo per le 3 fonti servono a sfocatura e nitidezza: la conversione in grigio
vuole 3 canali, e con valori 0-1 la varianza del Laplaciano sarebbe ~255² ≈ 65.000 volte più piccola.

### `segmenta(documento)` — funzione esterna (NumPy a mano, senza OpenCV)
Ritaglia e raddrizza il documento nella foto con i 4 angoli di `doc_quad` e salva il PNG in
`CARTELLA_SEGMENTATE`. È fuori dalla classe per tenere separato il calcolo dall'oggetto; i passi
sono **sottofunzioni** definite dentro `segmenta`. È decorata con `@timer` (colonna `segmenta_s`).

```
segmenta(documento)
  foto            ← documento.leggi_immagine("foto")       legge + ruota se sdraiata
  altezza, larg.  ← dimensioni_template(path_template)     il risultato ha la forma del template
  angoli_rettangolo = (0,0), (L-1,0), (L-1,A-1), (0,A-1)    stesso ordine di doc_quad
  matrice         ← omografia(angoli_rettangolo, doc_quad)  CALCOLA la regola (4 punti → 3×3)
  segmentata      ← raddrizza(foto, matrice, A, L)          APPLICA la regola (~3 milioni di pixel)
  plt.imsave(CARTELLA_SEGMENTATE / "<tipo>_<NN>.png", segmentata)
```

| Sottofunzione | Cosa fa | Input → output | Note / concetti |
|---|---|---|---|
| `dimensioni_template(path_template)` | dimensioni del template | → `(1360, 2167)` per `alb_id` | `.shape[:2]` |
| `omografia(da, a)` | matrice 3×3 che porta i 4 punti `da` nei 4 punti `a` | 4+4 punti → `ndarray (3, 3)` | 2 equazioni per coppia → sistema 8×8, `np.linalg.solve`, `np.append(h, 1).reshape(3, 3)` |
| `raddrizza(foto, matrice, altezza, larghezza)` | per ogni pixel del risultato prende il colore nella foto | → array `(A, L, 3)` | `np.indices`, broadcasting, `np.rint` (vicino più prossimo), maschera `dentro`, fancy indexing; pixel fuori = nero |

**Perché "all'indietro"** (dal risultato verso la foto): ogni pixel del risultato riceve esattamente
un colore, senza buchi né sovrapposizioni.

**Chi fa il lavoro**: `omografia` risolve 8 equazioni (microsecondi); `raddrizza` lavora su ogni
pixel (≈ 2,9 milioni per `alb_id`). Tempo misurato: ~0,7-1,7 s a documento, lettura compresa.

**Attenzione**
- Il PNG è salvato da `plt.imsave` con **4 canali (RGBA)**: rileggerlo con `leggi_immagine("segmentata")`,
  che toglie il quarto canale e lo riporta a `uint8`.
- Il nome del file `<tipo>_<NN>.png` è costruito in **due posti** (`trova_o_crea_segmentata` e
  `segmenta`): vanno cambiati insieme.
- Le sottofunzioni non sono raggiungibili da fuori: pytest può testare solo `segmenta` intera.
- La segmentata ha le **dimensioni del template**: il documento è ingrandito rispetto alla foto, quindi
  lo stesso σ la sfoca meno della foto intera (vedi `sfocatura.md`).

---

## Struttura del JSON (formato VIA)

```
{"_via_img_metadata": {
    "05.jpg4442128": {                       ← chiave = nome file + dimensione: si cerca per "filename"
        "filename": "05.jpg",
        "regions": [
            {"shape_attributes": {...},      ← foto: poligono (all_points_x, all_points_y)
                                             ← template: rettangolo (x, y, width, height)
             "region_attributes": {"field_name": "surname", "value": "..."}}]}}}
```
- JSON **foto**: solo `face` e `doc_quad`.
- JSON **template**: i campi (`name`, `surname`, `number`, `birth_date`, `id_number`, …).

---

## Fatti verificati sui dati
- 1000 documenti (10 × 100), tutti con foto, template e annotazioni.
- `doc_quad`: sempre 4 punti interi.
- `number` manca solo in `lva_passport/92` → `None` (è nel campione).
- Foto: 500 salvate in verticale (2268×4032, senza EXIF), 500 in orizzontale (4032×2268, EXIF
  orientation 6 = ruotare di 90° in senso orario); `doc_quad` è annotato sulla foto **ruotata**
  → regola: se larghezza > altezza, `np.rot90(foto, k=-1)`.
- Ordine degli angoli di `doc_quad`: 0 alto-sx, 1 alto-dx, 2 basso-dx, 3 basso-sx (senso orario).
  Figura: `docs/img/doc_quad_su_foto.png`.
- Dimensioni dei template: fisse per tipo (es. `alb_id` 2167×1360, `est_id` 929×580).
- Formato colore dei template: CMYK per `alb_id`, `aze_passport`, `esp_id`, `est_id`, `fin_id`;
  RGB per gli altri 5 (letto con Pillow, `Image.open(...).mode`).
- Nel campione (64 documenti, seed 42) 3 foto hanno un angolo fuori dall'inquadratura
  (`esp_id_47`, `srb_passport_21`, `srb_passport_81`): nella segmentata la zona mancante è nera.

## Decisioni prese
- **Esclusi i tipi con alfabeto non latino** (`grc_passport` greco, `rus_internalpassport` cirillico):
  il confronto esatto e la normalizzazione sono pensati per l'alfabeto latino. Nella prova del prompt
  sui template 00 il greco veniva unito alla traslitterazione latina (`ΠΑΠΑΓΟΣ PAPAGO`) e nel russo il
  patronimico finiva nel nome. Restano 8 tipi: con 8 documenti per tipo sono 64 (minimo della traccia: 60).
- **Escluso il riflesso** (60-69), direttamente in `CONDIZIONI`.
- **Cognome spagnolo**: `surname_second` è salvato a parte in `DatiDocumento` e unito a `surname` nel
  confronto (`confronto.valori_veri`).
- **Segmentazione con il vicino più prossimo** (`np.rint`), non con l'interpolazione bilineare.

## Decisioni aperte
- `number` o `id_number` per i 6 tipi che li hanno entrambi.
