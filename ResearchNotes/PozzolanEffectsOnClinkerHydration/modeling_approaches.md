# Modeling approaches for SCM effects on clinker hydration kinetics

Notes compiled 2026-12-01. Full-text vs abstract-only status is marked on each source. Where a statement comes from the researcher's prior knowledge of a paper and was NOT re-verified from text retrieved this session, it is marked **[not verified this session]** and should be checked before being quoted.

## Parrot-Killoh extensions for blended cements (Lothenbach group, Kolani, Glosser/Isgor/Weiss): what multipliers or terms do they add to clinker rates?

### Takeaway
The PK-based blended-cement models examined do not apply an explicit "pozzolan slows the clinker" multiplier. They change clinker rates only indirectly: (a) through the Lothenbach-Winnefeld water-to-binder factor f(w/b) with fitting constant H, evaluated on a binder-wide degree of reaction, and (b) through a surface-area ratio A/A0. The SCM gets its own PK-type rate equations with separately fitted constants.

### Cited Findings
- **Modified Parrot-Killoh (MPK), Glosser, Suraneni, Isgor, Weiss 2020 (full text read).** Each phase follows the PK form α_ph(t) = DoR*_ph ∫ min(r_ph,1, r_ph,2, r_ph,3) · f_w/b · β_H · (A_ph/A_0) · exp[−E_i/R (1/T − 1/T_0)] dt. The three rates are r1 = (K1/N1)(1−α)(−ln(1−α))^(1−N1) (nucleation/growth), r2 = K2(1−α)^(2/3)/(1−(1−α)^(1/3)) (diffusion), r3 = K3(1−α)^N3 (shell/space). The approach extends the PK model from four clinker phases to seven components: C3A, C2S, C3S, C4AF, amorphous SiO2, amorphous CaO and amorphous Al2O3. — [Glosser et al., Cem. Concr. Compos. 112 (2020) 103655, NSF PAR full text](https://par.nsf.gov/servlets/purl/10166788)
- **w/b factor (the only coupling term):** f_w/b = [1 + 3.33·(H·w/b − α_t)]^4 for α_t > H·w/b, where H is "a fitting factor added to the original PK model by Lothenbach" (Lothenbach & Winnefeld 2006). α_t is the **average system degree of reaction over all seven phases/oxides**, so slow-reacting fly ash oxides lower α_t and delay the onset of the f_w/b throttle. The authors state: "the acceleration or retardation of the reactions by the amorphous fly ash will be captured" through this weighting. — [Glosser et al. 2020](https://par.nsf.gov/servlets/purl/10166788)
- **RH factor:** β_H = ((h − 0.55)/0.45)^4, set to 1 for saturated conditions. — [Glosser et al. 2020](https://par.nsf.gov/servlets/purl/10166788)
- **Silica fume version (OPC/amorphous SiO2):** fit to 29Si NMR silica fume dissolution data from Muller et al. (silica fume with 98.6 % amorphous SiO2, specific surface area 20 m²/g) and Li et al. (nanosilica). Surface areas used: 20,000 m²/kg for silica fume and 385 m²/kg for clinker. "The reference surface area of both the SF and clinker phases was 385 m2/kg, since a better fit was obtained when the SF surface area was taken as a ratio to the clinker surface area." Silica fume activation energy was 80,000 J/mol. The validation silica fume "contained 93.47% SiO2 and had an LOI of 3.82." No LOI or SiO2 correction term appears in the rate law. — [Glosser, Isgor, Weiss, "Non-equilibrium thermodynamic modeling framework for OPC/SCM systems," ACI Mater. J. special issue, NSF PAR full text](https://par.nsf.gov/servlets/purl/10257074)
- The silica fume shotcrete study by Lothenbach, Rentsch and Wieland (Phys. Chem. Earth 70, 2014) calculated clinker and silica fume hydration "using the Parrot and Killoh empirical kinetics model modified as described by Lothenbach et al." — [ResearchGate abstract page (abstract/snippet only)](https://www.researchgate.net/publication/259161048_Hydration_of_a_Silica_Fume_Blended_Low-Alkali_Shotcrete_Cement)
- **Lothenbach, Le Saout, Gallucci, Scrivener 2008 (limestone):** couples thermodynamic modeling to "a set of kinetic equations which described the dissolution of the clinker". The authors found limestone "accelerate[s] the initial hydration reaction" and stabilizes monocarbonate rather than monosulfate. — [OSTI abstract (abstract only)](https://www.osti.gov/biblio/21130729); [DOI 10.1016/j.cemconres.2008.01.002](https://www.doi.org/10.1016/J.CEMCONRES.2008.01.002). The full text is open at [EPFL Infoscience](https://infoscience.epfl.ch/record/160949?ln=en) but was not read this session.
- **Kolani, Buffo-Lacarrière, Sellier, Escadeillas, Boutillon, Linger 2012:** this is a multiphasic model with separate kinetic laws for clinker and slag. The coupling terms are: activation of slag dissolution by alkalis released from clinker, portlandite consumption by slag, and temperature and moisture effects. One parameter set fits the whole experimental plan. **Citation correction:** the paper is in *Cement and Concrete Composites* 34(9):1009–1018 (2012), not CCR. — [ISC mirror abstract (abstract only)](https://search.isc.ac/Inventory/10/1279555.htm); citation confirmed in a [2023 benchmarking chapter reference list](https://dx.doi.org/10.1007/978-3-031-33211-1_2)
- A micromechanics paper notes the PK model "has been extended to blended cements". Another source uses a default specific surface of 2000 m²/kg for silica fume so that the same kinetics apply to silica fume and fly ash. — [Search snippet, ScienceDirect abstract S0008884617304015 (abstract only)](https://www.sciencedirect.com/science/article/abs/pii/S0008884617304015)

### Inferences
- In the MPK family the SCM-on-clinker coupling is weak and indirect. Dilution enters through α_t, and fineness enters only as a ratio to a 385 m²/kg reference. No published PK extension examined has a multiplicative clinker-rate penalty that depends on SCM SiO2 content, BET or LOI.
- In a lattice model like THAMES, dilution (w/c effectively higher per gram of clinker) and space effects happen explicitly, so a PK f(w/c) term that uses clinker-only w/c may double-count or under-count the dilution. This should be checked.

### Gaps
- The exact modified-PK equations of Lothenbach et al. 2008 (limestone filler term) and Lothenbach & Winnefeld 2006 were not read in full this session. **[not verified this session]** My recollection is that the Lothenbach-group PK modifications for blends (e.g., De Weerdt et al. 2011, Lothenbach et al. 2012 LAC CEM III/B) handle the filler effect by adjusting the clinker surface-area term or the fitted rate constants per mix rather than by a general law. This needs confirmation from the full text.
- I did not obtain the Kolani 2012 or Buffo-Lacarrière 2007 equations (paywalled). Ben Haha's slag papers were not reached.
- I found no PK variant with a published "fly ash factor" on clinker rates.

## Engineering hydration models: Schindler & Folliard, Riding, De Schutter, Wang & Lee, HYMOSTRUC, µic, CEMHYD3D/VCCTL

### Takeaway
The engineering (calorimetry-fit) models put SCM effects into the parameters of a single binder-level exponential curve. Fly ash and slag lengthen the time parameter τ, raise the ultimate degree of hydration α_u, and change activation energy, with fly ash effects scaled by its CaO content. Wang's kinetic model couples SCM to clinker only through capillary-water consumption and CH availability. CEMHYD3D/VCCTL uses reaction probabilities and has no clinker-slowing factor.

### Cited Findings
- **Schindler & Folliard 2005**, "Heat of Hydration Models for Cementitious Materials," ACI Mater. J. 102(1):24–33. The model's inputs include cement composition, fineness, Class F fly ash, Class C fly ash and GGBF slag. Fly ash heat differences are explained by fly ash CaO content (Class F <15 % CaO, Class C typically >20 %). — [ACI abstract page (abstract only)](https://concrete.org/publications/internationalconcreteabstractsportal/m/details/id/14246); [DOI 10.14359/14246](https://www.doi.org/10.14359/14246)
- **Schindler-Folliard functional forms [not verified this session; from prior knowledge of the full text]:**
  - α(t_e) = α_u · exp[−(τ/t_e)^β]
  - α_u = 1.031·w/cm/(0.194 + w/cm) + 0.50·p_FA + 0.30·p_SLAG ≤ 1
  - τ = 66.78·p_C3A^−0.154·p_C3S^−0.401·Blaine^−0.804·p_SO3^−0.758·exp(2.187·p_SLAG + 9.50·p_FA·p_FA-CaO)
  - β = 181.4·p_C3A^0.146·p_C3S^0.227·Blaine^−0.535·p_SO3^0.558·exp(−0.647·p_SLAG)
  - E_a = 22,100·f_E·p_C3A^0.30·p_C4AF^0.25·Blaine^0.35, with f_E = 1 − 1.05·p_FA·(1 − p_FA-CaO/0.40) + 0.40·p_SLAG
  - H_u = H_cem·p_cem + 461·p_SLAG + 1800·p_FA-CaO·p_FA (J/g)

  The exp(9.50·p_FA·p_FA-CaO) term is the "fly ash slows cement" factor: τ grows with the product of fly ash mass fraction and its CaO fraction.
- **Riding et al.** restated and recalibrated the Schindler-Folliard model. It was based on semi-adiabatic calorimetry of 13 concrete mixtures and was used in pavement temperature prediction. — [search summary of a 2013 ACI paper (abstract only)](https://www.doi.org/10.14359/14246). **[not verified this session]** Riding et al. 2012 (ACI Mater. J. 109(2), "Modeling hydration of cementitious systems") refit τ, β, α_u and E_a over a larger isothermal-calorimetry data set, including fly ash CaO, slag and chemical admixture terms. Exact coefficients were not retrieved.
- **Wang (Xiao-Yong) kinetic model (full text read, 2021 version).** Clinker rate: dα_i/dt = f[B(T), C(T), D_e(T), k_ri(T), r0] · C_w-free · (S_w/S_0). The capillary-water coefficient is C_w-free = (W0 − 0.4·C0·α − 0.33·FA_glass·α_glass)/W0. **The SCM affects clinker only by consuming capillary water** (0.33 g per g reacted glass) and through dilution. Fly ash glass rate: dα_glass/dt = [CH(t)/FA_glass]·f(B_glass, C_glass, D_e,glass, k_r,glass, r0_FA), with CH(t) = R_CH,CE·C·α − ν_FA·α_glass·FA_glass. The crystalline part of the ash is inert. Arrhenius for both. — [Wang, Ceramics-Silikáty 65(1):58–68 (2021), full text](https://www.irsm.cas.cz/materialy/cs_content/2021_doi/Wang_CS_2021_0002.pdf)
- Wang & Lee 2009 (silica fume and mixed minerals): "considers both chemical and physical effect of SCM on hydration." Low- and high-calcium fly ash variants exist; the high-Ca version adds free-CaO reaction. — [Korea Science / ACI abstract pages (abstract only)](https://koreascience.kr/article/CFKO200923160546985.pdf); [ACI abstract](https://concrete.org/publications/internationalconcreteabstractsportal/m/details/id/56464)
- **CEMHYD3D/VCCTL:** Bentz & Remond, NISTIR 6050 (1997), "Incorporation of Fly Ash into a 3-D Cement Hydration Microstructure Model". Its reaction rate constants and dissolution rates were "only preliminarily calibrated" against adiabatic heat data. NISTIR 6485 (v2.0) improved pozzolanic reactions for silica fume and fly ash. Source parameters include PPOZZ = 0.05 (base probability for pozzolanic reaction) and PCSH2CSH = 0.002 (C-S-H dissolution probability). — [NISTIR 6485 (full text available; parameters seen via search)](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nistir6485.pdf); [govdocs copy of a CEMHYD3D report](https://corpora.tika.apache.org/base/docs/govdocs1/487/487316.pdf)
- **[not verified this session]** In CEMHYD3D the pozzolanic reaction is a cellular-automaton event in which diffusing CH reacts with a silica fume (or fly ash ASG/CAS2) pixel with a probability that is scaled down as the reaction proceeds. Silica fume affects clinker only through space, CH consumption and nucleation sites. Fly ash is represented as several phases (ASG, CAS2, CaCl2, anhydrite, inert) with dissolution probabilities. **I found no "fly ash slows cement" multiplier in CEMHYD3D.**
- **HYMOSTRUC (van Breugel) and µic (Bishnoi & Scrivener):** no equations retrieved this session. **[not verified this session]** In µic, the SCM effect enters through explicit particles, nucleation density and space. In HYMOSTRUC blended extensions (TU Delft theses), the effects enter through water withdrawal and the interaction-shell geometry.
- General experimental context: silica fume accelerates cement hydration at high w/cm and retards it at low w/cm, and fly ash retards cement hydration more at high w/cm. — [summary of a J. Therm. Anal. Calorim. 2014 ternary-blend paper (abstract only)](https://link.springer.com/article/10.1007/s10973-014-4182-8)

### Inferences
- The only published empirical "SCM slows clinker" law found is the Schindler-Folliard exp(9.50·p_FA·p_FA-CaO) term on τ (plus the slag term). It operates at binder level on a calorimetry curve, not on individual clinker phases, and it depends on CaO, not on SiO2, BET or LOI.
- Mechanistic models (Wang, CEMHYD3D, µic, MPK) all express SCM–clinker coupling through shared resources: water, CH, space, nucleation surface and pH/alkalis (Kolani). None uses a composition-based rate multiplier.

### Gaps
- The Schindler-Folliard and Riding coefficients above should be verified against the ACI full texts. I recall them with moderate confidence; the τ exponent on fly ash in particular should be checked.
- No De Schutter blended-cement equations were retrieved.
- NISTIR 7232 (CEMHYD3D v3 manual) was not retrieved. The NIST publication page URL I tried returned 404.

## Origin hunt: THAMES `KineticController::setPozzEffectOnPK` (SiO2 0.94, BET 29, LOI 0.8)

### Takeaway
**No published source was found for this rule or for the constant set (SiO2 = 0.94, BET = 29 m²/g, LOI = 0.8).** The git history shows it is a THAMES-internal heuristic. It was added by Jeffrey W. Bullard on 2023-12-20 (submodule commit `af83803`, "Modified pozzolanic rate law; ... (needs debug)") on top of an older LOI-only rule. No literature citation appears in the code or the commit.

### Cited Findings
- **Code (read directly):** `backend/thames-hydration/src/thameslib/KineticController.cc:1637`. For each Pozzolanic phase, pozzeffect = (sio2/0.94)²·(phaseSA/29). minpozzeffect starts at 1.0 and is lowered only when pozzeffect < 1, with a floor of 0.8. Then minpozzeffect *= 0.8/maxLOI, where maxLOI is the largest LOI over **all** kinetic phases, including PK clinker phases, with floor 0.8. The result is set as `pfk_` on every Parrot-Killoh phase. The PK rate uses it as `rate *= pfk_ * rhFactor_ * arrhenius_` (`ParrotKillohModel.cc:260, 393, 452`).
- **History (git, read directly):** before `af83803` the block was `refloi = 0.08; pfk = refloi/maxloi` (LOI only, apparently as a fraction). `af83803` changed refloi to 0.8 (apparently percent, consistent with `PozzolanicModel.cc`'s `1 − LOI/100`) and added the SiO2²·BET term. Later commits by F. Nita (`262c798`, 2025-01-30; `368133a`, 2025-03-10) touched only formatting and logging. I did not trace when the original `refloi = 0.08` rule first entered (a full-history pickaxe search timed out).
- **Constant comparisons, none matching:**
  - NIST SRM 2696 silica fume: BET 22.92 ± 0.36 m²/g, LOI at 750 °C 2.11 % — [NIST SRM 2696 certificate](https://tsapps.nist.gov/srmext/certificates/2696.pdf)
  - Glosser et al. silica fume: 93.47 % SiO2, LOI 3.82 — [Glosser et al. ACI](https://par.nsf.gov/servlets/purl/10257074)
  - Muller et al. silica fume: 98.6 % SiO2, 20 m²/g — [ibid.](https://par.nsf.gov/servlets/purl/10257074)
  - ASTM C1240 limits: SiO2 ≥ 85 %, LOI ≤ 6 % — [ASTM C1240 catalog](https://standards.iteh.ai/catalog/standards/astm/b73dddab-5cc5-4469-be09-813f2917ba30/astm-c1240-20)

  A silica fume with 94 % SiO2, 29 m²/g and 0.8 % LOI is plausible for a commercial undensified product, but no specific product was identified. The 0.94 and 0.8 values in Bharadwaj et al.'s oxide table are unrelated oxide entries. — [Bharadwaj et al. (NSF PAR)](https://par.nsf.gov/servlets/purl/10257098)
- `PozzolanicModel.cc:55-56` holds a separate reference specific surface area of 1437.04 m²/kg, commented "Reference is for an undensified silica fume". This is inconsistent with the 29 m²/g (= 29,000 m²/kg) reference in `setPozzEffectOnPK`.
- `Lattice::getSurfaceArea()` returns surface area in **m² per 100 g of all solid** (`Lattice.h:2279`), not the BET of the pozzolan in m²/g. The ratio phaseSA/29 therefore compares quantities with different units and depends on the pozzolan dosage and microstructure.
- The searched literature (MPK, Lothenbach, Wang, CEMHYD3D, Schindler-Folliard) contains no factor of the form (SiO2/ref)²·(BET/ref) or ref/LOI applied to clinker rates. Searches for the constant combination and for Glosser's thesis turned up nothing. — [search: silica fume constants](https://tsapps.nist.gov/srmext/certificates/2696.pdf); [Glosser 2020](https://par.nsf.gov/servlets/purl/10166788)

### Inferences
- The rule is best treated as an undocumented, uncalibrated placeholder (the commit says "needs debug").
- The rule's effective behavior:
  - It can only **retard** clinker, never accelerate it. This is the opposite sign from the well-documented silica fume and filler acceleration at moderate to high w/c.
  - The SiO2/BET part is bounded to [0.8, 1].
  - The LOI part is unbounded below. A clinker or SCM LOI of 4 % gives a factor of 0.2.
  - The LOI scan includes clinker phases, so a cement's own LOI slows its own PK rates even with no pozzolan present.
- Because of the m²/100 g surface-area units, the BET term probably never matches what its constants imply. For a 10 % silica fume addition at ~20 m²/g, phaseSA would be on the order of 200 m² per 100 g solid, so pozzeffect > 1 and the term is inactive. If so, the active part in practice is the LOI factor. This should be checked by reading the `KineticController::setPozzEffectOnPK` clog output from a run.
- A plausible physical intent for the LOI term is that high-LOI fly ash carries unburned carbon that adsorbs admixtures or retards. There is literature on carbon and admixture adsorption, but no rate law was found that encodes it as a clinker multiplier.

### Gaps
- The earliest commit introducing `refloi = 0.08` was not identified (the search timed out). It may predate the public 2017 history import (`8ed71c6`).
- No published source was found for the rule or the constants. If one exists, it is likely an internal NIST/TAMU note or a specific product datasheet.

## Kinetic models for pozzolan (glass, silica fume) dissolution and their coupling to clinker

### Takeaway
Published dissolution laws for SCM glass are surface-area-normalized, pH (OH⁻) power-law, TST-type affinity laws, r = k·A·a_OH^n·(1 − Ω), with composition dependence. Higher Ca/(Al+Si) and NBO/T make the glass faster, and aqueous Al inhibits dissolution. Coupling to clinker in the models runs through pore-solution pH and alkalis, Al and Ca concentration, CH availability and water, not through clinker-rate multipliers.

### Cited Findings
- A TST form r = r₊(1 − IAP/K_sp), with a pH power-law coefficient and an apparent activation energy, describes glass dissolution from far from equilibrium to near equilibrium. A Brouwers-group conference paper reports an OH⁻ exponent of about 0.9–1 in one regime and about 1.4 in another. — [eScholarship (Oey/Sant group) PDF](https://escholarship.org/content/qt6g30d4sc/qt6g30d4sc.pdf?t=smezjd); [U. Twente conference paper](https://ris.utwente.nl/ws/files/5674694/Conference12.pdf)
- Snellings & Scrivener: at pH 13, glass dissolution rates scale linearly with glass Ca/(Al+Si), and aqueous Al strongly inhibits dissolution of tectosilicate (fly ash-type) glasses. — [EPFL poster (full text)](https://wiki.epfl.ch/amorph/documents/PosterRSnellings.pdf)
- Durdzinski, Snellings, Dunant et al.: surface-area-normalized reactivity of model Ca–Mg–Na aluminosilicate glasses correlates with NBO/T. — [TRID record "Fly ash as an assemblage of model Ca–Mg–Na-aluminosilicate glasses" (abstract only)](https://trid.trb.org/view/1371069)
- Oey, Pignatelli, Yu, Neithalath, Bullard, Bauchy, Sant: fly ash glass dissolution rates measured by vertical scanning interferometry and tied to topological constraints from MD. The topological dependence weakens as pH rises, and Ca and Al slow dissolution beyond surface-area effects. — [eScholarship dissertation/papers](https://escholarship.org/content/qt38j5n7pm/qt38j5n7pm.pdf?t=pxrmhe)
- In empirical models, the SCM glass gets its own PK triple with fitted K and N values per oxide. In the MPK fit, CaO's K1 and N1 are ≥1.0 while Al2O3's are <1.0, and fly ash SiO2 and Al2O3 dissolve faster than CaO (1-day rates of about 0.6 g/100 g binder/day). — [Glosser et al. 2020](https://par.nsf.gov/servlets/purl/10166788)
- In Wang's model, the fly ash glass rate is proportional to CH(t)/FA_glass, giving CH-limited pozzolanic kinetics. — [Wang 2021](https://www.irsm.cas.cz/materialy/cs_content/2021_doi/Wang_CS_2021_0002.pdf)
- In Kolani 2012, slag dissolution is activated by alkalis released from clinker and depends on portlandite consumption. — [ISC abstract](https://search.isc.ac/Inventory/10/1279555.htm)
- THAMES's own `PozzolanicModel` applies `loiCorrection = 1 − LOI/100` and multiplies the rate by sio2 and an Arrhenius term, using an affinity term with SI exponents (`PozzolanicModel.cc:343-356, 506-568`, read directly).

### Inferences
- For THAMES, which already has GEMS pH and Al and an affinity-based SCM rate, the literature-supported route is to:
  - let SCM effects on clinker emerge from shared state (CH, water, pore-solution Al and pH, space);
  - add a filler or nucleation acceleration term only where the literature has one, i.e., SCM surface area acting as extra C-S-H nucleation substrate, as in µic and the Oey et al. 2013 and Berodier & Scrivener 2014 filler-effect work **[those two not retrieved this session]**;
  - consider Al-inhibition of clinker dissolution as a candidate mechanism for fly ash and slag retardation. Aluminum inhibition of alite dissolution is documented (Nicoleau, Bellotto, Suraneni and others) **[not verified this session]**.
- The composition (SiO2²·BET, LOI) multiplier in `setPozzEffectOnPK` has no counterpart in this literature.

### Gaps
- I did not identify the "Bullard 2015 slag/glass" reference named in the assignment.
- Oey et al. 2013 (JACerS, filler effect vs surface area) and Berodier & Scrivener 2014 equations were not retrieved this session, so no quantitative filler-acceleration law is cited here.
- No published model was found that quantitatively represents SCM-induced induction-period lengthening of clinker (item i) other than Schindler-Folliard's empirical τ term.
