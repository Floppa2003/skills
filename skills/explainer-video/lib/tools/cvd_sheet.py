"""Colour-blind preview of QA frames The user is red-green colour-blind (deuteranomaly + protanomaly):
look at what he sees before accepting a chapter.

    $PY tools/cvd_sheet.py renders/qa/<scene_id>/contact.png [more.png ...] [--triptych] [--sev 1.0|0.6]
    -> <stem>_deutan.png, <stem>_protan.png next to each input (same size; overwritten on rerun)
    --triptych -> also <stem>_cvd.png: normal | deutan | protan side by side (for single 640-px mark frames)

Simulation: Machado et al. 2009 matrices in linear RGB; severity 1.0 =
dichromat (worst case, default), 0.6 = strong anomalous trichromat. Check: every colour distinction that carries meaning
must still be readable (or be duplicated by shape / line style / label / position).
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

MACHADO = {
    ("deutan", 1.0): [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    ("protan", 1.0): [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    ("deutan", 0.6): [[0.498864, 0.674741, -0.173604], [0.205199, 0.754872, 0.039929], [-0.011131, 0.030969, 0.980162]],
    ("protan", 0.6): [[0.385450, 0.769005, -0.154455], [0.100526, 0.829802, 0.069673], [-0.007442, -0.022190, 1.029632]],
}
FONT = Path(__file__).resolve().parent.parent / "vkit/fonts/JetBrainsMono-Regular.ttf"


def simulate(img, kind, sev):
    x = np.asarray(img.convert("RGB"), dtype=np.float64) / 255
    lin = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    y = np.clip(lin @ np.array(MACHADO[kind, sev]).T, 0, 1)
    srgb = np.where(y <= 0.0031308, 12.92 * y, 1.055 * y ** (1 / 2.4) - 0.055)
    return Image.fromarray((srgb * 255 + 0.5).astype(np.uint8))


def _triptych(panels):
    w, h = panels[0][1].size
    out = Image.new("RGB", (3 * w, h + 26), "black")
    draw, font = ImageDraw.Draw(out), ImageFont.truetype(str(FONT), 16)
    for i, (name, im) in enumerate(panels):
        out.paste(im, (i * w, 26))
        draw.text((i * w + 6, 4), name, fill="white", font=font)
    return out


ap = argparse.ArgumentParser()
ap.add_argument("png", nargs="+")
ap.add_argument("--sev", type=float, default=1.0, choices=(1.0, 0.6))
ap.add_argument("--triptych", action="store_true")
a = ap.parse_args()
for p in map(Path, a.png):
    img = Image.open(p).convert("RGB")
    sims = {k: simulate(img, k, a.sev) for k in ("deutan", "protan")}
    for k, im in sims.items():
        im.save(p.with_name(f"{p.stem}_{k}.png"))
    if a.triptych:
        _triptych([("normal", img), (f"deutan {a.sev}", sims["deutan"]), (f"protan {a.sev}", sims["protan"])]).save(
            p.with_name(f"{p.stem}_cvd.png"))
    print(p.with_name(f"{p.stem}_deutan.png"))
