#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Converte os .wav das 12 playlists selecionadas (lista_selecionada.csv) para
MP3 320 kbps, preservando as tags ID3 (copiadas via mutagen do WAV para o MP3,
para que o Windows Explorer exiba Título/Artista/Álbum/Gênero nas Propriedades).

Uso:
    py wav_para_mp3.py                 # converte, NÃO apaga o wav (seguro/teste)
    py wav_para_mp3.py --limit=2       # converte só 2 arquivos (teste rápido)
    py wav_para_mp3.py --delete        # converte e apaga cada wav após validar o mp3

Idempotente: se o .mp3 já existe e é válido, pula (e, com --delete, remove o wav).
"""

import os
import sys
import csv
import logging
import subprocess

from converter import _resolve_ffmpeg

from mutagen.wave import WAVE
from mutagen.mp3 import MP3

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)

CSV_FILE = "lista_selecionada.csv"
BASE_DIR = "downloads"


def _ffprobe_path(ffmpeg):
    d = os.path.dirname(ffmpeg)
    cand = os.path.join(d, "ffprobe.exe") if d else "ffprobe"
    return cand if (not d or os.path.exists(cand)) else "ffprobe"


def ffprobe_duration(path, ffprobe):
    try:
        out = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", path],
            capture_output=True, text=True,
        )
        return float((out.stdout or "0").strip() or 0)
    except Exception:
        return 0.0


def convert(wav, mp3, ffmpeg):
    cmd = [
        ffmpeg, "-y", "-i", wav,
        "-vn", "-ar", "44100", "-ac", "2", "-b:a", "320k",
        "-map_metadata", "0", "-id3v2_version", "3",
        mp3,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0


def copy_tags(wav, mp3):
    """Copia todos os frames ID3 do WAV para o MP3 (autoritativo p/ Explorer)."""
    try:
        w = WAVE(wav)
    except Exception:
        return False
    if not w.tags:
        return False
    try:
        m = MP3(mp3)
    except Exception:
        return False
    if m.tags is None:
        m.add_tags()
    for k in list(w.tags.keys()):
        m.tags.setall(k, w.tags.getall(k))
    m.save(v2_version=3)
    return True


def main():
    delete = "--delete" in sys.argv
    limit = None
    for a in sys.argv:
        if a.startswith("--limit="):
            limit = int(a.split("=", 1)[1])

    ffmpeg = _resolve_ffmpeg()
    ffprobe = _ffprobe_path(ffmpeg)

    with open(CSV_FILE, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    conv = skip = fail = deleted = notag = 0
    for row in rows:
        nome = row["Nome"]
        safe = nome.replace(" ", "_").replace("/", "_")
        d = os.path.join(BASE_DIR, safe)
        if not os.path.isdir(d):
            continue

        pconv = pskip = pfail = 0
        for fn in sorted(os.listdir(d)):
            if not fn.lower().endswith(".wav"):
                continue
            wav = os.path.join(d, fn)
            mp3 = os.path.splitext(wav)[0] + ".mp3"

            # já convertido?
            if os.path.exists(mp3) and os.path.getsize(mp3) > 1000:
                skip += 1
                pskip += 1
                if delete and os.path.exists(wav):
                    os.remove(wav)
                    deleted += 1
                continue

            if limit is not None and conv >= limit:
                break

            dur_wav = ffprobe_duration(wav, ffprobe)
            if not convert(wav, mp3, ffmpeg):
                fail += 1
                pfail += 1
                logging.error(f"falha conversão: {fn}")
                continue

            dur_mp3 = ffprobe_duration(mp3, ffprobe)
            if os.path.getsize(mp3) < 1000 or (dur_wav and abs(dur_mp3 - dur_wav) > 2):
                fail += 1
                pfail += 1
                logging.error(f"mp3 inválido (dur wav={dur_wav:.1f} mp3={dur_mp3:.1f}): {fn}")
                continue

            if not copy_tags(wav, mp3):
                notag += 1
                logging.warning(f"sem tags copiadas: {fn}")

            conv += 1
            pconv += 1
            if delete:
                os.remove(wav)
                deleted += 1

        logging.info(f"{nome}: convertidos={pconv} pulados={pskip} falhas={pfail}")
        if limit is not None and conv >= limit:
            break

    logging.info(
        f"TOTAL: convertidos={conv} pulados={skip} falhas={fail} "
        f"wav_apagados={deleted} sem_tag={notag}"
    )


if __name__ == "__main__":
    main()
