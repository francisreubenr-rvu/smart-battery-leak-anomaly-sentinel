#!/usr/bin/env python3
"""Generate BibTeX, IEEE and APA reference lists and one research document per source.

usage (from repo root):  python references/build_references.py
"""
from pathlib import Path

from sources import SOURCES, UNVERIFIED

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "references"
SRC = ROOT / "research" / "sources"


def initials(name):
    if "|" in name:                       # explicit "given|family" for multi-word family names
        g, fam = name.split("|")
        return " ".join(p[0] + "." for p in g.replace("-", " ").split()), fam
    parts = name.split()
    if len(parts) == 1:
        return name
    given, family = parts[:-1], parts[-1]
    ini = " ".join(p[0] + "." if not p.endswith(".") else p for p in given)
    return ini, family


def is_org(s):
    return len(s["authors"]) == 1 and any(w in s["authors"][0] for w in ("Electronics", "Systems", "Corporation", "Maxim", "S.A.", "Co.,"))


def ieee_authors(s):
    if is_org(s):
        return s["authors"][0]
    names = []
    for a in s["authors"]:
        i, f = initials(a)
        names.append(f"{i} {f}")
    if len(names) > 6:
        return names[0] + " et al."
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + ", and " + names[-1]


def apa_authors(s):
    if is_org(s):
        return s["authors"][0]
    names = []
    for a in s["authors"]:
        i, f = initials(a)
        names.append(f"{f}, {i}")
    if len(names) == 1:
        return names[0]
    if len(names) <= 20:
        return ", ".join(names[:-1]) + ", & " + names[-1]
    return ", ".join(names[:19]) + ", ... " + names[-1]


def ieee(s, n):
    a = ieee_authors(s)
    if s["type"] == "article":
        vol = f", vol. {s['volume']}" if s["volume"] else ""
        no = f", no. {s['number']}" if s["number"] else ""
        pg = s["pages"].replace("--", "-") if s["pages"] else ""
        pg = (f", pp. {pg}" if "-" in pg else f", Art. no. {pg}") if pg else ""
        return f"[{n}] {a}, \"{s['title']},\" *{s['journal']}*{vol}{no}{pg}, {s['year']}, doi: {s['doi']}."
    if s["type"] == "inproceedings":
        pg = f", pp. {s['pages'].replace('--', '-')}" if s["pages"] else ""
        doi = f", doi: {s['doi']}" if s["doi"] else f". [Online]. Available: {s['url']}"
        return f"[{n}] {a}, \"{s['title']},\" in *{s['journal']}*, {s['year']}{pg}{doi}."
    if s["type"] == "patent":
        return f"[{n}] {a}, \"{s['title']},\" {s['journal']}, {s['year']}. [Online]. Available: {s['url']}"
    return f"[{n}] {a}, \"{s['title']},\" {s['journal']}, {s['year']}{'' if s['year'].endswith('.') else '.'} [Online]. Available: {s['url']} (accessed Oct. 22, 2026)."


def apa(s):
    a = apa_authors(s)
    y = s["year"]
    if s["type"] == "article":
        vol = f", *{s['volume']}*" if s["volume"] else ""
        no = f"({s['number']})" if s["number"] else ""
        pg = f", {s['pages'].replace('--', '-')}" if s["pages"] else ""
        return f"{a} ({y}). {s['title']}. *{s['journal']}*{vol}{no}{pg}. https://doi.org/{s['doi']}"
    if s["type"] == "inproceedings":
        pg = f" (pp. {s['pages'].replace('--', '-')})" if s["pages"] else ""
        link = f"https://doi.org/{s['doi']}" if s["doi"] else s["url"]
        return f"{a} ({y}). {s['title']}. In *{s['journal']}*{pg}. {link}"
    if s["type"] == "patent":
        return f"{a} ({y}). *{s['title']}* ({s['journal']}). {s['url']}"
    return f"{a} ({y}). *{s['title']}* [{s['journal']}]. Retrieved October 22, 2026, from {s['url']}"


def bibtex(s):
    t = {"article": "article", "inproceedings": "inproceedings", "patent": "misc", "misc": "misc",
         "techreport": "techreport"}[s["type"]]
    auth = " and ".join("{" + a + "}" if is_org(s) else (f"{a.split('|')[1]}, {a.split('|')[0]}" if "|" in a else a)
                        for a in s["authors"])
    f = [f"  author = {{{auth}}}", f"  title = {{{{{s['title']}}}}}", f"  year = {{{s['year']}}}"]
    if s["type"] == "article":
        f.append(f"  journal = {{{s['journal'].replace('&', chr(92) + '&')}}}")
    elif s["type"] == "inproceedings":
        f.append(f"  booktitle = {{{s['journal']}}}")
    elif s["type"] == "techreport":
        f.append(f"  institution = {{{s['journal']}}}")
    else:
        f.append(f"  howpublished = {{{s['journal']}}}")
    for k in ("volume", "number", "pages", "doi"):
        if s.get(k):
            f.append(f"  {k} = {{{s[k]}}}")
    f.append(f"  url = {{{s['url']}}}")
    # ieeetr.bst ignores url and doi, so carry them in note as well
    if s.get("doi"):
        f.append(f"  note = {{doi: \\href{{https://doi.org/{s['doi']}}}{{{s['doi'].replace('_', chr(92) + '_')}}}}}")
    else:
        f.append(f"  note = {{[Online]. Available: \\url{{{s['url']}}}, accessed Oct. 22, 2026}}")
    return f"@{t}{{{s['key']},\n" + ",\n".join(f) + "\n}"


def slug(s):
    first = s["key"]
    return f"{s['id']}_{first}.md"


def source_doc(s, n):
    L = [f"# {s['id']}: {s['title']}", "",
         f"Source {n} of {len(SOURCES)} in this project's reference list. Topic: **{s['topic']}**.", "",
         "## Citation", "", "**IEEE**", "", ieee(s, n), "", "**APA 7**", "", apa(s), "",
         f"**BibTeX key:** `{s['key']}` (see `references/references.bib`)", "",
         f"**Link:** {s['url']}", "",
         "## What the source says (paraphrased)", ""]
    L += [f"- {x}" for x in s["summary"]]
    if s.get("quote"):
        L += ["", f"Short quotation used in this project: \"{s['quote']}\" ({initials(s['authors'][0])[1] if not is_org(s) else s['authors'][0]}, {s['year']})."]
    L += ["", "## How this project uses it", "", s["used_for"], "",
          "## Verification", "", s["verification"], ""]
    if s.get("caveat"):
        L += ["## Limits and caveats", "", s["caveat"], ""]
    return "\n".join(L)


def main():
    SRC.mkdir(parents=True, exist_ok=True)
    (REF / "references.bib").write_text(
        "% Generated by references/build_references.py from references/sources.py. Do not edit by hand.\n\n"
        + "\n\n".join(bibtex(s) for s in SOURCES) + "\n")
    (REF / "references_ieee.md").write_text(
        "# References (IEEE style)\n\nNumbering follows `references/sources.py` (S01 = [1]).\n\n"
        + "\n\n".join(ieee(s, i + 1) for i, s in enumerate(SOURCES)) + "\n")
    (REF / "references_apa.md").write_text(
        "# References (APA 7, alphabetical)\n\n"
        + "\n\n".join(sorted(apa(s) for s in SOURCES)) + "\n")
    idx = ["# Research sources", "",
           "One document per cited source. Each file gives the IEEE and APA citation, a paraphrase of what the "
           "source says, how this project uses it, how it was verified, and its limits.", "",
           "| ID | Topic | Source | Year | File |", "|---|---|---|---|---|"]
    for i, s in enumerate(SOURCES):
        (SRC / slug(s)).write_text(source_doc(s, i + 1))
        who = s["authors"][0] if is_org(s) else initials(s["authors"][0])[1] + (" et al." if len(s["authors"]) > 2 else "")
        idx.append(f"| {s['id']} | {s['topic']} | {who}, *{s['title'][:70]}{'...' if len(s['title']) > 70 else ''}* | {s['year']} | [{slug(s)}]({slug(s)}) |")
    idx += ["", "## Seen during research but not cited", "",
            "These appeared in the research pass but their metadata could not be verified in this session, "
            "so no claim in the paper depends on them.", "", "| Item | Link | Status |", "|---|---|---|"]
    for name, url, note in UNVERIFIED:
        idx.append(f"| {name} | {url or 'not retained'} | {note} |")
    (SRC / "README.md").write_text("\n".join(idx) + "\n")
    print(f"wrote {len(SOURCES)} sources")


if __name__ == "__main__":
    main()
