# Dati: MIDV-2020

I dati non sono nella repository (circa 4,6 GB) e vanno scaricati a parte.

## Fonte
- **Dataset**: MIDV-2020, 1000 documenti d'identità fittizi (10 tipi, 100 per tipo),
  con valori dei campi e volti generati artificialmente.
- **Download ufficiale**: `ftp://smartengines.com/midv-2020`
  (mirror con lo stesso contenuto: http://l3i-share.univ-lr.fr).
- **Articolo da citare**: K. Bulatov et al., "MIDV-2020: A Comprehensive Benchmark
  Dataset for Identity Document Analysis", *Computer Optics*, 46(2), 2022, pp. 252-270.
  DOI [10.18287/2412-6179-CO-1006](https://doi.org/10.18287/2412-6179-CO-1006),
  [PDF](https://computeroptics.ru/KO/PDF/KO46-2/460212.pdf),
  preprint [arXiv:2107.00396](https://arxiv.org/abs/2107.00396).
- **Licenza**: Creative Commons Attribution-ShareAlike 2.5 Generic (CC BY-SA 2.5).
  I volti sono stati ottenuti con Generated Photos (https://generated.photos/) e gli autori
  chiedono di citarlo nei lavori derivati. Testo completo in `dati/raw/midv2020/license.txt`.

## Versione usata
Scaricati il 2026-12-05. Si usano solo due archivi, con gli MD5 pubblicati dagli autori
in `md5.txt`:

| Archivio        | MD5                                |
|-----------------|------------------------------------|
| `photo.tar`     | `e716b2044a0af872cb21c9dc2f51d752` |
| `templates.tar` | `5bf6bd22df4808d4c8df9500e01f4f0a` |

## Struttura attesa in locale
```
dati/raw/midv2020/
  license.txt, readme.txt, md5.txt
  photo/images/<tipo>/<NN>.jpg      una foto per documento (NN = 00..99)
  photo/annotations/<tipo>.json     poligono del documento in ogni foto
  templates/images/<tipo>/<NN>.jpg  immagine originale del documento
  templates/annotations/<tipo>.json campi veri del documento, tra cui name e surname
```
Tipi: `alb_id`, `aze_passport`, `esp_id`, `est_id`, `fin_id`, `grc_passport`,
`lva_passport`, `rus_internalpassport`, `srb_passport`, `svk_id`.

Il numero della foto indica telefono e condizioni di scatto (tabella in `readme.txt`):
ad esempio 00-19 hanno distorsioni prospettiche e 70-89 poca luce.

`dati/processed/` contiene le foto segmentate (`segmentate/<tipo>_<NN>.png`) e il database
`esperimento.duckdb` (tabelle `chiamate` e `campi`), entrambi rigenerabili con `codice/main.py`. Le
segmentate sono escluse da Git; il database della run finale (576 chiamate, 2295 campi, 12/12/2026) è
incluso, così `codice/analisi.py` ricalcola metriche e grafici senza rieseguire l'esperimento. Le immagini sfocate non si salvano: si calcolano al volo durante l'esperimento.
