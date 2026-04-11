import time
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

    print(f"Baixando {len(arquivos)} arquivos com {DOWNLOAD_WORKERS} workers...")

    with ThreadPoolExecutor(max_workers=DOWNLOAD_WORKERS) as executor:
        futuros = {executor.submit(_baixar, arq): arq for arq in arquivos}
        baixados = []
        for futuro in as_completed(futuros):
            baixados.append(futuro.result())

    return baixados


def _baixar(arquivo: RemoteFile):
    dest = DOWNLOADS_DIR / arquivo.name

    if dest.exists():
        tamanho_local = dest.stat().st_size
        if arquivo.size > 0 and tamanho_local >= arquivo.size:
            print(f"{arquivo.name} completo, pulando.")
            return dest
        if arquivo.size > 0 and tamanho_local < arquivo.size:
            print(f"{arquivo.name} incompleto ({tamanho_local // 1024 // 1024}MB/{arquivo.size // 1024 // 1024}MB), continuando...")

    for tentativa in range(1, DOWNLOAD_RETRIES + 1):
        try:
            return _baixar_com_resume(arquivo.url, dest)
        except requests.RequestException as exc:
            if tentativa == DOWNLOAD_RETRIES:
                raise RuntimeError(f"Falha ao baixar {arquivo.name}: {exc}") from exc
            espera = 2**tentativa
            print(f"Tentativa {tentativa} falhou. Aguardando {espera}s...")
            time.sleep(espera)


def _baixar_com_resume(url: str, dest: Path) -> Path:
    ja_baixado = dest.stat().st_size if dest.exists() else 0
    headers = {"Range": f"bytes={ja_baixado}-"} if ja_baixado > 0 else {}

    r = requests.get(
        url,
        auth=(SHARE_TOKEN, ""),
        headers=headers,
        stream=True,
        timeout=DOWNLOAD_TIMEOUT,
    )

    if r.status_code == 416:  # arquivo já completo
        return dest

    r.raise_for_status()

    modo = "ab" if r.status_code == 206 else "wb"  # 206 = continua de onde parou
    total = int(r.headers.get("content-length", 0))

    with (
        open(dest, modo) as f,
        tqdm(
            total=total or None,
            initial=ja_baixado,
            unit="B",
            unit_scale=True,
            desc=dest.name,
            leave=False,
        ) as bar,
    ):
        for chunk in r.iter_content(chunk_size=DOWNLOAD_CHUNK_SIZE):
            f.write(chunk)
            bar.update(len(chunk))

    return dest
