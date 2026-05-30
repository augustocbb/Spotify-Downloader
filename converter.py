import os
import subprocess
import logging
import shutil

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)

def _resolve_ffmpeg() -> str:
    """
    Resolve o executável do ffmpeg:
    1) Usa variável de ambiente FFMPEG_PATH se existir
    2) Senão, usa 'ffmpeg' do PATH
    """
    env_path = os.environ.get("FFMPEG_PATH")
    if env_path and os.path.exists(env_path):
        return env_path

    which = shutil.which("ffmpeg")
    if which:
        return which

    raise FileNotFoundError(
        "FFmpeg não encontrado. Coloque no PATH ou defina FFMPEG_PATH com o caminho completo do ffmpeg.exe"
    )

def convert_to_mp3(input_file: str, output_file: str | None = None, bitrate: str = "320k") -> bool:
    if not os.path.exists(input_file):
        logging.error("Arquivo não encontrado: %s", input_file)
        return False

    if output_file is None:
        output_file = os.path.splitext(input_file)[0] + ".mp3"

    ffmpeg = _resolve_ffmpeg()

    cmd = [
        ffmpeg,
        "-y",
        "-i", input_file,
        "-vn",
        "-ar", "44100",
        "-ac", "2",
        "-b:a", bitrate,
        output_file,
    ]

    try:
        subprocess.run(cmd, check=True)
        logging.info("Conversão concluída: %s", output_file)
        return True
    except subprocess.CalledProcessError as e:
        logging.error("Erro convertendo '%s': %s", input_file, e)
        return False

def convert_all_files_in_directory(directory: str) -> None:
    exts = {".webm", ".m4a"}
    for root, _, files in os.walk(directory):
        for name in files:
            ext = os.path.splitext(name)[1].lower()
            if ext in exts:
                input_file = os.path.join(root, name)
                convert_to_mp3(input_file)

if __name__ == "__main__":
    convert_all_files_in_directory(".")
