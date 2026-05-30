import os
import librosa

def analisar_musica(caminho_arquivo):
    """
    Carrega o arquivo de áudio, calcula o BPM e detecta os momentos das batidas.
    Retorna o BPM e uma lista com os tempos (em segundos) de cada batida.
    """
    try:
        # Carrega o áudio com a taxa de amostragem original
        y, sr = librosa.load(caminho_arquivo, sr=None)
    except Exception as e:
        print(f"Erro ao carregar {caminho_arquivo}: {e}")
        return None, None

    # Realiza a detecção de batidas
    try:
        tempo, batidas = librosa.beat.beat_track(y=y, sr=sr)
        tempos_batidas = librosa.frames_to_time(batidas, sr=sr)
    except Exception as e:
        print(f"Erro ao analisar {caminho_arquivo}: {e}")
        return None, None

    return tempo, tempos_batidas

def processar_pasta(caminho_pasta):
    # Define as extensões de áudio que deseja analisar
    extensoes_audio = ('.webm', '.wav', '.flac', '.aac', '.ogg')

    for raiz, diretorios, arquivos in os.walk(caminho_pasta):
        for arquivo in arquivos:
            if arquivo.lower().endswith(extensoes_audio):
                caminho_completo = os.path.join(raiz, arquivo)
                print(f"\nAnalisando: {caminho_completo}")
                bpm, pontos_cue = analisar_musica(caminho_completo)
                if bpm is None:
                    continue

                print(f"BPM: {bpm:.2f}")
                print("Pontos de cue (segundos):")
                for tempo in pontos_cue:
                    print(f"{tempo:.2f}")

                # Aqui você pode implementar a geração de um arquivo XML ou outro formato
                # para que o Rekordbox possa importar os pontos de cue automaticamente.
                # Por exemplo, escrevendo em um arquivo XML compatível com o formato do Rekordbox.
                
if __name__ == '__main__':
    caminho_set = "downloads"
    processar_pasta(caminho_set)
