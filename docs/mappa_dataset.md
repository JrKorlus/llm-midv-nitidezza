# Mappa del dataset MIDV-2020 (copia locale)

Rilevata il 2026-12-07 sulla copia in `dati/raw/midv2020/`, senza modificare nulla.
Usiamo solo due dei pacchetti del dataset: `photo` e `templates`, e 8 dei 10 tipi
(esclusi `grc_passport` e `rus_internalpassport`, vedi `docs/dataset.md`).

## 1. Albero delle cartelle

```
dati/raw/midv2020/                      2023 file   4,64 GB
├── license.txt                         CC BY-SA 2.5 + attribuzione Generated Photos
├── readme.txt                          descrizione ufficiale, tabelle delle condizioni
├── md5.txt                             MD5 degli archivi .tar originali
├── photo/                              1010 file   3,82 GB
│   ├── annotations/<tipo>.json         10 file     0,6 MB
│   └── images/<tipo>/00.jpg … 99.jpg   1000 file   3,82 GB  (~3,8 MB a foto)
└── templates/                          1010 file   0,82 GB
    ├── annotations/<tipo>.json         10 file     3,5 MB
    └── images/<tipo>/00.jpg … 99.jpg   1000 file   0,82 GB
```

Peso delle immagini per tipo:

| Tipo | Foto (100) | Template (100) |
|---|---|---|
| `alb_id` | 385 MB | 179 MB |
| `aze_passport` | 391 MB | 136 MB |
| `esp_id` | 395 MB | 56 MB |
| `est_id` | 387 MB | 19 MB |
| `fin_id` | 373 MB | 37 MB |
| `grc_passport` | 377 MB | 45 MB |
| `lva_passport` | 374 MB | 122 MB |
| `rus_internalpassport` | 363 MB | 45 MB |
| `srb_passport` | 387 MB | 147 MB |
| `svk_id` | 384 MB | 33 MB |

**Corrispondenza chiave:** `photo/images/<tipo>/NN.jpg` è la foto del documento descritto da
`templates/images/<tipo>/NN.jpg`. Lo stesso `NN` identifica lo stesso documento.

## 2. Struttura dei JSON di annotazione

Tutti i JSON sono nel formato di VGG Image Annotator (VIA) 2.0.11. Chiavi principali:

```
_via_settings, _via_img_metadata, _via_attributes, _via_data_format_version, _via_image_id_list
```

I dati stanno in `_via_img_metadata`, un dizionario con una voce per immagine. La chiave è il nome
del file seguito dalla sua dimensione in byte, per esempio `"00.jpg578858"`. Ogni voce ha
`filename`, `size`, `regions` (le aree annotate) e `file_attributes` (vuoto).

### Template: i valori veri dei campi
Ogni regione è un rettangolo con il nome del campo e il valore scritto sul documento
(estratto da `templates/annotations/esp_id.json`, documento 00):

```json
{
  "filename": "00.jpg",
  "size": 578858,
  "regions": [
    {"shape_attributes": {"name": "rect", "x": 386, "y": 400, "width": 241, "height": 33},
     "region_attributes": {"field_name": "birth_date", "value": "31 01 1971", "features": {}}},
    {"shape_attributes": {"name": "rect", "x": 933, "y": 367, "width": 327, "height": 437},
     "region_attributes": {"field_name": "photo", "value": "", "features": {}}}
  ]
}
```

Per leggere il valore di un campo: si scorre `regions` e si cerca
`region_attributes.field_name == "<campo>"`, poi si prende `region_attributes.value`.

### Foto: il quadrilatero del documento
Le annotazioni delle foto hanno **solo due campi**: `face` (rettangolo del volto) e `doc_quad`
(i quattro angoli del documento nella foto). I valori del testo **non** ci sono: si prendono dal template.

```json
{
  "filename": "00.jpg",
  "size": 5471336,
  "regions": [
    {"shape_attributes": {"name": "rect", "x": 1585, "y": 924, "width": 252, "height": 265},
     "region_attributes": {"field_name": "face", "value": "", "features": {}}},
    {"shape_attributes": {"name": "polygon",
                          "all_points_x": [306, 2047, 1908, 562],
                          "all_points_y": [723, 399, 1195, 1449]},
     "region_attributes": {"field_name": "doc_quad"}}
  ]
}
```

Tutte le 1000 foto hanno esattamente un `doc_quad` con 4 punti.

### Campi disponibili nei template, per tipo
In grassetto i quattro che usiamo.

| Tipo | Campi |
|---|---|
| `alb_id` | authority, **birth_date**, birth_place, expiry_date, face, gender, id_number, issue_date, **name**, nationality, **number**, photo, signature, **surname** |
| `aze_passport` | authority, authority_eng, **birth_date**, birth_place, code, expiry_date, expiry_date_2, face, gender, id_number, issue_date, mrz_line0, mrz_line1, **name**, name_eng, nationality/nationality_eng, **number**, photo, signature, **surname**, surname_eng, type |
| `esp_id` | **birth_date**, expiry_date, face, gender, id_number, issue_date, **name**, name_code, nationality, **number**, photo, signature, **surname**, surname_second |
| `est_id` | **birth_date**, expiry_date, face, gender, id_number, **name**, nationality, **number**, number2, number3, photo, signature, **surname** |
| `fin_id` | **birth_date**, birth_date_2, birth_date_22, code, expiry_date, face, gender, issue_date, **name**, nationality, **number**, photo, signature, **surname** |
| `grc_passport` | authority, birth_country, **birth_date**, birth_place, birth_place_eng, code, expiry_date, face, gender, height, issue_date, mrz_line0, mrz_line1, **name**, name_eng, nationality, **number**, photo, **surname**, surname_eng, type |
| `lva_passport` | authority_line0, authority_line1, **birth_date**, birth_place, code, expiry_date, face, gender, height, id_number, issue_date, mrz_line0, mrz_line1, **name**, nationality, **number**, photo, signature, **surname**, type |
| `rus_internalpassport` | **birth_date**, birth_place_line0, birth_place_line1, birth_place_line2, face, gender, **name**, **number**, patronymic, photo, **surname** |
| `srb_passport` | authority, **birth_date**, birth_place, code, expiry_date, expiry_date2, face, gender, id_number, issue_date, mrz_line0, mrz_line1, **name**, nationality, **number**, photo, residence_line0, residence_line1, signature, **surname**, type |
| `svk_id` | **birth_date**, expiry_date, face, gender, id_number, issue_date, issue_place, **name**, nationality, **number**, photo, signature, **surname** |

Copertura dei quattro campi: 100/100 in ogni tipo, tranne `number` in `lva_passport/92` (assente).

## 3. I 10 tipi di documento

| Codice | Paese | Documento | Alfabeto di nome e cognome | Formato data di nascita (esempi) | Template (px) |
|---|---|---|---|---|---|
| `alb_id` | Albania | Carta d'identità | latino | `20-11-1991` | 2167 × 1360 |
| `aze_passport` | Azerbaigian | Passaporto | latino con lettere azere (Ə, Ğ) | `14.08.1994` | 2167 × 1525 |
| `esp_id` | Spagna | Carta d'identità | latino | `31 01 1971` | 1327 × 827 |
| `est_id` | Estonia | Carta d'identità | latino | `12.11.1999` | 929 × 580 |
| `fin_id` | Finlandia | Carta d'identità | latino | `01. 04. 1981` | 931 × 584 |
| `grc_passport` | Grecia | Passaporto | greco (+ traslitterazione in `*_eng`) | `02 Jan 87` | 1136 × 803 |
| `lva_passport` | Lettonia | Passaporto | latino | `28.09.1974.` | 2167 × 1521 |
| `rus_internalpassport` | Russia | Passaporto interno | cirillico | `03.06.1978` | 1519 × 1069 |
| `srb_passport` | Serbia | Passaporto | latino | `15.08.1974` | 2163 × 1488 |
| `svk_id` | Slovacchia | Carta d'identità | latino | `22.05.1955` | 1134 × 716 |

Particolarità da ricordare per il confronto con le risposte del modello:
- **Spagna**: i cognomi sono due, `surname` contiene solo il primo e `surname_second` il secondo
  (per esempio `CALERO` + `CONDE`).
- **Azerbaigian**: `name` include il patronimico (`ADIL BƏKIR OĞLU`); ci sono anche `name_eng`
  e `surname_eng`.
- **Grecia**: nome e cognome in greco, con la versione latina in `name_eng` e `surname_eng`.
- **Russia**: solo cirillico; il patronimico è un campo a parte (`patronymic`).
- **Date**: un formato diverso per quasi ogni paese, compreso l'anno a due cifre greco e il punto
  finale lettone.
- **Numeri**: in `rus_internalpassport` il numero contiene spazi interni (`45    98    647461`).

## 4. Condizioni di scatto (dal `readme.txt`)

| Condizione | iPhone XR | Samsung S10 | Usata nel progetto |
|---|---|---|---|
| Distorsione prospettica | 00-09 | 10-19 | sì |
| Altri documenti sullo sfondo | 20-24 | 25-29 | sì |
| Tastiera sullo sfondo | 30-34 | 35-39 | sì |
| Luce naturale, all'aperto | 40-44 | 45-49 | sì |
| Tavolo sullo sfondo | 50-54 | 55-59 | sì |
| Riflesso | 60-64 | 65-69 | no |
| Poca luce | 70-79 | 80-89 | sì |
| Stoffa sullo sfondo | 90-94 | 95-99 | sì |

## 5. Risoluzioni

- **Foto**: tutte 4032 × 2268 px (circa 9 megapixel, ~3,8 MB), 50 per telefono in ogni tipo.
  Le foto dell'iPhone sono salvate in verticale (2268 × 4032) senza tag EXIF di orientamento.
  Le foto del Samsung sono salvate in orizzontale (4032 × 2268) con EXIF orientation 6, cioè da
  ruotare di 90° in senso orario per mostrarle (verificato su tutte le 1000 foto).
  **Le annotazioni `doc_quad` sono riferite alla foto ruotata**: il codice ruota le foto Samsung
  (`np.rot90(foto, k=-1)` in `Documento.leggi_immagine`), così angoli e immagine sono nello stesso riferimento.
- **Angoli fuori dalla foto**: in 28 foto su 1000 almeno un angolo del `doc_quad` cade fuori
  dall'inquadratura (il documento esce in parte dalla foto).
- **Template**: una risoluzione fissa per tipo (tabella della sezione 3), da 929 × 580 (`est_id`)
  a 2167 × 1525 (`aze_passport`).

## 6. File d'esempio per le immagini del PDF

Percorsi relativi a `dati/raw/midv2020/`:

| Cosa mostra | Foto | Template |
|---|---|---|
| Carta d'identità spagnola, luce naturale (Samsung, salvata in orizzontale) | `photo/images/esp_id/45.jpg` | `templates/images/esp_id/45.jpg` |
| Passaporto greco, tavolo sullo sfondo (iPhone, verticale) | `photo/images/grc_passport/52.jpg` | `templates/images/grc_passport/52.jpg` |
| Distorsione prospettica (il ritaglio la corregge) | `photo/images/esp_id/03.jpg` | `templates/images/esp_id/03.jpg` |
| Poca luce (degrado naturale) | `photo/images/esp_id/75.jpg` | `templates/images/esp_id/75.jpg` |
| Condizione esclusa: riflesso | `photo/images/esp_id/62.jpg` | `templates/images/esp_id/62.jpg` |

Per mostrare il `doc_quad` si possono disegnare i quattro punti di
`photo/annotations/esp_id.json` (voce di `45.jpg`) sopra la foto corrispondente.
