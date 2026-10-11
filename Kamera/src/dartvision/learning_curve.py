"""Lernkurve: alle Modellversionen mit denselben Testbildern und Einstellungen messen
und als Diagramm zeigen, zusammen mit den Trainingsdaten und der Modellgrösse.

Damit die Versionen vergleichbar sind, laufen alle mit denselben Einstellungen:
ohne Mehrfachauswertung und ohne Feinanpassung, pro Bild zählt die sicherste
Spitze (wie an der Maschine). Auf meinen Testbildern ist die Kennzahl der Anteil
richtiger Felder, auf den DeepDarts-Testbildern die Punktzahl im Bild (PCS).
"""

from __future__ import annotations

import csv
from pathlib import Path

import yaml

from .config import PROJECT_ROOT, load_config

VERSIONS_FILE = PROJECT_ROOT / "config" / "modellversionen.yaml"
RESULTS_FILE = PROJECT_ROOT / "docs" / "lernkurve.csv"
CHART_FILE = PROJECT_ROOT / "docs" / "bilder" / "lernkurve.png"
DEEPDARTS_TEST = PROJECT_ROOT / "datensaetze" / "deepdarts" / "test_d1.txt"
DEEPDARTS_COUNT = 500


def load_versions(path: Path = VERSIONS_FILE) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _images(folders) -> list[Path]:
    from .camera import IMAGE_SUFFIXES

    folders = folders if isinstance(folders, list) else [folders]
    return [f for d in folders for f in sorted((PROJECT_ROOT / d).iterdir()) if f.suffix.lower() in IMAGE_SUFFIXES]


def measure_versions(data: dict, progress=print) -> list[dict]:
    """Misst alle Versionen. Gibt pro Version und Test eine Zeile zurück."""
    import numpy as np

    from .detect_dl import OnnxDetector
    from .evaluate import evaluate

    rows = []
    deepdarts = []
    if DEEPDARTS_TEST.is_file():
        lines = [Path(s) for s in DEEPDARTS_TEST.read_text(encoding="utf-8").split("\n") if s.strip()]
        idx = np.random.default_rng(0).choice(len(lines), min(DEEPDARTS_COUNT, len(lines)), replace=False)
        deepdarts = [lines[i] for i in sorted(idx)]
    for v in data["versionen"]:
        config = load_config(overrides={"model": {"path": v["datei"], "tta": 1},
                                        "detection": {"refine": False}})
        seen = set(v.get("gesehen", []))
        base = {"version": v["name"], "datum": str(v["datum"]), "groesse": v["groesse"],
                "eigene_handy": v["eigene_handy"], "eigene_webcam": v["eigene_webcam"]}
        detector = OnnxDetector.from_config(config)
        for test in data["tests"]:
            m = evaluate(detector, _images(test["ordner"]), config).machine_summary()
            folders = test["ordner"] if isinstance(test["ordner"], list) else [test["ordner"]]
            rows.append({**base, "test": test["name"], "wert_prozent": round(m["feld_richtig_prozent"], 1),
                         "median_mm": round(m["fehler_median_mm"], 2), "wuerfe": m["wuerfe"],
                         "gesehen": any(Path(f).parts[2] in seen for f in folders)})
            progress(f"  {v['name']} {test['name']}: Felder richtig {m['feld_richtig_prozent']:.0f} %")
        if deepdarts:
            detector2 = OnnxDetector.from_config(config, two_pass=False)
            s = evaluate(detector2, deepdarts, config).summary()
            rows.append({**base, "test": "DeepDarts D1 (PCS)", "wert_prozent": round(s["pcs_prozent"], 1),
                         "median_mm": round(s["spitzen_fehler_mm_median"], 2), "wuerfe": s["bilder"],
                         "gesehen": False})
            progress(f"  {v['name']} DeepDarts D1: PCS {s['pcs_prozent']:.1f} %")
    return rows


def save_results(rows: list[dict], path: Path = RESULTS_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";")
        w.writeheader()
        w.writerows(rows)


def load_results(path: Path = RESULTS_FILE) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def plot(rows: list[dict], path: Path = CHART_FILE) -> Path:
    """Zeichnet die Lernkurve: oben die Ergebnisse, unten die Trainingsdaten."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as e:
        raise RuntimeError("Für das Diagramm braucht es matplotlib (in den Trainingspaketen: "
                           "uv sync --all-groups).") from e

    versions = list(dict.fromkeys(r["version"] for r in rows))
    first = {r["version"]: r for r in rows}
    x = range(len(versions))
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(10, 7.5), sharex=True,
                                      gridspec_kw={"height_ratios": [3, 2]})
    styles = {"Schlusstest (test_final)": ("#d62728", "D"), "Runde 3 von links": ("#1f77b4", "o"), "Test von vorne": ("#2ca02c", "s"),
              "DeepDarts D1 (PCS)": ("#7f7f7f", "^")}
    for test, (color, marker) in styles.items():
        pts = [(i, float(r["wert_prozent"]), str(r["gesehen"]) == "True")
               for i, v in enumerate(versions) for r in rows if r["version"] == v and r["test"] == test]
        if not pts:
            continue
        fair = [p for p in pts if not p[2]]
        top.plot([p[0] for p in fair], [p[1] for p in fair], color=color, marker=marker, label=test)
        for i, val, seen in pts:
            if seen:   # beim Training gesehen: zählt nicht, deshalb hohl und gestrichelt angehängt
                prev = max((p for p in fair if p[0] < i), default=None, key=lambda p: p[0])
                if prev:
                    top.plot([prev[0], i], [prev[1], val], color=color, linestyle=":", alpha=0.6)
                top.plot(i, val, marker=marker, color="white", markeredgecolor=color, markersize=9)
                top.annotate("trainiert,\nzählt nicht", (i, val), textcoords="offset points", xytext=(-62, -24),
                             fontsize=8, color=color)
    top.set_ylabel("richtig (%)")
    top.set_ylim(0, 102)
    top.grid(alpha=0.3)
    top.legend(loc="lower right")
    top.set_title("Lernkurve der Kamera-KI: Felder richtig (meine Testbilder) und Punktzahl richtig (DeepDarts)")

    handy = [int(first[v]["eigene_handy"]) for v in versions]
    webcam = [int(first[v]["eigene_webcam"]) for v in versions]
    bottom.bar(x, handy, color="#c7c7c7", label="Handyfotos")
    bottom.bar(x, webcam, bottom=handy, color="#ff7f0e", label="Webcam-Bilder")
    for i, v in enumerate(versions):
        total = handy[i] + webcam[i]
        size = "klein (n)" if first[v]["groesse"] == "n" else "gross (x)"
        bottom.annotate(f"{total}\n{size}", (i, total), textcoords="offset points", xytext=(0, 3),
                        ha="center", fontsize=8)
    bottom.set_ylabel("eigene Trainingsbilder")
    bottom.set_ylim(0, max(h + w for h, w in zip(handy, webcam)) * 1.35 + 1)
    bottom.legend(loc="upper left")
    bottom.set_xticks(list(x), [f"{v}\n{first[v]['datum'][5:]}" for v in versions])
    bottom.text(1.0, -0.32, "Alle Versionen zusätzlich mit 12'830 DeepDarts-Bildern. Gleiche Einstellungen für alle: "
                "ohne Mehrfachauswertung, ohne Feinanpassung.", transform=bottom.transAxes, ha="right",
                fontsize=8, color="#555555")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path
