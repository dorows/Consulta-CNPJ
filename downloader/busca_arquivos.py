import xml.etree.ElementTree as ET
from dataclasses import dataclass

import requests

from config import DOWNLOAD_TIMEOUT, SHARE_TOKEN, WEBDAV_BASE, WEBDAV_ROOT

DAV_NS = "{DAV:}"
PROPFIND_HEADERS = {"Depth": "1", "Content-Type": "application/xml"}


@dataclass(frozen=True)
class RemoteFile:
    name: str
    url: str
    size: int


def request_conteudo(url_root: str) -> ET.Element:
    response = requests.request(
        "PROPFIND",
        url_root,
        auth=(SHARE_TOKEN, ""),
        headers=PROPFIND_HEADERS,
        timeout=DOWNLOAD_TIMEOUT,
    )
    response.raise_for_status()
    return ET.fromstring(response.text)


# recebe o retorno de request_conteudo
def extrair_referencias_download(root: ET.Element) -> list[str]:
    hrefs = []

    for response in root.findall(f"{DAV_NS}response"):
        href_element = response.find(f"{DAV_NS}href")

        if href_element is None:
            continue
        if href_element.text is None:
            continue

        hrefs.append(href_element.text)

    return hrefs


# listar meses disponiveis em ordem, precisa ser util, depois quero uma funcao que consiga um mes inteiro
# e outra que baixa o minimo do mes para testes
def meses_disponiveis() -> list[str]:
    root = request_conteudo(WEBDAV_ROOT)
    hrefs = extrair_referencias_download(root)

    meses = []
    for href in hrefs:
        # cada href é algo como "/public.php/dav/files/TOKEN/2026-03/"
        # pega o último segmento sem a barra
        segmento = href.rstrip("/").split("/")[-1]

        # filtra só os que têm formato YYYY-MM
        if len(segmento) == 7 and segmento[4] == "-":
            meses.append(segmento)

    return sorted(meses)


def arquivos_do_mes(mes: str) -> list[RemoteFile]:
    url = f"{WEBDAV_ROOT}{mes}/"
    root = request_conteudo(url)

    arquivos = []
    for response in root.findall(f"{DAV_NS}response"):
        href_element = response.find(f"{DAV_NS}href")

        if href_element is None or href_element.text is None:
            continue

        nome = href_element.text.rstrip("/").split("/")[-1]

        if not nome.endswith(".zip"):
            continue

        size_el = response.find(
            f"{DAV_NS}propstat/{DAV_NS}prop/{DAV_NS}getcontentlength"
        )
        size = int(size_el.text) if size_el is not None and size_el.text is not None else 0

        url_completa = f"{WEBDAV_BASE}{href_element.text}"
        arquivos.append(RemoteFile(name=nome, url=url_completa, size=size))

    return sorted(arquivos, key=lambda f: f.name)


def mes_mais_recente() -> str:
    months = meses_disponiveis()
    if not months:
        raise RuntimeError("Nenhum mês encontrado no WebDAV da Receita Federal.")
    return months[-1]
