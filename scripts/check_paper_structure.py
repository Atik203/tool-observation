"""Structural checks for the ToolResult-800 manuscript.

Run from the repository root:

    python scripts/check_paper_structure.py

The script is stdlib-only and checks the skill-aligned structure: exactly six
numbered main sections (Introduction, Conventional Method, Proposed Method,
Experiment, Results, Conclusion) with Discussion and Limitations as Results
subsections, an abstract within 300 words (the skill's six-question ceiling),
concise captions (<=35 words), core subsection counts <=5 per section and no
``\\paragraph`` headings, plain-text keywords, no unresolved placeholders, one
survival/recovery definition, and the full-scale recovery figure.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "paper" / "toolresults.tex"
FIG9_SCRIPT = ROOT / "scripts" / "paper_figures" / "make_result_figures.py"

MAIN_TABLE_LABELS = {
    "tab:neighbors",
    "tab:notation",
    "tab:arms",
    "tab:models",
    "tab:gate-status",
    "tab:hypotheses",
    "tab:primary",
    "tab:tiers",
    "tab:audit",
    "tab:fieldtypes",
    "tab:recovery",
}
SUPPLEMENT_TABLE_LABELS = {
    "tab:supply",
    "tab:gates",
    "tab:envelope",
    "tab:pilot",
    "tab:g1",
    "tab:diagnostics",
    "tab:missing",
    "tab:typology",
    "tab:armrates",
    "tab:panel",
    "tab:wrongdir",
    "tab:utility",
    "tab:recovery_all",
    "tab:sensitivity",
}


def body(text: str) -> str:
    """Return the document body without the comment-only preamble."""
    return text[text.index("\\begin{document}") :]


def section_slice(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    stop = text.index(end, begin)
    return text[begin:stop]


def count_words(abstract: str) -> int:
    cleaned = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?(?:\{[^{}]*\})?", " ", abstract)
    cleaned = cleaned.replace("$", " ").replace("~", " ")
    return len(cleaned.split())


def main() -> int:
    tex = TEX.read_text(encoding="utf-8")
    doc = body(tex)
    failures: list[str] = []

    def check(condition: bool, message: str) -> None:
        print(("PASS " if condition else "FAIL ") + message)
        if not condition:
            failures.append(message)

    # 1. Exactly six numbered sections in skill order; no top-level Discussion or
    # Limitations sections (both live inside Results as subsections).
    numbered = re.findall(r"\\section\{([^}]*)\}", doc)
    expected_sections = [
        "Introduction",
        "Conventional Method",
        "Proposed Method",
        "Experiment",
        "Results",
        "Conclusion",
    ]
    check(numbered == expected_sections, f"six numbered sections in order ({len(numbered)})")
    check("\\section{Discussion}" not in doc, "no top-level Discussion section")
    check("\\section{Limitations}" not in doc, "no top-level Limitations section")
    check(
        "\\label{sec:discussion}" in doc and "\\label{sec:limitations}" in doc,
        "Discussion/Limitations labels live inside Results",
    )
    check("\\paragraph{" not in doc, "no \\paragraph micro-headings")
    body_secs = re.findall(
        r"\\section\{[^}]*\}(.*?)(?=\\section\{|\\section\*\{|\\clearpage|\Z)", doc, re.S
    )
    sub_counts = [len(re.findall(r"\\subsection\{", sec)) for sec in body_secs]
    check(
        len(sub_counts) == 6 and max(sub_counts) <= 5,
        f"core subsections <=5 per section {sub_counts}",
    )

    # 2. Tables: 11 main-text tables, no supplement.
    main_labels = set(re.findall(r"\\label\{(tab:[^}]+)\}", doc))
    check(main_labels == MAIN_TABLE_LABELS, f"main-text labels ({len(main_labels)})")
    check(doc.count("\\begin{table}") == 11, "11 table environments")
    check("\\section*{Supplementary tables}" not in tex, "no supplementary tables section")

    # 3. Abstract <= 300 words (six-question ceiling), keywords plain text.
    abstract = section_slice(tex, "\\begin{abstract}", "\\end{abstract}")
    words = count_words(abstract)
    check(words <= 300, f"abstract {words} words (cap 300)")
    keywords = section_slice(tex, "\\begin{keywords}", "\\end{keywords}")
    check("tau-bench" in keywords, "keywords contain plain-text tau-bench")
    check("$" not in keywords, "keywords contain no math")

    # 3b. Captions concise (<=35 words by the same cleaning).
    caption_words = []
    pos = 0
    while True:
        start = tex.find("\\caption{", pos)
        if start < 0:
            break
        i = start + len("\\caption{")
        depth, j = 1, i
        while j < len(tex) and depth:
            if tex[j] == "{":
                depth += 1
            elif tex[j] == "}":
                depth -= 1
            j += 1
        caption_words.append(count_words(tex[i : j - 1]))
        pos = j
    check(bool(caption_words) and max(caption_words) <= 35, f"captions <=35 words (max {max(caption_words)})")

    # 4. No unresolved placeholder outside its definition/comment.
    placeholder = [
        line
        for line in tex.splitlines()
        if "\\pending{" in line
        and not line.lstrip().startswith("%")
        and "\\newcommand" not in line
    ]
    check(not placeholder, "no \\pending usages")

    # 5. Survival/recovery defined once, and the table column uses 1-S_KM(4).
    check(
        len(re.findall(r"recovery\s+complement", tex)) == 1,
        "one survival-vs-recovery definition",
    )
    check(
        "$1-S_{\\mathrm{KM}}(4)$" in tex,
        "table column uses 1-S_KM(4)",
    )

    # 6. Figure 9: full 0-1 scale and recovery complement.
    fig_src = FIG9_SCRIPT.read_text(encoding="utf-8")
    check("ax.set_ylim(0.0, 1.0)" in fig_src, "figure 9 y-axis spans 0-1")
    check("1.0 - value for value in surv" in fig_src, "figure 9 plots 1-S_KM")
    check((ROOT / "paper" / "figures" / "fig9.png").is_file(), "fig9.png exists")

    if failures:
        print(f"\n{len(failures)} check(s) failed")
        return 1
    print("\nall structural checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
