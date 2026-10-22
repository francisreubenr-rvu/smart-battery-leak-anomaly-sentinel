# Literature review

Citations use the project source IDs (S01 to S24), which match [1] to [24] in
`references/references_ieee.md`. The paper numbers references in order of first citation
(IEEE convention), so its numbers differ; its BibTeX keys are listed in each source file. One document per source, with full
citation, paraphrase and verification notes, is in `research/sources/`.

## 1. What leaks, and why it matters

Lithium-ion electrolyte is a lithium salt, usually LiPF6, dissolved in a blend of organic
carbonates such as dimethyl carbonate (DMC), diethyl carbonate (DEC), ethyl methyl carbonate
(EMC), ethylene carbonate (EC) and propylene carbonate (PC) [S01], [S02]. Hildebrand et al.
separate three release modes: slow leakage, venting, and fire. Venting can also release HF,
CH4, CO and CO2 with the solvent vapour, and the vapour itself is flammable [S09].

Leakage is hard to detect electrically. Lu et al. built an ionically conductive metal-organic
framework sensor that detected DMC at 50 ppb and a 20 nL electrolyte leak, and showed a leaking
commercial cell whose voltage stayed almost unchanged for hours while the sensor already
responded. They describe electrolyte sensing as urgent but lacking [S01]. Zhao et al. used
computational screening to design a covalent-organic framework sensor for EC vapour [S02].
These sensors are research devices; none is a cheap off-the-shelf module.

## 2. Gas as an early-warning channel

Several groups show that gas appears before thermal runaway. Koch et al. studied detection for
cells in large traction batteries [S21]. Cai et al. showed that the first venting precedes
runaway and that its main component is CO2, and used CO2 sensors to detect it [S06]. Essl et
al. grouped pre-runaway emissions into hydrogen and electrolyte vapour or VOCs and found that
detectability depends strongly on the failure mode [S07]. Torres-Castro et al. compared
commercial diagnostics in abuse tests; VOC sensors gave about 7.1 minutes of warning in a
single-cell over-temperature test, behind rapid impedance spectroscopy and ahead of hydrogen
sensors [S08].

The common thread is that these results use selective sensors. The MQ-135 is a tin-oxide
(SnO2) metal-oxide sensor whose datasheet lists ammonia, NOx, alcohol, benzene, smoke and CO2
as targets, not carbonates, requires a 24 hour preheat, and shows resistance shifting with
temperature and humidity [S10]. Water acts like a reducing gas on SnO2, moving both baseline
and sensitivity [S11], and field measurements on four commercial MOX sensors found that higher
temperature and humidity reduced the response of most of them, partly correctable with a
regression model [S12]. So in this project the gas channel can only say "some reducing vapour
appeared", and must be read relative to a baseline that tracks humidity.

## 3. Swelling and strain

Gas generation inside a cell pushes its case outward before the seal vents. Bang et al.
detected module-level thermal runaway 1,357 s before explosion during an overcharge, using a
piezoresistive sponge sensor tracking swelling [S03]. Gu et al. report that strain warns of
runaway earlier than temperature [S18]. Cai et al. combined cell expansion force with enclosure
CO2 to detect internal shorts in large packs, the closest precedent for this project's gas
plus force fusion [S24]. An FSR has been patented as a pressure sensor for traction batteries,
but it senses vent-gas pressure in the housing, not cell swelling [S04].

The FSR-402 used here has a resistance above 1 Mohm unloaded, falling to a few hundred ohms
under a hard press, with roughly 5 to 25 percent force accuracy; only qualitative results are
generally attainable [S22]. It creeps by under 5 percent per time decade and has up to about
10 percent hysteresis [S19]. It is therefore a relative swelling indicator, which again calls
for an adaptive baseline.

## 4. Online statistics for drifting sensors

Welford's one-pass update gives a numerically stable running mean and variance [S13], used for
the boot quiet window. Exponentially weighted moving averages, introduced as control-chart
tests by Roberts [S14], track a slowly moving baseline; Finch gives the matching incremental
exponentially weighted variance [S23]. Page's CUSUM accumulates small persistent deviations and
is the standard answer to slow shifts [S15], which matters because simulation shows the
EW baseline absorbs slow ramps.

## 5. Learned detectors on microcontrollers

Isolation Forest isolates anomalies with fewer random splits than normal points [S16]. Antonini
et al. trained and ran unsupervised detectors, including a 50-tree Isolation Forest, on an
ESP32 with MicroPython: under 16 ms per detection and about 80 KB of RAM [S05]. The project uses
Isolation Forest as a benchmark comparator; the rule-based fused detector stays the primary
logic because it is transparent, testable and explainable at a viva.

## 6. The platform

On the ESP32, ADC2 is used by the Wi-Fi driver, so analog sensors must use ADC1 pins (GPIO32 to
39). At 11 dB attenuation the recommended input range is about 150 to 2450 mV, and eFuse
calibration corrects chip-to-chip reference error [S17]. The DS18B20 offers 9 to 12 bit
resolution (375 ms conversion at 11 bits), plus or minus 0.5 C accuracy, needs a pull-up, and
powers up reading 85 C [S20].

## 7. Gap this project addresses

| What exists | What is missing for small consumer packs |
|---|---|
| Selective research sensors for carbonate vapour [S01], [S02] | A cheap embeddable detector |
| Gas, pressure and force detection for EV and traction packs [S04], [S06], [S21], [S24] | A small-pack, sub-Rs-2,000 node |
| Hobby ESP32 + MQ gas alarms | Drift handling, a mechanical channel, fusion, and an evaluation |

The project does not close the selectivity gap. It contributes a low-cost, drift-tolerant,
multi-channel anomaly detector with an honest evaluation of what such a node can and cannot
see.
