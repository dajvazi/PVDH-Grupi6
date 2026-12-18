# Faza 3: udhëzuesi për dashboard-in në Tableau Public

Ky udhëzues tregon hap pas hapi si ndërtohet dashboard-i interaktiv **"Importet e Kosovës 2025"** në Tableau Public dhe si publikohet me link, që të vendoset te README (kërkesa: të paktën 4 vegza).

**Koha e përafërt:** 2–3 orë herën e parë.

---

## 0. Çka ju duhet

| | |
|---|---|
| Programi | **Tableau Public** (falas): https://public.tableau.com/app/discover → *Sign up* për llogari, pastaj *Create → Download Tableau Public* (Windows/Mac). Alternativë pa instalim: *Create → Web Authoring* në shfletues. |
| Të dhënat | `data/tableau/importet_tableau.csv` (krijohet me `python src/faza3_vizualizimi/main.py`, ~58 MB, 254,615 rreshta) |
| Përmbledhjet | `data/tableau/tableau_vendet.csv` (një rresht për vend), `data/tableau/tableau_seksion_muaj.csv` (seksion × muaj) |

> **Kujdes:** Tableau Public i ruan punët **vetëm në cloud dhe publikisht**. Mos ngarkoni të dhëna private (këtu janë të dhëna publike të Doganës, pra s'ka problem).

---

## 1. Lidhja me të dhënat

1. Hapni Tableau Public → *Connect → To a File → **Text file*** → zgjidhni `importet_tableau.csv`.
2. Në *Data Source*, kontrolloni tipet (klikoni ikonën mbi emrin e kolonës):

| Kolona | Tipi që duhet | Pse |
|---|---|---|
| `data` | **Date** | që të ketë hierarki kohore (vit → tremujor → muaj) |
| `iso3` | **Geographic Role → Country/Region** | Tableau e njeh vendin nga kodi ISO-3 dhe e vendos në hartë |
| `kodi_hs4`, `kapitulli_hs`, `kodi_vendit` | **String** | kodet nuk janë numra; "0101" humbet zeron po të lexohet si numër; "NA" është Namibia |
| `muaji`, `tremujori`, `eshte_anomali` | Number (dimension për muajin/tremujorin) | |
| `vlera`, `netweight`, `taksa_*`, `cmimi_per_kg` | Number (decimal), **Measure** | |

3. Kaloni te *Sheet 1*.

---

## 2. Fushat e llogaritura (Analysis → Create Calculated Field)

| Emri | Formula | Përdorimi |
|---|---|---|
| `Vlera (mln €)` | `SUM([vlera]) / 1000000` | KPI dhe boshte më të lexueshme |
| `Deklarata` | `COUNT([vlera])` | numri i importeve |
| `Norma doganore` | `SUM([taksa_doganes]) / SUM([vlera])` | format: Percentage |
| `Çmimi për kg` | `SUM([vlera]) / SUM([netweight])` | çmimi mesatar i ponderuar |
| `Pjesa e anomalive` | `SUM([eshte_anomali]) / COUNT([vlera])` | format: Percentage |
| `Vlera e anomalive` | `SUM(IF [eshte_anomali] = 1 THEN [vlera] END)` | sa vlerë kanë anomalitë reale |

**Grup (set) për 15 vendet kryesore:** djathtas mbi `emri_vendit` → *Create → Set* → *Top* → *By field: Top 15 by vlera Sum* → emri `Top 15 vendet`.

---

## 3. Fletët (sheets): një për çdo pyetje

Për çdo fletë: *Worksheet → New Worksheet*, jepni emër (dy-klik në skedë).

### 3.1 `KPI` (numrat kryesorë)
- Tërhiqni `Vlera (mln €)`, `taksa_totale` (SUM), `Deklarata`, `Pjesa e anomalive` te *Text* (Marks).
- *Show Me → Text table*; madhësia e shkronjave 20+. Këto janë kartat lart në dashboard.

### 3.2 `Harta` (gjeografike)
- Dy-klik mbi `iso3` → Tableau krijon hartën (Longitude/Latitude automatikisht).
- `vlera` (SUM) → **Color**. *Edit Colors → Sequential, Blue*. 
- `emri_vendit`, `Norma doganore`, `Deklarata` → **Tooltip**. *Tooltip* → shkruani: `<emri_vendit>: <SUM(vlera)> €, norma doganore <Norma doganore>`.
- **Kujdes:** 2 rreshta (`XX` prodhime vendore, `XY` mallra të denacionalizuara) s'kanë vend në hartë: Tableau tregon "2 unknown" poshtë djathtas → *Filter data*.

### 3.3 `Seria kohore` (kohore)
- `data` → **Columns**, djathtas → zgjidhni **MONTH(data)** (versioni i vazhdueshëm, i gjelbër).
- `Vlera (mln €)` → **Rows**. `blloku` → **Color**. *Marks: Line*.
- *Analytics → Reference Line* (opsionale): mesatarja.

### 3.4 `Partnerët` (nominale)
- `emri_vendit` → **Rows**, `Vlera (mln €)` → **Columns**, renditja zbritëse (butoni sort).
- Tërhiqni setin `Top 15 vendet` te **Filters** (vetëm *In*). `blloku` → **Color**.
- *Label*: `Vlera (mln €)` me 0 decimale.

### 3.5 `Treemap HS` (hierarkike)
- `emri_seksionit` → **Detail**, `vlera` (SUM) → **Size** dhe **Color** → *Show Me → Treemap*.
- Për nivelin e dytë: tërhiqni `kapitulli_hs` mbi `emri_seksionit` në panelin *Data* → krijohet **hierarkia** (shenja +). Në treemap klikoni + për të zbritur në kapituj.

### 3.6 `Sezonaliteti` (dy kategorike → heatmap)
- `emri_seksionit` → **Rows**, `MONTH(data)` (diskret, blu) → **Columns**, `vlera` (SUM) → **Color**, *Marks: Square*.
- Për indeksin si te Python-i: djathtas mbi `SUM(vlera)` → *Quick Table Calculation → Percent of Total* → *Compute Using → Table (across)*.

### 3.7 `Anomalitë` (shumëdimensionale: 4 dimensione në një grafik)
- Krijoni nivelin `kodi_hs4` (një pikë për çdo mall), jo çdo deklaratë (254 mijë pika e rëndojnë faqen).
- `netweight` (SUM) → **Columns**, `vlera` (SUM) → **Rows**. Djathtas mbi secilin bosht → *Edit Axis → Logarithmic*.
- `kodi_hs4` → **Detail**, `Deklarata` → **Size**, `Pjesa e anomalive` → **Color** (sekuenciale), `emri_seksionit` → **Tooltip**.
- Kështu një grafik tregon 4 dimensione: peshën (x), vlerën (y), numrin e deklaratave (madhësia), pjesën e anomalive (ngjyra).

---

## 4. Dashboard-i (Dashboard → New Dashboard)

1. *Size*: **Automatic** ose *Fixed 1400 × 900*.
2. Vendosja (tërhiqni fletët nga majtas):
   ```
   ┌──────────────────────── KPI ────────────────────────┐
   │  Harta (e madhe)               │  Partnerët (top 15) │
   ├────────────────────────────────┼─────────────────────┤
   │  Seria kohore                  │  Treemap HS         │
   ├────────────────────────────────┴─────────────────────┤
   │  Anomalitë (scatter 4D)        │  Sezonaliteti       │
   └──────────────────────────────────────────────────────┘
   ```
3. **Filtrat (interaktiviteti):** te çdo fletë → djathtas mbi filtër → *Apply to Worksheets → All Using This Data Source*:
   - `muaji` (Range slider)
   - `blloku` (Multiple values, checkbox)
   - `kontinenti` (Dropdown)
   - `grupi_zbulimit` (normal / zbulim jo i saktë / anomali reale)
4. **Veprimet (Dashboard → Actions → Add Action):**
   - *Filter*: Source = `Harta`, Target = të gjitha, *Run on: Select* → klik mbi një vend filtron të gjitha grafikët.
   - *Highlight*: Source = `Seria kohore`, field = `blloku` → kalimi me maus mbi BE ndriçon BE kudo.
5. Shtoni një *Text* me titullin, burimin dhe datën: "Burimi: Dogana e Kosovës, Open Data. Faza 2: 246 gabime të hequra."

### Story (opsionale, për prezantimin)
*Story → New Story*, 4 pika: (1) harta + KPI, (2) partnerët dhe BE/CEFTA, (3) seksionet HS dhe sezonaliteti, (4) anomalitë. Çdo pikë me një fjali përfundimi.

---

## 5. Publikimi dhe linku

1. *File → Save to Tableau Public As…* → emri: `Importet e Kosoves 2025 - PVDH Grupi 6`.
2. Hapet shfletuesi me faqen publike. Kopjoni adresën, p.sh. `https://public.tableau.com/app/profile/<emri-juaj>/viz/ImportetEKosoves2025-PVDHGrupi6/Dashboard`.
3. Te *Settings* e vizualizimit, aktivizoni **Show Viz on Profile** dhe **Allow access** (që profesori ta hapë pa llogari).
4. Vendoseni linkun te `README.md`, seksioni *Faza 3 → Vegzat*.

---

## 6. Faqja publike e grafikëve Python (GitHub Pages)

Grafikët interaktivë të Python-it (`reports/faza3/`) bëhen faqe publike me GitHub Pages:

1. Pronari i repos (Donart): *GitHub → Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main`, folder `/ (root)` → Save*. (Repo duhet të jetë publike.)
2. Pas 1–2 minutash faqja hapet te: `https://dajvazi.github.io/PVDH-Grupi6/reports/faza3/`
3. Kjo faqe (`index.html`) ka lidhjet drejt të gjitha grafikëve statikë dhe interaktivë.

---

## 7. Kontrolli para dorëzimit

- [ ] Dashboard-i hapet nga një shfletues pa u kyçur (dritare *incognito*).
- [ ] Filtrat ndikojnë të gjitha grafikët.
- [ ] Klik mbi vendin në hartë filtron grafikët e tjerë.
- [ ] Linku i Tableau dhe linku i GitHub Pages funksionojnë dhe janë te README.
- [ ] README ka të paktën 4 vegza.
