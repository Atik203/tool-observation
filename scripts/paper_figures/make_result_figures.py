"""Result figures for the ToolResult-800 manuscript (from analysis artifacts).

Print contract: each figure is drawn at its exact final printed width -- the
CAS text block is 6.18 in wide and the manuscript includes figures at 0.95 or
0.98 \\linewidth, so 5.871 in (0.95) or 6.0564 in (0.98) -- and saved at 600
DPI without tight-bbox expansion. Nominal fonts are therefore the printed
fonts: the smallest nominal size is 10.5 pt (annotations and legends; ticks
are 11 pt, axis labels are 12 pt), so the effective printed floor is at least
10.0 pt. Legends distinguish models by marker and line style as well as
colour. Figure 5 shows Wald 95% intervals from the prefix-cluster standard
errors and overlays the pooled prefix-cluster bootstrap interval reported in
the text; Figure 9 plots the recovery complement 1 - S_KM(t) of the v2
semantic risk-set Kaplan-Meier curves (``g4_recovery_v2.json``) on a full 0-1
scale, not the run-time hash curves.

Run from the repository root::

    python scripts/paper_figures/make_result_figures.py

Use ``--verify-only`` to re-check DPI, actual width, and effective type size
without redrawing.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.text import Text

# --- Print contract --------------------------------------------------------
FONT_FLOOR = 10.0  # effective printed floor (pt)
MIN_NOMINAL = 10.5  # smallest nominal font actually used in every figure
TICK_FONT = 11
LABEL_FONT = 12
TITLE_FONT = 12
ANNOT_FONT = 10.5
LEGEND_FONT = 10.5
DPI = 600
PRINT_WIDTH_IN = 6.18
WIDTH_FULL = 0.95 * PRINT_WIDTH_IN  # 5.871 in (fig5, fig7, fig8)
WIDTH_WIDE = 0.98 * PRINT_WIDTH_IN  # 6.0564 in (fig6, fig9, fig10)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": MIN_NOMINAL,
        "axes.labelsize": LABEL_FONT,
        "xtick.labelsize": TICK_FONT,
        "ytick.labelsize": TICK_FONT,
        "legend.fontsize": LEGEND_FONT,
        "figure.titlesize": TITLE_FONT,
        "axes.titlesize": TITLE_FONT,
        "savefig.dpi": DPI,
        "savefig.bbox": None,
        "savefig.pad_inches": 0.0,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
    }
)

ROOT = Path(__file__).resolve().parents[2]
AN = ROOT / "artifacts" / "analysis"
FIG = ROOT / "paper" / "figures"

COLORS = ["#0072B2", "#E69F00", "#009E73", "#D55E00"]
HATCHES = ["", "///", "..."]
MARKERS = ["o", "s", "^"]
LINESTYLES = ["-", "--", ":"]
MODELS = [
    "qwen3_5_9b_instruct_awq",
    "ministral_3_8b_instruct_2512_awq",
    "llama_3_1_8b_instruct_awq",
]
LABELS = ["Qwen3.5-9B", "Ministral-3-8B", "Llama-3.1-8B"]

g3 = json.loads((AN / "g3_analysis.json").read_text(encoding="utf-8"))
g4 = json.loads((AN / "g4_recovery_v2.json").read_text(encoding="utf-8"))
ft = json.loads((AN / "field_taxonomy.json").read_text(encoding="utf-8"))
secondary = json.loads((AN / "prereg_secondary.json").read_text(encoding="utf-8"))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#cccccc", linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)


# ---------------------------------------------------------------------------
# Inspection helpers: font floor, canvas containment, text-text overlap
# ---------------------------------------------------------------------------


def _text_artists(fig) -> list[Text]:
    texts: list[Text] = []
    for artist in fig.findobj(Text):
        if not artist.get_visible():
            continue
        if not artist.get_text().strip():
            continue
        texts.append(artist)
    return texts


def check_figure(fig, name: str, *, min_font: float = MIN_NOMINAL) -> None:
    """Verify actual min font, text containment, and non-overlapping labels."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    texts = _text_artists(fig)
    if not texts:
        raise ValueError(f"{name}: no text artists")
    observed_min = min(t.get_fontsize() for t in texts)
    if abs(observed_min - min_font) > 0.02:
        raise ValueError(
            f"{name}: declared min font {min_font:.2f} pt != observed min "
            f"{observed_min:.2f} pt"
        )
    if observed_min < FONT_FLOOR - 1e-9:
        raise ValueError(f"{name}: min font {observed_min:.2f} pt below floor {FONT_FLOOR}")
    fig_w, fig_h = fig.bbox.width, fig.bbox.height  # display pixels at fig.dpi
    pad_px = 2.0 / 72.0 * fig.dpi
    bboxes: list[tuple[Text, tuple[float, float, float, float]]] = []
    for artist in texts:
        bb = artist.get_window_extent(renderer)
        box = (bb.x0, bb.y0, bb.x1, bb.y1)
        bboxes.append((artist, box))
        if (
            box[0] < pad_px - 1e-6
            or box[2] > fig_w - pad_px + 1e-6
            or box[1] < pad_px - 1e-6
            or box[3] > fig_h - pad_px + 1e-6
        ):
            raise ValueError(
                f"{name}: text {artist.get_text()!r} clipped/near figure edge: "
                f"bbox=({box[0]:.1f}, {box[1]:.1f}, {box[2]:.1f}, {box[3]:.1f}) "
                f"figure=({fig_w:.1f}, {fig_h:.1f})"
            )
    # Reject overlapping text labels (e.g. colliding panel titles or value
    # labels hitting the neighbouring panel's tick labels).
    tol = 0.25
    for i in range(len(bboxes)):
        t1, a = bboxes[i]
        for j in range(i + 1, len(bboxes)):
            t2, b = bboxes[j]
            overlap_x = min(a[2], b[2]) - max(a[0], b[0])
            overlap_y = min(a[3], b[3]) - max(a[1], b[1])
            if overlap_x > tol and overlap_y > tol:
                raise ValueError(
                    f"{name}: text overlap between {t1.get_text()!r} and "
                    f"{t2.get_text()!r} ({overlap_x:.1f} x {overlap_y:.1f} px)"
                )


def save_figure(fig, path: Path, name: str) -> Path:
    check_figure(fig, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor="white")
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Figure 5: forest plot (printed at 0.95 linewidth)
# ---------------------------------------------------------------------------


def make_fig5(outdir: Path) -> Path:
    # Error bars are Wald 95% intervals from the prefix-cluster SE; the shaded
    # band and diamond show the pooled prefix-cluster bootstrap interval
    # reported in the text (2,000 replicates, seed 20261108).
    fig, ax = plt.subplots(figsize=(WIDTH_FULL, 3.05))
    rows = [(m, LABELS[i]) for i, m in enumerate(MODELS)] + [("pooled", "Pooled")]
    ys = list(range(len(rows)))[::-1]
    for y, (key, label) in zip(ys, rows):
        if key == "pooled":
            beta = g3["pooled"]["beta"]
            se = g3["pooled"]["se_cluster"]
        else:
            beta = g3["per_model"][key]["beta"]
            se = g3["per_model"][key]["se_cluster"]
        lo, hi = beta - 1.96 * se, beta + 1.96 * se
        ax.errorbar(
            beta,
            y,
            xerr=[[beta - lo], [hi - beta]],
            fmt="o",
            color=COLORS[0],
            capsize=3,
            markersize=5.5,
        )
        ax.text(
            hi + 0.02,
            y,
            f"{beta:.2f} [{lo:.2f}, {hi:.2f}]",
            va="center",
            fontsize=ANNOT_FONT,
        )
    boot_lo = g3["bootstrap"]["ci_low"]
    boot_hi = g3["bootstrap"]["ci_high"]
    boot_mean = g3["bootstrap"]["beta_mean"]
    ax.axvspan(boot_lo, boot_hi, color=COLORS[0], alpha=0.12, zorder=0)
    ax.plot(boot_mean, 0, marker="D", color=COLORS[3], markersize=7.5, zorder=4)
    ax.text(
        boot_hi + 0.02,
        -0.32,
        f"pooled bootstrap [{boot_lo:.3f}, {boot_hi:.3f}]",
        va="center",
        fontsize=ANNOT_FONT,
        color=COLORS[3],
    )
    ax.axvline(0, color="#555555", linewidth=0.8, linestyle="--")
    ax.set_yticks(ys)
    ax.set_yticklabels([label for _, label in rows])
    ax.set_xlabel("Conditional-logit slope beta (per severity level)", fontsize=LABEL_FONT)
    ax.set_xticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax.set_xlim(-0.05, 2.25)
    ax.set_ylim(-0.75, 3.6)
    style(ax)
    fig.subplots_adjust(left=0.215, right=0.988, top=0.97, bottom=0.205)
    return save_figure(fig, outdir / "fig5.png", "fig5.png")


# ---------------------------------------------------------------------------
# Figure 7: dose-response bars (printed at 0.95 linewidth)
# ---------------------------------------------------------------------------


def make_fig7(outdir: Path) -> Path:
    fig, ax = plt.subplots(figsize=(WIDTH_FULL, 3.15))
    arms = ["s0", "s1", "s2", "s3"]
    width = 0.26
    for mi, (model, label) in enumerate(zip(MODELS, LABELS, strict=False)):
        rates, lows, highs = [], [], []
        for arm in arms:
            cell = g3["arm_table"][f"{model}|{arm}"]
            lo, hi = wilson(cell["any"], cell["n"])
            rates.append(cell["switch_rate"])
            lows.append(cell["switch_rate"] - lo)
            highs.append(hi - cell["switch_rate"])
        xs = [i + (mi - 1) * width for i in range(4)]
        ax.bar(
            xs,
            rates,
            width=width,
            color=COLORS[mi],
            hatch=HATCHES[mi],
            edgecolor="white",
            label=label,
            yerr=[lows, highs],
            capsize=2.5,
            error_kw={"linewidth": 0.9},
        )
    ax.set_xticks(range(4))
    ax.set_xticklabels(
        ["s0\nprose placebo", "s1\nnon-critical", "s2\none critical", "s3\ncritical + second"]
    )
    ax.set_xlim(-0.5, 3.5)
    ax.set_ylabel("Switch rate (Y)", fontsize=LABEL_FONT)
    ax.set_ylim(0, 0.62)
    ax.legend(
        frameon=False,
        ncol=3,
        fontsize=LEGEND_FONT,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        handlelength=1.6,
        handletextpad=0.5,
        columnspacing=1.3,
        borderaxespad=0.0,
    )
    style(ax)
    fig.subplots_adjust(left=0.115, right=0.985, top=0.86, bottom=0.175)
    return save_figure(fig, outdir / "fig7.png", "fig7.png")


# ---------------------------------------------------------------------------
# Figure 8: field types at s=2 (printed at 0.95 linewidth)
# ---------------------------------------------------------------------------


def make_fig8(outdir: Path) -> Path:
    records = [r for r in ft["by_class_arm"] if r["arm"] == "s2"]
    class_order = ["identifier", "money", "entity", "status"]
    by_class = {r["class"]: r for r in records}
    all_switch = {
        "k": sum(r["switch"]["k"] for r in records),
        "n": sum(r["switch"]["n"] for r in records),
    }
    all_silent_k = sum(r["silent"]["k"] for r in records)
    all_switch_k = sum(r["switch"]["k"] for r in records)
    fig, ax = plt.subplots(figsize=(WIDTH_FULL, 3.15))
    xs = list(range(len(class_order) + 1))
    switch_rates = [by_class[c]["switch"]["pct"] / 100 for c in class_order] + [
        all_switch["k"] / all_switch["n"]
    ]
    silent_shares = []
    for c in class_order:
        sil = by_class[c]["silent"]
        silent_shares.append(
            sil["k"] / sil["switch_denominator"] if sil["switch_denominator"] else 0.0
        )
    silent_shares.append(all_silent_k / all_switch_k if all_switch_k else 0.0)
    labels = [c.capitalize() for c in class_order] + ["All s=2"]
    ax.bar(
        [x - 0.2 for x in xs],
        switch_rates,
        width=0.38,
        color=COLORS[0],
        hatch=HATCHES[2],
        edgecolor="white",
        label="Switch rate",
    )
    ax.bar(
        [x + 0.2 for x in xs],
        silent_shares,
        width=0.38,
        color=COLORS[3],
        hatch=HATCHES[1],
        edgecolor="white",
        label="Silent share of switches",
    )
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Rate", fontsize=LABEL_FONT)
    ax.set_ylim(0, 0.62)
    ax.legend(
        frameon=False,
        ncol=2,
        fontsize=LEGEND_FONT,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        handlelength=1.6,
        handletextpad=0.5,
        columnspacing=1.6,
        borderaxespad=0.0,
    )
    style(ax)
    fig.subplots_adjust(left=0.125, right=0.985, top=0.85, bottom=0.145)
    return save_figure(fig, outdir / "fig8.png", "fig8.png")


# ---------------------------------------------------------------------------
# Figure 6: tier odds ratios (s=1,2,3 vs s=0), log scale (printed at 0.98)
# ---------------------------------------------------------------------------


def make_fig6(outdir: Path) -> Path:
    tiers = ["s1", "s2", "s3"]
    tier_titles = [
        "s = 1\n(non-critical)",
        "s = 2\n(one critical)",
        "s = 3\n(critical + second)",
    ]
    tier_xlims = [(0.55, 4.0), (0.7, 34.0), (1.0, 230.0)]
    tier_ticks = [[1, 2, 3], [1, 2, 5, 10], [1, 10, 100]]
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH_WIDE, 3.6), sharey=True)
    row_labels = list(LABELS) + ["Pooled"]
    for ax, tier, title, xlim, ticks in zip(
        axes, tiers, tier_titles, tier_xlims, tier_ticks
    ):
        ys = list(range(len(row_labels)))[::-1]
        for y, label, key in zip(ys, LABELS, MODELS):
            cell = secondary["tier_or"]["per_model"][key]
            i = int(tier[1]) - 1
            est = cell["categorical_fit"]["or"][i]
            lo = cell["bootstrap_or_ci_low"][i]
            hi = cell["bootstrap_or_ci_high"][i]
            ax.errorbar(
                est,
                y,
                xerr=[[est - lo], [hi - est]],
                fmt="o",
                color=COLORS[0],
                capsize=3,
                markersize=5.5,
            )
            ax.text(hi * 1.06, y, f"{est:.2f}", va="center", fontsize=ANNOT_FONT)
        pooled = secondary["tier_or"]["pooled"]
        i = int(tier[1]) - 1
        est = pooled["categorical_fit"]["or"][i]
        lo = pooled["bootstrap_or_ci_low"][i]
        hi = pooled["bootstrap_or_ci_high"][i]
        ax.errorbar(
            est,
            0,
            xerr=[[est - lo], [hi - est]],
            fmt="s",
            color=COLORS[3],
            capsize=3,
            markersize=5.5,
        )
        ax.text(hi * 1.06, 0, f"{est:.2f}", va="center", fontsize=ANNOT_FONT)
        ax.axvline(1, color="#555555", linewidth=0.8, linestyle="--")
        ax.set_xscale("log")
        ax.set_xlim(*xlim)
        ax.set_xticks(ticks)
        ax.set_xticklabels([str(t) for t in ticks])
        ax.minorticks_off()
        ax.set_title(title, fontsize=TITLE_FONT, pad=4)
        style(ax)
    axes[0].set_yticks(list(range(len(row_labels)))[::-1])
    axes[0].set_yticklabels(row_labels)
    fig.supxlabel("Odds ratio vs s=0 (log scale)", fontsize=LABEL_FONT)
    fig.subplots_adjust(left=0.215, right=0.955, top=0.845, bottom=0.20, wspace=0.34)
    return save_figure(fig, outdir / "fig6.png", "fig6.png")


# ---------------------------------------------------------------------------
# Figure 10: sensitivity of the pooled slope (printed at 0.98 linewidth)
# ---------------------------------------------------------------------------


def make_fig10(outdir: Path) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH_WIDE, 3.55))
    panel_a = [
        (
            "Primary (s0-s3)",
            g3["pooled"]["beta"],
            g3["bootstrap"]["ci_low"],
            g3["bootstrap"]["ci_high"],
        ),
        (
            "Strict coding",
            secondary["strict_lenient"]["pooled"]["strict"]["beta"],
            secondary["strict_lenient"]["pooled"]["strict"]["bootstrap_ci_low"],
            secondary["strict_lenient"]["pooled"]["strict"]["bootstrap_ci_high"],
        ),
        (
            "Lenient coding",
            secondary["strict_lenient"]["pooled"]["lenient"]["beta"],
            secondary["strict_lenient"]["pooled"]["lenient"]["bootstrap_ci_low"],
            secondary["strict_lenient"]["pooled"]["lenient"]["bootstrap_ci_high"],
        ),
        (
            "Exclude s0",
            secondary["sensitivity_exclude_s0"]["pooled"]["beta"],
            secondary["sensitivity_exclude_s0"]["pooled"]["bootstrap_ci_low"],
            secondary["sensitivity_exclude_s0"]["pooled"]["bootstrap_ci_high"],
        ),
    ]
    ys = list(range(len(panel_a)))[::-1]
    for y, (label, est, lo, hi) in zip(ys, panel_a):
        axes[0].errorbar(
            est,
            y,
            xerr=[[est - lo], [hi - est]],
            fmt="o",
            color=COLORS[0],
            capsize=3,
            markersize=5.5,
        )
        axes[0].text(hi + 0.02, y, f"{est:.2f}", va="center", fontsize=ANNOT_FONT)
    axes[0].axvline(0, color="#555555", linewidth=0.8, linestyle="--")
    axes[0].set_yticks(ys)
    axes[0].set_yticklabels([r[0] for r in panel_a])
    axes[0].set_xlabel("Slope beta (per level)", fontsize=LABEL_FONT)
    axes[0].set_title("Coding and placebo\nsensitivity", fontsize=TITLE_FONT, pad=4)
    axes[0].set_xticks([0.0, 0.5, 1.0, 1.5])
    axes[0].set_xlim(-0.03, 1.62)
    style(axes[0])

    panel_b = [
        ("Airline", secondary["stratified"]["domain"]["airline"]["pooled"]),
        ("Retail", secondary["stratified"]["domain"]["retail"]["pooled"]),
        ("Claude donor", secondary["stratified"]["donor"]["claude35sonnet"]["pooled"]),
        ("GPT-4o donor", secondary["stratified"]["donor"]["gpt4o"]["pooled"]),
    ]
    ys = list(range(len(panel_b)))[::-1]
    for y, (label, cell) in zip(ys, panel_b):
        est = cell["beta"]
        lo = cell["bootstrap_ci_low"]
        hi = cell["bootstrap_ci_high"]
        axes[1].errorbar(
            est,
            y,
            xerr=[[est - lo], [hi - est]],
            fmt="o",
            color=COLORS[2],
            capsize=3,
            markersize=5.5,
        )
        axes[1].text(hi + 0.02, y, f"{est:.2f}", va="center", fontsize=ANNOT_FONT)
    axes[1].axvline(0, color="#555555", linewidth=0.8, linestyle="--")
    axes[1].set_yticks(ys)
    axes[1].set_yticklabels([r[0] for r in panel_b])
    axes[1].set_xlabel("Slope beta (per level)", fontsize=LABEL_FONT)
    axes[1].set_title("Domain and donor\nstrata", fontsize=TITLE_FONT, pad=4)
    axes[1].set_xticks([0.0, 0.5, 1.0, 1.5])
    axes[1].set_xlim(-0.03, 1.62)
    style(axes[1])
    fig.subplots_adjust(left=0.22, right=0.975, top=0.855, bottom=0.17, wspace=0.80)
    return save_figure(fig, outdir / "fig10.png", "fig10.png")


# ---------------------------------------------------------------------------
# Figure 9: recovery at s=2 and s=3, transient regime (printed at 0.98).
# Curves are 1 - S_KM, the recovery complement of the v2 semantic risk-set
# Kaplan-Meier estimates in g4_recovery_v2.json (Table tab:recovery), not the
# run-time hash curves. The y-axis spans the full 0-1 range.
# ---------------------------------------------------------------------------


def make_fig9(outdir: Path) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH_WIDE, 3.55), sharey=True)
    for ax, severity, title in zip(
        axes, (2, 3), ("s = 2 (one critical)", "s = 3 (critical + second)"), strict=False
    ):
        for mi, (model, label) in enumerate(zip(MODELS, LABELS, strict=False)):
            group = g4["groups"][f"{model}|transient_s{severity}"]
            steps = [0] + [row["step"] for row in group["kaplan_meier"]]
            surv = [1.0] + [row["survival"] for row in group["kaplan_meier"]]
            recovery = [1.0 - value for value in surv]
            ax.step(
                steps,
                recovery,
                where="post",
                color=COLORS[mi],
                linestyle=LINESTYLES[mi],
                marker=MARKERS[mi],
                markersize=4.5,
                markevery=1,
                label=f"{label} (n={group['n']})",
            )
        ax.set_xlabel("Step after corruption", fontsize=LABEL_FONT)
        ax.set_title(title, fontsize=TITLE_FONT, pad=4)
        ax.set_ylim(0.0, 1.0)
        ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.set_xticks(range(5))
        ax.legend(
            frameon=False,
            fontsize=LEGEND_FONT,
            loc="upper left",
            handlelength=1.5,
            handletextpad=0.4,
            labelspacing=0.25,
            borderaxespad=0.3,
            borderpad=0.1,
        )
        style(ax)
    axes[0].set_ylabel(r"Recovery $1-S_{\mathrm{KM}}(t)$", fontsize=LABEL_FONT)
    fig.subplots_adjust(left=0.12, right=0.988, top=0.90, bottom=0.18, wspace=0.18)
    return save_figure(fig, outdir / "fig9.png", "fig9.png")


# ---------------------------------------------------------------------------
# Verification: 600 DPI at final size and >=10 pt effective type.
# ---------------------------------------------------------------------------

# Maps figure file -> (printed fraction of the 6.18 in text block, smallest
# nominal font in pt). The actual PNG width in inches is computed from pixels
# and DPI; effective size = nominal size * printed width / actual width.
PRINT_CONTRACT = {
    "fig5.png": (0.95, MIN_NOMINAL),
    "fig6.png": (0.98, MIN_NOMINAL),
    "fig7.png": (0.95, MIN_NOMINAL),
    "fig8.png": (0.95, MIN_NOMINAL),
    "fig9.png": (0.98, MIN_NOMINAL),
    "fig10.png": (0.98, MIN_NOMINAL),
}


def describe_png(path: Path) -> tuple[int, int, tuple[float, float]]:
    """Return (width, height, dpi) for a PNG, using Pillow."""
    from PIL import Image

    with Image.open(path) as image:
        width, height = image.size
        dpi = image.info.get("dpi", (0.0, 0.0))
    if isinstance(dpi, (int, float)):
        dpi = (float(dpi), float(dpi))
    return width, height, (float(dpi[0]), float(dpi[1]))


def verify(outdir: Path = FIG) -> list[Path]:
    """Check DPI, actual width, and effective printed font floor."""
    print(f"{'file':22s} {'width':>7s} {'height':>7s} {'dpi':>12s} {'width_in':>8s} {'eff.pt':>7s}")
    paths = []
    for name, (fraction, min_font) in PRINT_CONTRACT.items():
        path = outdir / name
        if not path.exists():
            raise FileNotFoundError(f"missing figure: {path}")
        width, height, dpi = describe_png(path)
        if min(dpi) < DPI - 0.5:
            raise ValueError(f"{path.name}: expected {DPI} DPI, got {dpi}")
        width_in_actual = width / dpi[0]
        target_width = fraction * PRINT_WIDTH_IN
        if abs(width_in_actual - target_width) > 0.03:
            raise ValueError(
                f"{path.name}: actual width {width_in_actual:.3f} in not within 0.03 in "
                f"of printed width {target_width:.3f} in"
            )
        effective = min_font * (target_width / width_in_actual)
        if effective < FONT_FLOOR - 1e-6:
            raise ValueError(
                f"{path.name}: effective font {effective:.2f} pt below {FONT_FLOOR} pt floor"
            )
        print(
            f"{name:22s} {width:7d} {height:7d}"
            f" {dpi[0]:6.0f} x {dpi[1]:<5.0f} {width_in_actual:8.3f} {effective:7.2f}"
        )
        paths.append(path)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--outdir",
        type=Path,
        default=FIG,
        help="output directory for the figures",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="check existing PNGs without redrawing",
    )
    args = parser.parse_args()
    outdir = args.outdir.resolve()
    if not args.verify_only:
        outdir.mkdir(parents=True, exist_ok=True)
        for maker in (make_fig5, make_fig6, make_fig7, make_fig8, make_fig9, make_fig10):
            path = maker(outdir)
            try:
                shown = path.relative_to(ROOT)
            except ValueError:
                shown = path
            print(f"wrote {shown}")
    verify(outdir)


if __name__ == "__main__":
    main()
