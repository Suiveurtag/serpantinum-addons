#!/usr/bin/env python3
"""Temps réel mot par mot depuis lrcmux (Deezer/KuGou/Musixmatch, sans clé).

Usage : lrcmux-words.py "<artiste>" "<titre>"
Écrit ~/.cache/lyric-sync/<md5("artiste - titre")>.json au format attendu par la face Cyberpunk :
[{"text", "start", "end"}, ...], un élément par mot des paroles Serpantinum (même découpage).
Les mots sans correspondance reçoivent le temps de leurs voisins.
"""
import difflib
import hashlib
import json
import os
import re
import sys
import urllib.parse
import urllib.request

LYRICS_DIR = os.path.expanduser("~/.cache/serpantinum/lyrics")
OUT_DIR = os.path.expanduser("~/.cache/lyric-sync")
API = "https://api.lrcmux.dev/get"


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def fetch(artist, title):
    q = urllib.parse.urlencode({"artist": artist, "title": title, "format": "json",
                                "timestamps": "true", "level": "word"})
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": "lrcmux-words/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def main(artist, title):
    key = f"{artist.strip()} - {title.strip()}"
    h = hashlib.md5(key.encode("utf-8")).hexdigest()
    with open(os.path.join(LYRICS_DIR, h + ".json"), encoding="utf-8") as f:
        lines = json.load(f)
    # Mêmes tokens que Lyrics.qml / la face : lignes non vides, hors « ♪ », découpées par espaces.
    serp = []
    for l in lines:
        t = l.get("text", "") or ""
        if t and t != "♪":
            serp += t.split()
    data = fetch(artist, title)
    src = []
    for l in data.get("lines") or []:
        for w in l.get("words") or []:
            src.append((norm(w["text"]), w["start"] / 1000.0, w["end"] / 1000.0))
    if not src:
        sys.exit(f"pas de mots lrcmux pour {key}: {data.get('detail')}")
    sm = difflib.SequenceMatcher(None, [norm(t) for t in serp], [s[0] for s in src], autojunk=False)
    times = [None] * len(serp)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = (src[b + k][1], src[b + k][2])
    matched = sum(t is not None for t in times)
    # Trou : temps entre le mot précédent (fin) et le suivant (début).
    for i, t in enumerate(times):
        if t is None:
            prev = next((times[j][1] for j in range(i - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(i + 1, len(times)) if times[j]), prev + 0.3)
            times[i] = (prev, max(prev, nxt))
    out = [{"text": tok, "start": s, "end": e} for tok, (s, e) in zip(serp, times)]
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, h + ".json")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    os.replace(path + ".tmp", path)
    print(f"{key}: {matched}/{len(serp)} mots appariés -> {path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
