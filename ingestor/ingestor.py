import os
import tempfile
import time
import zipfile
from io import TextIOWrapper
from pathlib import Path

import duckdb

from database.connection import get_connection
from schema.colunas import COLUNAS_DESCARTADAS, COLUNAS_POR_TIPO

BUFFER_SIZE = 64 * 1024  # 64KB


def tipo_do_arquivo(caminho_do_zip: Path) -> str:
    nome_base_arquivo = caminho_do_zip.stem.lower()
    tipo_tabela = nome_base_arquivo.rstrip("0123456789")

    if tipo_tabela not in COLUNAS_POR_TIPO:
        raise ValueError(
            f"Tipo desconhecido: '{tipo_tabela}' (arquivo: {caminho_do_zip.name})"
        )

    return tipo_tabela

def _montar_sql_colunas(definicao_colunas: dict[str, str]) -> str:
    pares = [f"'{nome}': '{tipo}'" for nome, tipo in definicao_colunas.items()]
    return f"{{{', '.join(pares)}}}"


def _read_csv_sql(fonte: str, codigo_sql_colunas: str, encoding: str, colunas_select: list[str]) -> str:
    select = ", ".join(colunas_select)
    return f"""
        SELECT {select} FROM read_csv('{fonte}', sep=';', header=false,
            encoding='{encoding}', columns={codigo_sql_colunas},
            strict_mode=false, parallel=true, ignore_errors=true)
    """

def _ingerir_com_fallback_utf8(
    caminho_do_zip: Path,
    tipo_tabela: str,
    codigo_sql_colunas: str,
    colunas_select: list[str],
    tabela_ja_existe: bool,
    conexao_banco: duckdb.DuckDBPyConnection,
) -> None:

    print(f"  [{tipo_tabela}] Fallback cp1252 → UTF-8...")

    with zipfile.ZipFile(caminho_do_zip) as arquivo_zip:
        nome_arquivo_interno = arquivo_zip.namelist()[0]

        fd, temp_path = tempfile.mkstemp(suffix=".csv")
        os.close(fd)

        try:
            with open(temp_path, "w", encoding="utf-8", buffering=BUFFER_SIZE) as file_out:
                with arquivo_zip.open(nome_arquivo_interno) as iter_interno:
                    leitor = TextIOWrapper(
                        iter_interno, encoding="cp1252", errors="replace"
                    )
                    for linha in leitor:
                        file_out.write(linha)

            read_csv = _read_csv_sql(temp_path, codigo_sql_colunas, "utf-8", colunas_select)

            if not tabela_ja_existe:
                conexao_banco.execute(f"CREATE TABLE {tipo_tabela} AS {read_csv}")
            else:
                conexao_banco.execute(f"INSERT INTO {tipo_tabela} {read_csv}")

        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)


def ingerir(caminho_do_zip: Path) -> None:
    tipo_tabela = tipo_do_arquivo(caminho_do_zip)
    definicao_colunas = COLUNAS_POR_TIPO[tipo_tabela]

    descartadas = COLUNAS_DESCARTADAS.get(tipo_tabela, set())
    colunas_select = [col for col in definicao_colunas if col not in descartadas]

    with zipfile.ZipFile(caminho_do_zip) as arquivo_zip:
        nome_arquivo_interno = arquivo_zip.namelist()[0]

    caminho_absoluto = caminho_do_zip.absolute()
    uri = f"zip://{caminho_absoluto}/{nome_arquivo_interno}"

    codigo_sql_colunas = _montar_sql_colunas(definicao_colunas)
    conexao_banco = get_connection()

    resultado = conexao_banco.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = ?",
        [tipo_tabela],
    ).fetchone()
    tabela_ja_existe = resultado is not None and resultado[0] > 0

    read_csv = _read_csv_sql(uri, codigo_sql_colunas, "latin-1", colunas_select)

    try:
        if not tabela_ja_existe:
            conexao_banco.execute(f"CREATE TABLE {tipo_tabela} AS {read_csv}")
        else:
            conexao_banco.execute(f"INSERT INTO {tipo_tabela} {read_csv}")
    except duckdb.InvalidInputException:
        _ingerir_com_fallback_utf8(
            caminho_do_zip,
            tipo_tabela,
            codigo_sql_colunas,
            colunas_select,
            tabela_ja_existe,
            conexao_banco,
        )


def ingerir_todos(diretorio_downloads: Path) -> None:
    arquivos_zip_encontrados = list(diretorio_downloads.glob("*.zip"))
    if not arquivos_zip_encontrados:
        print(f"Nenhum arquivo ZIP encontrado em {diretorio_downloads}")
        return

    arquivos_referencia = []
    arquivos_grandes = []

    for arquivo in arquivos_zip_encontrados:
        if arquivo.stem[-1].isdigit():
            arquivos_grandes.append(arquivo)
        else:
            arquivos_referencia.append(arquivo)

    arquivos_referencia.sort(key=lambda a: a.name)
    arquivos_grandes.sort(key=lambda a: a.name)

    total = len(arquivos_referencia) + len(arquivos_grandes)
    print(f"Ingestão: {len(arquivos_referencia)} referências + {len(arquivos_grandes)} particionadas = {total} arquivos")

    conexao = get_connection()
    contador = 0

    for arquivo in arquivos_referencia:
        contador += 1
        print(f"[{contador}/{total}] {arquivo.name}")
        ingerir(arquivo)

    tipo_anterior = None
    for arquivo in arquivos_grandes:
        contador += 1
        tipo_atual = tipo_do_arquivo(arquivo)

        if tipo_anterior and tipo_atual != tipo_anterior:
            print(f"  Checkpoint após {tipo_anterior}...")
            conexao.execute("CHECKPOINT;")

        print(f"[{contador}/{total}] {arquivo.name}")
        inicio = time.time()
        ingerir(arquivo)
        duracao = time.time() - inicio
        print(f"  {duracao:.0f}s")

        tipo_anterior = tipo_atual

    conexao.execute("CHECKPOINT;")
    print("Ingestão concluida!")
