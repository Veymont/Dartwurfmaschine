"""Abbildungen für die Maturaarbeit nach Kamera/docs/bilder."""
import json
import math
import shutil
from pathlib import Path

import cv2 as cv
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from dartvision.camera import Frame  # noqa: E402
from dartvision.config import load_config  # noqa: E402
from dartvision.detect_dl import OnnxDetector  # noqa: E402
from dartvision.evaluate import load_truth  # noqa: E402
from dartvision.geometry import (REFERENCE_POINTS, SEGMENTS, SEGMENT_WIDTH_DEG, apply_homography,  # noqa: E402
                                 estimate_homography, score_field)
from dartvision.images import read_image, write_image  # noqa: E402
from dartvision.measure import measure  # noqa: E402
from dartvision.overlay import control_image  # noqa: E402
from dartvision.session import Session  # noqa: E402

K = Path(r"C:\Users\mr_st\Dartwurfmaschine\Kamera")
OUT = K / "docs" / "bilder"
SRC = K / "daten/eigene/test_final"
config = load_config()
R = config.radius_mm


def save_jpg(img, path, width=1600):
    if img.shape[1] > width:
        img = cv.resize(img, (width, round(img.shape[0] * width / img.shape[1])), interpolation=cv.INTER_AREA)
    cv.imwrite(str(path), img, [cv.IMWRITE_JPEG_QUALITY, 82])


# 1. Robustheit (Werte aus dem Robustheitstest vom 11.10.2026, Modell v9, 40 Würfe)
rob = [("Original", 40), ("50 % Licht", 39), ("30 % Licht", 35), ("150 % Licht", 40), ("wenig Kontrast", 38),
       ("Schatten", 40), ("Bildrauschen", 31), ("JPEG stark", 35), ("640×360 Pixel", 37), ("5° verdreht", 39),
       ("15° verdreht", 39), ("Scheibe 60 %", 39), ("Scheibe 40 %", 14), ("Bewegung 5 px", 39),
       ("Bewegung 8 px", 34), ("Bewegung 11 px", 0), ("unscharf σ=1", 39), ("unscharf σ=2", 32)]
fig, ax = plt.subplots(figsize=(10, 5))
names, vals = zip(*rob)
colors = ["#2ca02c" if v >= 38 else "#ff7f0e" if v >= 30 else "#d62728" for v in vals]
ax.barh(range(len(vals)), [100 * v / 40 for v in vals], color=colors)
ax.set_yticks(range(len(vals)), names)
ax.invert_yaxis()
ax.set_xlim(0, 105)
ax.set_xlabel("Felder richtig (%) von 40 Würfen")
for i, v in enumerate(vals):
    ax.text(100 * v / 40 + 1, i, f"{v}/40", va="center", fontsize=8)
ax.set_title("Robustheitstest: Bilder des Schlusstests künstlich gestört (Modell v9)")
ax.text(1.0, -0.12, "«Scheibe 60 %»: Bild verkleinert, Doppelring nur noch ca. 60 % so gross. Falsche Treffer auf "
        "leeren Scheiben: in allen Fällen 0 von 5.", transform=ax.transAxes, ha="right", fontsize=8, color="#555")
fig.tight_layout()
fig.savefig(OUT / "robustheit.png", dpi=130)
plt.close(fig)

# 2. Schlusstest: alle Treffer in der Draufsicht, gemessen gegen annotiert
det = OnnxDetector.from_config(config)
ann = json.loads((SRC / "annotationen.json").read_text(encoding="utf-8"))["bilder"]
meta = {}
import csv  # noqa: E402
with (SRC / "aufnahmen.csv").open(encoding="utf-8-sig") as f:
    meta = {r["bild"]: r for r in csv.DictReader(f, delimiter=";")}
pts = []
session = Session(config, directory=Path(__file__).parent / "ausgabe" / "fig_session")
example = None
for p in sorted((SRC / "bilder").glob("*.jpg")):
    e = ann[p.name]
    if not e.get("spitze"):
        continue
    img = read_image(p)
    refs = {k: tuple(v) for k, v in e["punkte"].items() if k in REFERENCE_POINTS}
    t = apply_homography(estimate_homography(refs, ransac_threshold=1.0).image_to_board, [tuple(e["spitze"])])[0]
    m = measure(Frame(img, 0.0, p.name), det, config)
    rec = session.add(m)
    if m.ok:
        pts.append((t, m.tip_board, meta[p.name]["spitze"]))
    if p.name == "0035.jpg":
        example = control_image(img, rec, config, session.reference.position if session.reference else None)
fig, ax = plt.subplots(figsize=(7.5, 7.5))
rings = config.rings
for r in (rings.bull_inner, rings.bull_outer, rings.triple_inner, rings.triple_outer, rings.double_inner, 1.0):
    ax.add_patch(plt.Circle((0, 0), r * R, fill=False, color="#999", lw=0.8))
for i in range(20):
    a = math.radians(90 - SEGMENT_WIDTH_DEG / 2 - i * SEGMENT_WIDTH_DEG)
    ax.plot([rings.bull_outer * R * math.cos(a), R * math.cos(a)], [rings.bull_outer * R * math.sin(a), R * math.sin(a)],
            color="#bbb", lw=0.6)
    c = math.radians(90 - i * SEGMENT_WIDTH_DEG)
    ax.text(1.1 * R * math.cos(c), 1.1 * R * math.sin(c), str(SEGMENTS[i]), ha="center", va="center", fontsize=9)
for t, mpos, color in pts:
    ax.plot([t[0] * R, mpos[0] * R], [t[1] * R, mpos[1] * R], color="#d62728", lw=1)
    ax.plot(t[0] * R, t[1] * R, "o", mfc="white" if color == "weiss" else "black", mec="black", ms=5)
    ax.plot(mpos[0] * R, mpos[1] * R, "x", color="#d62728", ms=5)
ax.set_aspect("equal")
ax.set_xlim(-1.2 * R, 1.2 * R)
ax.set_ylim(-1.2 * R, 1.2 * R)
ax.set_xlabel("x (mm)")
ax.set_ylabel("y (mm)")
ax.set_title("Schlusstest, Modell v9: annotiert (Kreis: weisse bzw. schwarze Spitze)\n"
             "und gemessen (rotes Kreuz); 40 von 40 im richtigen Feld", fontsize=10)
fig.tight_layout()
fig.savefig(OUT / "schlusstest_treffer.png", dpi=130)
plt.close(fig)
errs = [math.dist(t, mp) * R for t, mp, _ in pts]
print(f"RESULT Treffer: {len(pts)}, Median {np.median(errs):.2f} mm, max {max(errs):.2f} mm, "
      f"Feld richtig {sum(score_field(*t, rings).name == score_field(*mp, rings).name for t, mp, _ in pts)}")

# 3. Kontrollbild eines Wurfs, Übersicht der Positionen, beste Position, Durchschnittsscheibe
save_jpg(example, OUT / "kontrollbild_schlusstest.jpg", 2000)
for name in ("kamerapositionen_uebersicht.jpg", "beste_kameraposition.jpg"):
    src = K / "sitzungen" / name
    if src.is_file():
        save_jpg(read_image(src), OUT / name)
if (K / "modelle" / "scheibenvorlage.png").is_file():
    shutil.copy(K / "modelle" / "scheibenvorlage.png", OUT / "durchschnittsscheibe.png")
print("RESULT fertig:", sorted(p.name for p in OUT.iterdir()))
