# Zero-Sequence Directional Overcurrent Protection (ZDOP) of a 220 kV Line in a Nuclear-Anchored Grid

We modelled a 220 kV transmission grid anchored by a 700 MW nuclear unit in **REPEAT VISION**. On its 80 km protected line we designed, set and tested a **four-stage zero-sequence directional overcurrent protection** at both ends. Then we checked whether it stays reliable when renewables push the fault current down.

---

## Highlights

- **Full EMT grid model**: 5 substations at 220 kV, with a 700 MW nuclear unit, a 150 MW gas CCGT, a 100–150 MW inverter-based wind farm and an external-grid equivalent. Every plant has its own step-up transformer, and every YN neutral is explicitly earthed.
- **Dual-end 4-stage ZDOP**: stages I–II run through a permissive directional relay and stages III–IV through a blocking relay. 3I0 and 3U0 come from sequence analysers. The operating angles (270° / 90°) were derived from the zero-sequence network, not copied from the demo values.
- **Settings calculated by script**: a Python sequence-network fault calculator computes every pickup, delay and sensitivity factor. It agrees with the EMT model to within ±6%.
- **Every selectivity test from the problem statement** runs in a single 9 s simulation: internal, adjacent-line, non-adjacent-line and reverse faults, at both relay ends.
- **High-renewable regime**: gas off, loads cut to 35%, weak grid. Fault level at the nuclear bus drops by 34%, yet the protection still trips reliably with the settings unchanged.
- **Extras**: POTT teleprotection with a 20 ms channel delay and channel-failure behaviour, autoreclose with lockout, and a fault-resistance sensitivity study.

## Results at a glance

| | Normal regime | High-renewable regime |
|---|---|---|
| 3-phase / SLG fault current at the nuclear bus | 10.0 / 12.6 kA | 6.6 / 8.8 kA (−34%) |
| Mid-line SLG, 3I0 at relay A / B | 3238 / 2801 A | 2507 / 2174 A |
| Mid-line clearing time (teleprotection / stage I alone) | 0.047 / 0.063 s | 0.045 / 0.066 s |
| Stage I sensitivity factor, A / B (required ≥ 1.2) | 2.39 / 2.31 | 1.85 / 1.79 |
| Stage II sensitivity factor at far end, A / B (required ≥ 1.5) | 3.23 / 3.48 | 2.02 / 2.47 |
| Selectivity (adjacent, non-adjacent, reverse faults) | ✅ all pass | ✅ all pass |

---

## The grid

![Single-line diagram of the 220 kV grid model](docs/images/single-line-diagram-grid.png)

- **A, B**: the ZDOP sets on the protected line. **C, D**: earth-fault protection on the adjacent lines.
- **K1–K4**: fault points (K1R is K1 through 60 Ω of fault resistance).
- The grid equivalent at Sub3 is 2.0 GVA in the normal regime and 0.5 GVA in the high-renewable regime. The wind farm is an inverter current-limited to 1.5 pu.
- Lines use twin conductors with X0/X1 = 3. The protected line has Z1 = 3.00 + j25.6 Ω and Z0 = 14.8 + j76.8 Ω.
- Normal base case: nuclear 705.6 MW, gas 157.2 MW, wind 99.0 MW. All buses sit at 222.9–228.2 kV. The protected line carries 1195 A (72% of rating).

## Protection scheme

![Structure of one ZDOP set as built in REPEAT VISION](docs/images/zdop-scheme.png)

Stages I–II need the permissive relay (fault ahead) and stages III–IV are stopped by the blocking relay (fault behind). TP = teleprotection trip input; AR = autoreclose with lockout. Set B is identical, with its own settings.

### Adopted settings (primary amperes, CT 1500/5)

| Stage | Delay | Set A (Sub1) | Set B (Sub2) | Criterion |
|---|---|---|---|---|
| I (permissive) | 0.05 s | 1357 A | 1214 A | 1.3 × max external 3I0 at the far bus |
| II (permissive) | 0.45 s | 243 A | 199 A | 1.1 × 3I0 at the end of the adjacent stage I zone |
| III (blocking) | 0.85 s | 186 A | 180 A | 1.1 × 3I0 at the end of the adjacent stage II zone |
| IV (blocking) | 1.25 s | 150 A | 150 A | above the residual unbalance at maximum load |

Grading step Δt = 0.4 s. Set B is calculated separately because there is less zero-sequence infeed behind it: |Z0| behind B is 12.2 Ω, against 5.2 Ω behind A.

## Fault sequence in each model (one 9 s run)

| Segment | Time | Fault | Result |
|---|---|---|---|
| F1 | 0.30–0.45 s | K3, non-adjacent line | 75 A < 150 A, nothing picks up |
| F2 | 0.80–0.95 s | K2, adjacent line (behind B) | A picks up II–IV, relay C clears in 0.060 s first; B is blocked |
| F3 | 1.60–1.75 s | K4, behind A | A is blocked (φ = +78°), relay D clears |
| F4 | 2.60–2.75 s | K1 mid-line, transient | teleprotection trip in 0.047 s, reclose succeeds |
| F5 | 4.40–4.55 s | K1R (60 Ω), channel healthy | teleprotection trip in 0.051 s |
| — | 5.5 s | teleprotection channel fails | — |
| F6 | 6.10–6.70 s | K1R, no channel | stage II trip in 0.462 s |
| F7 | 8.30–9.00 s | K1, permanent | stage I trip in 0.063 s, reclose, re-trip, lockout |

All faults are phase-A-to-earth. The full test record (3I0, 3U0, angle, stages, times for both relays) is in the [report](docs/report_Nucleus.pdf).

---

## Repository contents

```
zdop-nuclear-emt/
├── README.md
├── LICENSE                        MIT (code)
├── LICENSE-docs.md                CC BY 4.0 (docs and models)
├── models/
│   ├── normal_case.rpt
│   └── high_renewable_case.rpt
├── scripts/
│   ├── fault3.py
│   ├── settings3.py
│   └── requirements.txt
└── docs/
    ├── report_Nucleus.pdf
    ├── presentation_Nucleus.pdf
    └── images/
        ├── single-line-diagram-grid.png
        └── zdop-scheme.png
```

## How to open and run

**Models.** A `.rpt` file is a REPEAT VISION project archive. Import it into REPEAT VISION and press Run. The run covers 9 s of grid time (integration step 0.5 ms, sampling 1 ms) and takes about 4–5 minutes on the REPEAT server. When the time counter stops at 9 s, the graphs show the whole fault sequence. The note in the bottom-right corner of the canvas describes every graph. A REPEAT VISION account is needed to open the files.

**Scripts.**

```bash
pip install -r scripts/requirements.txt
python scripts/settings3.py
```

This prints the adopted settings for both sets (A: 1357/243/186/150 A, B: 1214/199/180/150 A) and the high-renewable sensitivity factors.

## Limits

- Remote back-up of the adjacent lines is not achieved (kch 0.38–0.91 < 1.2) because zero-sequence infeed at Sub1 and Sub2 splits the fault current. Local back-up at those substations is needed.
- CT saturation, mutual coupling and breaker-failure protection were not modelled.
- Fault resistance was studied for phase-A-to-earth faults only.
- The comparison of neutral-earthing modes was not completed.

## Authors

Sannihith Madasu and Arun Sourie (Team Nucleus).

## License

- **Code** (`scripts/`): [MIT License](LICENSE).
- **Documents and models** (`docs/`, `models/`): [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). You may share and adapt them with credit to the authors.

## Acknowledgements and disclaimer

Built at Atomic Hack India 2026, organised by JSC ETC GET (ROSATOM group), ROSATOM Corporate Academy and IIT Bombay GESH. Thanks to the ROSATOM engineers and IIT Bombay mentors.

This is independent student work. It is not endorsed by ROSATOM, JSC ETC GET or IIT Bombay. REPEAT VISION is a product of JSC ETC GET. The official problem statement and organiser materials are not included in this repository.