#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Grava tags ID3v2 nos .mp3 das 12 playlists selecionadas:
    Título (TIT2), Artista (TPE1/TPE2), Álbum (TALB), Gênero=playlist (TCON),
    Comentário=Playlist (COMM).

Diferente do WAV, o Windows Explorer EXIBE essas tags de .mp3 nas Propriedades.
Idempotente: pode rodar de novo (setall sobrescreve). Casa cada arquivo com seus
metadados recalculando o nome esperado (build_track_basename).
"""

import os
import csv
import logging

from mutagen.mp3 import MP3
from mutagen.id3 import TIT2, TPE1, TPE2, TALB, TCON, COMM

from spotify_downloader import build_track_basename, get_playlist_tracks

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)

CSV_FILE = "lista_selecionada.csv"
BASE_DIR = "downloads"


def tag_file(path, title, artist, album, genre):
    audio = MP3(path)
    if audio.tags is None:
        audio.add_tags()
    t = audio.tags
    t.setall("TIT2", [TIT2(encoding=3, text=[title])])
    t.setall("TPE1", [TPE1(encoding=3, text=[artist])])
    t.setall("TPE2", [TPE2(encoding=3, text=[artist])])
    t.setall("TALB", [TALB(encoding=3, text=[album])])
    t.setall("TCON", [TCON(encoding=3, text=[genre])])
    t.setall("COMM", [COMM(encoding=3, lang="por", desc="", text=[f"Playlist: {genre}"])])
    audio.save(v2_version=3)


def main():
    with open(CSV_FILE, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    total = fail = 0
    for row in rows:
        nome, link = row["Nome"], row["Link"]
        safe = nome.replace(" ", "_").replace("/", "_")
        pdir = os.path.join(BASE_DIR, safe)
        if not os.path.isdir(pdir):
            continue

        tracks = get_playlist_tracks(link)
        if not tracks:
            logging.error(f"{nome}: sem metadados, pulando")
            continue

        reserve = len(os.path.abspath(pdir)) + 1
        done = 0
        for tr in tracks:
            base = build_track_basename(tr, nome, reserve=reserve)
            path = os.path.join(pdir, base + ".mp3")
            if not os.path.exists(path):
                continue
            title = tr.get("name") or ""
            artist = ", ".join(tr.get("artists", []))
            album = tr.get("album") or ""
            try:
                tag_file(path, title, artist, album, nome)
                done += 1
                total += 1
            except Exception as e:
                fail += 1
                logging.error(f"falha ao taggear {base}: {e}")

        logging.info(f"{nome}: mp3 tags gravadas={done}")

    logging.info(f"TOTAL: mp3 tags gravadas={total} falhas={fail}")


if __name__ == "__main__":
    main()
