# Paper

- `paper.pdf`: compiled IEEE-conference-style paper (5 pages).
- `paper.tex`: source. Bibliography comes from `../references/references.bib`.
- `figures/`: copies of the figures from `docs/figures/` and `results/sim/`.

Build:

```bash
cd paper
pdflatex paper && bibtex paper && pdflatex paper && pdflatex paper
```

`IEEEtran.cls` was not installed in the build environment, so the paper uses `article`
in two columns with Times and IEEE-like margins, and the standard `ieeetr` bibliography
style. To submit with the official template, switch the preamble to
`\documentclass[conference]{IEEEtran}` and `\bibliographystyle{IEEEtran}`.

Results labelled [SIM] come from `results/sim/`; Tables 2 and 3 are [HW-TBD] and must be
filled from `results/hw/report.md` after the hardware protocol is run. Do not type numbers
into them by hand.
