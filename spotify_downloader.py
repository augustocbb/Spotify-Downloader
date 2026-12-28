#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Criação de Algoritmo para Download de Músicas a Partir de Playlists do Spotify utilizando CSV

Objetivo:
  A partir de um arquivo CSV com as colunas "Nome" e "Link", extrair os metadados (nome da música e artista)
  para buscar e baixar as faixas em alta qualidade de plataformas alternativas, como o YouTube,
  priorizando versões DJ para uso privado.
  
Cada playlist será salva em uma pasta com o nome fornecido na coluna "Nome".

Atenção:
  Utilize este código apenas para fins educacionais e de uso privado, respeitando os direitos autorais
  e as políticas de uso das plataformas.
"""

import os
import re
import argparse
import logging
import subprocess
import shutil
import json
import time
import unicodedata

import pandas as pd
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
from yt_dlp import YoutubeDL

# #region agent log
def _debug_log(location, message, data=None, hypothesis_id=None):
    return
# #endregion

# Tenta carregar variáveis de ambiente de um arquivo .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv não instalado, usa apenas variáveis de ambiente do sistema

# Configuração do logging
logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)

# Credenciais do Spotify via variáveis de ambiente
SPOTIPY_CLIENT_ID = os.environ.get("SPOTIPY_CLIENT_ID")
SPOTIPY_CLIENT_SECRET = os.environ.get("SPOTIPY_CLIENT_SECRET")

# #region agent log
_debug_log("spotify_downloader.py:40", "Verificando credenciais Spotify", {
    "has_client_id": bool(SPOTIPY_CLIENT_ID),
    "has_client_secret": bool(SPOTIPY_CLIENT_SECRET),
    "client_id_length": len(SPOTIPY_CLIENT_ID) if SPOTIPY_CLIENT_ID else 0
}, "A")
# #endregion

if not SPOTIPY_CLIENT_ID or not SPOTIPY_CLIENT_SECRET:
    # #region agent log
    _debug_log("spotify_downloader.py:43", "Credenciais faltando - levantando exceção", {}, "A")
    # #endregion
    raise ValueError(
        "Credenciais do Spotify não encontradas. "
        "Defina as variáveis de ambiente SPOTIPY_CLIENT_ID e SPOTIPY_CLIENT_SECRET, "
        "ou crie um arquivo .env com essas variáveis."
    )

DEFAULT_CSV_FILE = "lista_links.csv"

def _norm_text(s):
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", s.lower())

def _norm_key(name, arts):
    return _norm_text(f"{name} {arts}")

def _fmt_duration(duration_ms):
    s = round((duration_ms or 0) / 1000)
    return f"{s // 60}-{s % 60:02d}"

def _sanitize_filename(s):
    # Remove caracteres proibidos no Windows e normaliza espaços
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s.rstrip('. ')

def build_track_basename(track, playlist_name, reserve=0, ext_len=4):
    """Nome do arquivo (sem extensão): 'Artista - Título [playlist] [duração] [álbum]'."""
    artist = ", ".join(track.get('artists', []))
    title = track.get('name', '') or ''
    album = track.get('album', '') or ''
    dur = _fmt_duration(track.get('duration_ms'))
    name = _sanitize_filename(f"{artist} - {title} [{playlist_name}] [{dur}] [{album}]")
    max_name = 250 - reserve - ext_len
    if 0 < max_name < len(name):
        name = name[:max_name].rstrip('. ')
    return name

def _load_skip_keys(path="skip_existentes.txt"):
    keys = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                keys.add(line.split("|", 1)[0])
    return keys

def _resolve_ffmpeg() -> str:
    """
    Resolve o executável do ffmpeg:
    1) Usa variável de ambiente FFMPEG_PATH se existir
    2) Senão, usa 'ffmpeg' do PATH
    """
    # #region agent log
    _debug_log("spotify_downloader.py:52", "Resolvendo FFmpeg - entrada", {}, "C")
    # #endregion
    env_path = os.environ.get("FFMPEG_PATH")
    # #region agent log
    _debug_log("spotify_downloader.py:58", "FFMPEG_PATH verificado", {"env_path": env_path, "exists": os.path.exists(env_path) if env_path else False}, "C")
    # #endregion
    if env_path and os.path.exists(env_path):
        # #region agent log
        _debug_log("spotify_downloader.py:60", "FFmpeg encontrado via FFMPEG_PATH", {"path": env_path}, "C")
        # #endregion
        return env_path

    which = shutil.which("ffmpeg")
    # #region agent log
    _debug_log("spotify_downloader.py:63", "FFmpeg via PATH", {"found": bool(which), "path": which}, "C")
    # #endregion
    if which:
        return which

    # #region agent log
    _debug_log("spotify_downloader.py:66", "FFmpeg não encontrado - levantando exceção", {}, "C")
    # #endregion
    raise FileNotFoundError(
        "FFmpeg não encontrado. Coloque no PATH ou defina FFMPEG_PATH com o caminho completo do ffmpeg.exe"
    )

def get_playlist_tracks(playlist_url):
    """
    Conecta-se à API do Spotify e extrai os metadados (nome da música e artistas)
    da playlist informada. Lida com paginação para playlists grandes.
    """
    # #region agent log
    _debug_log("spotify_downloader.py:70", "get_playlist_tracks entrada", {"playlist_url": playlist_url}, "B")
    # #endregion
    try:
        # #region agent log
        _debug_log("spotify_downloader.py:76", "Criando cliente Spotify", {}, "A")
        # #endregion
        sp = spotipy.Spotify(
            auth_manager=SpotifyClientCredentials(
                client_id=SPOTIPY_CLIENT_ID,
                client_secret=SPOTIPY_CLIENT_SECRET
            )
        )
        tracks = []
        # #region agent log
        _debug_log("spotify_downloader.py:83", "Chamando playlist_tracks", {"url": playlist_url}, "B")
        # #endregion
        results = sp.playlist_tracks(playlist_url)
        # #region agent log
        _debug_log("spotify_downloader.py:84", "Resposta playlist_tracks recebida", {
            "has_results": bool(results),
            "has_items": bool(results.get('items')) if results else False,
            "items_count": len(results.get('items', [])) if results else 0,
            "has_next": bool(results.get('next')) if results else False
        }, "D")
        # #endregion
        
        page_num = 0
        while results:
            page_num += 1
            # #region agent log
            _debug_log("spotify_downloader.py:86", f"Processando página {page_num}", {"items_in_page": len(results.get('items', []))}, "D")
            # #endregion
            for item in results['items']:
                track = item.get('track')
                if track is None:
                    # #region agent log
                    _debug_log("spotify_downloader.py:88", "Track None encontrado, pulando", {}, "D")
                    # #endregion
                    continue
                track_name = track.get('name')
                artists = [artist.get('name') for artist in track.get('artists', [])]
                album = (track.get('album') or {}).get('name', '')
                duration_ms = track.get('duration_ms', 0)
                tracks.append({'name': track_name, 'artists': artists, 'album': album, 'duration_ms': duration_ms})
            
            # Verifica se há mais páginas
            if results['next']:
                # #region agent log
                _debug_log("spotify_downloader.py:95", "Buscando próxima página", {"next_url": results['next']}, "D")
                # #endregion
                results = sp.next(results)
            else:
                # #region agent log
                _debug_log("spotify_downloader.py:98", "Sem mais páginas, saindo do loop", {}, "D")
                # #endregion
                break
        # #region agent log
        _debug_log("spotify_downloader.py:100", "get_playlist_tracks sucesso", {"total_tracks": len(tracks)}, "B")
        # #endregion
        return tracks
    except Exception as e:
        # #region agent log
        _debug_log("spotify_downloader.py:101", "Erro em get_playlist_tracks", {"error": str(e), "error_type": type(e).__name__}, "A")
        # #endregion
        logging.error(f"Erro ao extrair faixas da playlist: {e}")
        return []

def search_youtube(query):
    """
    Realiza uma busca no YouTube utilizando yt-dlp com o prefixo 'ytsearch1:'.
    Retorna a URL da primeira ocorrência encontrada.
    """
    # #region agent log
    _debug_log("spotify_downloader.py:105", "search_youtube entrada", {"query": query}, "E")
    # #endregion
    ydl_opts = {
        'quiet': True,
        'skip_download': True,
        'format': 'bestaudio/best'
    }
    search_query = f"ytsearch1:{query}"
    try:
        # #region agent log
        _debug_log("spotify_downloader.py:117", "Chamando yt-dlp extract_info", {"search_query": search_query}, "E")
        # #endregion
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(search_query, download=False)
            # #region agent log
            _debug_log("spotify_downloader.py:118", "yt-dlp extract_info retornou", {
                "has_entries": 'entries' in info,
                "entries_count": len(info.get('entries', [])) if 'entries' in info else 0
            }, "E")
            # #endregion
            if 'entries' in info and len(info['entries']) > 0:
                video = info['entries'][0]
                url = video.get('webpage_url')
                # #region agent log
                _debug_log("spotify_downloader.py:121", "URL encontrada", {"url": url}, "E")
                # #endregion
                return url
            else:
                # #region agent log
                _debug_log("spotify_downloader.py:123", "Nenhum resultado encontrado", {}, "E")
                # #endregion
                return None
    except Exception as e:
        # #region agent log
        _debug_log("spotify_downloader.py:125", "Erro em search_youtube", {"error": str(e), "error_type": type(e).__name__}, "E")
        # #endregion
        logging.error(f"Erro na busca do YouTube para '{query}': {e}")
        return None

def download_audio(youtube_url, output_template, codec="mp3", quality="320"):
    """
    Utiliza yt-dlp para baixar o áudio do vídeo do YouTube.
    O áudio é extraído direto para o codec desejado (mp3 320 kbps ou wav), sem etapa intermediária.
    """
    # #region agent log
    _debug_log("spotify_downloader.py:128", "download_audio entrada", {"youtube_url": youtube_url, "output_template": output_template}, "C")
    # #endregion
    try:
        ffmpeg_path = _resolve_ffmpeg()
        # #region agent log
        _debug_log("spotify_downloader.py:132", "FFmpeg resolvido para yt-dlp", {"ffmpeg_path": ffmpeg_path}, "C")
        # #endregion
        # Extrai o diretório do ffmpeg (yt-dlp precisa do diretório, não do executável)
        ffmpeg_dir = os.path.dirname(ffmpeg_path)
        # #region agent log
        _debug_log("spotify_downloader.py:135", "Diretório FFmpeg extraído", {"ffmpeg_dir": ffmpeg_dir}, "C")
        # #endregion
    except FileNotFoundError:
        # #region agent log
        _debug_log("spotify_downloader.py:137", "FFmpeg não encontrado, yt-dlp tentará usar do PATH", {}, "C")
        # #endregion
        ffmpeg_dir = None
    
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': output_template,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': codec,
            'preferredquality': quality,
        }],
        'quiet': False,
        'no_warnings': True,
    }
    
    # Adiciona o caminho do FFmpeg se encontrado
    if ffmpeg_dir:
        ydl_opts['ffmpeg_location'] = ffmpeg_dir
        # #region agent log
        _debug_log("spotify_downloader.py:152", "ffmpeg_location configurado no yt-dlp", {"ffmpeg_location": ffmpeg_dir}, "C")
        # #endregion
    
    try:
        # #region agent log
        _debug_log("spotify_downloader.py:155", "Iniciando download com yt-dlp", {}, "C")
        # #endregion
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([youtube_url])
        # #region agent log
        _debug_log("spotify_downloader.py:158", "Download concluído com sucesso", {}, "C")
        # #endregion
    except Exception as e:
        # #region agent log
        _debug_log("spotify_downloader.py:160", "Erro em download_audio", {"error": str(e), "error_type": type(e).__name__}, "C")
        # #endregion
        logging.error(f"Erro ao baixar o áudio de {youtube_url}: {e}")

def convert_audio(input_file, output_file):
    """
    Converte o arquivo de áudio para o formato desejado utilizando FFmpeg.
    """
    ffmpeg = _resolve_ffmpeg()
    try:
        cmd = [ffmpeg, "-y", "-i", input_file, output_file]
        subprocess.run(cmd, check=True)
        logging.info(f"Conversão concluída: {output_file}")
    except subprocess.CalledProcessError as e:
        logging.error(f"Erro na conversão do arquivo {input_file}: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="Download de músicas a partir de playlists do Spotify utilizando CSV (uso privado)"
    )
    parser.add_argument(
        "csv_file",
        nargs="?",
        default=DEFAULT_CSV_FILE,
        help="Caminho para o arquivo CSV com as colunas 'Nome' e 'Link'"
    )
    parser.add_argument(
        "--format",
        default="mp3",
        choices=["mp3", "wav"],
        help="Formato de saída do áudio (padrão: mp3)"
    )
    
    args = parser.parse_args()

    # #region agent log
    _debug_log("spotify_downloader.py:179", "main entrada", {"csv_file": args.csv_file, "format": args.format}, "A")
    # #endregion

    if not os.path.exists(args.csv_file):
        # #region agent log
        _debug_log("spotify_downloader.py:181", "CSV não encontrado", {"file": args.csv_file}, "A")
        # #endregion
        logging.error(f"Arquivo CSV não encontrado: {args.csv_file}")
        return

    logging.info(f"Utilizando arquivo CSV: {args.csv_file}")
    
    try:
        playlists = pd.read_csv(args.csv_file)
        # #region agent log
        _debug_log("spotify_downloader.py:188", "CSV lido com sucesso", {"rows": len(playlists), "columns": list(playlists.columns)}, "A")
        # #endregion
    except Exception as e:
        # #region agent log
        _debug_log("spotify_downloader.py:190", "Erro ao ler CSV", {"error": str(e), "error_type": type(e).__name__}, "A")
        # #endregion
        logging.error(f"Erro ao ler o arquivo CSV: {e}")
        return

    base_output_dir = "downloads"
    os.makedirs(base_output_dir, exist_ok=True)
    logging.info(f"Playlists encontradas: {len(playlists)}")

    skip_keys = _load_skip_keys()
    logging.info(f"Faixas já presentes na biblioteca (serão puladas): {len(skip_keys)}")
    
    for index, row in playlists.iterrows():
        playlist_nome = row["Nome"]
        playlist_link = row["Link"]
        # #region agent log
        _debug_log("spotify_downloader.py:197", "Processando playlist", {"nome": playlist_nome, "link": playlist_link, "index": index}, "B")
        # #endregion
        logging.info(f"Processando playlist: {playlist_nome} - {playlist_link}")

        safe_playlist_name = playlist_nome.replace(" ", "_").replace("/", "_")
        playlist_dir = os.path.join(base_output_dir, safe_playlist_name)
        os.makedirs(playlist_dir, exist_ok=True)
        reserve = len(os.path.abspath(playlist_dir)) + 1

        tracks = get_playlist_tracks(playlist_link)
        if not tracks:
            logging.error(f"Falha ao processar a playlist: {playlist_nome}")
            continue

        logging.info(f"Playlist '{playlist_nome}' - {len(tracks)} faixas encontradas.")

        for idx, track in enumerate(tracks, start=1):
            track_name = track['name']
            artist_names = ", ".join(track['artists'])
            base_name = build_track_basename(track, playlist_nome, reserve=reserve)

            # Retomada: pula se já existe QUALQUER áudio dessa faixa (wav, mp3, etc.),
            # independente do formato pedido — não rebaixa nem converte o que já está lá.
            existing_ext = next(
                (e for e in (".wav", ".mp3", ".m4a", ".flac", ".opus")
                 if os.path.exists(os.path.join(playlist_dir, base_name + e))),
                None,
            )
            if existing_ext:
                logging.info(f"[{idx}/{len(tracks)}] Já existe ({existing_ext}), pulando: {base_name}")
                continue

            # Pula faixas que já estão na biblioteca de DJ do usuário
            if _norm_key(track_name, artist_names) in skip_keys:
                logging.info(f"[{idx}/{len(tracks)}] Já na biblioteca, pulando: {base_name}")
                continue

            query = f"{track_name} {artist_names}"
            logging.info(f"[{idx}/{len(tracks)}] Buscando no YouTube: '{query}'")

            video_url = search_youtube(query)
            if not video_url:
                logging.error(f"Não foi possível encontrar um vídeo para: {query}")
                continue

            logging.info(f"Vídeo encontrado: {video_url}")
            output_template = os.path.join(playlist_dir, base_name + ".%(ext)s")

            download_audio(video_url, output_template, codec=args.format)

        logging.info(f"Processo concluído para a playlist: {playlist_nome}")

    logging.info("Processo concluído para todas as playlists!")

if __name__ == "__main__":
    main()
