"""Picture of the certified NAND with computed inputs (compose_nand.build(3, 3, 1.7)):
left the layout, right the six-step clock, below the state of every island for a = 1, b = 0
after each field step of the last cycle.  python draw_nand.py nand.png"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch
from compose_nand import build

COL = {"A": "#1f77b4", "B": "#d62728", "C": "#2ca02c"}
ANG = {"A": 0, "B": 60, "C": 120}


def main(out):
    c = build(3, 3, 1.7); c.finish(cycles=8); c.run_certified()
    fig = plt.figure(figsize=(13, 9.6))
    ax = fig.add_axes([0.03, 0.30, 0.55, 0.62])
    # layout: islands as ellipses along their axis, arrows from input to reader
    for k, nm in enumerate(c.nm):
        x, y = c.pos[k]
        frozen = c.fn[k] is None
        e = Ellipse((x, y), 0.75, 0.27, angle=ANG[c.lat[k]], facecolor="white" if frozen else COL[c.lat[k]],
                    edgecolor=COL[c.lat[k]], lw=2, alpha=0.9)
        ax.add_patch(e)
        lab = nm if nm in ("g", "a", "b") or frozen else ""
        if nm == "g":
            lab = "NAND"
        if frozen:
            lab = "Quelle " + c.copy.get(nm, nm)
        if lab:
            ax.annotate(lab, (x, y), xytext=(0, 13), textcoords="offset points", ha="center", fontsize=10,
                        fontweight="bold" if nm == "g" else None)
        for src in c.ins[k]:
            j = c.idx[src]
            neg = c.fn[k] is not None and c.fn[k](*([0] * len(c.ins[k]))) == 1 and len(c.ins[k]) == 1
            ax.add_patch(FancyArrowPatch(c.pos[j], c.pos[k], arrowstyle="-|>", mutation_scale=12,
                                         shrinkA=12, shrinkB=12, color="black" if not neg else "#888888",
                                         linestyle="-" if not neg else "--", lw=1))
    P = np.array(c.pos)
    ax.set_xlim(P[:, 0].min() - 1, P[:, 0].max() + 1); ax.set_ylim(P[:, 1].min() - 1, P[:, 1].max() + 1)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title("NAND mit berechneten Eingängen, Verzweigung auf zwei Ausgänge\n"
                 "15 Inseln; voll = berechnet, hohl = eingefrorene Quelle; "
                 "Pfeil = liest (gestrichelt: als NOT)", fontsize=11)
    for cl, a in ANG.items():
        ax.plot([], [], color=COL[cl], lw=6, label=f"Sorte {cl} ({a}°)")
    ax.legend(loc="lower left", fontsize=9)

    # clock
    ax2 = fig.add_axes([0.62, 0.30, 0.36, 0.62]); ax2.set_axis_off()
    ax2.set_title("Ein Takt = sechs Feldschritte", fontsize=11)
    names = {"A": "A", "B": "B", "C": "C"}
    for t, (lat, h) in enumerate(c.steps[:6]):
        y = 0.9 - t * 0.15
        u = c.AX[lat] * (1 if h > 0 else -1)
        ax2.annotate("", xy=(0.12 + 0.08 * u[0], y + 0.08 * u[1] * 0.75), xytext=(0.12, y),
                     arrowprops=dict(arrowstyle="-|>", color=COL[lat], lw=3 if h < 0 else 2))
        txt = (f"Reset {names[lat]}: alle {lat}-Inseln auf 0" if h < 0 else
               f"Rechnen {names[lat]}: {lat} liest seinen Vorgänger")
        ax2.text(0.25, y, f"{t + 1}. {txt}\n    Feld {abs(h):.1f} entlang {lat}, die anderen sehen die Hälfte",
                 va="center", fontsize=9.5)
    ax2.text(0.02, 0.0, "Reihenfolge A → B → C → A: wenn eine Sorte rechnet,\n"
             "ist ihr Nachfolger gerade zurückgesetzt. Keine Rückwirkung,\nkein Gedächtnis.",
             fontsize=9.5, style="italic")
    ax2.set_xlim(0, 1); ax2.set_ylim(-0.05, 1)

    # state table for a=1, b=0 over the last cycle
    ax3 = fig.add_axes([0.16, 0.02, 0.66, 0.23]); ax3.set_axis_off()
    order = ["a", "b", "g", "o1_0", "o2_0"]
    tr = c.simulate({"a": 1, "b": 0})
    T = len(c.steps)
    rows = []
    for t in range(T - 6, T):
        rows.append([int(tr[t][c.idx[nm]]) for nm in order])
    cell = [[str(v) for v in r] for r in rows]
    lab = [("Reset " if h < 0 else "Rechnen ") + lat for lat, h in c.steps[T - 6:T]]
    tab = ax3.table(cellText=cell, rowLabels=lab, colLabels=["Eingang a", "Eingang b", "NAND", "Ausgang 1 (NOT)", "Ausgang 2 (NOT)"],
                    loc="center", cellLoc="center")
    tab.auto_set_font_size(False); tab.set_fontsize(10); tab.scale(1, 1.3)
    for (r, col), cl in tab.get_celld().items():
        if r > 0 and col >= 0 and cell[r - 1][col] == "1":
            cl.set_facecolor("#ffe08a")
    ax3.set_title(f"Zustand jeder berechneten Insel im letzten Takt, Eingabe a = 1, b = 0 (NAND = 1). "
                  f"Zertifizierter Sicherheitsabstand {min(c.per_island.values()):+.3f}", fontsize=10)
    fig.savefig(out, dpi=110)


if __name__ == "__main__":
    main(sys.argv[1])
