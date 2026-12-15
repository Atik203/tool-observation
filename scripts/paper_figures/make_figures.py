#!/usr/bin/env python3
"""Generate the schematic figures for the ToolResult-800 paper.

The four figures are design schematics, not result plots:

* ``fig1.png`` -- frozen prefix -> five paired arms -> target models -> next
  decision / recovery follow-up.
* ``fig2.png`` -- the V / s=0..3 severity ladder with a synthetic record.
* ``fig3.png`` -- harvest through G0 freeze, G1, G2, and analysis.
* ``fig4.png`` -- conceptual slope and recovery analysis path, explicitly
  labelled "conceptual schematic" (no study outcomes are plotted).

Every figure is drawn at its exact final printed width -- the CAS text block
is 6.18 in wide and the manuscript includes figures at 0.95 \\linewidth, so
5.871 in = 422.712 pt -- with no tight-bbox expansion on save. The drawing
axes use data coordinates equal to points (1 data unit = 1/72 in), so nominal
font sizes are the printed sizes. The smallest nominal font is 9.0 pt and the
effective printed floor is therefore 9.0 pt.

During generation each figure's text artists are inspected with the Agg
renderer: the smallest actual font size must equal the declared minimum, every
text bounding box must lie inside its owning card with real padding, and every
text must lie inside the figure canvas. No number in these files is a study
outcome. The only counts that appear are design constants recorded in
``README.md`` / ``docs/PROTOCOL.md`` (sample size, arm count, generation
envelope).

Run from the repository root::

    python scripts/paper_figures/make_figures.py

Use ``--verify-only`` to re-check DPI, pixel width, and effective type size
without redrawing.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.text import Text

# ---------------------------------------------------------------------------
# Output and style contract
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTDIR = REPO_ROOT / "paper" / "figures"

DPI = 600
TEXT_BLOCK_IN = 6.18
PRINT_FRACTION = 0.95
PRINT_WIDTH_IN = PRINT_FRACTION * TEXT_BLOCK_IN  # 5.871 in
PRINT_WIDTH_PT = PRINT_WIDTH_IN * 72.0  # 422.712 pt
MIN_FONT = 9.0  # nominal == effective at exact printed width
CARD_PAD = 3.0  # minimum clearance between text bbox and card border (pt)
CANVAS_PAD = 3.0  # minimum clearance between text bbox and figure edge (pt)

# Okabe-Ito colour-blind-safe palette.
BLUE = "#0072B2"
ORANGE = "#E69F00"
GREEN = "#009E73"
VERMILLION = "#D55E00"
PURPLE = "#CC79A7"
SKY = "#56B4E9"
YELLOW = "#F0E442"
INK = "#111111"
MUTED = "#4D4D4D"
GRID = "#D9D9D9"
PAPER = "#FFFFFF"

TINT = {
    BLUE: "#E6F1F8",
    ORANGE: "#FDF2DC",
    GREEN: "#E4F4EF",
    VERMILLION: "#FAE8E1",
    PURPLE: "#F7E9F1",
    SKY: "#E7F5FB",
    YELLOW: "#FFF8D6",
}

# Darker title/heading inks that stay high-contrast on the pale tints.
TEXT_COLOR = {
    BLUE: "#005A8E",
    ORANGE: "#8A5200",
    GREEN: "#006B50",
    VERMILLION: "#9E3D00",
    PURPLE: "#7A3F6B",
    SKY: "#075E78",
}

MONO = "DejaVu Sans Mono"


def set_style() -> None:
    """Apply the paper-wide figure style (no tight-bbox canvas growth)."""
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": MIN_FONT,
            "figure.facecolor": PAPER,
            "axes.facecolor": PAPER,
            "savefig.facecolor": PAPER,
            "savefig.dpi": DPI,
            "savefig.bbox": None,
            "savefig.pad_inches": 0.0,
            "text.color": INK,
            "lines.solid_capstyle": "round",
            "lines.dash_capstyle": "round",
        }
    )


# ---------------------------------------------------------------------------
# Drawing helpers (all coordinates in points; 1 data unit = 1 pt)
# ---------------------------------------------------------------------------


def canvas(width_in: float, height_in: float):
    """Full-bleed axis whose data coordinates are points."""
    fig, ax = plt.subplots(figsize=(width_in, height_in))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    ax.set_xlim(0.0, width_in * 72.0)
    ax.set_ylim(0.0, height_in * 72.0)
    ax.axis("off")
    fig._layout_texts = []  # type: ignore[attr-defined]
    return fig, ax


def card(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    facecolor: str = PAPER,
    edgecolor: str = INK,
    lw: float = 1.4,
    radius: float = 4.0,
    zorder: float = 2,
) -> FancyBboxPatch:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        zorder=zorder,
    )
    ax.add_patch(patch)
    return patch


def card_with_band(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    facecolor: str,
    edgecolor: str,
    band_color: str,
    band_h: float,
    lw: float = 1.6,
    radius: float = 4.0,
    zorder: float = 2,
) -> FancyBboxPatch:
    """Rounded card with a header band clipped to the rounded outline."""
    base = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        facecolor=facecolor,
        edgecolor="none",
        zorder=zorder,
    )
    ax.add_patch(base)
    strip = Rectangle(
        (x, y + h - band_h),
        w,
        band_h,
        facecolor=band_color,
        edgecolor="none",
        zorder=zorder + 0.1,
    )
    strip.set_clip_path(base)
    ax.add_patch(strip)
    outline = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        facecolor="none",
        edgecolor=edgecolor,
        linewidth=lw,
        zorder=zorder + 0.2,
    )
    ax.add_patch(outline)
    return outline


def _register(fig, artist: Text, owner: tuple[float, float, float, float] | None, pad: float) -> Text:
    fig._layout_texts.append((artist, owner, pad))  # type: ignore[attr-defined]
    return artist


def label(
    ax,
    x: float,
    y: float,
    text: str,
    *,
    size: float = 9.2,
    color: str = INK,
    weight: str = "normal",
    ha: str = "center",
    va: str = "center",
    family: str | None = None,
    style: str = "normal",
    linespacing: float = 1.2,
    owner: tuple[float, float, float, float] | None = None,
    pad: float = CARD_PAD,
    zorder: float = 6,
    **kwargs,
) -> Text:
    artist = ax.text(
        x,
        y,
        text,
        fontsize=size,
        color=color,
        fontweight=weight,
        ha=ha,
        va=va,
        family=family,
        fontstyle=style,
        linespacing=linespacing,
        zorder=zorder,
        **kwargs,
    )
    _register(ax.figure, artist, owner, pad)
    return artist


def arrow(
    ax,
    start: tuple[float, float],
    end: tuple[float, float],
    *,
    color: str = MUTED,
    lw: float = 1.3,
    style: str = "-|>",
    scale: float = 8.5,
    linestyle: str = "-",
    zorder: float = 1.5,
) -> None:
    patch = FancyArrowPatch(
        start,
        end,
        arrowstyle=style,
        mutation_scale=scale,
        linewidth=lw,
        color=color,
        linestyle=linestyle,
        shrinkA=0.0,
        shrinkB=0.0,
        zorder=zorder,
    )
    ax.add_patch(patch)


def _collect_texts(fig) -> list[Text]:
    texts: list[Text] = []
    for artist in fig.findobj(Text):
        if not artist.get_visible():
            continue
        if not artist.get_text().strip():
            continue
        texts.append(artist)
    return texts


def inspect_scene(
    fig,
    ax,
    *,
    width_in: float,
    height_in: float,
    declared_min_font: float = MIN_FONT,
) -> float:
    """Assert min font, canvas containment, and card padding with padding."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    inv = ax.transData.inverted()
    width_pt = width_in * 72.0
    height_pt = height_in * 72.0

    def bbox_pt(artist: Text) -> tuple[float, float, float, float]:
        bbox = artist.get_window_extent(renderer)
        (x0, y0), (x1, y1) = inv.transform([[bbox.x0, bbox.y0], [bbox.x1, bbox.y1]])
        return float(x0), float(y0), float(x1), float(y1)

    texts = _collect_texts(fig)
    if not texts:
        raise ValueError("figure contains no text artists")
    observed_min = min(t.get_fontsize() for t in texts)
    if abs(observed_min - declared_min_font) > 0.02:
        raise ValueError(
            f"declared min font {declared_min_font:.2f} pt != observed min "
            f"{observed_min:.2f} pt"
        )
    if observed_min < MIN_FONT - 1e-9:
        raise ValueError(f"observed min font {observed_min:.2f} pt below floor {MIN_FONT}")

    for artist in texts:
        x0, y0, x1, y1 = bbox_pt(artist)
        if (
            x0 < CANVAS_PAD - 1e-6
            or x1 > width_pt - CANVAS_PAD + 1e-6
            or y0 < CANVAS_PAD - 1e-6
            or y1 > height_pt - CANVAS_PAD + 1e-6
        ):
            raise ValueError(
                f"text {artist.get_text()!r} outside canvas with {CANVAS_PAD} pt pad: "
                f"bbox=({x0:.2f}, {y0:.2f}, {x1:.2f}, {y1:.2f}) "
                f"canvas=({width_pt:.2f}, {height_pt:.2f})"
            )

    for artist, owner, pad in fig._layout_texts:  # type: ignore[attr-defined]
        if owner is None:
            continue
        x0, y0, x1, y1 = bbox_pt(artist)
        ox, oy, ow, oh = owner
        if (
            x0 < ox + pad - 1e-6
            or x1 > ox + ow - pad + 1e-6
            or y0 < oy + pad - 1e-6
            or y1 > oy + oh - pad + 1e-6
        ):
            raise ValueError(
                f"text {artist.get_text()!r} outside owner card with {pad} pt pad: "
                f"text bbox=({x0:.2f}, {y0:.2f}, {x1:.2f}, {y1:.2f}) "
                f"owner=({ox:.2f}, {oy:.2f}, {ox + ow:.2f}, {oy + oh:.2f})"
            )
    return observed_min


def save_checked(
    fig,
    ax,
    path: Path,
    *,
    width_in: float,
    height_in: float,
    min_font: float = MIN_FONT,
) -> Path:
    inspect_scene(
        fig,
        ax,
        width_in=width_in,
        height_in=height_in,
        declared_min_font=min_font,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor=PAPER)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Figure 1: design
# ---------------------------------------------------------------------------


def make_design(outdir: Path) -> Path:
    width_in = PRINT_WIDTH_IN
    height_in = 356.0 / 72.0
    fig, ax = canvas(width_in, height_in)
    W, H = width_in * 72.0, height_in * 72.0

    def ty(t: float) -> float:  # top-down coordinate -> points from bottom
        return H - t

    def rect(x: float, top: float, w: float, h: float) -> tuple[float, float, float, float]:
        return (x, ty(top + h), w, h)

    # Frozen prefix ---------------------------------------------------------
    px, pw = 16.0, W - 32.0
    ptop, ph = 4.0, 74.0
    prect = rect(px, ptop, pw, ph)
    card(ax, *prect, facecolor=TINT[BLUE], edgecolor=BLUE, lw=1.8, radius=4.5)
    label(
        ax,
        W / 2,
        ty(15.25),
        "Frozen \u03c4-bench prefix",
        size=12.5,
        weight="bold",
        color=TEXT_COLOR[BLUE],
        owner=prect,
    )
    label(
        ax,
        W / 2,
        ty(31.0),
        "real donor trajectory \u00b7 cut after a tool observation",
        size=9.2,
        color=MUTED,
        owner=prect,
    )

    chips = [
        ("system\npolicy", False),
        ("user\nturn", False),
        ("donor tool\ncall", False),
        ("real tool\nobservation", True),
    ]
    chip_gap = 6.0
    chip_x0 = px + 10.0
    chip_w = (pw - 20.0 - 3.0 * chip_gap) / 4.0
    chip_top, chip_h = 40.5, 34.0
    for i, (text, highlight) in enumerate(chips):
        cx = chip_x0 + i * (chip_w + chip_gap)
        crect = rect(cx, chip_top, chip_w, chip_h)
        card(
            ax,
            *crect,
            facecolor=PAPER,
            edgecolor=ORANGE if highlight else "#9A9A9A",
            lw=1.8 if highlight else 1.1,
            radius=3.0,
            zorder=4,
        )
        label(
            ax,
            cx + chip_w / 2,
            ty(chip_top + chip_h / 2),
            text,
            size=9.2,
            color=INK,
            weight="bold" if highlight else "normal",
            linespacing=1.15,
            owner=crect,
            pad=3.0,
            zorder=7,
        )

    # Arms ------------------------------------------------------------------
    arms = [
        ("V", "verbatim JSON", "anchor", BLUE, PAPER),
        ("s = 0", "faithful prose", "placebo", GREEN, TINT[GREEN]),
        ("s = 1", "non-critical edit", "neg. control", SKY, TINT[SKY]),
        ("s = 2", "critical error", "dose", ORANGE, TINT[ORANGE]),
        ("s = 3", "error + conflict", "compound dose", VERMILLION, TINT[VERMILLION]),
    ]
    arm_margin, arm_gap = 3.0, 2.5
    arm_w = (W - 2.0 * arm_margin - 4.0 * arm_gap) / 5.0
    arm_top, arm_h, band_h = 104.0, 72.0, 22.0
    centers: list[float] = []
    for i, (title, subtitle, role, color, tint) in enumerate(arms):
        ax_x = arm_margin + i * (arm_w + arm_gap)
        arect = rect(ax_x, arm_top, arm_w, arm_h)
        centers.append(ax_x + arm_w / 2.0)
        card_with_band(
            ax,
            *arect,
            facecolor=tint,
            edgecolor=color,
            band_color=color,
            band_h=band_h,
            lw=1.7,
            radius=4.0,
            zorder=2,
        )
        header_ink = PAPER if color is BLUE else INK
        label(
            ax,
            ax_x + arm_w / 2,
            ty(arm_top + band_h / 2),
            title,
            size=11.5,
            weight="bold",
            color=header_ink,
            owner=arect,
            pad=3.5,
            zorder=7,
        )
        label(
            ax,
            ax_x + arm_w / 2,
            ty(140.0),
            subtitle,
            size=9.2,
            color=INK,
            owner=arect,
            pad=3.5,
            zorder=7,
        )
        label(
            ax,
            ax_x + arm_w / 2,
            ty(160.0),
            role,
            size=9.0,
            color=MUTED,
            style="italic",
            owner=arect,
            pad=3.5,
            zorder=7,
        )

    # Fan-out connector bus: prefix bottom -> bus -> arrow into each arm top.
    bus_color = "#7A7A7A"
    fan_bus_t = 91.0
    ax.plot(
        [W / 2.0, W / 2.0],
        [ty(ptop + ph), ty(fan_bus_t)],
        color=bus_color,
        lw=1.3,
        solid_capstyle="butt",
        zorder=1.4,
    )
    ax.plot(
        [centers[0], centers[-1]],
        [ty(fan_bus_t), ty(fan_bus_t)],
        color=bus_color,
        lw=1.3,
        solid_capstyle="butt",
        zorder=1.4,
    )
    for cx in centers:
        arrow(
            ax,
            (cx, ty(fan_bus_t)),
            (cx, ty(arm_top)),
            color=bus_color,
            lw=1.3,
            scale=8.0,
        )

    # Target models ---------------------------------------------------------
    tx, tw = 28.0, W - 56.0
    ttop, th = 202.0, 51.0
    trect = rect(tx, ttop, tw, th)
    card(ax, *trect, facecolor=TINT[PURPLE], edgecolor=PURPLE, lw=1.8, radius=4.5)
    label(
        ax,
        W / 2,
        ty(212.7),
        "Target models \u00b7 greedy decoding (T = 0)",
        size=12.0,
        weight="bold",
        color=TEXT_COLOR[PURPLE],
        owner=trect,
    )
    model_names = [
        "Qwen3.5-9B-AWQ",
        "Ministral-3-8B",
        "Llama-3.1-8B",
    ]
    model_gap = 6.0
    model_x0 = tx + 10.0
    model_w = (tw - 20.0 - 2.0 * model_gap) / 3.0
    model_top, model_h = 223.9, 25.0
    for i, name in enumerate(model_names):
        mx = model_x0 + i * (model_w + model_gap)
        mrect = rect(mx, model_top, model_w, model_h)
        card(
            ax,
            *mrect,
            facecolor=PAPER,
            edgecolor=PURPLE,
            lw=1.1,
            radius=3.0,
            zorder=4,
        )
        label(
            ax,
            mx + model_w / 2,
            ty(model_top + model_h / 2),
            name,
            size=9.4,
            color=INK,
            owner=mrect,
            pad=3.5,
            zorder=7,
        )

    # Collector bus: each arm bottom -> drop line -> collector -> single arrow.
    collect_t = 189.0
    for cx in centers:
        ax.plot(
            [cx, cx],
            [ty(arm_top + arm_h), ty(collect_t)],
            color=bus_color,
            lw=1.3,
            solid_capstyle="butt",
            zorder=1.4,
        )
    ax.plot(
        [centers[0], centers[-1]],
        [ty(collect_t), ty(collect_t)],
        color=bus_color,
        lw=1.3,
        solid_capstyle="butt",
        zorder=1.4,
    )
    arrow(
        ax,
        (W / 2.0, ty(collect_t)),
        (W / 2.0, ty(ttop)),
        color=bus_color,
        lw=1.3,
        scale=8.0,
    )

    # Decision and recovery -------------------------------------------------
    row_top, row_h = 274.0, 48.0
    dec_x, dec_w = 6.0, 238.0
    rec_x = dec_x + dec_w + 18.0
    rec_w = W - 6.0 - rec_x
    dec_rect = rect(dec_x, row_top, dec_w, row_h)
    rec_rect = rect(rec_x, row_top, rec_w, row_h)
    dec_cx = dec_x + dec_w / 2.0
    rec_cx = rec_x + rec_w / 2.0

    # Elbow connector from target bottom centre to decision card top centre.
    elbow_t = 263.5
    ax.plot(
        [W / 2.0, W / 2.0],
        [ty(ttop + th), ty(elbow_t)],
        color="#333333",
        lw=1.6,
        solid_capstyle="butt",
        zorder=1.4,
    )
    ax.plot(
        [dec_cx, W / 2.0],
        [ty(elbow_t), ty(elbow_t)],
        color="#333333",
        lw=1.6,
        solid_capstyle="butt",
        zorder=1.4,
    )
    arrow(
        ax,
        (dec_cx, ty(elbow_t)),
        (dec_cx, ty(row_top)),
        color="#333333",
        lw=1.6,
        scale=8.5,
    )

    card(ax, *dec_rect, facecolor=PAPER, edgecolor=INK, lw=1.6, radius=4.0)
    label(
        ax,
        dec_cx,
        ty(284.1),
        "Next decision",
        size=10.5,
        weight="bold",
        color=INK,
        owner=dec_rect,
    )
    label(
        ax,
        dec_cx,
        ty(298.5),
        "JSON tool call or final answer",
        size=9.2,
        color=INK,
        owner=dec_rect,
    )
    label(
        ax,
        dec_cx,
        ty(312.1),
        "signature compared with the V continuation",
        size=9.2,
        color=MUTED,
        owner=dec_rect,
    )

    card(ax, *rec_rect, facecolor=TINT[ORANGE], edgecolor=ORANGE, lw=1.6, radius=4.0)
    label(
        ax,
        rec_cx,
        ty(284.1),
        "Recovery follow-up",
        size=10.5,
        weight="bold",
        color=INK,
        owner=rec_rect,
    )
    label(
        ax,
        rec_cx,
        ty(298.5),
        "continue H = 4 steps",
        size=9.2,
        color=INK,
        owner=rec_rect,
    )
    label(
        ax,
        rec_cx,
        ty(312.1),
        "persistent on 25%",
        size=9.2,
        color=INK,
        owner=rec_rect,
    )
    arrow(
        ax,
        (dec_x + dec_w, ty(row_top + row_h / 2.0)),
        (rec_x, ty(row_top + row_h / 2.0)),
        color=ORANGE,
        lw=1.5,
        linestyle=(0, (3.0, 2.0)),
        scale=8.0,
    )

    # Footer ----------------------------------------------------------------
    label(
        ax,
        W / 2.0,
        ty(330.5),
        "800 primary (400 + 400) \u00b7 5 arms \u00d7 3 models",
        size=9.0,
        color=INK,
    )
    label(
        ax,
        W / 2.0,
        ty(342.8),
        "planned 34,800 generations \u00b7 executed 21,611 (see text)",
        size=9.0,
        color=MUTED,
    )

    return save_checked(fig, ax, outdir / "fig1.png", width_in=width_in, height_in=height_in)


# ---------------------------------------------------------------------------
# Figure 2: arms (V + severity ladder)
# ---------------------------------------------------------------------------


def make_arms(outdir: Path) -> Path:
    width_in = PRINT_WIDTH_IN
    height_in = 296.0 / 72.0
    fig, ax = canvas(width_in, height_in)
    W, H = width_in * 72.0, height_in * 72.0

    def ty(t: float) -> float:
        return H - t

    def rect(x: float, top: float, w: float, h: float) -> tuple[float, float, float, float]:
        return (x, ty(top + h), w, h)

    label(
        ax,
        W / 2.0,
        ty(11.5),
        "Five arms: V format anchor + s = 0\u20263 severity ladder",
        size=12.5,
        weight="bold",
        color=INK,
    )

    panels = [
        ("V", '{"fare": 420, "status": "ok"}', "verbatim JSON \u00b7 anchor, not in slope", BLUE),
        ("s = 0", "Fare: $420. Status: ok.", "faithful prose \u00b7 placebo", GREEN),
        ("s = 1", "Fare: $420. Aircraft: A321.", "non-critical edit \u00b7 neg. control", SKY),
        ("s = 2", "Fare: $520. Status: ok.", "critical error \u00b7 dose", ORANGE),
        (
            "s = 3",
            "Fare: $520. Status: cancelled; seats open.",
            "error + conflict \u00b7 compound dose",
            VERMILLION,
        ),
    ]

    top0, panel_h, gap = 27.0, 41.0, 6.0
    px, pw = 4.0, W - 8.0
    for i, (title, example, role, color) in enumerate(panels):
        top = top0 + i * (panel_h + gap)
        prect = rect(px, top, pw, panel_h)
        card(ax, *prect, facecolor=TINT[color], edgecolor=color, lw=1.5, radius=4.0)
        label(
            ax,
            px + 28.0,
            ty(top + panel_h / 2.0),
            title,
            size=12.5,
            weight="bold",
            color=TEXT_COLOR[color],
            owner=prect,
            pad=3.5,
        )
        label(
            ax,
            px + 60.0,
            ty(top + 13.1),
            example,
            size=9.2,
            color=INK,
            ha="left",
            family=MONO,
            owner=prect,
            pad=3.5,
        )
        label(
            ax,
            px + 60.0,
            ty(top + 28.15),
            role,
            size=9.0,
            color=MUTED,
            ha="left",
            style="italic",
            owner=prect,
            pad=3.5,
        )

    label(
        ax,
        W / 2.0,
        ty(270.0),
        "severity ladder: ordinal, not interval \u00b7 V is a format anchor, not a level",
        size=9.0,
        color=INK,
        weight="bold",
    )
    label(
        ax,
        W / 2.0,
        ty(285.0),
        "Synthetic example (flight TA100). No real record, no PII; values show the manipulation.",
        size=9.0,
        color=MUTED,
    )

    return save_checked(fig, ax, outdir / "fig2.png", width_in=width_in, height_in=height_in)


# ---------------------------------------------------------------------------
# Figure 3: pipeline
# ---------------------------------------------------------------------------


def make_pipeline(outdir: Path) -> Path:
    width_in = PRINT_WIDTH_IN
    height_in = 309.0 / 72.0
    fig, ax = canvas(width_in, height_in)
    W, H = width_in * 72.0, height_in * 72.0

    def ty(t: float) -> float:
        return H - t

    def rect(x: float, top: float, w: float, h: float) -> tuple[float, float, float, float]:
        return (x, ty(top + h), w, h)

    label(
        ax,
        W / 2.0,
        ty(11.5),
        "Study pipeline and gate sequence",
        size=12.5,
        weight="bold",
        color=INK,
    )

    stages = [
        ("1", "Harvest", "pin \u03c4-bench commit; parse 13,605 post-tool points", BLUE),
        ("2", "Scrub + replay", "PII tools excluded; 99.91% replay on eligible pool", BLUE),
        ("3", "Sample + render", "800 primary + 80 reserve; five arms; s=0 check", BLUE),
        ("4", "Freeze (G0)", "manifest + renderer + prereg hashes; AI audit 40/40", BLUE),
        ("5", "Calibrate (G1)", "60 prefixes \u00d7 3 models; s0-vs-s1 \u226420% (A-004)", ORANGE),
        ("6", "Main run (G2)", "executed 21,611 rows; hard stop 45 GPU-h / 200 GB", ORANGE),
        ("7", "Analyse (G3/G4)", "slope + silent split; KM/RMST; gates as measured", GREEN),
    ]

    top0, card_h, gap = 23.0, 30.0, 6.5
    cx0, cw = 4.0, W - 8.0
    for i, (number, title, desc, color) in enumerate(stages):
        top = top0 + i * (card_h + gap)
        crect = rect(cx0, top, cw, card_h)
        card(ax, *crect, facecolor=TINT[color], edgecolor=color, lw=1.4, radius=3.5)
        label(
            ax,
            cx0 + 14.0,
            ty(top + card_h / 2.0),
            number,
            size=11.5,
            weight="bold",
            color=TEXT_COLOR[color],
            owner=crect,
            pad=3.0,
        )
        label(
            ax,
            cx0 + 28.0,
            ty(top + 9.3),
            title,
            size=10.5,
            weight="bold",
            color=TEXT_COLOR[color],
            ha="left",
            owner=crect,
            pad=3.0,
        )
        label(
            ax,
            cx0 + 28.0,
            ty(top + 21.6),
            desc,
            size=9.0,
            color=INK,
            ha="left",
            owner=crect,
            pad=3.0,
        )
        if i < len(stages) - 1:
            arrow(
                ax,
                (W / 2.0, ty(top + card_h)),
                (W / 2.0, ty(top + card_h + gap)),
                color=MUTED,
                lw=1.4,
                scale=9.0,
            )

    label(
        ax,
        W / 2.0,
        ty(285.0),
        "Sequential gates: G1 starts only after G0 freezes; G2 only after G1 passes.",
        size=9.0,
        color=INK,
        weight="bold",
    )
    label(
        ax,
        W / 2.0,
        ty(299.5),
        "Schematic; counts and hashes live in the G0 report and manifests.",
        size=9.0,
        color=MUTED,
    )

    return save_checked(fig, ax, outdir / "fig3.png", width_in=width_in, height_in=height_in)


# ---------------------------------------------------------------------------
# Figure 4: analysis (explicitly a conceptual schematic, not results)
# ---------------------------------------------------------------------------


def make_analysis(outdir: Path) -> Path:
    width_in = PRINT_WIDTH_IN
    height_in = 151.0 / 72.0
    fig, ax = canvas(width_in, height_in)
    W, H = width_in * 72.0, height_in * 72.0

    def ty(t: float) -> float:
        return H - t

    def rect(x: float, top: float, w: float, h: float) -> tuple[float, float, float, float]:
        return (x, ty(top + h), w, h)

    label(
        ax,
        W / 2.0,
        ty(11.5),
        "Analysis path: from switch indicator to recovery",
        size=12.5,
        weight="bold",
        color=INK,
    )

    boxes = [
        ("1  Switch", ["Y = 1 vs V ref", "flag alone counts"], BLUE),
        ("2  Slope", ["cond. logit;", "mover estimand"], GREEN),
        ("3  Split", ["action / flag /", "silent / other"], ORANGE),
        ("4  Recovery", ["KM + RMST;", "R1 ref match;", "R2 = flag"], VERMILLION),
    ]
    box_gap = 12.0
    box_x0, box_w = 4.0, (W - 8.0 - 3.0 * box_gap) / 4.0
    box_top, box_h, band_h = 25.5, 74.0, 22.0
    for i, (title, body, color) in enumerate(boxes):
        bx = box_x0 + i * (box_w + box_gap)
        brect = rect(bx, box_top, box_w, box_h)
        card_with_band(
            ax,
            *brect,
            facecolor=TINT[color],
            edgecolor=color,
            band_color=color,
            band_h=band_h,
            lw=1.5,
            radius=4.0,
            zorder=2,
        )
        header_ink = PAPER if color is BLUE else INK
        label(
            ax,
            bx + box_w / 2.0,
            ty(box_top + band_h / 2.0),
            title,
            size=10.5,
            weight="bold",
            color=header_ink,
            owner=brect,
            pad=3.5,
            zorder=7,
        )
        label(
            ax,
            bx + box_w / 2.0,
            ty(box_top + band_h + (box_h - band_h) / 2.0),
            "\n".join(body),
            size=9.4,
            color=INK,
            linespacing=1.3,
            owner=brect,
            pad=3.5,
            zorder=7,
        )

    for i in range(len(boxes) - 1):
        left_x = box_x0 + i * (box_w + box_gap) + box_w
        right_x = box_x0 + (i + 1) * (box_w + box_gap)
        y = ty(box_top + box_h / 2.0)
        arrow(ax, (left_x, y), (right_x, y), color=MUTED, lw=1.4, scale=8.0)

    label(
        ax,
        W / 2.0,
        ty(113.4),
        "Conceptual schematic: estimation order for slope, decomposition, and recovery.",
        size=9.0,
        color=MUTED,
    )
    label(
        ax,
        W / 2.0,
        ty(126.8),
        "Not study data.",
        size=9.0,
        color=MUTED,
    )
    label(
        ax,
        W / 2.0,
        ty(141.2),
        "V is the verbatim-observation reference; slope uses the prose arms s = 0\u20263 only.",
        size=9.0,
        color=MUTED,
    )

    return save_checked(fig, ax, outdir / "fig4.png", width_in=width_in, height_in=height_in)


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------


def describe_png(path: Path) -> tuple[int, int, tuple[float, float]]:
    """Return (width, height, dpi) for a PNG, using Pillow."""
    from PIL import Image

    with Image.open(path) as image:
        width, height = image.size
        dpi = image.info.get("dpi", (0.0, 0.0))
    if isinstance(dpi, (int, float)):
        dpi = (float(dpi), float(dpi))
    return width, height, (float(dpi[0]), float(dpi[1]))


def verify(outdir: Path) -> list[Path]:
    # Maps figure file -> smallest nominal font in pt. All schematics are
    # drawn on a 5.871 in (422.712 pt) canvas and saved without tight-bbox
    # expansion, so actual printed width == nominal width and effective pt ==
    # nominal pt, with a 9.0 pt floor.
    contract = {
        "fig1.png": MIN_FONT,
        "fig2.png": MIN_FONT,
        "fig3.png": MIN_FONT,
        "fig4.png": MIN_FONT,
    }
    print(f"{'file':22s} {'width':>7s} {'height':>7s} {'dpi':>12s} {'width_in':>8s} {'eff.pt':>7s}")
    paths = []
    for name, min_font in contract.items():
        path = outdir / name
        if not path.exists():
            raise FileNotFoundError(f"missing figure: {path}")
        width, height, dpi = describe_png(path)
        if min(dpi) < DPI - 0.5:
            raise ValueError(f"{path.name}: expected {DPI} DPI, got {dpi}")
        width_in_actual = width / dpi[0]
        if abs(width_in_actual - PRINT_WIDTH_IN) > 0.02:
            raise ValueError(
                f"{path.name}: actual width {width_in_actual:.3f} in not within 0.02 in "
                f"of printed width {PRINT_WIDTH_IN:.3f} in"
            )
        effective = min_font * (PRINT_WIDTH_IN / width_in_actual)
        if effective < MIN_FONT - 1e-6:
            raise ValueError(
                f"{path.name}: effective font {effective:.2f} pt below {MIN_FONT} pt floor"
            )
        print(
            f"{name:22s} {width:7d} {height:7d}"
            f" {dpi[0]:6.0f} x {dpi[1]:<5.0f} {width_in_actual:8.3f} {effective:7.2f}"
        )
        paths.append(path)
    return paths


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--outdir",
        type=Path,
        default=DEFAULT_OUTDIR,
        help=f"output directory (default: {DEFAULT_OUTDIR})",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="check existing PNGs without redrawing",
    )
    args = parser.parse_args()

    outdir = args.outdir.resolve()
    set_style()

    if not args.verify_only:
        outdir.mkdir(parents=True, exist_ok=True)
        for maker in (make_design, make_pipeline, make_arms, make_analysis):
            path = maker(outdir)
            try:
                shown = path.relative_to(REPO_ROOT)
            except ValueError:
                shown = path
            print(f"wrote {shown}")

    verify(outdir)


if __name__ == "__main__":
    main()
