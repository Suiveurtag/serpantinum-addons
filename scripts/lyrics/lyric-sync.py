#!/usr/bin/env python3
"""Démon Cyberpunk lyrics : pour chaque titre joué (tout lecteur MPRIS), récupère les mots
horodatés via lrcmux-words.py dès que les paroles Serpantinum sont en cache.

Sortie : ~/.cache/lyric-sync/<md5("artiste - titre")>.json  ->  [{"text", "start", "end"}, ...]
Pas d'enregistrement audio, pas de dépendance à un lecteur précis (playerctl sans -p = lecteur actif).
"""
import hashlib
import os
import subprocess
import sys
import threading
import time

LYRICS_DIR = os.path.expanduser("~/.cache/serpantinum/lyrics")
OUT_DIR = os.path.expanduser("~/.cache/lyric-sync")
WORDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lrcmux-words.py")
POLL_S = 1
WAIT_LYRICS_S = 120  # Serpantinum écrit ses paroles quelques secondes après le début du titre


def md5(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()


def meta():
    """(statut, artiste, titre) du lecteur MPRIS actif, ou None."""
    try:
        out = subprocess.run(
            ["playerctl", "metadata", "--format", "{{status}}\t{{artist}}\t{{title}}"],
            capture_output=True, text=True, timeout=3).stdout.strip()
    except (subprocess.SubprocessError, OSError):
        return None
    parts = out.split("\t")
    if len(parts) != 3 or not parts[1].strip() or not parts[2].strip():
        return None
    return parts[0], parts[1].strip(), parts[2].strip()


def already_done(key):
    return os.path.exists(os.path.join(OUT_DIR, md5(key) + ".json"))


def fetch_words(artist, title, key):
    """Attend les paroles Serpantinum du titre, puis lance lrcmux-words.py une fois."""
    lyrics = os.path.join(LYRICS_DIR, md5(key) + ".json")
    deadline = time.monotonic() + WAIT_LYRICS_S
    while not os.path.exists(lyrics):
        if time.monotonic() > deadline:
            return
        time.sleep(POLL_S)
        if meta() is None or f"{artist} - {title}" != current_key():
            return  # le titre a changé : on abandonne
    r = subprocess.run([sys.executable, WORDS, artist, title], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print(f"mots indisponibles pour {key}: {r.stderr.strip()[-300:]}", file=sys.stderr, flush=True)


def current_key():
    m = meta()
    return f"{m[1]} - {m[2]}" if m else ""


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    last = None
    while True:
        m = meta()
        if m is None:
            time.sleep(POLL_S)
            continue
        status, artist, title = m
        key = f"{artist} - {title}"
        if key != last:
            last = key
            # un thread par titre : le démon garde l'œil sur le lecteur pendant l'attente
            if status == "Playing" and not already_done(key):
                threading.Thread(target=fetch_words, args=(artist, title, key), daemon=True).start()
        time.sleep(POLL_S)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
