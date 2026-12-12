# `sfocatura.py` — come funziona

Il **trattamento** dell'esperimento: sfoca un'immagine con un filtro gaussiano a σ noto e misura
quanto è nitida. Tutto in NumPy, scritto a mano (niente OpenCV).
Usato da `main.py`, a ogni chiamata: `sfoca` → `varianza_laplaciano` → `interroga_llm`.

---

## Diagrammi

### `sfoca`: sfocatura separabile

```mermaid
flowchart TD
    A["immagine uint8, σ"] --> B{"σ = 0?"}
    B -->|sì| R["restituisce l'immagine<br/>così com'è"]
    B -->|no| C["nucleo_gaussiano(σ)<br/>pesi da -3σ a +3σ, somma 1"]
    C --> D["convolvi lungo le righe<br/>media pesata dei vicini orizzontali"]
    D --> E["convolvi lungo le colonne<br/>media pesata dei vicini verticali"]
    E --> F["arrotonda, limita a 0-255,<br/>torna uint8"]
```

### `convolvi_lungo_asse`: il ciclo è sui pesi, non sui pixel

```mermaid
flowchart LR
    A["immagine"] --> B["bordi specchiati<br/>np.pad reflect"]
    B --> C["per ogni peso del nucleo:<br/>immagine intera spostata di un passo × peso"]
    C --> D["somma di tutte le<br/>immagini spostate"]
```

### `varianza_laplaciano`: quanto è nitida

```mermaid
flowchart LR
    A["immagine a colori"] --> B["grigio<br/>@ [0.299, 0.587, 0.114]"]
    B --> C["Laplaciano: 4 vicini a distanza 4<br/>meno 4 volte il centro"]
    C --> D["varianza<br/>bordi netti = alta"]
    D --> E["log10<br/>~4 nitida … ~0 sfocata"]
```

---

## Funzioni

| Funzione | Cosa fa | Input → output | Note / concetti |
|---|---|---|---|
| `sfoca(immagine, sigma)` | sfocatura gaussiana di deviazione standard `sigma` (pixel) | array `(A, L, 3)` `uint8` → stesso formato | `@timer`; con `sigma == 0` restituisce l'immagine così com'è (nessuna copia) |
| `varianza_laplaciano(immagine, passo=4)` | indice di nitidezza | array `(A, L, 3)` → `float` (~4 nitida … ~0 molto sfocata) | `@timer`; log10 della varianza del Laplaciano sul grigio |

### Dentro `sfoca`: due sottofunzioni

```
sfoca(immagine, σ)
  se σ == 0: restituisce l'immagine
  nucleo  ← nucleo_gaussiano(σ)                         pesi 1D da -3σ a +3σ, somma 1
  righe   ← convolvi_lungo_asse(immagine, nucleo, 1)    media pesata lungo le righe
  colonne ← convolvi_lungo_asse(righe, nucleo, 0)       poi lungo le colonne
  → np.clip(np.round(colonne), 0, 255).astype(uint8)
```

| Sottofunzione | Cosa fa | Note / concetti |
|---|---|---|
| `nucleo_gaussiano(sigma)` | pesi della campana di Gauss su `2·⌈3σ⌉+1` punti, normalizzati a somma 1 | `np.arange`, `np.exp` vettoriale; somma 1 → l'immagine non schiarisce né scurisce |
| `convolvi_lungo_asse(immagine, nucleo, asse)` | media pesata dei vicini lungo un asse, bordi specchiati | `np.pad(mode="reflect")`; il ciclo è **sui pesi** (~37 con σ = 6), non sui pixel: ogni giro somma l'immagine intera spostata di un passo con `slice` (viste, senza copie); `float32` per dimezzare la memoria |

**Filtro separabile**: la gaussiana 2D è il prodotto di due gaussiane 1D, quindi si applica prima
alle righe e poi alle colonne. Con σ = 6 sono 74 operazioni per pixel invece di 1369 (37 × 37).

### Dentro `varianza_laplaciano`

1. **Grigio**: `immagine @ [0.299, 0.587, 0.114]`, prodotto matrice-vettore sull'ultimo asse
   (pesi della luminosità percepita).
2. **Laplaciano** con lo slicing: somma dei 4 vicini (sopra, sotto, sinistra, destra) a distanza
   `passo` meno 4 volte il pixel centrale, su tutta l'immagine insieme (viste spostate), senza cicli.
3. **Varianza** del Laplaciano: alta se ci sono bordi netti (testo leggibile), bassa se l'immagine è uniforme.
4. **log10**: i valori vanno da ~10 000 a ~1; in scala logaritmica diventano ~4 … ~0 e si confrontano meglio.

**Perché `passo = 4`**: con i vicini adiacenti (passo 1) l'indice crolla già a σ = 3, perché misura il
rumore tra pixel e non le lettere; a distanza 4 scende di circa 1 (in log10) a ogni raddoppio di σ.

---

## Valori misurati (5 documenti `alb_id`, media)

| Fonte | σ = 0 | σ = 6 | σ = 12 |
|---|---|---|---|
| template | 4,14 | 1,53 | 0,46 |
| segmentata | 3,03 | 1,03 | 0,18 |
| foto | 2,94 | 0,74 | 0,05 |

Tempo di `sfoca` sulla foto intera (~9 megapixel): ~4-7 s con σ = 6, ~10-12 s con σ = 12.
È la fase più lenta dopo il modello.

---

## Attenzione
- **σ è in pixel dell'immagine**, e le tre fonti hanno risoluzioni diverse rispetto al documento: nella
  foto il documento è piccolo (c'è lo sfondo), nella segmentata è ingrandito alle dimensioni del template.
  Lo stesso σ sfoca quindi più la foto che la segmentata: **σ non è confrontabile tra fonti**.
  Per confrontare le fonti si usa l'indice di nitidezza.
- Il risultato è riportato a `uint8` (0-255) come gli originali, così il modello riceve sempre lo stesso formato.

## Legame col corso
NumPy (Modulo 2): operazioni vettoriali, viste e copie (`slice`, `astype`), broadcasting,
`np.pad`, prodotto matrice-vettore con `@`, tipi (`float32`, `uint8`). Decoratore `@timer` (Modulo 1).
