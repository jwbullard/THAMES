# Mechanisms by which SCMs (fly ash, calcined clay, slag) retard early portland cement / alite hydration

**Reading status legend.** [FT] = read in full text (local PDF in `~/Documents/Papers/` or open-access fetch). [ABS] = abstract, catalog record, or search-engine summary only. Search-engine summaries are second-hand and are flagged where they carry a claim.

**DOI caveat.** DOIs were verified for Begarin 2011, Quennoz 2013, Pustovgar 2017, Fajun 1985 and Sowoidnich 2023. The DOIs given for Nicoleau 2014, Suraneni & Flatt 2015, Scrivener 2015, Lothenbach 2011, Juenger & Siddique 2015 and Langan 2002 were written from memory. The journal/volume/page citations come from the local PDFs, which are authoritative.

**Confidence legend (for modelers).** *Established* = multiple independent full-text studies agree, mechanism understood. *Probable* = good evidence but mechanism or magnitude contested. *Debated* = conflicting primary evidence, or support from a single group / indirect only.

---

## Q1. Aluminate poisoning of alite dissolution and/or C-S-H nucleation

### Takeaway
Dissolved aluminate retards C3S/alite strongly, at concentrations as low as tens to hundreds of µM, and the effect is **strongly pH-dependent**: large at pH 10–12, small above pH ~13 (high-alkali pore solution). There are two competing (not mutually exclusive) mechanisms: (a) Al binding to the C3S surface, which inhibits dissolution (Nicoleau 2014, Suraneni & Flatt 2015, Pustovgar 2017), and (b) Al incorporation in the first C-S-H nuclei (C-A-S-H), which are poor substrates for C-S-H growth (Begarin 2011, Sowoidnich 2023). Sulfate removes the effect by tying up Al as ettringite/AFm. There is no published closed-form rate law. Nicoleau 2014 Fig. 9 (initial rate vs [Al] at several [NaOH]) is the closest thing to a calibration dataset. **Confidence: established that the effect exists; mechanism debated.**

### Cited Findings
**Nicoleau, Schreiner, Nonat 2014, "Ion-specific effects influencing the dissolution of tricalcium silicate," CCR 59:118–138 [FT, local `Nicoleau/Nicoleau_2014_Ion-specific.pdf`]**
- Dilute dissolution (0.1 g/L C3S) in NaOH solutions with 0.2–2 mM AlCl3. With 2 mM AlCl3 in 10 mM NaOH, "the dissolution is even almost totally inhibited: a quasi-concentration plateau of silicate is reached 2.5 min after the beginning." [Al] stayed constant over time, so the inhibition is not precipitation of an aluminosilicate in solution — [Nicoleau et al. 2014, CCR 59:118](https://doi.org/10.1016/j.cemconres.2014.02.006)
- pH dependence: "with 1 mM of AlCl3, the dissolution of alite is almost unchanged in 100 mM NaOH whereas it is divided by about a factor 2 in 10 mM NaOH." Also: "In low alkaline conditions, 500 μmol of Al divides the dissolution rate roughly by a factor 2." — same source.
- Hysteresis/irreversibility: when dissolution started in 10 mM NaOH + 2 mM Al and NaOH was then raised to 100 mM, the rate stayed "roughly one order of magnitude lower" than if 100 mM NaOH + 2 mM Al had been present from t = 0. Acidification (pH 4.4) released the inhibition. Al-binding is "not totally reversible." — same source.
- Mechanism (conclusions): aluminate undergoes covalent bonding, "condensation of an aluminosilicate species at the outermost surface of C3S"; Si–O–Al bonds form preferentially at low alkalinity but are "stabilized at higher pH by calcium ions in the coordination sphere of aluminum ions." "Aluminate ions, even at concentrations below 1 mmol/L, exhibit an inhibitory effect which can be strong enough to affect the dissolution during the very first seconds/minutes." — same source.
- Sulfate (same paper, Sec. 3.3): Na2SO4 at 50–200 mM in Ca(OH)2 solutions of 0–20 mM. The rate vs [SO4] goes through a maximum, and the position of the maximum rises with [Ca(OH)2]. Sulfate shows a specific surface effect (increased surface protonation via ion pairing with adsorbed Ca), not explained by activity corrections alone — same source.
- Alkali cations (Na, K) change the rate at fixed undersaturation only slightly, mostly via ionic strength (Debye–Hückel adequate below 0.5 mol/L). Cs is stronger. — same source.

**Suraneni & Flatt 2015, "Use of micro-reactors to obtain new insights into the factors influencing tricalcium silicate dissolution," CCR 78:208–215 [FT, local `Suraneni/Suraneni-2015-Use_of.pdf`]**
- Micro-milled gaps in C3S exposed to sodium aluminate solutions. "Between a pH of 8 and 12, dissolution is strongly reduced, even with aluminum amounts as small as 40 μM. Above pH 13, there is very little effect of the aluminum, regardless of the concentration, and in a pH range of 12–13, the effect depends on the aluminum concentration." At pH 12.5, 3 mM Al allowed much more dissolution than 60 mM Al. — [Suraneni & Flatt 2015, CCR 78:208](https://doi.org/10.1016/j.cemconres.2015.07.011)
- Reduced dissolution was "apparent at all times considered, up to 2 days." Al added after 5 min of pure-water hydration was somewhat less effective than Al present from the start — same source.
- Found no detectable difference between alite and C3S dissolution extent at the same exposed surface. This challenges the idea that the small amount of Al in alite (< 0.5 %) is what makes alite slower than C3S — same source.
- Suggested mechanisms: Al adsorbs on silicate surfaces and blocks OH⁻ access, or bonds covalently, or slows step retreat from etch pits — same source.

**Begarin, Garrault, Nonat, Nicoleau 2011, "Hydration of alite containing aluminium," Adv. Appl. Ceram. 110:127–130 [FT, local `Begarin/Begarin_2011_Hydration_of_alite.pdf`]**
- Alite with 0.1 wt % Al vs pure C3S at equal specific surface (~1 m²/g), L/S = 250. Alite showed a prolonged conductivity plateau (a "dormant period" that pure C3S lacks in dilute suspension) and lower [Ca], [Si] maxima. — [Begarin et al. 2011](https://doi.org/10.1179/1743676110Y.0000000007)
- During the first 30 min, [Si] and [Al] dropped together while [Ca] plateaued. Interpreted as precipitation of C-A-S-H (or Al-poisoned C-S-H). The paper reports no numeric [Al] in the text (figure only) — same source.
- Seeding: synthetic C-S-H seeds removed the delay for both C3S and alite. C-A-S-H seeds (C-S-H equilibrated with C3A-hydrate solution) did **not** shorten it at all. Conclusion: "the dormant period last[s] as long as aluminium concentrations remain greater than a limit value for which precipitated C–S–H nuclei are not poisoned and can grow." The limit value is not quantified — same source.

**Pustovgar et al. 2017, "Influence of aluminates on the hydration kinetics of tricalcium silicate," CCR 100:245–262 [ABS only — full text not accessible (core.ac.uk returned 403)]**
- Reported (via abstract summary): aluminates slow C3S hydration mainly by hindering dissolution. MD simulations show aluminate binding to the hydroxylated C3S surface through ionic interaction with surface Ca. Binding weakens as pH rises during hydration, which reduces passivation. Initial and total Al dosage control induction length and main-peak timing. Results are "consistent with C3S dissolution being rate limiting." — [CU Experts record](https://vivo-cub.colorado.edu/display/pubid_160421); [DOI 10.1016/j.cemconres.2017.06.006](https://doi.org/10.1016/j.cemconres.2017.06.006)
- Note: the binding picture here (ionic, via surface Ca) differs from Nicoleau's (covalent Si–O–Al). Both predict weaker effects at high pH.

**Sowoidnich, Cölfen, Rößler, Damidot, Ludwig 2023, "The impact of metakaolin on the hydration of tricalcium silicate: effect of C-A-S-H precipitation," Front. Mater. 10:1159772 [FT via open-access fetch, first ~100k characters]**
- Metakaolin (MK) in saturated Ca(OH)2: [Al] ≈ 24 µmol/L within minutes, ≈ 117 µmol/L after 7 h. C3S + MK suspension: [Al] peaked ≈ 46 µmol/L at 1 h, then became undetectable at 7 h. In NaOH at the same pH (12.45), dissolved Si and Al from MK were ~40× higher than in Ca(OH)2 (Ca suppresses MK dissolution) — [Sowoidnich et al. 2023](https://www.frontiersin.org/journals/materials/articles/10.3389/fmats.2023.1159772/full)
- Induction period: pure C3S ≈ 2.2 h. C3S + 50 wt % MK in water ≈ 15.0 h. In saturated gypsum solution the MK retardation "vanishes almost completely" (dissolved Al undetectable; consumed by ettringite/AFm). In clinker, MK delayed the main peak by ~6 h — same source.
- The authors conclude that their data indicate aluminate does **not** hinder C3S or MK dissolution, contradicting Nicoleau 2014 and Pustovgar 2017. They attribute retardation to C-A-S-H precipitating on C3S/MK surfaces within minutes as an "unsuitable substrate for C-S-H nucleation" — same source.

**Quennoz & Scrivener 2013, "Interactions between alite and C3A-gypsum hydrations in model cements," CCR 44:46–54 [FT, local `Quennoz/Quennoz_2013_Interactions.pdf`]**
- Gypsum accelerates alite (doped with 1 % alumina) but not pure C3S to the same degree. The authors interpret this as alite alone being "slowed down during the acceleration period due to the presence of aluminium in solution," which gypsum removes. They checked and ruled out sulfate adsorption on C-S-H as the explanation — [Quennoz & Scrivener 2013](https://doi.org/10.1016/j.cemconres.2012.10.018)
- Undersulfated alite/C3A/gypsum systems (2 and 2.6 % gypsum): the aluminate peak occurs before the silicate peak, and the silicate peak is "delayed and broader... The delay is probably due to the presence of aluminium in solution due to the early aluminate reaction." — same source.

**Mota, Matschei, Scrivener 2015 (alkali/alite) [ABS via search summary]**: later-age alkali inhibition of the silicate reaction attributed to "alkalis increas[ing] the solubility of aluminate," which "further inhibits the silicate reaction" — [EPFL Infoscience record](https://infoscience.epfl.ch/record/212021). This links the alkali and Al mechanisms (see Q5).

### Inferences
- **Two pH regimes matter for a GEMS-coupled model.** Pure-C3S/water and lime-saturated experiments (pH 11–12.5) show strong Al inhibition at 40–500 µM. Real portland/fly-ash pore solutions after the first minutes are pH 13–13.5 (alkali hydroxide), where Suraneni & Flatt and Nicoleau saw little effect. But the first seconds to minutes are at lower pH with high Al, and Nicoleau shows the inhibition is partly irreversible once formed. So the poisoning acts mostly at the very start, and its lasting effect may be **history-dependent**. A state variable (surface Al coverage that is set early and decays slowly) would capture this better than an instantaneous function of [Al].
- A defensible phenomenological form would be a multiplicative factor on alite dissolution rate, f_Al = 1 / (1 + ([Al]/K_Al(pH))^m), with K_Al ≈ 0.5 mM at ~[OH⁻] = 10 mM (Nicoleau: factor 2 at 500 µM) and K_Al ≫ 1–2 mM at [OH⁻] = 100 mM. Equivalently, an adsorption isotherm in which Al competes with OH⁻ (θ_Al ∝ [Al(OH)4⁻]/[OH⁻]^p) would naturally produce the pH dependence. **This is my construction from the data, not a published law.** Calibrate it against Nicoleau Fig. 9.
- The C-A-S-H nucleation-poisoning alternative (Begarin, Sowoidnich) suggests a different encoding: lower C-S-H nucleation density / growth rate when the Al/Si ratio of early C-S-H (or the aqueous [Al]/[Si]) exceeds a threshold. Given the 2023 disagreement, a modeler could implement either. Calibration data cannot cleanly separate them at the induction-length level.
- In all studies, sulfate (gypsum) suppresses Al retardation by keeping [Al] very low via ettringite. So in a GEMS-coupled model the Al effect will automatically be small while gypsum is present. It becomes important for undersulfated blends and after sulfate depletion.
- Scrivener 2015 states that in a properly sulfated cement "the aluminate containing phases have little impact of the hydration of C3S" — [Scrivener, Juilland, Monteiro 2015, CCR 78:38](https://doi.org/10.1016/j.cemconres.2015.05.025) [FT, local]. This is consistent with the above.

### Gaps
- Pustovgar 2017 full text not obtained: its dose–response numbers (Al dosage vs induction-period length) are missing. This is the single most useful missing calibration source.
- No study found that measures dissolved [Al] in a real fly-ash/portland **paste** pore solution in the first hour together with alite rate. Most data are dilute suspensions.
- Zunino & Scrivener's dedicated aluminum/undersulfation papers were seen only as abstracts (see Q3). The paper named in the assignment (Zunino & Scrivener 2021 CCR 140:106307, "The reaction between metakaolin and limestone…") was read in full [FT, EPFL Infoscience]. It concerns the third (carboaluminate) peak at 48–72 h and porosity refinement, **not** early alite retardation. It notes alumina from MK can form ettringite while gypsum lasts — [Zunino & Scrivener 2021](https://infoscience.epfl.ch/record/282142).
- No measurement found of Al threshold concentration as a function of [Ca] specifically. Nicoleau's sulfate/Ca experiments did not combine Ca with Al.

---

## Q2. Calcium uptake by SCM surfaces delaying C-S-H/portlandite supersaturation

### Takeaway
Fly ash retards early cement hydration through a **surface-related** effect: Fajun, Grutzeck & Roy 1985 found that ash retards but its leachate does not. Calcium hydroxide addition (5 % CH) largely cures high-volume-fly-ash retardation (Bentz 2010). Both are consistent with a Ca-deficit / CH-nucleation-delay mechanism, but I found no primary full-text source that quantifies Ca uptake per m² of fly ash. **Confidence: probable (phenomenon), debated (Ca-adsorption as the specific mechanism).**

### Cited Findings
- Class C and Class F fly ashes both retarded Type I cement in the first 24 h. Leached ashes retarded "to some degree." Leachates did **not** retard. "The retardation phenomenon is apparently related to the presence and condition of the fly ash surfaces." [ABS] — [Fajun, Grutzeck, Roy 1985, CCR 15(1), OSTI record](https://www.osti.gov/biblio/5474402)
- Companion MRS paper: both ashes retarded early hydration, "the high-Ca more so than the low-Ca" [ABS] — [Grutzeck & Fajun, MRS Proc., Cambridge listing](https://www.cambridge.org/core/product/2257371C1437DF53DBD57F022CDD3688)
- Low-Ca fly ash point of zero charge ~pH 5, shifting more acidic after aging in Ca-bearing solutions. This indicates Ca–surface interaction but is not direct evidence of retardation by Ca uptake [ABS] — [Malek & Roy, MRS Proc.](https://www.cambridge.org/core/journals/mrs-online-proceedings-library-archive/article/abs/electrokinetic-phenomena-and-surface-characteristics-of-fly-ash-particles/5A62B91BDAEDB6784160C9B64334352B)
- 5 % Ca(OH)2 or 10 % rapid-set cement (by mass of solids) "significantly reduced" retardation in both Class C and Class F high-volume fly ash mixtures. Aluminum hydrate, cement kiln dust, silica fume and limestone were also tested [ABS] — [Bentz 2010, ACI Mater. J., NIST page](https://www.nist.gov/publications/calorimetric-studies-powder-additions-mitigate-excessive-retardation-high-volume-fly). Follow-up rheology/Vicat work found the benefit depends on fly-ash class [ABS] — [Bentz & Ferraris, NIST](https://www.nist.gov/node/617651)
- Langan, Weng & Ward 2002 (CCR 32:1045) [FT, local]: 20 % fly ash retarded "mainly in the dormant and acceleration periods," more strongly at higher w/cm. Their table (garbled in extraction) shows the main peak moving from ~7–8 h (plain) to ~9–10 h (20 % FA). They argue that SF/pozzolan surfaces chemisorb Ca²⁺/OH⁻ via silanol groups. That statement is about silica fume, not demonstrated for fly ash.
- Sowoidnich 2023 [FT]: the Ca plateau duration (C-S-H formation stage) lengthened from ~0.5 h (C3S) to 1.75–2.5 h with MK. MK dissolution was much slower in Ca(OH)2 than in NaOH, showing strong Ca–aluminosilicate surface interaction — [Sowoidnich et al. 2023](https://www.frontiersin.org/journals/materials/articles/10.3389/fmats.2023.1159772/full)
- Scrivener 2015 [FT, local]: in concentrated pastes "the end of the induction period is always associated" with CH precipitation. HydratiCA simulations showed that inhibiting CH nucleation/growth alone produces retardation. This supports CH supersaturation as a lever for retardation — [Scrivener et al. 2015](https://doi.org/10.1016/j.cemconres.2015.05.025)
- Lothenbach, Scrivener, Hooton 2011 [FT, local]: blending with silica-rich SCMs lowers alkali, OH⁻ and (after CH depletion) Ca in pore solution, through dilution, CH consumption, and alkali uptake by low-Ca/Si C-(A)-S-H. High-Ca fly-ash systems show pH 12–13 "with relatively low alkali concentration but higher alumina concentrations than Portland cement systems." These are longer-term changes — [Lothenbach et al. 2011, CCR 41:1244](https://doi.org/10.1016/j.cemconres.2010.12.001)

### Inferences
- In a GEMS-coupled model a Ca sink on SCM surfaces could be represented as a Ca (and OH⁻) adsorption term proportional to SCM surface area. That would lower SI(CH) and slow approach to CH saturation. The leachate experiment argues the effect is surface-bound, not a dissolved poison. But with no isotherm data, the adsorption capacity would be a free parameter. Cheaper alternative: the Al mechanism (Q1) and the sulfate mechanism (Q3) can explain much of the same data, especially for Class C ash. The CH-addition cure is also consistent with raising Ca/OH⁻ to weaken Al binding.
- The higher retardation by high-Ca (Class C) ash, which supplies Ca, argues *against* Ca adsorption being the dominant mechanism for Class C. For Class C, aluminate/sulfate imbalance is more probable (Q3).

### Gaps
- Full text of Fajun et al. 1985 not obtained. I could not confirm whether it proposes Ca chemisorption or CH nucleation poisoning.
- I recall (unverified, from training memory, not sourced here) that Plowman & Cabrera (1984) and Ogawa et al. (1980) proposed Ca²⁺ adsorption onto fly-ash surfaces as the cause of retardation. Treat as a lead to check, not a citation.
- No quantitative Ca-adsorption capacity (µmol/m²) for fly ash glass in lime solutions found.

---

## Q3. Sulfate balance: undersulfation, sulfate adsorption on C-S-H, fineness, peak timing

### Takeaway
SCMs shift the sulfate balance in two directions. (1) Filler effect: faster alite and C-S-H formation adsorbs more sulfate, so gypsum depletes earlier and the aluminate peak moves forward (Zunino & Scrivener). (2) Reactive aluminate from Class C ash or calcined clay consumes sulfate. If sulfate depletes before the silicate peak (undersulfation), the silicate peak is delayed, broadened and lowered, probably through dissolved Al (Quennoz & Scrivener 2013). Zunino & Scrivener (2022 abstract) find sulfate demand correlates with sulfate adsorption on C-(A)-S-H and does **not** correlate with SCM alumina content. **Confidence: established (undersulfation delays silicate peak; filler raises sulfate demand); probable (Class C ash retardation via sulfate imbalance).**

### Cited Findings
- Zunino & Scrivener 2019 (filler effect, CCR): the main factor in blended-cement sulfate balance is the filler effect accelerating alite. "As the rate of precipitation of C-S-H is increased, more sulfate is adsorbed by the C-S-H and consequently, the depletion of gypsum is reached earlier" [ABS] — [EPFL record 273286](https://infoscience.epfl.ch/record/273286)
- Zunino & Scrivener 2020, "Factors influencing the sulfate balance in pure phase C3S/C3A systems," CCR: both C3S and C3A rates govern the balance (sulfate adsorbed on C-S-H, and ettringite formed). Sulfate source (gypsum vs hemihydrate) noticeably shifts the aluminate peak for equal total SO3 [ABS] — [EPFL record 278209](https://infoscience.epfl.ch/record/278209)
- Zunino & Scrivener 2022 (PC, PC-slag, LC3): sulfate adsorption on surfaces, mainly C-(A)-S-H, dominates sulfate demand. It does not correlate with total SCM alumina [ABS, via search summary] — [EPFL Infoscience](https://infoscience.epfl.ch/entities/publication/457e57a0-3217-4d80-bfa3-e45aa575b155/articledetails)
- Zunino thesis: increased sulfate demand linked to enhanced alite reaction and sulfate adsorption in C-A-S-H "rather than the aluminate content of the calcined clay" [ABS, via search summary] — [EPFL thesis record](https://infoscience.epfl.ch/entities/publication/d3603231-ebf4-484a-a4e8-13e2cc9e8e13/thesisdetails)
- Zunino & Scrivener 2021 [FT]: LC3 needs added gypsum "to compensate the acceleration of the aluminate peak due to the 'filler effect' of metakaolin and limestone." Sulfate should be set so the aluminate peak follows the alite peak. In MK95 LC3 with 0–12 % gypsum, higher sulfate shifts the aluminate peak right and broadens it — [Zunino & Scrivener 2021, CCR 140:106307](https://infoscience.epfl.ch/record/282142)
- Scrivener 2015 [FT]: SCMs affect the aluminate reaction, so calcium sulfate "should be re-optimized for a blended cement." Antoni et al.: optimized gypsum raised 1-d strength of a clinker–calcined clay–limestone blend by >50 % — [Scrivener et al. 2015](https://doi.org/10.1016/j.cemconres.2015.05.025)
- Quennoz & Scrivener 2013 [FT]: in undersulfated model cements the aluminate peak precedes the silicate peak, and the silicate reaction is "delayed and lowered," attributed to Al in solution — [Quennoz & Scrivener 2013](https://doi.org/10.1016/j.cemconres.2012.10.018)
- Class C fly ash (25–70 %) with five Type I/II cements: early-age results "attributable to sulfate imbalances and increased aluminate hydration," often mitigated by gypsum [ABS, thesis summary] — [Beckemeier 2012, Missouri S&T](https://core.ac.uk/download/229049905.pdf)
- Barali & Roesler: fly ash carries negligible calcium sulfate but may have significant C3A, especially Class C. Class C high-volume mixes had a larger sulfate imbalance and final set 4.5 h later than straight cement [ABS, search summary] — [White Rose eprint](https://eprints.whiterose.ac.uk/206689/1/95_HIGHER_VOLUME_FLY_ASH_FOR_CONCRETE_PAVEMENT_APPLICATIONS.pdf)
- Purdue thesis: optimum SO3 from isothermal calorimetry matches 1-d strength optimum. Fly ash can retard the main alite peak, which requires extra sulfate to keep depletion after it [ABS] — [Purdue dissertation AAI3556556](https://docs.lib.purdue.edu/dissertations/AAI3556556)
- Fineness: a 2024 Mater. Struct. study (kaolinitic vs montmorillonitic calcined clays) found clay fineness did not significantly change sulfate depletion kinetics [ABS, search summary] — [Mater. Struct. 2024, White Rose](https://eprints.whiterose.ac.uk/id/eprint/217532/1/s11527-024-02462-3.pdf)
- Nicoleau 2014 [FT]: sulfate also has a direct, non-monotonic effect on C3S dissolution rate via surface charge (see Q1).

### Inferences
- A GEMS-coupled model gets much of this for free **if** (i) sulfate uptake by C-S-H is represented and (ii) aluminate from SCM dissolution is released at a realistic rate. CemData18 CSHQ has no sulfate-adsorption end-member, so (i) would need an explicit surface-sorption term (e.g., moles SO4 sorbed ∝ C-S-H surface area or mass). Without it, a model will predict sulfate depletion too late in filler-accelerated blends.
- The slowing of alite itself after premature sulfate depletion can then be encoded by the Q1 Al factor. The same factor serves both the "SCM Al poisoning" and "undersulfation" cases.

### Gaps
- Quantitative sulfate-adsorption coefficients on C-S-H (e.g., mg SO3 per g C-S-H vs [SO4], Ca/Si) were not retrieved in this pass. Zunino's papers contain them but were seen only as abstracts.
- No source found on how fly-ash fineness specifically shifts silicate/aluminate peaks.

---

## Q4. Loss on ignition (unburned carbon)

### Takeaway
I found **no evidence** that unburned carbon directly retards clinker hydration in admixture-free paste. All sources connect carbon to adsorption of air-entraining admixtures (and, by extension, other organics). LOI is also an imperfect proxy for carbon. **Confidence: probable that LOI acts only via admixture adsorption; direct effect not demonstrated (absence of evidence).**

### Cited Findings
- LOI is commonly used to estimate unburned carbon "however, this may be inaccurate" (carbonate CO2 and bound water also lost). Two-atmosphere TGA proposed instead [ABS] — [Penn State Pure record](https://pure.psu.edu/en/publications/evaluation-of-two-atmosphere-thermogravimetric-analysis-for-deter/)
- NIST-hosted abstract: unburnt carbon is a key contributor to variable air content in fly-ash concrete. Isothermal calorimetry is a troubleshooting tool for the associated "retardation" — context suggests admixture interaction, not verified [ABS] — [NIST](https://www.nist.gov/node/1137956)

### Inferences
- For a model with no admixtures, LOI can be treated as inert mass (dilution only). If admixtures are modeled later, carbon should act as an adsorbent that reduces their effective dose.

### Gaps
- No admixture-free calorimetry study isolating carbon content was found. The search was limited (one query).

---

## Q5. Alkalis, pH, soluble organics, heavy metals (Zn, Pb), boron

### Takeaway
Alkali hydroxides **accelerate** early alite hydration (shorter induction period, higher C-S-H nucleation density) but lower later-age degree of hydration. One proposed reason for the later penalty is higher aluminate solubility, which feeds the Q1 Al inhibition. High pH also *weakens* direct Al poisoning of dissolution. Zn, Pb and borate are strong retarders. Zn acts through calcium zincate formation (a Ca/OH⁻ sink) or surface poisoning; borate acts by suppressing dissolution. Their relevance to ordinary fly ash depends on leachable concentrations, which I did not find quantified. **Confidence: established (alkali early acceleration); probable (alkali later penalty via Al); established that Zn/borate retard as pure additions; debated/unquantified for fly-ash-borne trace levels.**

### Cited Findings
- Kumar et al. 2012 (alite + NaOH/KOH, experiments and simulations): the pH increase "accelerates the rate of hydration and reduces the duration of the induction, acceleration and deceleration regimes," linked to higher C-S-H nucleation density [ABS] — [Missouri S&T Scholars' Mine](https://scholarsmine.mst.edu/matsci_eng_facwork/2393)
- Mota, Matschei, Scrivener 2015: alkalis give "a clear early acceleration" in all cases. The later-age penalty is attributed to alkalis raising aluminate solubility, which inhibits the silicate reaction [ABS] — [EPFL record 212021](https://infoscience.epfl.ch/record/212021). An uncorroborated second-hand claim that 1.45 M NaOH almost eliminated the induction period was **not verified**.
- Nicoleau 2014 [FT]: at fixed undersaturation, Na⁺/K⁺ change C3S dissolution rate only weakly (ionic strength), but raising [OH⁻] from 10 to 100 mM nearly abolishes the inhibition by 1 mM Al — [Nicoleau et al. 2014](https://doi.org/10.1016/j.cemconres.2014.02.006)
- Suraneni & Flatt 2015 [FT]: above pH 13, Al has "very little effect" on C3S dissolution regardless of concentration — [Suraneni & Flatt 2015](https://doi.org/10.1016/j.cemconres.2015.07.011)
- Lothenbach 2011 [FT]: some Class C ashes have very high alkali contents and raise pH relative to PC. Low-alkali siliceous SCMs lower pH and alkali concentrations — [Lothenbach et al. 2011](https://doi.org/10.1016/j.cemconres.2010.12.001)
- Zinc: forms calcium zincate in alkaline pore solution, removing Ca from solution and inhibiting C3S hydration. Hydration resumes once zincate is consumed. Older work proposes surface adsorption or protective layers for Pb and Zn. Borax suppresses dissolution of cement phases [ABS, search summary] — [Influence of cementitious system composition on the retarding effects of borax and zinc oxide, Materials (PMC6696052)](https://pmc.ncbi.nlm.nih.gov/articles/PMC6696052)
- Juenger & Siddique 2015 [FT, local]: calcined clays combined with ZnO reduced the cement hydration retardation normally seen with ZnO additions — [Juenger & Siddique 2015, CCR 78:71](https://doi.org/10.1016/j.cemconres.2015.03.018)

### Inferences
- In a GEMS-coupled model, alkali effects split into: (i) a pH-dependent shift in C-S-H nucleation density (acceleration), (ii) automatic weakening of the Al factor at high [OH⁻] if f_Al is written in terms of [OH⁻], and (iii) higher equilibrium [Al] at high pH (GEMS provides this). These partly cancel. That is consistent with Mota's early-acceleration/late-penalty pattern.
- Zn/Pb/B are probably not worth encoding for typical Class F/C fly ash or calcined clay unless a specific ash is known to be heavy-metal- or boron-rich. If needed, Zn could be represented thermodynamically (calcium zincate as a Ca sink) where the database contains it.

### Gaps
- No data found on leachable Zn/Pb/B levels from commercial fly ashes at concentrations relevant to retardation.
- Soluble organics in fly ash: no source found.

---

## Q6. Dilution effect alone

### Takeaway
Replacing clinker with an SCM dilutes the early Ca/OH⁻/alkali/sulfate supply per unit water, but inert fillers **accelerate** alite per gram of clinker (filler effect: more nucleation surface, more space). Net retardation by fly ash therefore needs a chemical mechanism beyond dilution. Fly ash's low surface area gives a weaker filler effect than quartz, limestone, MK or SF, and it retards more at higher w/cm. **Confidence: established (filler acceleration per g clinker); probable (dilution alone does not retard per g clinker).**

### Cited Findings
- Lothenbach 2011 [FT]: "even inert materials blended with cement may have a significant effect on the hydration of the clinker phases... a filler effect." 30 % fine quartz increases heat rate normalized to PC content (Fig. 9) — [Lothenbach et al. 2011](https://doi.org/10.1016/j.cemconres.2010.12.001)
- Scrivener 2015 [FT]: with 40 % quartz or slag substitution, normalized heat rises, "indicating that provision of more surface for nucleation of hydrates is also important" — [Scrivener et al. 2015](https://doi.org/10.1016/j.cemconres.2015.05.025)
- Lapeyre & Kumar 2018, JACerS 101:3557: at low dosage, silica fume and MK accelerate C3S through the filler effect (extra C-S-H nucleation surface). Their pozzolanic reactivity does not significantly alter early kinetics [ABS] — [Scholars' Mine](https://scholarsmine.mst.edu/matsci_eng_facwork/2381)
- Langan 2002 [FT, local]: fly ash retards "more significantly at high water/cementitious ratios." Silica fume accelerates at high w/cm and retards at low w/cm — [Langan, Weng, Ward 2002, CCR 32:1045](https://doi.org/10.1016/S0008-8846(02)00742-1)
- Fajun 1985 [ABS]: leachates do not retard, so dissolved species from the ash (at leachate concentrations) are not sufficient — [OSTI](https://www.osti.gov/biblio/5474402)

### Inferences
- In THAMES-style models, dilution is handled automatically: lower clinker mass per water lowers ion concentrations, and GEMS computes SI. A filler term (C-S-H nucleation density ∝ total solid surface, including SCM) is needed so dilution does not falsely predict retardation for fine inert SCMs.
- For fly ash the observed net retardation (~1–2 h main-peak delay at 20 %, Langan) has to come from a surface-specific term (Q2) and/or Al/sulfate (Q1, Q3). The greater retardation at high w/cm is consistent with lower ionic concentrations (Ca, OH⁻), hence lower pH, hence stronger Al inhibition. **Speculative linkage.**

### Gaps
- No experiment found that directly compares fly ash with an inert filler of matched PSD in the same cement, which would isolate the chemical retardation term. Such studies probably exist (e.g., in Berodier's EPFL work on fly ash and slag), but they were not retrieved here.

---

### Modeler's summary table (synthesized from the above; my judgment)

| Mechanism | Key variable(s) GEMS provides | Magnitude / threshold evidence | Confidence |
|---|---|---|---|
| Al inhibition of alite dissolution | [Al(OH)4⁻], [OH⁻] (pH), history | factor ~2 at 0.5 mM Al, [OH⁻] 10 mM; near-total at 2 mM; ~none at 100 mM OH⁻; effects from 40 µM at pH ≤ 12; partly irreversible | Established (exists); mechanism debated |
| C-A-S-H poor-substrate nucleation poisoning | aqueous Al/Si, C-S-H Al uptake | C3S+50 % MK: induction 2.2 → 15 h; removed by gypsum | Probable / debated vs above |
| Undersulfation (SCM aluminate, filler-enhanced sulfate sorption on C-S-H) | [SO4], ettringite/AFm, C-S-H surface | Class C final set +4.5 h; silicate peak delayed/broadened | Established |
| Ca/OH⁻ uptake by SCM surfaces | [Ca], SI(CH) | Surface effect (leachate inert); 5 % CH cures | Probable phenomenon; mechanism debated |
| Alkali / pH | [OH⁻], [Na], [K] | Early acceleration; later penalty via Al solubility | Established / probable |
| Zn, Pb, B | trace aqueous species | strong as additives; fly-ash relevance unquantified | Debated for fly ash |
| LOI / carbon | none | no direct effect found; admixture adsorption only | Probable (no direct effect) |
| Dilution | concentrations | offset by filler acceleration | Established |
