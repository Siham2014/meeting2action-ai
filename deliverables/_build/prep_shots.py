"""Recadre les captures brutes : retire la barre latérale + l'en-tête et supprime le blanc final.
Usage : python prep_shots.py <dossier_brut> <dossier_sortie>"""
import sys, os
import numpy as np
from PIL import Image

src, dst = sys.argv[1:3]
os.makedirs(dst, exist_ok=True)
SIDEBAR, HEADER = 392, 100
for name in ("dashboard", "import", "detail", "proposals", "actions", "validation", "history", "livedemo", "review"):
    im = Image.open(os.path.join(src, name + ".png")).convert("RGB")
    im = im.crop((SIDEBAR, HEADER, im.width, im.height))
    a = np.asarray(im).astype(int)
    bg = a[-3, -3]
    diff = np.abs(a - bg).max(axis=2).max(axis=1)
    rows = np.where(diff > 12)[0]
    end = min(im.height, (rows.max() + 34) if len(rows) else im.height)
    im = im.crop((0, 0, im.width, end))
    # marge latérale réduite
    im.save(os.path.join(dst, name + ".png"), optimize=True)
    print(name, im.size)
