"""Robustheitstest: Bilder des Schlusstests künstlich verändern und v9 darauf messen.

Für jede Störung entsteht ein Ordner mit veränderten Bildern und passend
umgerechneten Annotationen. Ausgewertet wird wie an der Maschine.
"""
import json
import math
import shutil
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

from dartvision.config import load_config
from dartvision.detect_dl import OnnxDetector
from dartvision.evaluate import evaluate
from dartvision.images import read_image, write_image

SRC = Path(r"C:\Users\mr_st\Dartwurfmaschine\Kamera\daten\eigene\test_final")
OUT = Path(__file__).parent / "ausgabe" / "robust"
ann = json.loads((SRC / "annotationen.json").read_text(encoding="utf-8"))
rng = np.random.default_rng(0)


def affine_case(img, m):
    h, w = img.shape[:2]
    return cv.warpAffine(img, m, (w, h), borderValue=(40, 40, 40)), m


def rotate(deg):
    def f(img):
        h, w = img.shape[:2]
        return affine_case(img, cv.getRotationMatrix2D((w / 2, h / 2), deg, 1.0))
    return f


def shrink(factor):
    def f(img):
        h, w = img.shape[:2]
        m = np.array([[factor, 0, w * (1 - factor) / 2], [0, factor, h * (1 - factor) / 2]])
        return affine_case(img, m)
    return f


def photometric(fn):
    return lambda img: (fn(img), None)


def motion_blur(img, n=15):
    k = np.zeros((n, n), np.float32)
    k[n // 2, :] = 1 / n
    return cv.filter2D(img, -1, k)


def jpeg(img, q=25):
    ok, buf = cv.imencode(".jpg", img, [cv.IMWRITE_JPEG_QUALITY, q])
    return cv.imdecode(buf, cv.IMREAD_COLOR)


def lowres(img):
    h, w = img.shape[:2]
    small = cv.resize(img, (640, 360), interpolation=cv.INTER_AREA)
    return cv.resize(small, (w, h), interpolation=cv.INTER_LINEAR)


def shade(img):
    """Ein starker Schatten über der linken Hälfte des Bildes."""
    out = img.astype(np.float32)
    w = img.shape[1]
    ramp = np.clip(np.linspace(0.35, 1.3, w), 0.35, 1.0)
    return np.clip(out * ramp[None, :, None], 0, 255).astype(np.uint8)


CASES = {
    "original": photometric(lambda i: i),
    "dunkel (50 % Licht)": photometric(lambda i: (i * 0.5).astype(np.uint8)),
    "sehr dunkel (30 % Licht)": photometric(lambda i: (i * 0.3).astype(np.uint8)),
    "hell (150 %)": photometric(lambda i: np.clip(i * 1.5, 0, 255).astype(np.uint8)),
    "wenig Kontrast": photometric(lambda i: (i * 0.5 + 64).astype(np.uint8)),
    "Schatten links": photometric(shade),
    "unscharf (Fokus)": photometric(lambda i: cv.GaussianBlur(i, (0, 0), 2.5)),
    "Bewegungsunschärfe 15 px": photometric(motion_blur),
    "Bildrauschen": photometric(lambda i: np.clip(i + rng.normal(0, 18, i.shape), 0, 255).astype(np.uint8)),
    "starke JPEG-Kompression": photometric(jpeg),
    "tiefe Auflösung (640×360)": photometric(lowres),
    "Kamera 5° verdreht": rotate(5),
    "Kamera 15° verdreht": rotate(15),
    "Scheibe kleiner (60 %)": shrink(0.6),
    "Scheibe viel kleiner (40 %)": shrink(0.4),
}


def build(name, fn):
    folder = OUT / name.replace(" ", "_").replace("%", "pz").replace("(", "").replace(")", "").replace("°", "grad").replace("×", "x")
    if folder.exists():
        shutil.rmtree(folder)
    (folder / "bilder").mkdir(parents=True)
    shutil.copy(SRC / "aufnahmen.csv", folder / "aufnahmen.csv")
    new = {"version": ann.get("version", 1), "bilder": {}}
    for img_name, entry in ann["bilder"].items():
        img = read_image(SRC / "bilder" / img_name)
        out, m = fn(img)
        write_image(folder / "bilder" / img_name, out)
        e = json.loads(json.dumps(entry))
        if m is not None:
            def tr(p):
                return [float(m[0, 0] * p[0] + m[0, 1] * p[1] + m[0, 2]), float(m[1, 0] * p[0] + m[1, 1] * p[1] + m[1, 2])]
            e["punkte"] = {k: tr(v) for k, v in e["punkte"].items()}
            if e.get("spitze"):
                e["spitze"] = tr(e["spitze"])
        new["bilder"][img_name] = e
    (folder / "annotationen.json").write_text(json.dumps(new), encoding="utf-8")
    return sorted((folder / "bilder").glob("*.jpg"))


backend = sys.argv[1] if len(sys.argv) > 1 and __name__ == "__main__" else "auto"
tta = int(sys.argv[2]) if len(sys.argv) > 2 and __name__ == "__main__" else 5
config = load_config(overrides={"model": {"backend": backend, "tta": tta}})
det = OnnxDetector.from_config(config)
for name, fn in (CASES.items() if __name__ == "__main__" else []):
    images = build(name, fn)
    res = evaluate(det, images, config)
    m = res.machine_summary()
    s = res.summary()
    print(f"RESULT {name:<28} Felder {m['feld_richtig']:>2}/{m['wuerfe']} gemessen {m['gemessen']:>2} "
          f"<10mm {m['unter_10mm']:>2} Median {m['fehler_median_mm']:4.1f} mm  leer falsch {m['leer_falsch']}/{m['leer']}  "
          f"Scheibe {s['scheibe_erkannt_prozent']:.0f} %", flush=True)
