import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
from tqdm import tqdm

from config import (
    DOWNLOAD_CHUNK_SIZE,
    DOWNLOAD_RETRIES,
    DOWNLOAD_TIMEOUT,
    DOWNLOAD_WORKERS,
    DOWNLOADS_DIR,
    SHARE_TOKEN,
)
from downloader.busca_arquivos import RemoteFile, arquivos_do_mes, mes_mais_recente


def baixar_mes_mais_recente() -> list[Path]:
    mes = mes_mais_recente()
    arquivos = arquivos_do_mes(mes)

    DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)

    bytes_totais = sum(arq.size for arq in arquivos)
    bytes_ja_baixados = _calcular_bytes_ja_baixados(arquivos)

    barra_progresso = tqdm(
        total=bytes_totais,
        initial=bytes_ja_baixados,
        unit="B",
        unit_scale=True,
        desc="Download total",
    )
    lock_barra = threading.Lock()

    def atualizar_progresso(bytes_novos: int) -> None:
        with lock_barra:
            barra_progresso.update(bytes_novos)

    print(f"Baixando {len(arquivos)} arquivos com {DOWNLOAD_WORKERS} workers...")

    with ThreadPoolExecutor(max_workers=DOWNLOAD_WORKERS) as executor:
        futuros = {
            executor.submit(_baixar, arq, atualizar_progresso): arq
            for arq in arquivos
        }
        baixados = [futuro.result() for futuro in as_completed(futuros)]

    barra_progresso.close()
    return baixados


def _calcular_bytes_ja_baixados(arquivos: list[RemoteFile]) -> int:
    total = 0
    for arquivo in arquivos:
        caminho_local = DOWNLOADS_DIR / arquivo.name
        if caminho_local.exists():
            tamanho_local = caminho_local.stat().st_size
            total += min(tamanho_local, arquivo.size) if arquivo.size > 0 else 0
    return total


def _baixar(
    arquivo: RemoteFile,
    ao_receber_bytes: Callable[[int], None],
) -> Path:
    dest = DOWNLOADS_DIR / arquivo.name

    if _download_ja_completo(dest, arquivo.size):
        return dest

    ultima_excecao: requests.RequestException | None = None

    for tentativa in range(1, DOWNLOAD_RETRIES + 1):
        try:
            return _baixar_com_resume(arquivo.url, dest, ao_receber_bytes)
        except requests.RequestException as exc:
            ultima_excecao = exc
            if tentativa == DOWNLOAD_RETRIES:
                raise RuntimeError(f"Falha ao baixar {arquivo.name}: {exc}") from exc
            espera = 2**tentativa
            print(f"Tentativa {tentativa} falhou para {arquivo.name}. Aguardando {espera}s...")
            time.sleep(espera)

    raise RuntimeError(f"Falha ao baixar {arquivo.name}: {ultima_excecao}")


def _download_ja_completo(caminho: Path, tamanho_remoto: int) -> bool:
    if not caminho.exists():
        return False
    return tamanho_remoto > 0 and caminho.stat().st_size >= tamanho_remoto


def _baixar_com_resume(
    url: str,
    dest: Path,
    ao_receber_bytes: Callable[[int], None],
) -> Path:
    bytes_existentes = dest.stat().st_size if dest.exists() else 0
    headers = {"Range": f"bytes={bytes_existentes}-"} if bytes_existentes > 0 else {}

    resposta = requests.get(
        url,
        auth=(SHARE_TOKEN, ""),
        headers=headers,
        stream=True,
        timeout=DOWNLOAD_TIMEOUT,
    )

    if resposta.status_code == 416:
        return dest

    resposta.raise_for_status()

    modo_escrita = "ab" if resposta.status_code == 206 else "wb"

    with open(dest, modo_escrita) as arquivo:
        for chunk in resposta.iter_content(chunk_size=DOWNLOAD_CHUNK_SIZE):
            arquivo.write(chunk)
            ao_receber_bytes(len(chunk))

    return dest
