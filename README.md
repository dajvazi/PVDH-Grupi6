# PVDH-Grupi6: Importet e Kosovës 2025

Projekt për lëndën **Përgatitja dhe vizualizimi i të dhënave** (PVDH), Fakulteti i Inxhinierisë Elektrike dhe Kompjuterike, Universiteti i Prishtinës, studimet master 2026/27.

Projekti analizon të gjitha importet e Kosovës për vitin 2025 (janar–dhjetor), sipas vendit të origjinës dhe kodit tarifor.

## Dataseti

| | |
|---|---|
| **Burimi** | Dogana e Kosovës, Open Data |
| **Skedari** | `data/raw/Open_DATA_Import_Janar-Dhjetor_2025.xlsx` |
| **Përmasat** | 254,870 rreshta × 11 kolona |
| **Periudha** | Janar–Dhjetor 2025 |

| Kolona | Përshkrimi | Tipi |
|---|---|---|
| VITI | Viti (2025) | Interval, diskret |
| MUAJI | Muaji (1–12) | Interval, diskret |
| Regjimi | Regjimi doganor (IM4) | Nominal |
| Origjina | Vendi i origjinës, "KOD - EMRI" | Nominal |
| Kodi Tarifor | Kodi HS10 dhe përshkrimi i mallit | Nominal, hierarkik |
| Sasia | Sasia në njësi plotësuese | Ratio, kontinual |
| Vlera Mallrave | Vlera e mallit (€) | Ratio, kontinual |
| Netweight | Pesha neto (kg) | Ratio, kontinual |
| Taksa Doganës / Akcizës / TVSH-së | Taksat e paguara (€) | Ratio, kontinual |

## Struktura e projektit

```
PVDH-Grupi6/
├── data/
│   ├── raw/                  # të dhënat origjinale (nuk ndryshohen)
│   ├── external/             # tabela ndihmëse: vendet.csv, kapitujt_hs.csv
│   └── processed/            # daljet e fazës 1 (krijohen me main.py, nuk ruhen në Git)
├── notebooks/
├── src/
│   ├── utils.py              # funksione të përbashkëta (lexo, ruaj, rrugët)
│   └── faza1_preprocesimi/
│       ├── 01_mbledhja_tipet_kualiteti.py
│       ├── 02_pastrimi_vlerat_zbrazeta.py
│       ├── 03_integrimi_agregimi_mostrimi.py
│       ├── 04_krijimi_vetive.py
│       ├── 05_diskretizimi_binarizimi.py
│       ├── 06_transformimi_reduktimi.py
│       └── main.py           # ekzekuton hapat 01–06 me radhë
│   └── faza2_outliers/
│       ├── 01_detektimi_univariat.py
│       ├── 02_detektimi_multivariat.py
│       ├── 03_menjanimi_zbulimeve_jo_te_sakta.py
│       ├── 04_eksplorimi_statistika.py
│       └── main.py           # ekzekuton hapat 01–04 me radhë
│   └── faza3_vizualizimi/
│       ├── stili.py          # ngjyrat, leximi i të dhënave, faqja index.html
│       ├── 01_vizualizimi_statik.py
│       ├── 02_vizualizimi_interaktiv.py
│       ├── 03_vizualizimi_shumedimensional.py
│       └── main.py           # ekzekuton hapat 01–03 me radhë
├── reports/
│   ├── faza2/                # figurat e fazës 2
│   └── faza3/                # index.html + statik/ (PNG), interaktiv/ dhe shumedimensional/ (HTML)
├── data/tableau/             # CSV për Tableau Public
├── docs/faza3_udhezuesi_tableau.md
└── requirements.txt
```

## Instalimi dhe ekzekutimi

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt

python src/faza1_preprocesimi/main.py
python src/faza2_outliers/main.py       # faza 2 (~40 sekonda), kërkon daljet e fazës 1
python src/faza3_vizualizimi/main.py    # faza 3 (~20 sekonda), kërkon daljet e fazës 2
```

Ekzekutimi zgjat disa minuta. Të gjitha daljet ruhen në `data/processed/`. Çdo skriptë mund të ekzekutohet edhe veçmas, me kusht që të jenë ekzekutuar hapat para saj.

> Nëse ndryshoni kontinentet ose listat BE/CEFTA te skripta 03, fshini `data/external/vendet.csv` që të krijohet përsëri.

## Faza 1: Para-procesimi

| Hapi | Kërkesa e detyrës | Çfarë bëhet |
|---|---|---|
| **01** | Mbledhja, tipet, kualiteti | Leximi, tipet statistikore (nominal/ordinal/interval/ratio, diskret/kontinual), raporti i kualitetit (NaN, zerot, negativet, duplikatet, encoding-u, konsistenca e TVSH-së) |
| **02** | Pastrimi, vlerat e zbrazëta | Ndarja e kolonave "KOD - EMRI", pastrimi i tekstit, heqja e 9 rreshtave me vlerë 0, krahasimi i 3 strategjive për `Sasia` (68.8% NaN), me vendim: flamuri `ka_sasi` pa imputim |
| **03** | Integrimi, agregimi, mostrimi | Bashkimi me tabelat e vendeve (kontinenti, BE, CEFTA) dhe të seksioneve HS. Redundanca me korrelacion, kovariancë dhe test χ². Agregimi sipas muajit, vendit dhe kapitullit HS. Mostra e rastit (me dhe pa zëvendësim) dhe e shtresuar |
| **04** | Krijimi i vetive | `cmimi_per_kg`, `taksa_totale`, `norma_doganore`, `norma_taksave`, `pjesa_e_tvsh`, `tremujori`, `kodi_hs4` |
| **05** | Diskretizimi, binarizimi | Bin-a me frekuencë të barabartë dhe me gjerësi të barabartë, intervale doganore, zbutja me mesataren e bin-it, flamuj binarë, one-hot për kontinentin dhe tremujorin |
| **06** | Transformimi, reduktimi, zgjedhja e vetive | Transformimi log, z-score, min-max dhe decimal scaling. Largimi i vetive me variancë të ulët dhe i atyre redundante (\|r\| > 0.9). PCA |

### Daljet kryesore (`data/processed/`)

| Skedari | Përdorimi |
|---|---|
| `importet_final.csv` | Dataseti i plotë i përpunuar (72 kolona), **hyrja për fazën 2** |
| `importet_per_vizualizim.csv` | 23 kolona dhe kolona `data` (UTF-8), **hyrja për fazën 3** (Power BI / Tableau) |
| `kualiteti_raport.csv` | Raporti i kualitetit për çdo kolonë |
| `agregim_*.csv` | Agregimet sipas muajit, vendit, kapitullit HS dhe vend × muaj |
| `mostra_10*.csv` | Mostrat 10% |
| `integrimi_korrelacioni.csv`, `korrelacioni.csv` | Matricat e korrelacionit |
| `vetite_e_zgjedhura.txt`, `pca_varianca.csv` | Rezultatet e zgjedhjes së vetive dhe të PCA |
| `histogramet_log.png` | Shpërndarja e vlerës para dhe pas transformimit log |

### Rezultatet kryesore

- **Kualiteti:** 0 duplikate. NaN vetëm te `Sasia` (68.8%). Norma mediane e TVSH-së është 18%, e njëjtë me normën ligjore, pra të dhënat janë konsistente.
- **Vlera totale e importeve:** 7.0 miliardë €, me 1.95 miliardë € taksa.
- **Partnerët kryesorë:** Gjermania (14.3%), Turqia (13.3%), Kina (13.1%).
- **Sipas kontinentit:** Evropa 71.9%, Azia 22.5%.
- **Redundanca:** Vlera–TVSH r = 0.83, Akciza–TVSH r = 0.89. Testi χ² (BE × taksë doganore) = 12,408.6, p ≈ 0.
- **Zgjedhja e vetive:** hiqen `eshte_shtet` (variancë 0.0002) dhe `log_taksa_totale` (redundante).
- **PCA:** 10 komponentë ruajnë ≥ 95% të variancës nga 15 veti.

### Shënime për fazën 2

- Outlier-at **nuk janë hequr** në fazën 1, sepse detektimi i tyre është detyrë e fazës 2. Kolonat `z_*` janë gati për metodën statistikore (\|z\| > 3).
- `norma_taksave` ka vlera ekstreme (maksimumi 26,829), te mallrat me vlerë të deklaruar shumë të vogël. Është kandidat për "zbulime jo të sakta".

## Faza 2: Detektimi i përjashtuesve, mënjanimi i zbulimeve jo të sakta, eksplorimi

Ideja kryesore: **jo çdo outlier është gabim, dhe jo çdo "outlier" që gjen një metodë është outlier i vërtetë.** Prandaj faza ka tri pjesë: (1) detektimi me disa metoda, (2) klasifikimi i çdo kandidati si *gabim*, *zbulim jo i saktë* ose *anomali reale*, dhe (3) eksplorimi i datasetit të pastruar.

| Hapi | Kërkesa e detyrës | Çfarë bëhet |
|---|---|---|
| **01** | Detektimi univariat | z-score (\|z\| > 3) dhe IQR (Tukey 1.5·IQR), mbi vlerat origjinale dhe mbi log. z-score i modifikuar me MAD (\|Mz\| > 3.5). Testi i Grubbs-it (iterativ, α = 0.05), i verifikuar me shembullin e ligjëratës (G = 2.77 > 2.29). **Anomali kontekstuale:** çmimi/kg krahasohet vetëm me mallrat e të njëjtit kod HS4 |
| **02** | Detektimi multivariat | Mbi log(vlera), log(pesha) dhe log(taksa), metoda nga të katër familjet: **Mahalanobis** (D² > χ²₃,₀.₉₉₉ = 16.27), **k-NN** (distanca deri te fqinji i 10-të), **LOF** (k = 20), **K-Means** (distanca deri te qendra), si dhe **Isolation Forest** dhe **One-class SVM**. Votimi ndërmjet metodave dhe përputhja e tyre me ngjashmërinë Jaccard |
| **03** | Mënjanimi i zbulimeve jo të sakta | Çdo kandidat klasifikohet me rregulla të shpjegueshme (tabela më poshtë). Gabimet hiqen ose korrigjohen, zbulimet jo të sakta kthehen në normale, anomalitë reale mbahen me flamur |
| **04** | Eksplorimi: statistika përmbledhëse dhe multivariante | Mesatarja, mesatarja e prerë, mediana, moda, percentilet, varianca, IQR, MAD, skewness/kurtosis (para dhe pas log), histogramet me KDE. Përmbledhje sipas kontinentit, bllokut BE/CEFTA, seksionit HS dhe muajit. Kovarianca kundrejt korrelacionit, Pearson kundrejt Spearman (çifti më i lidhur), χ² dhe Cramér's V, matrica scatter. Ngjashmëria e partnerëve: cosine, Jaccard, SMC, L1/L2/L∞ |

### Rezultatet kryesore

**1. Skewness-i i bën metodat klasike të pavlefshme mbi të dhënat origjinale.** `vlera` ka skewness 46.6, prandaj IQR mbi vlerat origjinale shënon **38,892** "outlier-a" (15% e rreshtave). Pas log1p (skewness −0.12) mbeten **195**. Testi i Grubbs-it nuk gjen asnjë muaj outlier (N = 12) dhe asnjë vend outlier (log i vlerës vjetore, N = 203).

**2. Konteksti ka rëndësi.** Një çmim prej 50 €/kg është normal për telefona, por absurd për çimento. Brenda grupeve HS4 gjenden **4,510** anomali çmimi (Mz) dhe **1,169** me Grubbs; **1,131** i gjejnë të dyja metodat.

**3. Metodat multivariate nuk pajtohen shumë mes vete** (Jaccard 0.00–0.38), sepse secila e përkufizon ndryshe "të ndryshmen". LOF gjen anomali *lokale* në zona të dendura dhe pothuajse nuk mbivendoset me të tjerat. Prandaj vendimi merret me **konsensus**: rreshtat që i shënojnë ≥ 3 nga 6 metodat (1,673). Mahalanobis gjen 6,727 pika që nuk janë ekstreme në asnjë veti, por shkojnë kundër korrelacionit.

**4. Klasifikimi i 18,691 kandidatëve (7.3% e rreshtave):**

| Kodi | Grupi | Arsyeja | Rreshta | Trajtimi |
|---|---|---|---:|---|
| G1 | gabim | Vlerë simbolike: ≤ 1 € dhe çmimi/kg shumë nën normalen e mallit (p.sh. frigorifer 80 kg për 0.01 €, liker me vlerë 0.01 € dhe taksa 268 €) | 246 | **hiqet** |
| G2 | gabim | Origjinë e pamundshme: Antarktika (AQ) | 4 | **korrigjohet** në "E panjohur" |
| F1 | zbulim jo i saktë | Energjia elektrike (HS 2716) deklarohet në MWh, jo në kg, prandaj çmimi/kg del 13 mln € | 86 | mbetet normal |
| F2 | zbulim jo i saktë | Akciza specifike për njësi (duhan, pije, karburante, qese plastike): taksat > vlera janë ligjore | 428 | mbetet normal |
| F3 | zbulim jo i saktë | TVSH > 20% vetëm nga rrumbullakimi në cent te vlerat < 1 € | 12 | mbetet normal |
| F4 | zbulim jo i saktë | Taksa = 0 (mallra të liruara): grupi te log(taksa) = 0 shkel supozimin e normalitetit të Mahalanobis-it | 7,889 | mbetet normal |
| F5 | zbulim jo i saktë | Transaksion i madh por konsistent (vetëm z-score origjinal; çmimi dhe taksat normale) | 614 | mbetet normal |
| F6 | zbulim jo i saktë | I pakonfirmuar: e shënon vetëm një metodë, pa konsensus | 7,540 | mbetet normal |
| F7 | zbulim jo i saktë | Pesha < 0.1 kg: çmimi/kg i fryrë nga emëruesi i vogël | 365 | mbetet normal |
| A1 | anomali reale | Çmim kontekstual i konfirmuar nga Mz **dhe** Grubbs brenda HS4 | 811 | mbetet, `eshte_anomali = 1` |
| A2 | anomali reale | Konsensus multivariat (≥ 3 metoda) | 696 | mbetet, `eshte_anomali = 1` |

Pra **90% e kandidatëve ishin zbulime jo të sakta**. Vetëm 250 rreshta ishin gabime të vërteta, ndërsa 1,507 anomali reale (p.sh. 144 importe me çmim shumë nën normalen e mallit, të dyshuara për nënvlerësim) mbahen, sepse janë pikërisht objekti i interesit (Java VI: anomalitë nga "një klasë tjetër" nuk fshihen).

**5. Ndikimi i heqjes së gabimeve:** heqja e 246 rreshtave (0.1%) e ul devijimin standard të `norma_taksave` nga **53.14 në 0.14**, ndërsa mediana mbetet 0.267. Mesatarja dhe devijimi std janë të ndjeshme ndaj gabimeve, mediana jo.

**6. Eksplorimi:**
- Importi tipik është shumë më i vogël se mesatarja: mediana 1,382 €, mesatarja e prerë 10% 5,280 €, mesatarja 27,495 €.
- BE dhe CEFTA paguajnë normë doganore mesatare 3.8% dhe 1.1%, kundrejt 7.1% për vendet e tjera (MSA/CEFTA). Lidhja kontinent × interval doganor: χ² = 62,360, Cramér's V = 0.29.
- Çifti më i lidhur është vlera–pesha (Pearson mbi log 0.86, Spearman 0.87). Kovarianca dhe korrelacioni kanë gjithmonë të njëjtën shenjë, por vetëm korrelacioni është i krahasueshëm ndërmjet çifteve, sepse kovarianca varet nga shkalla e variablave.
- Pearson mbi vlerat origjinale mashtron: akciza–TVSH r = 0.89 (nga disa ngarkesa cigaresh dhe karburanti), ndërsa Spearman jep 0.15. Vlera–pesha: Pearson 0.56, Spearman 0.87.
- Struktura e importit (cosine sipas seksionit HS): Shqipëria, Greqia, Maqedonia e Veriut dhe India janë shumë të ngjashme (0.86–0.99, të dominuara nga karburantet dhe energjia), ndërsa Gjermania dallon nga to (0.05–0.12). Sipas Jaccard-it të produkteve HS4, Gjermania, Turqia, Kina dhe Italia eksportojnë gamën më të gjerë të përbashkët (0.73–0.77).

### Daljet (`data/processed/faza2/`, figurat në `reports/faza2/`)

| Skedari | Përmbajtja |
|---|---|
| `importet_faza2.csv` | Dataseti pa gabimet G1, me kolonat `kodi_zbulimit`, `grupi_zbulimit`, `eshte_anomali`, `drejtimi_cmimit`, `votat_multivariat` |
| `importet_per_vizualizim_f2.csv` | **Hyrja për fazën 3**: kolonat e vizualizimit + flamujt e anomalive |
| `f2_flamujt_univariat.csv`, `f2_flamujt_multivariat.csv` | Flamujt dhe rezultatet (score) për çdo metodë dhe çdo rresht |
| `f2_univariat_krahasimi.csv`, `f2_grubbs_*.csv`, `f2_multivariat_*.csv` | Krahasimi i metodave, hapat e Grubbs-it, Jaccard ndërmjet metodave |
| `f2_klasifikimi.csv`, `f2_gabimet_e_hequra.csv`, `f2_anomalite_reale.csv`, `f2_para_pas.csv` | Klasifikimi i kandidatëve, listat dhe statistikat para dhe pas |
| `f2_stat_*.csv` | Statistikat përmbledhëse, skewness, kategorike, sipas grupeve, kovarianca, korrelacionet, χ², ngjashmëria e vendeve |

| Figura | Çfarë tregon |
|---|---|
| `01_skewness_dhe_zscore.png` | Pse z-score mbi vlerat origjinale nuk funksionon |
| `01_kontekstual_cmimi.png` | Çmimi/kg sipas HS4: secili mall ka normalen e vet |
| `02_multivariat_scatter.png` | Outlier-at sipas numrit të metodave; Mahalanobis dhe vija taksa = 0 |
| `02_jaccard_metodat.png` | Përputhja ndërmjet 6 metodave |
| `03_klasifikimi_kandidateve.png` | Gabime / zbulime jo të sakta / anomali reale |
| `04_1_lokacioni_mesatarja_mediana.png` | Mesatarja kundrejt medianës: pse mediana përshkruan më mirë importin tipik |
| `04_2_skewness_para_pas_log.png`, `04_10_histogramet_kde.png` | Skewness para/pas log; histogramet me KDE me skewness dhe kurtosis |
| `04_3_kurtosis.png` | Kurtosis: bishtat e rëndë dhe krahasimi me shpërndarjen normale |
| `04_4_boxplot_iqr_kontinentet.png` | Boxplot dhe IQR sipas kontinentit |
| `04_5_pearson_kundrejt_spearman.png`, `04_6_matrica_korrelacionit.png` | Pearson kundrejt Spearman; matrica e korrelacionit |
| `04_11_kovarianca_korrelacioni.png` | Kovarianca kundrejt korrelacionit |
| `04_7_kontigjenca_chi2.png` | Tabela e kontigjencës dhe testi χ² |
| `04_8_scatter_anomalite.png` | Scatter multivariant: normal kundrejt anomalive reale |
| `04_9_ngjashmeria_cosine.png` | Ngjashmëria cosine ndërmjet partnerëve kryesorë |

### Shënime për fazën 3

- Përdorni `data/processed/faza2/importet_per_vizualizim_f2.csv`: gabimet janë hequr dhe kolonat `eshte_anomali` / `drejtimi_cmimit` mund të përdoren si filtra në Power BI / Tableau.

## Faza 3: Vizualizimi i të dhënave

Faza ka tri pjesë: (1) **vizualizimi statik sipas tipit të të dhënave**, ku tipi i kolonës vendos llojin e grafikut, (2) **vizualizimi interaktiv** me Plotly (hover, zoom, menu, rrëshqitës, animacion, klikim në hierarki), (3) **të dhënat shumëdimensionale** (matrica scatter, koordinatat paralele, PCA, bubble, radar, heatmap) dhe **dashboard-i në Tableau Public** me filtra dhe veprime ndërmjet grafikëve.

### Vegzat

| | Vegza |
|---|---|
| Dashboard-i në Tableau Public | **https://public.tableau.com/app/profile/EMRI/viz/...** *(plotësohet pas publikimit, shih `docs/faza3_udhezuesi_tableau.md`)* |
| Grafikët interaktivë (GitHub Pages) | https://dajvazi.github.io/PVDH-Grupi6/reports/faza3/ |
| Repozitori | https://github.com/dajvazi/PVDH-Grupi6 |
| Burimi i të dhënave | https://dogana.rks-gov.net/OpenData/Index?id=4 (Dogana e Kosovës, Open Data) |
| Statistikat zyrtare për krahasim | https://ask.rks-gov.net (Agjencia e Statistikave të Kosovës) |
| Mjetet | https://public.tableau.com · https://plotly.com/python/ |

### Hapat

| Hapi | Kërkesa e detyrës | Çfarë bëhet |
|---|---|---|
| **01** | Vizualizimi sipas tipeve të të dhënave (statik) | 10 grafikë PNG: numerike (histogram me bosht log, boxplot), nominale (shtylla, Pareto), ordinale (shtylla në rendin natyral), kohore (vijë), hierarkike (treemap), relacionale (hexbin për 254 mijë pika), dy kategorike (heatmap i sezonalitetit), binare (anomalitë) |
| **02** | Vizualizimi interaktiv | 6 faqe HTML me Plotly: harta choropleth me menu treguesish, seria kohore me range slider, treemap 3-nivelësh (seksion → kapitull → HS4), sunburst kontinent → vend, scatter i anomalive me hover, animacion mujor |
| **03** | Vizualizimi shumëdimensional + Tableau | Matrica scatter, koordinatat paralele (40 vende × 7 veti, filtrim me tërheqje), PCA (20 dimensione → 2), bubble chart (4 dimensione), radar, heatmap vend × seksion. Eksporti i CSV-ve për Tableau Public |
| **Tableau** | Vizualizimi përmes softuerit BI | Dashboard me hartë, KPI, seri kohore, partnerë, treemap, scatter 4D dhe sezonalitet; filtrat (muaji, blloku, kontinenti, grupi i zbulimit) dhe veprimet filter/highlight ndërmjet grafikëve |

### Zgjedhja e grafikut sipas tipit të të dhënave

| Tipi | Shembulli në projekt | Grafiku | Pse |
|---|---|---|---|
| Numerike kontinuale (ratio) | `vlera`, `cmimi_per_kg` | histogram me bosht log, boxplot | skewness 46.6: pa log, 99% e importeve bien në një shtyllë |
| Nominale | vendi, seksioni HS | shtylla horizontale të renditura, Pareto | emrat e gjatë lexohen më mirë horizontalisht; renditja tregon rangun |
| Ordinale | `kategoria_vleres`, `intervali_doganor` | shtylla në rendin natyral | rendi (e vogël → shumë e madhe) ka kuptim, nuk renditet alfabetikisht |
| Kohore | muaji | vijë | vija tregon vazhdimësinë dhe prirjen |
| Hierarkike | seksion → kapitull → HS4 → HS10 | treemap, sunburst | sipërfaqja = pjesa; niveli i brendshëm brenda të jashtmit |
| Gjeografike | vendi i origjinës (ISO-3) | choropleth | pozita në hartë është vetë informacioni |
| Dy numerike | vlera × pesha | hexbin / scatter në log | me 254 mijë pika scatter-i mbivendoset; hexbin numëron dendësinë |
| Dy kategorike | seksion × muaj, vend × seksion | heatmap | çdo qelizë një kombinim; ngjyra = madhësia |
| Binare | `eshte_anomali` | shtylla të krahasuara | krahasimi i pjesës së numrit me pjesën e vlerës |
| Shumëdimensionale | 6–20 veti për vend | koordinata paralele, PCA, bubble, radar, matrica scatter | ekrani ka 2 dimensione, prandaj përdoren boshte paralele, projeksion ose ngjyrë/madhësi si dimensione shtesë |

**Ngjyrat** zgjidhen sipas punës që bëjnë: *kategorike* për identitetin (BE / CEFTA / Tjetër, me rend të fiksuar dhe të testuar për daltonizëm), *sekuenciale* (një ngjyrë, e çelët → e errët) për madhësinë, *divergjente* (blu ↔ gri ↔ kuq) për indeksin e sezonalitetit rreth 100. Asnjë grafik nuk ka dy boshte y me shkallë të ndryshme.

### Rezultatet kryesore

- **Përqendrimi:** 9 nga 20 seksione HS përbëjnë 84% të vlerës; tre partnerët e parë (Gjermania, Turqia, Kina) mbi 40%.
- **Koha:** importi më i ulët në janar (471 mln €), më i larti në korrik (652 mln €). CEFTA mbetet e qëndrueshme rreth 70–100 mln € në muaj.
- **Sezonaliteti:** janari është nën mesataren mujore për 19 nga 20 seksione (indeksi 32–92); përjashtim janë karburantet (118). Seksionet e vogla (vepra arti, metale të çmuara) luhaten më shumë, sepse pak deklarata të mëdha e ndryshojnë muajin.
- **Ordinalja:** çdo kategori vlere ka 25% të importeve, por kategoria "shumë e madhe" ka 96% të vlerës.
- **Shumëdimensionale:** PCA mbi strukturën e importit (20 seksione) ndan vendet e karburanteve (Greqia, Shqipëria, India, Arabia Saudite) nga vendet e makinerisë dhe tekstilit (Kina, Vietnami, Bangladeshi). Dy komponentët e parë shpjegojnë 29% të variancës, pra struktura e importit është vërtet shumëdimensionale.
- **Anomalitë:** 0.6% e importeve, por 19% e vlerës. Në scatter, anomalitë mbi 1,000 ton (lart djathtas) janë kryesisht karburante (155 nga 327), ndërsa rreshti poshtë, rreth 1 €, janë mallra me vlerë të deklaruar shumë të vogël për peshën e tyre.

### Daljet

| Skedari | Përmbajtja |
|---|---|
| `reports/faza3/index.html` | Faqja me lidhjet drejt të gjitha grafikëve (faqja kryesore e GitHub Pages) |
| `reports/faza3/statik/01_*.png` | 10 grafikë statikë sipas tipit të të dhënave |
| `reports/faza3/interaktiv/02_*.html` | 6 grafikë interaktivë (kërkojnë internet për Plotly dhe hartën) |
| `reports/faza3/shumedimensional/03_*` | 3 PNG + 3 HTML shumëdimensionale |
| `data/tableau/importet_tableau.csv` | Çdo deklaratë me kolonat për Tableau dhe `iso3` (nuk ruhet në Git, ~58 MB) |
| `data/tableau/tableau_vendet.csv`, `tableau_seksion_muaj.csv` | Përmbledhjet sipas vendit dhe sipas seksion × muaj |
| `docs/faza3_udhezuesi_tableau.md` | Udhëzuesi hap pas hapi për dashboard-in dhe publikimin |

## Fazat e projektit

- [x] **Faza 1:** Para-procesimi (15%)
- [x] **Faza 2:** Detektimi i përjashtuesve, mënjanimi i zbulimeve jo të sakta, eksplorimi (10%)
- [x] **Faza 3:** Vizualizimi statik, interaktiv dhe shumëdimensional (Tableau Public) (5%)

