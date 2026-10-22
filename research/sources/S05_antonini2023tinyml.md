# S05: An Adaptable and Unsupervised TinyML Anomaly Detection System for Extreme Industrial Environments

Source 5 of 24 in this project's reference list. Topic: **On-device anomaly detection**.

## Citation

**IEEE**

[5] M. Antonini, M. Pincheira, M. Vecchio, and F. Antonelli, "An Adaptable and Unsupervised TinyML Anomaly Detection System for Extreme Industrial Environments," *Sensors*, vol. 23, no. 4, Art. no. 2344, 2023, doi: 10.3390/s23042344.

**APA 7**

Antonini, M., Pincheira, M., Vecchio, M., & Antonelli, F. (2023). An Adaptable and Unsupervised TinyML Anomaly Detection System for Extreme Industrial Environments. *Sensors*, *23*(4), 2344. https://doi.org/10.3390/s23042344

**BibTeX key:** `antonini2023tinyml` (see `references/references.bib`)

**Link:** https://doi.org/10.3390/s23042344

## What the source says (paraphrased)

- Presents a low-cost retrofitting kit built on an ESP32 running MicroPython that trains and runs unsupervised anomaly detectors on the device.
- Isolation Forest with 50 trees detected anomalies in under 16 ms using about 80 KB of RAM; on-device training took roughly 1.2 to 6.4 s.
- Shows that tree-ensemble anomaly detection fits on the same class of microcontroller this project uses.

Short quotation used in this project: "detect an anomaly in less than 16 milliseconds" (Antonini, 2023).

## How this project uses it

Optional Isolation Forest stretch goal; benchmark comparator configuration (50 trees).

## Verification

Metadata verified via Crossref. Figures and the ESP32 + MicroPython platform confirmed from the abstract by the research agent.

## Limits and caveats

Their system retrains periodically; our benchmark trains Isolation Forest once on a quiet window and never retrains, which is why it drifts into false alarms in [SIM]. That is a statement about our configuration, not about their system.
