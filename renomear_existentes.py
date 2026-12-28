#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Renomeia os .wav já baixados para o formato:
    'Artista - Título [playlist] [duração] [álbum].wav'

Busca os metadados (álbum, duração) no Spotify por playlist e casa com os
arquivos existentes via normalização (sem acento, só alfanumérico). Idempotente:
arquivos já renomeados (que contêm '[<playlist>]') são ignorados.
"""

import os
import csv
import logging

from spotify_downloader import (
    _norm_text,
    _norm_key,
    build_track_basename,
    get_playlist_tracks,
)

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)

CSV_FILE = "lista_selecionada.csv"
BASE_DIR = "downloads"


def main():
    with open(CSV_FILE, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    total_ren = total_skip = total_miss = 0

    for row in rows:
        nome = row["Nome"]
        link = row["Link"]
        safe_pl = nome.replace(" ", "_").replace("/", "_")
        pdir = os.path.join(BASE_DIR, safe_pl)
        if not os.path.isdir(pdir):
            continue

        wavs = [f for f in os.listdir(pdir) if f.lower().endswith(".wav")]
        if not wavs:
            continue

        tracks = get_playlist_tracks(link)
        if not tracks:
            logging.error(f"{nome}: falha ao buscar metadados, pulando playlist")
            continue

        by_key = {}
        for t in tracks:
            by_key.setdefault(_norm_key(t["name"], ", ".join(t["artists"])), t)

        reserve = len(os.path.abspath(pdir)) + 1
        ren = skip = miss = 0

        for fn in wavs:
            # já renomeado?
            if f"[{nome}]" in fn:
                skip += 1
                continue
            stem = os.path.splitext(fn)[0]
            t = by_key.get(_norm_text(stem))
            if not t:
                miss += 1
                logging.warning(f"  [sem match] {nome}/{fn}")
                continue
            new_fn = build_track_basename(t, nome, reserve=reserve) + ".wav"
            if new_fn == fn:
                skip += 1
                continue
            dst = os.path.join(pdir, new_fn)
            if os.path.exists(dst):
                skip += 1
                continue
            os.rename(os.path.join(pdir, fn), dst)
            ren += 1

        logging.info(f"{nome}: renomeados={ren} pulados={skip} sem_match={miss} (arquivos={len(wavs)})")
        total_ren += ren
        total_skip += skip
        total_miss += miss

    logging.info(f"TOTAL: renomeados={total_ren} pulados={total_skip} sem_match={total_miss}")


if __name__ == "__main__":
    main()
