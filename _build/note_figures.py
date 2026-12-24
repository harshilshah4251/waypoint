"""Figures for the three notes. Same palette as the course notebooks."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "content" / "notes" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
for ttf in (ROOT / "content" / "_work" / "fonts").glob("*.ttf"):
    font_manager.fontManager.addfont(str(ttf))
TEXT = "#201f20"
INK, MID, LIGHT, GRID, ACCENT = "#2e5bff", "#f76707", "#0ca678", "#e0e0df", "#e64980"
plt.rcParams.update({
    "font.family": "Host Grotesk", "font.size": 12, "axes.edgecolor": TEXT, "axes.labelcolor": TEXT,
    "xtick.color": TEXT, "ytick.color": TEXT, "text.color": TEXT, "axes.grid": True, "grid.color": GRID,
    "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white",
    "axes.prop_cycle": matplotlib.cycler(color=[INK, MID, LIGHT, "#7048e8"]),
})


def save(fig, name):
    fig.savefig(OUT / name, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# 1. atan versus atan2 for goals in all four quadrants.
pts = [(1, 2), (-1, 1), (-1, -2), (2, -1)]
fig, ax = plt.subplots(figsize=(6, 4.5))
ax.axhline(0, color="#9a9a99", lw=1); ax.axvline(0, color="#9a9a99", lw=1)
for x, y in pts:
    a2 = np.arctan2(y, x)
    a1 = np.arctan(y / x)
    ax.annotate("", xy=(np.cos(a2) * 2, np.sin(a2) * 2), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=2))
    ax.annotate("", xy=(np.cos(a1) * 1.4, np.sin(a1) * 1.4), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", color=MID, lw=1.6, ls="--"))
    ax.plot(x, y, "o", color=ACCENT, ms=8)
    ax.text(x + 0.12, y + 0.12, f"({x}, {y})", fontsize=11)
ax.plot([], [], color=INK, lw=2, label="atan2(y, x): points at the goal")
ax.plot([], [], color=MID, lw=1.6, ls="--", label="atan(y / x): half the circle only")
ax.set_xlim(-2.6, 2.9); ax.set_ylim(-2.6, 2.6); ax.set_aspect("equal")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), frameon=False, fontsize=10)
save(fig, "atan2.png")

# 2. Rotating around a pivot: rotate directly (wrong) versus shift, turn, shift back.
def rot(t):
    return np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
pivot, p = np.array([1.0, 1.0]), np.array([3.0, 1.0])
t = np.pi / 2
wrong = rot(t) @ p
right = rot(t) @ (p - pivot) + pivot
fig, ax = plt.subplots(figsize=(6, 4.5))
th = np.linspace(0, t, 50)
ax.plot(pivot[0] + 2 * np.cos(th), pivot[1] + 2 * np.sin(th), color=INK, lw=2)
r0 = np.hypot(*p)
a0 = np.arctan2(p[1], p[0])
ax.plot(r0 * np.cos(a0 + th), r0 * np.sin(a0 + th), color=MID, lw=1.6, ls="--")
ax.plot(*pivot, "s", color=LIGHT, ms=8); ax.text(pivot[0] + 0.12, pivot[1] - 0.32, "pivot (1, 1)")
ax.plot(*p, "o", color=TEXT, ms=8); ax.text(p[0] + 0.1, p[1] - 0.35, "start (3, 1)")
ax.plot(*right, "o", color=ACCENT, ms=9); ax.text(right[0] + 0.15, right[1] + 0.05, "shift, turn, shift back (1, 3)")
ax.plot(*wrong, "o", color=MID, ms=9, mfc="white", mew=2); ax.text(wrong[0] - 0.2, wrong[1] + 0.25, "turn only (-1, 3)")
ax.plot(0, 0, "+", color=TEXT, ms=10); ax.text(0.1, -0.35, "origin")
ax.set_xlim(-1.8, 4.8); ax.set_ylim(-0.8, 3.9); ax.set_aspect("equal")
save(fig, "pivot.png")

# 3. Std of the average versus N: the 1 / sqrt(N) rule against a simulation.
rng = np.random.default_rng(1)
sigma = 2.0
ns = np.array([1, 2, 4, 8, 16, 32, 64, 128])
sim = [rng.normal(0, sigma, (4000, n)).mean(axis=1).std() for n in ns]
fig, ax = plt.subplots(figsize=(6, 4.5))
ax.plot(ns, sigma / np.sqrt(ns), color=INK, lw=2, label="rule: 2 / sqrt(N)")
ax.plot(ns, sim, "o", color=ACCENT, ms=7, label="4000 simulated averages")
ax.set_xscale("log", base=2); ax.set_yscale("log", base=2)
ax.set_xticks(ns); ax.set_xticklabels([str(n) for n in ns])
ax.set_yticks([2, 1, 0.5, 0.25]); ax.set_yticklabels(["2", "1", "0.5", "0.25"])
ax.set_xlabel("N readings averaged"); ax.set_ylabel("std of the average")
ax.legend(frameon=False)
save(fig, "sqrt-n.png")
print("ok", sorted(x.name for x in OUT.iterdir()), [round(s, 3) for s in sim])
