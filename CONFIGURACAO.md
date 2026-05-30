# Configuração de Credenciais

## Spotify API

1. Acesse https://developer.spotify.com/dashboard
2. Crie uma nova aplicação
3. Copie o `Client ID` e `Client Secret`
4. Crie um arquivo `.env` na raiz do projeto com:

```
SPOTIPY_CLIENT_ID=seu_client_id_aqui
SPOTIPY_CLIENT_SECRET=seu_client_secret_aqui
```

**IMPORTANTE**: O arquivo `.env` está no `.gitignore` e NÃO será commitado. Nunca compartilhe suas credenciais!

## FFmpeg (Opcional)

Se o FFmpeg não estiver no PATH do sistema, você pode definir no `.env`:

```
FFMPEG_PATH=C:\caminho\completo\para\ffmpeg.exe
```

Ou adicione o FFmpeg ao PATH do Windows.

## Dependências Python

Instale as dependências necessárias:

```bash
pip install spotipy yt-dlp pandas python-dotenv
```


