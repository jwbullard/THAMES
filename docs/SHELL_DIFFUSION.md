# Shell-Diffusion Transport Correction — Reference

The shell-diffusion transport-correction framework adds a Fickian
resistance term in series with the surface-reaction rate law. It lets
the physics decide when diffusion becomes rate-limiting: as the product
shell around a reactant grain thickens, the diffusive flux through the
shell drops until it eventually caps the intrinsic dissolution rate.

    r_effective = r(SI in the pore solution) · factor

where `factor` is between 0 and 1. For each shell thickness, the saturation
index at the surface is found from a balance between surface reaction and
diffusion, using the phase's full rate law (§3). The factor is the rate there
divided by the rate without a shell, averaged over the surface.

**Why it exists.** There is a long-standing and unresolved
controversy in cement science about when diffusion-controlled kinetics
takes over during hydration. One camp locates the transition at or
before the main heat-flow peak (12 h or less); another attributes the
peak to space-filling of hydration products and puts the onset days
later. THAMES stays neutral by design: the framework is available for
any phase that opts in, throttling emerges naturally as shells thicken,
and no time-based onset is hand-coded anywhere. See
`~/.claude/projects/-Users-jwbullard-Code-THAMES/memory/project_transport_kinetics_science_position.md`
for the position in full.

**Which phases should use it:** any phase whose intrinsic surface-
reaction rate is fast enough that diffusion through a growing product
shell can plausibly become rate-limiting at some point in hydration.
Alite is the natural first target (C-S-H shell around C3S is the
canonical shell-diffusion setup in the cement-kinetics literature).
Off by default for every production phase in the current release —
enabling for a specific phase is a science-review decision that
requires reasonable calibration of `dEff` for that reactant / shell
pair.

## 1. File responsibilities

| File | Role |
|---|---|
| `src/thameslib/TransportStats.h/.cc` | Pure-math POD types + `aggregateShellDistribution` free function in `namespace transport` — no THAMES deps. Turns a raw per-site δ distribution into a K-bin equal-frequency histogram. Unit-tested standalone (`test_transport_stats`). |
| `src/thameslib/TransportParameters.h` | POD struct holding `{dEff, normalRadiusVoxels, numShellBins, maxWalkSteps, limitingDCName, stoich}` for one phase's opt-in transport block. |
| `src/thameslib/TransportCorrection.h/.cc` | Pure-math free functions in `namespace transport` — `solveSurfaceSI` (saturation index under one shell thickness), `shellCorrectionFactor` (average over the bins), `pickDEff` (returns one global `dEff`; a map by shell phase is deferred). Unit-tested standalone (`test_transport_correction`). |
| `src/thameslib/KineticData.h` | Adds `std::optional<TransportParameters> transport` — parse-time carrier. |
| `src/thameslib/KineticController.h/.cc` | Adds `parseTransportBlock` and calls it from `parseKineticDataForStandard / -Pozzolanic / -SaturatingRate` after `parseNucleationBlock`. Also carries a verbose-gated per-cycle shell-thickness histogram diagnostic that is independent of the production consumption path. |
| `src/thameslib/Lattice.h/.cc` | Adds `estimateOutwardNormal` (ball-centroid outward-normal method), `walkToElectrolyte` (step-limited walk through product-phase voxels), and `computeShellStats` (aggregates one phase's per-site δ into the K-bin histogram). |
| `src/thameslib/KineticModel.h/.cc` | Base class. Holds `transport_`, `limitingDCId_` and the shell functions used by all three models: `setTransport`, `measureShell` (thickness, from the microstructure only), `calcEquilibriumConcentration` (C_eq, from the solution only) and `shellFactor`. |
| `src/thameslib/{StandardKineticModel, SaturatingRateModel, PozzolanicModel}.{h,cc}` | Each supplies `surfaceRate(SI)`, its rate per square meter without a shell, and multiplies its rate by `shellFactor`. |
| `src/unit_tests/{test_transport_stats,test_transport_correction}` + build harnesses | Standalone regression tests. |

## 2. JSON schema

```json
"kinetic_data": {
  "type": "SaturatingRate",
  "dissolution": { "rateConstant": 1.253e-4, "B": 0.0475, "n": 3.73 },
  "transport": {
    "D_eff": { "value": 1.0e-13 },
    "normalRadius": { "value": 2.5 },
    "numShellBins": { "value": 5 },
    "maxWalkSteps": { "value": 50 },
    "stoich": { "value": 3.0 },
    "limitingDC": "Ca+2"
  }
}
```

Each number is given as `{"value": ...}`; `range` and `provenance` may be added
and are ignored by the program. `D_eff` and `limitingDC` are required.

**Absence of the `transport` block is the default.** When the block
is absent, `KineticData::transport` stays empty, the kinetic model
sees `transport_.has_value() == false`, and the factor is exactly 1. Backwards-compatible with every existing config.

**Field notes:**

| Field | Default | Notes |
|---|---|---|
| `D_eff` | (required) | Effective diffusivity of the limiting DC through the shell, m²/s. Literature order: Ca²⁺ through C-S-H ~1e-13; SO₄²⁻ through AFm ~1e-14; Ca²⁺ through calcite shell ~1e-12. Users calibrate. |
| `normalRadius` | 2.5 | Radius of the ball used to estimate the outward normal at each surface site (Bullard's centroid method). Voxel units. Too small collapses to nearest-neighbor and is noisy; too large lets non-local topography bias the direction. |
| `numShellBins` | 5 | K, the number of equal-frequency bins in the per-phase δ histogram. K=1 collapses to a single scalar (debugging / byte-parity); K → N_sites approaches per-site rate summation. |
| `maxWalkSteps` | 50 | Cap on the outward walk through product voxels. Sites whose walk exceeds this without reaching electrolyte are dropped from the average, so in effect they react like the average of the other sites — the fraction thus dropped is logged. |
| `limitingDC` | (required) | Name of the DC whose diffusion through the shell rate-limits the reaction. **DC name, not IC name** — `Ca+2` for Alite / Belite / Portlandite, `SO4-2` for ettringite / gypsum, `SiO2@` for silica fume. If the database does not have it, THAMES warns and leaves the correction off. |
| `stoich` | 1.0 | Stoichiometric coefficient of the limiting DC in the solid's dissolution reaction. 1 for Ca in Portlandite; 3 for Ca in C3S; 6 for Ca in ettringite; 3 for SO₄ in ettringite. Used to invert bulk SI back to C_eq (see §3). |

## 3. Derivation

At steady state, the surface releases ions as fast as the shell carries them
away. For a shell of thickness δ:

    stoich · r(SI_surf)  =  D_eff · (C_surf − C_bulk) / δ
    SI_surf              =  SI · (C_surf / C_bulk)^stoich

`r` is the phase's own rate law per square meter of surface [mol/m²/s],
including its temperature, humidity and surface-area factors. `solveSurfaceSI`
finds the one value of `C_surf` between `C_bulk` and `C_eq` that satisfies this,
by bisection. Then, for each bin,

    factor  =  r(SI_surf) / r(SI)

and the bins are averaged, weighted by their share of the surface. Bare sites
count as 1. Growth (SI > 1) works the same way in the other direction.

**The Damköhler number.** For the simple law `r = k · (1 − C/C_eq)` the result
is exactly

    factor  =  1 / (1 + Da)
    Da      =  stoich · k · δ / (D_eff · C_eq)

`Da` is the surface reaction rate divided by the rate of diffusion through the
shell. It has no units when `k` is in mol/m²/s, `δ` in m, `D_eff` in m²/s and
`C_eq` in mol/m³.

**Earlier versions.** Before backend 6.0.11 the models passed `C_eq` in mol/kg
of water, which made `Da` 1000 times too large. Backend 6.0.11 used
`1 / (1 + Da)`, without `stoich`, for every rate law. That slows a phase too
much if it reacts far below `k`. For alite in a paste (SI 0.0043, 22 mol/m³ Ca,
3 Ca per alite):

| Shell | 6.0.11 | 6.0.12 |
|---|---|---|
| 0.5 µm | 0.178 | 0.554 |
| 1 µm | 0.098 | 0.419 |
| 5 µm | 0.021 | 0.176 |
| 20 µm | 0.005 | 0.069 |

**Limits.**

- **`Da → 0`** (thin shell, large D_eff, or fast supply):
  `factor → 1` — no throttle, intrinsic rate dominates. As δ → 0 the
  bin contributes exactly 1 to the average.
- **`Da → ∞`** (thick shell, small D_eff): `factor → 0` — diffusion
  fully rate-limits; `C_surf → C_eq` and the intrinsic rate at the
  surface collapses.
- **`C_bulk → C_eq`** (near-equilibrium): rate is small regardless
  of shell; `factor` stays well-behaved.

## 4. C_eq / K-correction dependency (critical for cold readers)

`KineticModel::calcEquilibriumConcentration` gets C_eq from the reactant's
own saturation index:

    C_eq = C_bulk / SI^(1/stoich)

with `SI = (C_bulk / C_eq)^stoich` assuming dilute-solution behavior
(activity ≈ concentration) and single-species-dominant contribution
to the ion-activity product. Both approximations are fine for typical
Portland pore solutions and worth revisiting at high ionic strength.

**The numeric magnitude of C_eq is only physically sensible when the
phase's equilibrium constant is itself physical.** Sessions 56 and 57
corrected `ln K(C3S)` and `ln K(C3A)` to reconcile the Babushkin-
heritage CemData18 values with experimentally-measured dissolution
equilibria (Nicoleau/Bullard 2015 for C3S, Ye et al. 2022 for C3A).
Before those corrections, `S(Alite)` in a real paste was ~1e−14 and
the derived `C_eq` came out ~1e14 mol/m³ — an artifact, not a
formulation error, and one that made the shell throttle indistinguishable
from zero regardless of δ.

**Post-correction sanity check.** Pure C3S in pure water reaching
equilibrium via `K = [Ca²⁺]³ · [H₄SiO₄] · [OH⁻]⁶ = exp(−50.7)`:

    x = (K / (27 · 46656))^(1/10) ≈ 1.54 mM   (extent of reaction)
    [Ca²⁺] ≈ 4.6 mM,  [H₄SiO₄] ≈ 1.5 mM,  [OH⁻] ≈ 9.2 mM  (pH ≈ 12)

In a real Portland paste with `C_bulk[Ca²⁺] ≈ 20 mM` buffered by
Portlandite and `S(Alite) ≈ 1e−3` post-K-fix, `C_eq(Alite, Ca) ≈ 200
mM`. Critical shell thickness `δ_critical = D_eff · C_eq / k` with
`D_eff = 1e−13 m²/s`, `k = 1e−7 mol/m²/s` comes out `≈ 200 μm` —
reachable in late-age cement paste, so the current formulation should
throttle in that regime.

**Glass.** The saturation index of a glass can be 1e−7 to 1e−15, because
hydrates keep dissolved Al and Si low. C_eq then comes out as high as 1e14
mol/m³, so the shell has almost no effect. In reality portlandite or C-S-H would
precipitate under the shell long before. See "Shell diffusion has no effect on
glass" in `docs/DEFERRED.md`.

**Any future clinker phase moving from PK to SR / Standard needs the
same K audit before its transport block will behave sensibly.**
`docs/DEFERRED.md` carries the standing action item.

## 5. What's landed vs deferred

**Landed** (Session 55, submodule commits `43dd74c` / `5fbb4b6` /
`0185cf8` / `1bdf5d5`):

- Per-site δ estimation via `Lattice::estimateOutwardNormal` +
  `walkToElectrolyte` (ball-centroid outward-normal method).
- K-bin equal-frequency histogram aggregator (`aggregateShellDistribution`).
- Shell correction with each model's full rate law (backend 6.0.12).
- Per-phase parser (`KineticController::parseTransportBlock`) with
  fail-loud validation.
- Wired into Standard, SaturatingRate, and Pozzolanic
  `calculateKineticStep` — opt-in per phase via the `transport` block.
- Byte-parity preserved on CNT-off `HY-ccr152-ws45` — dispatch is
  inert unless the phase declares a transport block.

**Deferred / not yet done** (tracked in `docs/DEFERRED.md`
under "Shell-diffusion long-duration validation run" and its
"Refinements that may be worth landing first" list):

- A realistic limit on C_eq for glass (§4).
- Per-shell-phase D_eff map in `pickDEff` — the loop in
  `shellCorrectionFactor` already passes `bin.dominantShellPhaseId`
  through, so the only remaining piece is a real config-driven map.
- Runtime selection of the limiting DC when a phase has multiple
  candidates (currently pinned per-phase in config).
- Long-duration validation run: watch emergent throttling grow with
  shell thickness through hydration on a realistic microstructure to
  28 d — 90 d. The empirical anchor needed before defensibly enabling
  transport for a production phase.

## 6. Verification

- `src/unit_tests/test_transport_stats` — 6 groups covering the walk,
  the normal-vector estimate, the K-bin aggregator, and the
  distributionIsPathological detector.
- `src/unit_tests/test_transport_correction`: the simple law must give
  1/(1 + Da), for dissolution and growth; alite must give the values in §3; and
  the balance must hold at the surface.
- **Ordinary pastes unchanged** (backend 6.0.12): limestone and fly ash pastes
  without `transport` blocks are identical to 6.0.11 through 28 d.
- **Pure alite paste, w/c 0.45** (backend 6.0.12, D_eff 1e-13, 3 Ca per alite).
  Percent of alite reacted at 1, 6, 14 and 24 h: 17, 48, 74, 88. Without a
  shell: 25, 79, 96, then stopped for lack of space.
- **Byte-parity on CNT-off `HY-ccr152-ws45`** (Session 55) —
  17/17 CSVs identical to pre-transport-plumbing baseline through
  11 cycles when no phase declares a `transport` block.
- **Long-duration validation run:** pending — see the POST_ALPHA
  entry. The current 6-day electrolyte-exhaustion in the S55
  pure-alite runs is a known limit that a realistic Portland paste
  at higher resolution and w/c should avoid.

## 7. References

- G. Damköhler, *"Einfluß von Diffusion, Strömung und Wärmeübergang
  auf die Ausbeute bei chemisch-technischen Reaktionen"*, Zeitschrift
  für Elektrochemie und angewandte physikalische Chemie **42** (1936)
  846–862. Original introduction of the four Damköhler numbers.
- O. Levenspiel, *Chemical Reaction Engineering* (3rd ed., Wiley,
  1999), Chapter 25 (Fluid-Particle Reactions) — shrinking-core and
  shell-diffusion models.
- C.I. Steefel, A.C. Lasaga, *"A coupled model for transport of
  multiple chemical species and kinetic precipitation/dissolution
  reactions with application to reactive flow in single phase
  hydrothermal systems"*, American Journal of Science **294** (1994)
  529–592.
- P.C. Lichtner, *Continuum Formulation of Multicomponent-
  Multiphase Reactive Transport*, in *Reactive Transport in Porous
  Media*, Reviews in Mineralogy Vol. 34, MSA (1996) — Damköhler /
  Péclet regime analysis.
- J.W. Bullard, *"Approximate rate constants for nonideal diffusion
  in complex reaction-diffusion systems"*, Journal of Physical
  Chemistry A **111** (2007) 2084–2092.
- L. Nicoleau, A. Nonat, *"A new view on the kinetics of tricalcium
  silicate hydration"*, Cement and Concrete Research **86** (2016)
  1–11. Reaction-diffusion coupling context in cement paste.

**Related THAMES documents.**

- `docs/transport_kinetics_brainstorm.md` — verbatim record of the
  design conversation from Session 49.
- `docs/SATURATING_RATE.md` — companion kinetic-law reference.
- `docs/CNT_ARCHITECTURE.md` — companion CNT nucleation reference.
