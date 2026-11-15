"""Auswertung einer Sitzung: fertige Grafiken und Kennzahlen für die Arbeit.

Liest `wuerfe.csv`, `modell.json` und (falls vorhanden) `streuung.json` und
`kontrollen.csv` aus einem Sitzungsordner und schreibt in den Unterordner
`auswertung/`:

- `lernkurve.png`: Abstand zum Ziel für jeden Wurf, farbig nach Phase.
  Zeigt, wie schnell die Maschine lernt.
- `trefferbild.png`: alle Treffer auf der Scheibe, Ziele als Kreuze, beim
  Zielen Mittelpunkt und Streukreis (2 σ).
- `modell.png`: was die Physik vorhergesagt hat und was die Maschine gelernt
  hat (mm pro Grad).
- `streuung.png`: Treffer des Streuungstests mit Streuellipse (nur nach einem
  Streuungstest).
- `zusammenfassung.txt`: die wichtigsten Zahlen.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

# Ringe des Toledo-301 relativ zur Doppelring-Aussenkante (gemessen vom Kamerateil, 5.10.2026)
RINGS = (1.0, 0.951, 0.617, 0.577, 0.092, 0.037)
RADIUS_MM = 170.0
PHASE_COLORS = {"Streuungstest": "#888780", "Referenzschuss": "#D85A30", "Probeschuss": "#7F77DD",
                "Zielen": "#1D9E75"}


def _num(value: str) -> float | None:
    return float(value) if value not in ("", None) else None


def read_throws(session: Path) -> list[dict]:
    with open(session / "wuerfe.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    for r in rows:
        for key in ("x_mm", "y_mm", "ziel_x_mm", "ziel_y_mm", "abweichung_x_mm", "abweichung_y_mm",
                    "pan_grad", "tilt_grad", "vorhersage_x_mm", "vorhersage_y_mm"):
            r[key] = _num(r.get(key, ""))
        r["phase_kurz"] = next((p for p in PHASE_COLORS if r.get("phase", "").startswith(p)), "Zielen")
        r["ok"] = r.get("status") == "ok"
        r["distance"] = (math.hypot(r["abweichung_x_mm"], r["abweichung_y_mm"])
                         if r["abweichung_x_mm"] is not None else None)
    return rows


def _board(ax) -> None:
    import matplotlib.patches as patches

    for r in RINGS:
        ax.add_patch(patches.Circle((0, 0), r * RADIUS_MM, fill=False, color="#B4B2A9", linewidth=0.8))
    for k in range(20):
        a = math.radians(99 - 18 * k)
        ax.plot([RINGS[4] * RADIUS_MM * math.cos(a), RADIUS_MM * math.cos(a)],
                [RINGS[4] * RADIUS_MM * math.sin(a), RADIUS_MM * math.sin(a)], color="#D3D1C7", linewidth=0.6)
    ax.set_aspect("equal")
    ax.set_xlim(-200, 200)
    ax.set_ylim(-200, 200)
    ax.set_xlabel("x (mm)")
    ax.set_ylabel("y (mm)")


def make_report(session: Path, out: Path | None = None, with_images: bool = False) -> list[str]:
    """Erstellt Grafiken, Kennzahlen und INFO.md im Ergebnisordner und gibt die Zusammenfassung zurück.

    out: Ergebnisordner, Standard Steuerung/ergebnisse/<Sitzungsname> (kommt ins Repository).
    with_images: auch die Kontrollbilder der Kamera mitkopieren (grösser).
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if out is None:
        from .config import CONTROL_ROOT
        out = CONTROL_ROOT / "ergebnisse" / session.name
    out.mkdir(parents=True, exist_ok=True)
    rows = read_throws(session)
    model = json.loads((session / "modell.json").read_text(encoding="utf-8")) if (session / "modell.json").exists() \
        else {}
    sigma = model.get("streuung_mm")
    measured = [r for r in rows if r["ok"]]
    aimed = [r for r in measured if r["phase_kurz"] == "Zielen" and r.get("ausreisser") != "ja"]

    # Lernkurve
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for phase, color in PHASE_COLORS.items():
        pts = [(int(r["wurf"]), r["distance"]) for r in measured if r["phase_kurz"] == phase and r["distance"] is not None]
        if pts:
            ax.plot(*zip(*pts), "o", color=color, label=phase, markersize=7)
    outliers = [(int(r["wurf"]), r["distance"]) for r in measured if r.get("ausreisser") == "ja"]
    if outliers:
        ax.plot(*zip(*outliers), "x", color="#E24B4A", markersize=10, label="Ausreisser")
    missed = [int(r["wurf"]) for r in rows if not r["ok"]]
    for w in missed:
        ax.axvline(w, color="#E24B4A", alpha=0.15)
    if sigma:
        ax.axhline(sigma * math.sqrt(math.pi / 2), color="gray", linestyle="--", linewidth=1,
                   label="nur Streuung (Mittel)")
    ax.set_xlabel("Wurf")
    ax.set_ylabel("Abstand zum Ziel (mm)")
    ax.set_title("Lernkurve: Abstand zum Ziel pro Wurf" + (" (rot hinterlegt: nicht erkannt)" if missed else ""))
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "lernkurve.png", dpi=150)
    plt.close(fig)

    # Trefferbild
    fig, ax = plt.subplots(figsize=(7, 7))
    _board(ax)
    for phase, color in PHASE_COLORS.items():
        pts = [(r["x_mm"], r["y_mm"]) for r in measured if r["phase_kurz"] == phase]
        if pts:
            ax.plot(*zip(*pts), "o", color=color, label=phase, markersize=6, alpha=0.85)
    targets = {(r["ziel_x_mm"], r["ziel_y_mm"]) for r in rows if r["ziel_x_mm"] is not None}
    for tx, ty in targets:
        ax.plot(tx, ty, "+", color="black", markersize=14, markeredgewidth=1.5)
    if len(aimed) >= 2 and sigma:
        dev = np.array([[r["abweichung_x_mm"], r["abweichung_y_mm"]] for r in aimed])
        mean = dev.mean(axis=0)
        import matplotlib.patches as patches
        tx, ty = aimed[-1]["ziel_x_mm"], aimed[-1]["ziel_y_mm"]
        ax.add_patch(patches.Circle((tx + mean[0], ty + mean[1]), 2 * sigma, fill=False, color="#1D9E75",
                                    linestyle="--", label="Streukreis 2 σ (ca. 86 %)"))
    ax.set_title("Trefferbild (+ = Ziele)")
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "trefferbild.png", dpi=150)
    plt.close(fig)

    # Modell: Physik gegen gelernt
    lines = [f"Sitzung: {session.name}", f"Würfe: {len(rows)}, gemessen: {len(measured)}, nicht erkannt: {len(missed)}"]
    if "A_mm_pro_grad" in model:
        a, p = np.array(model["A_mm_pro_grad"]), np.array(model["A_physik"])
        labels = ["Pan → seitlich", "Tilt → seitlich", "Pan → Höhe", "Tilt → Höhe"]
        fig, ax = plt.subplots(figsize=(8, 4))
        x = np.arange(4)
        ax.bar(x - 0.2, p.ravel(), 0.4, label="Physik (Startwert)", color="#B4B2A9")
        ax.bar(x + 0.2, a.ravel(), 0.4, label="gelernt", color="#1D9E75")
        ax.set_xticks(x, labels)
        ax.axhline(0, color="black", linewidth=0.6)
        ax.set_ylabel("mm pro Grad")
        ax.set_title("Wie stark ein Grad den Treffer verschiebt: Physik und Messung")
        ax.legend()
        ax.grid(axis="y", alpha=0.3)
        fig.tight_layout()
        fig.savefig(out / "modell.png", dpi=150)
        plt.close(fig)
        lines += [f"Pan seitlich: Physik {p[0, 0]:+.1f}, gelernt {a[0, 0]:+.1f} mm/Grad",
                  f"Tilt Höhe: Physik {p[1, 1]:+.1f}, gelernt {a[1, 1]:+.1f} mm/Grad",
                  f"Kopplungen gelernt: {a[0, 1]:+.1f} und {a[1, 0]:+.1f} mm/Grad"]
    if sigma:
        lines.append(f"Streuung: {sigma:.1f} mm pro Richtung")
    if aimed:
        d = [r["distance"] for r in aimed]
        lines += [f"Beim Zielen: {len(aimed)} Würfe, mittlerer Abstand {np.mean(d):.1f} mm, "
                  f"bester {min(d):.1f} mm"]

    # Streuungstest
    scatter_file = session / "streuung.json"
    if scatter_file.exists():
        s = json.loads(scatter_file.read_text(encoding="utf-8"))
        hits = np.array(s["treffer_mm"])
        fig, ax = plt.subplots(figsize=(6, 6))
        ax.plot(hits[:, 0], hits[:, 1], "o", color="#888780")
        mx, my = s["mittelpunkt_mm"]
        import matplotlib.patches as patches
        for k, alpha in ((1, 0.5), (2, 0.25)):
            ax.add_patch(patches.Ellipse((mx, my), 2 * k * s["sigma_x_mm"], 2 * k * s["sigma_y_mm"], fill=False,
                                         color="#D85A30", alpha=alpha + 0.3, label=f"{k} σ"))
        ax.plot(mx, my, "+", color="#D85A30", markersize=14)
        ax.set_aspect("equal")
        ax.set_title(f"Streuungstest: {s['wuerfe']} Würfe, σx = {s['sigma_x_mm']:.1f} mm, "
                     f"σy = {s['sigma_y_mm']:.1f} mm")
        ax.set_xlabel("x (mm)")
        ax.set_ylabel("y (mm)")
        ax.grid(alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(out / "streuung.png", dpi=150)
        plt.close(fig)
        lines.append(f"Streuungstest: {s['wuerfe']} Würfe, σx = {s['sigma_x_mm']:.1f} mm, "
                     f"σy = {s['sigma_y_mm']:.1f} mm")

    checks = session / "kontrollen.csv"
    if checks.exists():
        with open(checks, encoding="utf-8-sig", newline="") as f:
            rows_c = [r for r in csv.DictReader(f, delimiter=";") if r["abweichung_schritte"] != ""]
        if rows_c:
            worst = max(rows_c, key=lambda r: abs(int(r["abweichung_schritte"])))
            lines.append(f"Schrittverlust-Wächter: {len(rows_c)} Kontrollen, grösste Abweichung "
                         f"{worst['abweichung_schritte']} Schritte ({worst['achse']})")

    (out / "zusammenfassung.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    import shutil

    for name in ("wuerfe.csv", "modell.json", "streuung.json", "kontrollen.csv", "sitzung.json", "fenster.png"):
        if (session / name).exists() and session != out:
            shutil.copy2(session / name, out / name)
    if with_images and (session / "kamera" / "bilder").exists():
        shutil.copytree(session / "kamera" / "bilder", out / "kontrollbilder", dirs_exist_ok=True)
    write_info(session, out, lines)
    return lines


FILES = {
    "lernkurve.png": "Abstand zum Ziel für jeden Wurf, farbig nach Phase (rot hinterlegt: Dart nicht erkannt)",
    "trefferbild.png": "alle Treffer auf der Scheibe, + = Ziele, gestrichelt der Streukreis beim Zielen",
    "modell.png": "wie viele mm ein Grad bewirkt: Startwert aus der Physik gegen das, was die Maschine gelernt hat",
    "streuung.png": "Streuungstest: Treffer bei immer gleicher Einstellung mit Streuellipse (1 σ und 2 σ)",
    "fenster.png": "Bildschirmfoto des Steuerungsfensters am Ende der Sitzung",
    "zusammenfassung.txt": "die wichtigsten Zahlen als Text",
    "wuerfe.csv": "alle Würfe: Winkel, Treffer, Ziel, Abweichung, Vorhersage, Korrektur (Semikolon, Excel)",
    "modell.json": "das gelernte Modell (A, c, Streuung) und die Physik-Startwerte",
    "streuung.json": "Ergebnis des Streuungstests",
    "kontrollen.csv": "Schrittverlust-Wächter: um wie viele Schritte der Zähler danebenlag",
    "sitzung.json": "Herkunft: Zeit, Modus, Programmversion, Einstellungen (bei Simulation: simulierte Maschine)",
    "kontrollbilder/": "Kontrollbilder der Kamera (Raster über dem Kamerabild und Draufsicht) pro Wurf",
}


def write_info(session: Path, out: Path, lines: list[str]) -> None:
    """INFO.md: woher die Ergebnisse stammen (echt oder Simulation, Einstellungen, Programmversion)."""
    info_file = session / "sitzung.json"
    info = json.loads(info_file.read_text(encoding="utf-8")) if info_file.exists() else {}
    mode = info.get("modus", "unbekannt")
    simulated = mode == "simulation" or "simulation" in session.name
    text = [f"# Ergebnisse der Sitzung {session.name}", ""]
    if simulated:
        text += ["> **SIMULATION, keine echten Würfe.** Arduino und Würfe hat der Computer simuliert. Die",
                 "> simulierte Maschine ist absichtlich anders eingestellt als die Physik-Schätzung der",
                 "> Steuerung (siehe unten), damit man sieht, wie die Steuerung lernt. Die Zahlen zeigen",
                 "> also, ob die Rechnung funktioniert, nicht wie genau die echte Maschine ist.", ""]
    else:
        text += [f"**Art:** {info.get('beschreibung', 'echte Würfe (keine Angaben zur Herkunft gespeichert)')}", ""]
    prog = info.get("programm", {})
    text += [f"- **Aufgenommen:** {info.get('zeit', '?')}",
             f"- **Programmversion:** Commit `{prog.get('commit', '?')}` (Branch `{prog.get('branch', '?')}`)"
             + (" mit ungespeicherten Änderungen" if prog.get("ungespeicherte_aenderungen") else ""),
             f"- **Befehl:** `{info.get('befehl', '?')}`"]
    settings = info.get("einstellungen", {})
    aim = settings.get("zielen", {})
    if aim:
        text.append(f"- **Einstellungen:** Streuung angenommen {aim.get('scatter_guess_mm')} mm, "
                    f"Nachstellen mit g = max(1/n, {aim.get('min_gain')}), Probeziele {aim.get('probe_targets_mm')}, "
                    f"Startwerte aus der Physik mit {aim.get('speed_m_s')} m/s und {aim.get('distance_m')} m")
    place = info.get("aufstellung")
    if place:
        text.append(f"- **Aufstellung ({place['quelle']}):** Boden bis Unterseite Basis "
                    f"{place['boden_bis_basis_m'] * 100:.1f} cm, Dartspitze bis Scheibe "
                    f"{place['dartspitze_bis_scheibe_m'] * 100:.1f} cm, Bullmitte "
                    f"{place['bullmitte_ueber_boden_m'] * 100:.1f} cm über Boden → Bull "
                    f"{place['bull_ueber_dartspitze_m'] * 100:.1f} cm über der Dartspitze "
                    f"(bei Tilt {place['bei_tilt_grad']:g}° ab Klick)")
    sim = info.get("simulierte_maschine")
    if sim:
        text.append(f"- **Simulierte Maschine:** A = {sim['A_mm_pro_grad']} mm/Grad, erster Schuss "
                    f"{sim['c_mm']} mm neben dem Bull, Streuung σ = {sim['streuung_mm']} mm pro Richtung, "
                    f"Tilt-Krümmung {sim['tilt_kruemmung_mm_pro_grad2']} mm/Grad², "
                    f"{sim['anteil_nicht_erkannt']:.0%} der Würfe «nicht erkannt», Zufallszahl (Seed) {sim['seed']}")
    cam = info.get("kamera")
    if cam:
        text.append(f"- **Kamera-KI:** Modell `{cam['modell']}`, Backend {cam['backend']}, "
                    f"Mehrfachauswertung {cam['mehrfachauswertung']}x, Gerät: {cam['geraet']}")
    text += ["", "## Kennzahlen", ""] + [f"- {line}" for line in lines]
    text += ["", "## Dateien", "", "| Datei | Inhalt |", "|---|---|"]
    for name, desc in FILES.items():
        if (out / name.rstrip("/")).exists():
            text.append(f"| `{name}` | {desc} |")
    text += ["", "## Wieder erzeugen", "",
             "Die Rohdaten der Sitzung (auch alle Kamerabilder) liegen auf dem PC unter "
             f"`Steuerung/sitzungen/{session.name}/`. Die Grafiken entstehen neu mit",
             "", "```powershell", f".\\steuerung.cmd auswertung sitzungen\\{session.name}", "```", ""]
    (out / "INFO.md").write_text("\n".join(text), encoding="utf-8")


def latest_session(sessions_dir: Path) -> Path | None:
    candidates = sorted(p for p in sessions_dir.glob("*_maschine*") if (p / "wuerfe.csv").exists())
    return candidates[-1] if candidates else None
