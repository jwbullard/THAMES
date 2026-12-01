# Calorimetry and clinker degree-of-hydration data for portland cement blended with fly ash, silica fume, slag, and inert fillers

Provenance key used throughout:
- **[FT-read]**: I read the number in the paper's full text (table or prose). Full texts came from Jeff's local library (`~/Documents/Papers/...`, extracted with pdftotext) or from open-access PDFs.
- **[derived]**: my own arithmetic on [FT-read] numbers. The method is stated each time.
- **[abstract/snippet]**: taken from an abstract, an index record, or a search-engine summary. I did not see the paper's own data.

Normalization: I converted to per-gram-of-clinker (cement) wherever the source allowed, using 1 cal/(g·h) = 1.163 mW/g and 1 kcal/kg = 4.184 J/g.

## Q1. How much do SCMs shift the main (silicate) peak and lengthen the induction period? How does this depend on SCM type, replacement level, fineness, chemistry, and temperature?

### Takeaway
At equal replacement, fly ash delays the main peak by about 1–3.5 h at 20–38 °C and 20–50 % replacement. Delays above 5 h occur only with individual high-Ca ashes. Quartz at the same dilution gives essentially no delay, so the delay is a chemical effect of the ash, not dilution. Per gram of clinker, the peak height changes from −26 % to +6 %: high-Ca ash and high w/b reduce it most.

Silica fume (10 %) prolongs the induction period by about 0.5 h and delays the peak by about 1 h at w/cm 0.40. It then raises the post-peak rate. Inert quartz does not retard: it lengthens the acceleration period and raises the cumulative heat per gram of clinker after about 10 h. Limestone is the most efficient filler.

### Cited Findings

**Table 1a. Fly ash, isothermal calorimetry, primary data**

| Source | Cement / SCM (CaO, BET) | Replacement, w/b, T | Main-peak time (h): control → blend | Main-peak height | Cumulative heat | Provenance |
|---|---|---|---|---|---|---|
| Fajun, Grutzeck & Roy 1985, CCR 15:174–184, [DOI 10.1016/0008-8846(85)90024-2](https://doi.org/10.1016/0008-8846(85)90024-2) | Type I (C 63.8 %, BET 0.89 m²/g); Class C "high-lime" FA (CaO 27.84 %, Al₂O₃ 18.1 %, BET 1.06); Class F "low-lime" (CaO 4.44 %, Al₂O₃ 25.7 %, BET 4.03) | 40 wt %, w/s 0.4, **38 °C** | Neat 5.5 → **Class C 12.0 (+6.5 h)**; **Class F 6.5 (+1.0 h)**. First (min-scale) peak unchanged at 3 min. Leached ashes still retard, but less. Leachate solutions alone do not retard. | Neat 6.78 cal/g·h (7.89 mW/g). Per g cement: C 5.03 (5.85 mW/g, **0.74× control**), F 5.88 (6.84 mW/g, **0.87×**). Per g solids: C 3.02, F 3.53 cal/g·h. | Non-evaporable water about equal in all three pastes by 24 h. After about 12 h the FA blends carry more normalized Wn than cement alone. | [FT-read] Table 1, Table 2, text. Unit conversion [derived]. |
| Langan, Weng & Ward 2002, CCR 32:1045–1051, [DOI 10.1016/S0008-8846(02)00742-1](https://doi.org/10.1016/S0008-8846(02)00742-1) | CSA Type 10 PC; CSA "Type C" FA with **CaO only 9.90 %** (intermediate Ca; Al₂O₃ 23.0 %, Na₂O 2.30 %) | 20 wt %; w/cm 0.35, 0.40, 0.50; **25 °C** | w/cm 0.35: 7.3 → 9.0 (+1.7). w/cm 0.40: 8.0 → 10.0 (+2.0). w/cm 0.50: 8.2 → 10.0 (+1.8). Acceleration starts at about 3.0 h (FA) vs 1.5–2 h (PC) at 0.35. Text: "retarding effect of FA is more significant at higher w/c0 ratios." | Per kg cement: 0.35: 3.3 → 3.5 kcal/h·kg (**1.06×**); 0.40: 3.3 → 3.3 (1.00×); 0.50: 3.2 → 3.0 (**0.94×**) | Per kg cement, 1 d: 45.9 → 47.9 (0.35), 46.7 → 46.6 (0.40), 46.4 → 43.5 (0.50) kcal/kg (≈192→200, 195→195, 194→182 J/g cement). 3 d at 0.35: 56.9 → 59.1 kcal/kg (238 → 247 J/g cement). Heat 2–8 h per g cement drops 11.7 → 8.9 / 11.8 → 7.8 / 10.1 → 7.1 kcal/kg; 8–24 h rises. | [FT-read] Tables 1, 4, 5. Table 5 mislabels the second row's w/c0. J/g [derived]. |
| Deschner et al. 2012, CCR 42:1389–1400, [DOI 10.1016/j.cemconres.2012.06.009](https://doi.org/10.1016/j.cemconres.2012.06.009) | CEM I (C₃S 57.1 %, C₂S 17.2 %, SO₃ 3.7 %); two siliceous (EN type V) FA: F1 CaO 3.7 %, BET 1.8 m²/g, glass 83 %; F2 CaO 5.6 %, BET 2.4, glass 68 %, 0.8 % anhydrite; quartz reference (d50 2.2 µm, BET 4.5 m²/g, PSD similar to FA) | 50 wt %, w/b 0.5, **23 °C** | OPC and OPC–Qz: induction from 1 h, acceleration from 2.5 h, main peak about 9 h. **Fly ash blends: induction 2 h longer, main maximum 3.5 h later.** Heat flow during induction 0.3 mW/g OPC lower. | OPC peak 3.8 mW/g OPC. Quartz raises the silicate peak only slightly per g OPC but strengthens the aluminate "shoulder". | OPC–Qz exceeds OPC per g OPC after 10–12 h. FA cumulative curves have the same shape, shifted 3.5 h. F2 > Qz after 28 h (anhydrite, enhanced aluminate). FA reaction not detectable until 2 d. | [FT-read] Table 1, section 3.1.1. |
| Narmluk & Nawa 2011, CCR 41:579–589, [DOI 10.1016/j.cemconres.2011.02.005](https://doi.org/10.1016/j.cemconres.2011.02.005) ([OA](https://eprints.lib.hokudai.ac.jp/repo/huscap/all/46735/CCR41-6_579-589.pdf)) | OPC C₃S 64.5 %; JIS FA, **CaO 3.36 %**, amorphous 82 % | 0, 25, 50 **vol %** (25 vol % ≈ 19.7 wt %), w/b 0.25 (+PCE), **20, 35, 50 °C** | At 20 °C, the FA25 acceleration period starts "around 10 hours", later than OPC. FA50 shows a longer induction period at all temperatures. | – | Fitted shrinking-core E/R (Table 5): **6173 K (OPC) → 5075 K (FA25) → 3022 K (FA50)**, i.e. the blends are much less temperature-sensitive in the fitted term. | [FT-read] |
| Bentz, Sato, de la Varga & Weiss 2012, Cem. Concr. Compos. 34:11–17, [DOI 10.1016/j.cemconcomp.2011.09.004](https://doi.org/10.1016/j.cemconcomp.2011.09.004) | Type I/II (52 % C₃S, 8 % C₃A, Blaine 476 m²/kg); **Class C FA, CaO 23.5 %**, Al₂O₃ 19.2 % | 40 **vol %** FA, w/cm 0.321 (HRWRA), 25 °C (by inference; not checked) | Calorimetry curve shifted right **≈2.5 h** vs the 100 % cement w/c 0.30 control. Initial set 3.81 → 6.0 h; final 5.5 → 8.25 h. | "Shape of the main hydration peak … somewhat altered." | Heat at initial set, J/mL water: 36.4 (control) vs 40.2 (FA). | [FT-read] Tables 1–2, text. |
| Tanikella & Olek 2017, Indiana JTRP FHWA/IN/JTRP-2017/11, [DOI 10.5703/1288284315213](https://doi.org/10.5703/1288284315213) ([OA PDF](https://rosap.ntl.bts.gov/view/dot/34455/dot_34455_DS1.pdf)) | One cement; **13 Class C** (CaO 16.98–27.66 %) and **7 Class F** (CaO 1.25–9.31 %) Midwestern ashes. Full chemistry in Table A.1. | **20 wt %**, w/b 0.41, isothermal bath **21 °C** | Plain cement peak **449 min (7.48 h)**. Class C: 484–784 min. Class F: 440–587 min (Table 5.18). | Peak W/kg (Table 5.10): **Class C 2.19–4.22 (mean 3.21)**, **Class F 2.78–4.34 (mean 3.69)**. Plain-cement peak value not stated in text. | Total heat 1 h–3 d (Table 5.26, labeled "J/kg", values about 194–257, evidently J/g): C 207–234, F 194–257 | [FT-read] Tables 5.10, 5.18, 5.26, A.1 |

**Derived from Tanikella & Olek Table 5.18 and A.1** [derived; delay = t_peak(blend) − 449 min]:
- **Class C (n = 13):** delay mean **+2.27 h**, median +2.42 h, range +0.58 to +5.58 h. Kenosha (+5.6 h) flash-set and had the lowest peak.
- **Class F (n = 7):** delay mean **+1.31 h**, median +1.85 h, range −0.15 to +2.30 h. Miami 8 (CaO 3.98 %) was the only ash that advanced the peak.
- Pearson r(peak time, CaO) = 0.41 across all 20 ashes but only 0.14 within Class C. Class membership predicts more than CaO does within the class.
- If the W/kg peaks are per kg of binder, then per g cement (÷ 0.8) the means are C ≈ 4.0 and F ≈ 4.6 mW/g. The report does not state the normalization basis, so treat this conversion as unverified.
- The report also states: "Class F ashes tend to delay the initial setting time, whereas Class C ashes could act either way" ([Tanikella & Olek 2017](https://doi.org/10.5703/1288284315213), p. 34–35) [FT-read].

**Table 1b. Silica fume**

| Source | Mix | Peak time (h) | Peak height per kg cement | Heat per g cement | Provenance |
|---|---|---|---|---|---|
| [Langan et al. 2002](https://doi.org/10.1016/S0008-8846(02)00742-1) | 10 wt % SF (92–94 % SiO₂), 25 °C. Acceleration period at w/cm 0.35: PC 1.5–2 → 5.5 h; SF 2.0–2.5 → 8.5 h. SF rate surpasses PC at 7.5 h. | w/cm 0.40: 8.0 → **9.0 (+1.0)** | 3.3 → **3.7 kcal/h·kg (1.12×)** | 1 d (kcal/kg cement): 45.9→46.6 (0.35), 46.7→47.4 (0.40), 46.4→48.7 (0.50). 3 d at 0.35: 56.9→56.1. Heat 2–8 h reduced (11.7→8.7 at 0.35); 8–24 h increased (31.3→34.5). | [FT-read] Tables 2, 7, text |
| Same | 10 % SF + 20 % FA, w/cm 0.40 | 8.0 → **12.0 (+4.0)**: the combination retards more than either alone | 3.3 → 3.2 | 1 d 46.7 → 45.1 kcal/kg cement. Heat 2–8 h 11.8 → 3.7. | [FT-read] Tables 6, 7 |

The authors' mechanism (opinion): at low w/cm, SF layers around cement grains hinder water access during the dormant period. At high w/cm, SF dissolution and seeding dominate. FA plus SF depresses [Ca²⁺] and slows SF reactivity ([Langan 2002](https://doi.org/10.1016/S0008-8846(02)00742-1)) [FT-read].

[Lothenbach, Scrivener & Hooton 2011](https://doi.org/10.1016/j.cemconres.2010.12.001) (CCR 41:1244), Fig. 10 (Kocaba/Fernandez data, per g clinker): with silica fume, "the increase in heat evolution during the acceleration period is much steeper. The heat maximum is much higher", consistent with more nucleation sites [FT-read, qualitative; numbers only in figure].

**Table 1c. Inert fillers (quartz, limestone), separating filler from chemical effects**
- **Quartz, 30 % (Fernandez data, in [Lothenbach et al. 2011](https://doi.org/10.1016/j.cemconres.2010.12.001) Fig. 9), per g PC:** "almost no impact on the slope … during the acceleration period. However the acceleration period is extended, with the maximum heat evolution occurring later." This is extra space, not extra nucleation. Fine fillers (corundum, rutile) affect the aluminate peak much more than the silicate peak; the aluminate peak becomes "narrower and higher" [FT-read; the delay in hours is only in the figure].
- **Quartz 10–70 %, w/s 0.4** ([Berodier & Scrivener 2014](https://doi.org/10.1111/jace.13177), JACerS 97:3764), quartz d50 4, 13, 18 µm (BET 3.48, 1.53, 0.79 m²/g); cement BET 1.0. Mix Table I: w/c 0.44, 0.5, 0.66, 0.8, 1.3 for 10, 20, 40, 50, 70 % quartz. With quartz the main peak is higher and the acceleration slope steeper. Raising total surface from 1 to 2 m²/g raises the acceleration slope by only **~20 %**, whereas doubling plain-cement fineness doubles the slope (Costoya alite data). Quartz surface is therefore ~1/5 as efficient as clinker surface per m², and interparticle distance (shear) is proposed as the controlling parameter. Text: "Quantitatively slag and fly ash behave very similarly to quartz. Limestone … seems also to stimulate C-S-H nucleation giving it a higher efficiency." The fly ash here was low-Ca (CaO 5.07 %, BET 0.72, 61 % amorphous), at 40 and 70 % replacement [FT-read].
- **Quartz in fly ash systems**: at 50 % quartz and equal dilution, there was **no retardation**, while the low-Ca FAs retarded by 3.5 h ([Deschner et al. 2012](https://doi.org/10.1016/j.cemconres.2012.06.009)) [FT-read]. The authors conclude "the change of the effective w/c ratio alone is not sufficient to explain the observed hydration kinetics."
- **Quartz (inert), 180–2000 m²/kg, up to 75 % replacement** ([Lawrence, Cyr & Ringot 2003](https://doi.org/10.1016/S0008-8846(03)00183-2), CCR 33:1939): short-term degrees of hydration per g cement are "always higher than for a reference mortar." Dilution is most visible with coarse filler. Heterogeneous nucleation increases with fineness but "presents an optimum depending on the replacement rate" [abstract/snippet only; numbers not read]. The empirical model is in Cyr, Lawrence & Ringot 2005, CCR 35(4) [abstract/snippet].
- **Fine silica powder in a Ca-deficient Class C FA system** ([Bentz et al. 2012](https://doi.org/10.1016/j.cemconcomp.2011.09.004), Table 2): 60:35:5 cement:FA:2.7-µm silica gave initial set **7.33 h** vs 5.29 h with 5 % 4.4-µm limestone and 6.0 h for 60:40 FA. Nano-limestone at 5 % restored initial set to 3.95 h (control 3.81 h) and shifted the calorimetry curve more than 3 h left of the 40 % FA curve. At 12 h, heat with 5 % nano-limestone exceeded the FA blend by more than 50 %. Setting time is linear in the limestone surface area supplied (Gurney et al. 2012, per [NIST abstract](https://www.nist.gov/publications/reducing-set-retardation-high-volume-fly-ash-mixtures-use-limestone-improving)) [FT-read for Bentz 2012 tables; abstract for Gurney].
- **Calcium-deficiency context**: [Bentz 2010 (ACI Mater. J.)](https://www.nist.gov/publications/calorimetric-studies-powder-additions-mitigate-excessive-retardation-high-volume-fly) found that 5 % Ca(OH)₂ or 10 % rapid-set cement "provide significant reductions in the retardation" for both Class C and Class F HVFA [abstract/snippet].

**Temperature**
- At 38 °C, Fajun et al. found a Class C delay of +6.5 h at 40 % ([Fajun 1985](https://doi.org/10.1016/0008-8846(85)90024-2)) [FT-read].
- At 50 °C and 50 vol % low-Ca FA (w/b 0.25), cement DOH levels off below 0.80 after 100 h. The authors attribute this to an accelerated pozzolanic reaction "impeding the hydration of the cement". At 20 and 35 °C, the same ash "retards … in the early period and accelerates … in the later period" ([Narmluk & Nawa 2011](https://doi.org/10.1016/j.cemconres.2011.02.005)) [FT-read].

**Chemistry and reactivity of the leachate**
- Fajun: leachates (Class C leachate had 600 ppm Ca and 1340 ppm SO₄) did not retard; ash surfaces did. During 0–6 h, solution Ca was 1100–1200 ppm in the 40 % FA bottle hydration vs ~1700 ppm for cement ([Fajun 1985](https://doi.org/10.1016/0008-8846(85)90024-2)) [FT-read].
- The proposed mechanism is a Ca sink (Al-rich ash surface or Ca chemisorption) delaying C-S-H nucleation ([Deschner 2012](https://doi.org/10.1016/j.cemconres.2012.06.009); [Narmluk 2011](https://doi.org/10.1016/j.cemconres.2011.02.005)) [FT-read; mechanism is the authors' hypothesis].

### Inferences
- For a model, low-Ca (Class F, CaO < ~10 %) ash at 20–50 % and 20–25 °C gives an onset and peak delay of about **+1 to +3.5 h**, larger at higher replacement (+1.3 h mean at 20 %; +3.5 h at 50 %). High-Ca (Class C) ash at 20–40 % gives **+0.6 to +6.5 h**, mean ≈ +2.3 h at 20 % and 21 °C. Within Class C, the delay is not well predicted by CaO alone.
- Peak height per g clinker is roughly unchanged (0.94–1.06×) for intermediate-Ca ash at 20 %. It falls to ~0.74–0.87× for 40 % ash at 38 °C, with Class C lower.
- An inert filler at the same dilution produces **no delay** and a modestly higher, broader silicate peak per g clinker. A THAMES SCM-retardation term should therefore be chemistry-specific (Ca-sink or aluminate), not a dilution term.
- Higher w/b strengthens FA retardation (Langan) but weakens SF retardation, consistent with a solution-Ca mechanism.

### Gaps
- I did not obtain Riding et al. 2012 (ACI MJ 109:225, [DOI 10.14359/51683709](https://doi.org/10.14359/51683709)) or Schindler & Folliard 2005 (ACI MJ 102:24, [DOI 10.14359/14246](https://doi.org/10.14359/14246)). Their regression equations for τ, β, and α_u as functions of p_FA, FA CaO, slag, and SO₃ are the most directly useful parametrizations for a modeler, but both PDFs were blocked (403) or not retrieved. The fly ash term uses FA CaO mass fraction ([Riding/Schindler snippet](https://www.doi.org/10.14359/14246)) [abstract/snippet], but I could not verify the coefficients.
- I did not get slag calorimetry numbers (peak delay, height per g clinker) from a primary source. Berodier & Scrivener say slag behaves "very similarly to quartz" in acceleration slope, but I extracted no slag-specific hour values.
- Snelson, Wild & O'Farrell 2008 (PC–MK–PFA heat), Hanehara et al. 2001 (CCR 31:31), and the Wang/Juenger fly ash calorimetry papers were not retrieved.
- I extracted no Lawrence/Cyr numerical delays or heats.
- Fineness dependence for fly ash specifically: Tanikella & Olek's regressions on specific surface had p > 0.1 for peak height. I found no clean dataset that varies FA fineness at constant chemistry.

## Q2. Is retardation by Class F fly ash larger or smaller than by Class C? Low-Ca vs high-Ca? How do quartz or limestone fillers at equal fineness compare?

### Takeaway
High-Ca (Class C) ash retards more than low-Ca (Class F) ash on average. Every direct comparison I found agrees: Fajun +6.5 h vs +1.0 h at 40 % and 38 °C; Tanikella & Olek mean +2.27 h vs +1.31 h at 20 % (20 ashes). The scatter within Class C is large, and some Class C ashes barely retard. Low-Ca ash still retards measurably (+1 to +3.5 h) relative to an equal-dilution quartz control, which does not retard. Limestone accelerates more than quartz at equal size and can cancel FA retardation.

### Cited Findings
- 40 % FA, w/s 0.4, 38 °C: Class C (27.8 % CaO) delays the main peak +6.5 h, Class F (4.4 % CaO) +1.0 h. Per-g-cement peak: C 0.74×, F 0.87× control. "The Class C fly ash/cement blend was the most severely retarded. The cement was retarded less by the low-lime fly ash and less yet by leached fly ashes" — [Fajun et al. 1985](https://doi.org/10.1016/0008-8846(85)90024-2) [FT-read].
- 20 % FA, w/b 0.41, 21 °C, 13 Class C vs 7 Class F ashes: mean delay +2.27 h (C) vs +1.31 h (F). "Eight out of thirteen Class C ashes show a higher delay in the time of peak heat of hydration compared to all the Class F ashes." Class F peaks are higher on average (3.69 vs 3.21 W/kg) — [Tanikella & Olek 2017](https://doi.org/10.5703/1288284315213) [FT-read; statistics derived].
- In the same study, Class F ashes tend to delay initial set, while Class C ashes go either way; 8 of 13 Class C ashes set faster than the reference and one flash-set — [Tanikella & Olek 2017](https://doi.org/10.5703/1288284315213) [FT-read]. The behavior of Class C ash depends on its own C₃A, sulfate, and free lime.
- An FHWA pavement study reportedly found Class C mixtures "yielded higher degrees of retardation than Class F" at equal mass replacement — [FHWA-HRT-12-062](https://www.fhwa.dot.gov/publications/research/infrastructure/pavements/12062/12062.pdf) [abstract/snippet; the PDF I downloaded was a one-page cover, so unverified].
- Counter-observation: De Weerdt et al. found that a Class F ash in a Norwegian blend "caused little if any retardation", while Sato & Beaudoin found significant retardation with Class F. Both are cited in [Bentz et al. 2012](https://doi.org/10.1016/j.cemconcomp.2011.09.004) intro [FT-read, secondary]. The ash-to-ash variability of Class F behavior is real.
- Quartz vs FA at matched PSD and 50 %: quartz gives no delay; low-Ca FA gives +2 h induction and +3.5 h peak — [Deschner et al. 2012](https://doi.org/10.1016/j.cemconres.2012.06.009) [FT-read].
- Limestone vs quartz at equal size: limestone shows "much higher C-S-H nucleation density" and needle morphology — [Berodier & Scrivener 2014](https://doi.org/10.1111/jace.13177) and [Berodier thesis, EPFL TH6417](https://infoscience.epfl.ch/record/204690/files/EPFL_TH6417.pdf?version=1) [FT-read abstract; snippet for thesis]. At about 5 µm, limestone and quartz powders had no accelerating effect in a Class F blend that was not Ca-deficient (De Weerdt, cited in [Bentz 2012](https://doi.org/10.1016/j.cemconcomp.2011.09.004)) [FT-read, secondary].

### Inferences
- In a Ca-deficient system (high-Ca Class C ash with high aluminate and sulfate demand), fine limestone strongly offsets retardation while fine silica worsens it (Bentz 2012). This supports a solution-Ca, C-S-H-nucleation mechanism rather than a purely surface-area mechanism.
- Class F ash is not chemically inert at early age: quartz controls show its delay is not dilution. Its delay is smaller than Class C's on average.

### Gaps
- No single study varied CaO continuously at fixed fineness, glass content, and alkali. The Tanikella dataset is the best available, but its peak-time regressions were weak (Tables 5.20–5.23 not fully transcribed here).

## Q3. Measured clinker (alite, belite) degree of hydration in blended vs plain pastes at 1–90 d by QXRD, Rietveld, PONKCS, or SEM-IA

### Takeaway
At 28 d and beyond, clinker DOH in fly ash blends is **equal to or higher than** in plain paste at the same w/b. Typical enhancements are +5 to +15 percentage points at 25–50 % replacement. The enhancement grows with replacement level, because the effective w/c rises (extra space).

Clinker DOH is lower in the blend at early ages (< 1 d) during the FA-induced delay. At high temperature (50 °C) with 50 % FA it can also be reduced at later ages.

### Cited Findings
- **Narmluk & Nawa 2011** (XRD-Rietveld with 10 % corundum, sealed, w/b 0.25, low-Ca FA). OPC paste DOH at 672 h, 20 °C: **≈0.65 (w/b 0.25)** and **≈0.80 (w/b 0.35)**. FA25 (19.7 wt %) at 1000 h "converges to about 0.75" at all temperatures, "slightly higher than with the OPC pastes". FA50 at 1000 h: **> 0.80** at 20 and 35 °C, but at 50 °C "levels off below 0.80 after 100 hours". Long-term cement DOH increases with FA replacement "regardless of curing temperature". Early hydration is retarded at all T, more so at FA50 — [Narmluk & Nawa 2011](https://doi.org/10.1016/j.cemconres.2011.02.005) [FT-read; values read from prose, which in turn reads the figures].
- **Berodier (EPFL), cited in the RILEM TC 238-SCM review**: "for pastes at an equivalent w/c ratio of 0.4, the degree of hydration in the plain Portland cement pastes was around 80 % at 28 days, compared to 90 % in blends containing 30 % quartz or fly ash" — Scrivener et al. 2015, Mater. Struct. 48:835, [DOI 10.1617/s11527-015-0527-4](https://doi.org/10.1617/s11527-015-0527-4), [rero copy](https://doc.rero.ch/record/332246/files/11527_2015_Article_527.pdf) [abstract/snippet: quoted from a search result. The PDF returned HTTP 410, so I could not verify the context, for example whether "w/c 0.4" means w/c or w/s].
- **Deschner et al. 2012** (50 % low-Ca FA vs 50 % quartz, w/b 0.5, 23 °C): no clinker DOH by QXRD was reported. Proxies: bound water per g OPC is slightly higher in OPC–Qz than OPC after 7 d (filler effect), and higher still in OPC–FA from 2–7 d. Portlandite per g OPC peaks at 7 d in FA blends and then falls. No FA reaction detected until 2 d — [Deschner 2012](https://doi.org/10.1016/j.cemconres.2012.06.009) [FT-read].
- **Fajun 1985**: by 24 h, normalized non-evaporable water is about the same for neat, Class C, and Class F pastes (40 %, 38 °C). After about 12 h the FA blends exceed neat cement per g cement — [Fajun 1985](https://doi.org/10.1016/0008-8846(85)90024-2) [FT-read].
- **Lothenbach et al. 2011 review**: "During the first days of hydration more portlandite may be observed in a Portland cement–fly ash paste than in a pure PC, if the CH content is normalised to the amount of clinker … Only after 28 days and longer less portlandite is present". At early ages the filler effect increases clinker reaction — [Lothenbach 2011](https://doi.org/10.1016/j.cemconres.2010.12.001) [FT-read].
- **Methods**: XRD-Rietveld/PONKCS protocols for amorphous siliceous FA in blended pastes give good accuracy above 10 wt % FA (Durdzinski et al., [EPFL Infoscience 274183](https://infoscience.epfl.ch/record/274183?ln=en)) [abstract/snippet]. EPFL slide material shows clinker DOH and FA DOH for SFA_10/30/50 at 28 d ([Li, EPFL LMC slides](https://www.epfl.ch/labs/lmc/wp-content/uploads/2019/08/06-Xuerun_XRD.pdf)) [FT-read slides, but the numbers are only in figures, which I could not extract].
- Durdzinski, Ben Haha, Zajac & Scrivener 2017, "Phase assemblage of composite cements", CCR 99:172–182: clinker reaction by XRD-Rietveld, SCM reaction by SEM-EDS mapping [abstract/snippet; no numbers extracted].

### Inferences
- A reasonable modeling target at w/b ~0.4–0.5 and 20–25 °C: clinker DOH at 28 d ≈ 0.80 plain vs ≈ 0.85–0.90 at 30–50 % FA or quartz. Most of the gain is the filler or space effect, shared with quartz. The 50 °C and 50 % FA case is a documented exception in which pozzolanic products may impede clinker.
- At low w/b (0.25) the space effect is stronger: Narmluk shows OPC ≈ 0.65 vs FA50 > 0.80 at ~40 d.

### Gaps
- I found no primary table of alite and belite DOH separately at 1, 3, 7, 28, 90 d in plain vs FA pastes. Candidates not retrieved: Durdzinski 2015/2017 CCR, Kocaba thesis (EPFL 2009, slag), Berodier thesis (EPFL TH6417), Snellings/Li PONKCS paper (CCR 2016?), Termkhajornkit/Saengsoy (cited by Narmluk), Lam, Wong & Poon 2000 (HVFA degree of hydration, CCR 30:747).
- Slag, silica fume, and limestone clinker-DOH tables were not obtained.

## Q4. How does the delay depend on sulfate (undersulfation) when SCMs add aluminate?

### Takeaway
The best-supported current view (EPFL) is that the extra sulfate demand of blended cements tracks the filler effect: faster C-S-H formation adsorbs more sulfate onto C-(A)-S-H, so gypsum depletes earlier. It does not track total SCM Al₂O₃. Class C ashes with reactive aluminates (and their own SO₃ of 1–3 %) add an aluminate-sulfate balance problem, and in extreme cases flash set. Quantitative delay-vs-SO₃ curves for blends were not found.

### Cited Findings
- Zunino & Scrivener 2022, CCR 160, "Insights on the role of alumina content and the filler effect on the sulfate requirement of PC and blended cements": "Adsorption of sulfate on surfaces, mainly C-(A)-S-H, appears to be the main factor controlling sulfate demand … these effects do not correlate with total alumina in the SCM" — [EPFL Infoscience 298108](https://infoscience.epfl.ch/record/298108) [abstract/snippet].
- Zunino & Scrivener 2019, CCR 126 (metakaolin and limestone): no significant effect of SCM Al content; the filler effect accelerating alite is the main factor. A relationship was established between heat released at the onset of the aluminate peak and the gypsum content — [EPFL Infoscience](https://infoscience.epfl.ch/handle/20.500.14299/192363) [abstract/snippet].
- Fine fillers sharpen and advance the aluminate (sulfate-depletion) peak more than the silicate peak. The "shoulder" appears in quartz and FA blends alike and is a filler effect — [Deschner 2012](https://doi.org/10.1016/j.cemconres.2012.06.009); [Lothenbach 2011](https://doi.org/10.1016/j.cemconres.2010.12.001) [FT-read].
- Kocaba (cited in Lothenbach 2011) used progressive gypsum additions and peak deconvolution and found the amount of C₃A reaction in the aluminate peak "the same" in plain and slag-blended pastes, within method precision — [Lothenbach 2011](https://doi.org/10.1016/j.cemconres.2010.12.001) [FT-read].
- One Class C ash (Kenosha, SO₃ 1.11 %, CaO 23.35 %) flash-set, had the latest peak (+5.6 h), and the lowest peak height. Class C SO₃ ranged 0.98–2.73 % vs Class F 0.21–3.07 % — [Tanikella & Olek 2017](https://doi.org/10.5703/1288284315213) [FT-read].
- Gypsum restored calorimeter curve positions in HVFA mixtures — [Missouri S&T, "Effects of Powder Additive on High-Volume Fly Ash Mixtures"](https://scholarsmine.mst.edu/civarc_enveng_facwork/1355) [abstract/snippet].
- Narmluk & Nawa note that Schindler & Folliard found the induction period extended with increasing sulfate content while the acceleration rate rose, and that model coefficients for induction and acceleration would need sulfate adjustment — [Narmluk 2011](https://doi.org/10.1016/j.cemconres.2011.02.005) [FT-read, secondary].

### Inferences
- For a THAMES calibration, separate (i) Ca-sink and nucleation retardation of the silicate peak by FA (chemistry- and Ca-dependent) from (ii) earlier sulfate depletion caused by filler-accelerated C-S-H. The second effect needs a sulfate-adsorption-on-C-S-H term, not an SCM-alumina term.

### Gaps
- I found no quantitative dataset of hours of delay vs SO₃ addition for FA blends; Richardson et al. 2015 (ACI MJ) and Chaunsali et al. 2018 (Mater. Struct.) are leads I did not retrieve.
- Roberts & Taylor (FHWA) and Wang/Juenger high-Ca FA sulfate-balance papers were not retrieved.
