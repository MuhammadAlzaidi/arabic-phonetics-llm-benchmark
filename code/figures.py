#!/usr/bin/env python3
"""Figures for the report (static PNG, light theme, 200 dpi). Run with the speech venv after score.py."""
import json, os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, os.path.dirname(__file__))
import run, score  # noqa: E402

ROOT = run.ROOT
SC, FIG = os.path.join(ROOT, "scores"), os.path.join(ROOT, "figures")
os.makedirs(FIG, exist_ok=True)
INK, INK2, GRID, SURF = "#191919", "#666666", "#e6e6e6", "#ffffff"
BLUE, BLUE_DARK, REF = "#257de0", "#1757ac", "#666666"
SEQ = LinearSegmentedColormap.from_list("blue", ["#f4f8fd", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.facecolor": SURF, "axes.facecolor": SURF})


def short(m):
    return m.replace("-ft", " (ft)").replace("-", " ", 1)


def save(fig, name):
    fig.savefig(os.path.join(FIG, name), dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_heatmap(T):
    T = T.copy()
    order = T["Composite (mean)"].sort_values(ascending=False).index
    T = T.loc[order]
    fig, ax = plt.subplots(figsize=(11, 3.6))
    im = ax.imshow(T.values.astype(float), cmap=SEQ, vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(T.shape[1]), [c.replace(" (", "\n(").replace("Orthography quiz", "Orthography\nquiz").replace("Phonetic maths", "Phonetic\nmaths").replace("Syllable & morphology", "Syllable &\nmorphology").replace("CVVC materials", "CVVC\nmaterials").replace("Praat script", "Praat\nscript").replace("Speech agent", "Speech\nagent") for c in T.columns], fontsize=8.5)
    ax.set_yticks(range(T.shape[0]), [short(m) for m in T.index])
    for i in range(T.shape[0]):
        for j in range(T.shape[1]):
            v = T.values[i, j]
            ax.text(j, i, "–" if v != v else f"{v:.2f}", ha="center", va="center", fontsize=9,
                    color=SURF if (v == v and v > 0.6) else INK)
    ax.set_xticks(np.arange(-.5, T.shape[1]), minor=True); ax.set_yticks(np.arange(-.5, T.shape[0]), minor=True)
    ax.grid(which="minor", color=SURF, linewidth=2); ax.tick_params(which="minor", length=0); ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01); cb.outline.set_visible(False); cb.ax.tick_params(labelsize=8)
    ax.set_title("Task scores by model (0 = worst, 1 = best)", loc="left", fontsize=12, color=INK, pad=10)
    save(fig, "fig1_task_heatmap.png")


def fig_ci(S):
    panels = [("quiz", "Orthography quiz\n(30 items)"), ("math", "Phonetic maths\n(10 items)"), ("morph", "Syllable & morphology\n(30 judgements)")]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    order = list(S.sort_values("quiz_acc").model)
    y = np.arange(len(order))
    for ax, (k, title) in zip(axes, panels):
        d = S.set_index("model").loc[order]
        acc, lo, hi = d[f"{k}_acc"].values, d[f"{k}_lo"].values, d[f"{k}_hi"].values
        ax.hlines(y, lo, hi, color=BLUE, lw=2, alpha=.45)
        ax.plot(acc, y, "o", color=BLUE, ms=8, mec=SURF, mew=2)
        for yi, a in zip(y, acc):
            ax.annotate(f"{a:.0%}" if a == a else "n/a", (a if a == a else 0, yi), xytext=(0, -13), textcoords="offset points",
                        ha="center", va="top", fontsize=8.5, color=INK)
        ax.set_xlim(-0.06, 1.06); ax.set_ylim(-.7, len(order) - .5); ax.set_title(title, fontsize=10.5, loc="left", color=INK, pad=8)
        ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1)); ax.grid(axis="x", color=GRID, lw=.8); ax.set_axisbelow(True)
        ax.tick_params(length=0)
    axes[0].set_yticks(y, [short(m) for m in order])
    fig.suptitle("Accuracy with 95% Wilson confidence intervals", x=0.01, ha="left", fontsize=12)
    fig.tight_layout()
    save(fig, "fig2_accuracy_ci.png")


def fig_speed(S, T):
    d = S.set_index("model")
    fig, ax = plt.subplots(figsize=(6.8, 4.4))
    x, yv = d["median_s_per_item"], T.loc[d.index, "Composite (mean)"]
    ax.scatter(x, yv, s=90, color=BLUE, edgecolor=SURF, linewidth=2, zorder=3)
    for m in d.index:
        ax.annotate(short(m), (x[m], yv[m]), xytext=(7, -13 if m.startswith("Qwen4") else 5), textcoords="offset points", fontsize=9, color=INK)
    ax.set_xlabel("Median seconds per quiz/maths item (incl. thinking)"); ax.set_ylabel("Composite score (0–1)")
    ax.grid(color=GRID, lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    ax.set_title("Quality vs. response time", loc="left", fontsize=12)
    save(fig, "fig3_quality_vs_time.png")


def fig_boundaries():
    import soundfile as sf
    ref = json.load(open(os.path.join(run.ITEMS, "speech_ref.json"), encoding="utf-8"))
    if os.path.exists(run.WAV):
        y, sr = sf.read(run.WAV)
    else:   # recording not distributed: draw the boundary panel without the waveform
        sr = 1000; y = np.zeros(int(3.5316 * sr))
    t = np.arange(len(y)) / sr
    rows = [("Manual (Pword tier)", [(a, b) for _, a, b in ref["words"]])]
    bl = os.path.join(ROOT, "baseline", "A1R1.TextGrid")
    if os.path.exists(bl):
        tg = score.read_textgrid(bl); rows.append(("WhisperX only (no LLM)", [(a, b) for a, b, l in tg.get("words", []) if l.strip()]))
    for m in run.MODELS:
        p = os.path.join(run.WORK, m, "agent", "words.TextGrid")
        iv = []
        if os.path.exists(p):
            try:
                tg = score.read_textgrid(p); tier = tg.get("words") or (list(tg.values())[0] if tg else [])
                iv = [(a, b) for a, b, l in tier if l.strip()]
            except Exception:
                pass
        rows.append((short(m), iv))
    fig, (a0, a1) = plt.subplots(2, 1, figsize=(11, 1.6 + .42 * len(rows)), gridspec_kw={"height_ratios": [1.2, .42 * len(rows)]}, sharex=True)
    a0.plot(t, y, color=INK2, lw=.4); a0.set_yticks([]); a0.spines["left"].set_visible(False)
    for _, a, b in ref["words"]:
        a0.axvline(a, color=BLUE_DARK, lw=1, alpha=.7); a0.axvline(b, color=BLUE_DARK, lw=1, alpha=.7)
    a0.set_title("Word boundaries for A1R1.wav: manual annotation vs. each model's TextGrid", loc="left", fontsize=12)
    for i, (name, iv) in enumerate(rows):
        yy = len(rows) - 1 - i
        col = BLUE_DARK if i == 0 else BLUE
        for a, b in iv:
            a1.add_patch(plt.Rectangle((a, yy - .32), b - a, .64, facecolor=col, edgecolor=SURF, lw=2, alpha=1 if i == 0 else .75))
        if not iv:
            a1.text(0.05, yy, "no valid TextGrid produced", va="center", fontsize=8.5, color=INK2)
    a1.set_yticks(range(len(rows)), [r[0] for r in rows][::-1]); a1.set_ylim(-.6, len(rows) - .4)
    a1.set_xlim(0, t[-1]); a1.set_xlabel("Time (s)"); a1.tick_params(length=0)
    for _, a, b in ref["words"]:
        a1.axvline(a, color=BLUE_DARK, lw=.8, alpha=.35); a1.axvline(b, color=BLUE_DARK, lw=.8, alpha=.35)
    fig.tight_layout()
    save(fig, "fig4_word_boundaries.png")


def main():
    S = pd.read_csv(os.path.join(SC, "summary.csv"))
    T = pd.read_csv(os.path.join(SC, "task_scores.csv"), index_col=0)
    fig_heatmap(T); fig_ci(S); fig_speed(S, T); fig_boundaries()
    print("figures written:", sorted(os.listdir(FIG)))


if __name__ == "__main__":
    main()
