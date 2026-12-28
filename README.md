# Spotify-Downloader

Command-line tool to download tracks from a list of Spotify links and convert them to local audio files.

## What it does

- Reads a list of Spotify links from `lista_links.csv`.
- Resolves and downloads the tracks (`spotify_downloader.py`, `map_musics.py`).
- Converts the output to MP3 / WAV (`converter.py`, `converter_wav.py`).

## Setup

```bash
pip install -r requirements.txt
```

Configure your Spotify API credentials — see [`CONFIGURACAO.md`](CONFIGURACAO.md) (on Windows you can use `credentials.bat`).

## Usage

1. Put the Spotify links in `lista_links.csv`.
2. Run `run_downloader.bat` (Windows) — or `python spotify_downloader.py`.
3. Converted audio is written alongside the script.

> For personal use only. Respect Spotify's Terms of Service and applicable copyright law.
