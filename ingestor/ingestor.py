"""Ingestão de ZIPs no DuckDB."""

import os
import tempfile
import zipfile
from io import TextIOWrapper
from pathlib import Path

import duckdb

from database.connection import get_connection
from schema.colunas import COLUNAS_POR_TIPO


def tipo_do_arquivo(caminho_do_zip: Path) -> str:
    """Detecta o tipo de tabela pelo nome do ZIP.

    Empresas0.zip → "empresas"
    Cnaes.zip     → "cnaes"
    """
    nome_base_arquivo = caminho_do_zip.stem.lower()
    tipo_tabela = nome_base_arquivo.rstrip("0123456789")

    if tipo_tabela not in COLUNAS_POR_TIPO:
        raise ValueError(
            f"Tipo desconhecido: '{tipo_tabela}' (arquivo: {caminho_do_zip.name})"
        )

    return tipo_tabela


def _ingerir_com_fallback_utf8(
    caminho_do_zip: Path,
    tipo_tabela: str,
    codigo_sql_colunas: str,
    tabela_ja_existe: bool,
    conexao_banco: duckdb.DuckDBPyConnection,
) -> None:
    """Fallback para ler arquivos com erros de encoding.

    Extrai o CSV, lê como cp1252, reescreve temporariamente
    em UTF-8 e então usa o read_csv nativo sem o zipfs.
    """
    print(f"[{tipo_tabela}] Encoding latin-1 falhou, reingerindo com fallback UTF-8...")

    with zipfile.ZipFile(caminho_do_zip) as arquivo_zip:
        nome_arquivo_interno = arquivo_zip.namelist()[0]

        # Cria o arquivo temporário
        fd, temp_path = tempfile.mkstemp(suffix=".csv")
        # Fecha fd de menor nível para podermos abrir via open() normal abaixo
        os.close(fd)

        try:
            # 1. Reescreve localmente garantindo decodificação
            # usando erro replacing e encondig cp1252 validado
            with open(temp_path, "w", encoding="utf-8") as file_out:
                with arquivo_zip.open(nome_arquivo_interno) as iter_interno:
                    leitor = TextIOWrapper(
                        iter_interno, encoding="cp1252", errors="replace"
                    )
                    for linha in leitor:
                        file_out.write(linha)

            # 2. Re-tenta a importação nativa mas direto pelo arquivo utf-8 gerado
            if not tabela_ja_existe:
                conexao_banco.execute(f"""
                    CREATE TABLE {tipo_tabela} AS
                    SELECT * FROM read_csv('{temp_path}', sep=';', header=false,
                        encoding='utf-8', columns={codigo_sql_colunas}, strict_mode=false, parallel=false, ignore_errors=true)
                """)
            else:
                conexao_banco.execute(f"""
                    INSERT INTO {tipo_tabela}
                    SELECT * FROM read_csv('{temp_path}', sep=';', header=false,
                        encoding='utf-8', columns={codigo_sql_colunas}, strict_mode=false, parallel=false, ignore_errors=true)
                """)

        finally:
            # Garante que o arquivo de até +3gb será deletado
            if os.path.exists(temp_path):
                os.remove(temp_path)


def ingerir(caminho_do_zip: Path) -> None:
    """Ingere um arquivo ZIP no DuckDB.

    Cria a tabela se não existir, ou insere os dados se já existir.
    """
    tipo_tabela = tipo_do_arquivo(caminho_do_zip)
    definicao_colunas = COLUNAS_POR_TIPO[tipo_tabela]

    with zipfile.ZipFile(caminho_do_zip) as arquivo_zip:
        nome_arquivo_interno = arquivo_zip.namelist()[0]

    caminho_absoluto = caminho_do_zip.absolute()
    uri_leitura_duckdb = f"zip://{caminho_absoluto}/{nome_arquivo_interno}"

    # 3. Montar string SQL de colunas
    # duckdb read_csv columns syntax: {'col1': 'VARCHAR', 'col2': 'VARCHAR'}
    lista_colunas_formatadas = []
    for nome_coluna, tipo_dado in definicao_colunas.items():
        coluna_formatada = f"'{nome_coluna}': '{tipo_dado}'"
        lista_colunas_formatadas.append(coluna_formatada)

    string_colunas_juntas = ", ".join(lista_colunas_formatadas)
    codigo_sql_colunas = f"{{{string_colunas_juntas}}}"

    conexao_banco = get_connection()

    query_verifica_tabela = f"SELECT COUNT(*) FROM information_schema.tables WHERE table_name = '{tipo_tabela}'"
    resultado_contagem = conexao_banco.execute(query_verifica_tabela).fetchone()[0]
    tabela_ja_existe = resultado_contagem > 0

    try:
        if not tabela_ja_existe:
            print(
                f"[{tipo_tabela}] Criando tabela a partir de {caminho_do_zip.name}..."
            )
            conexao_banco.execute(f"""
                CREATE TABLE {tipo_tabela} AS
                SELECT * FROM read_csv('{uri_leitura_duckdb}', sep=';', header=false,
                    encoding='latin-1', columns={codigo_sql_colunas}, strict_mode=false, parallel=false, ignore_errors=true)
            """)
        else:
            print(f"[{tipo_tabela}] Inserindo dados de {caminho_do_zip.name}...")
            conexao_banco.execute(f"""
                INSERT INTO {tipo_tabela}
                SELECT * FROM read_csv('{uri_leitura_duckdb}', sep=';', header=false,
                    encoding='latin-1', columns={codigo_sql_colunas}, strict_mode=false, parallel=false, ignore_errors=true)
            """)
    except duckdb.InvalidInputException:
        _ingerir_com_fallback_utf8(
            caminho_do_zip,
            tipo_tabela,
            codigo_sql_colunas,
            tabela_ja_existe,
            conexao_banco,
        )


def ingerir_todos(diretorio_downloads: Path) -> None:
    """Ingere todos os ZIPs de um diretório.

    Ingere tabelas de referência primeiro e as particionadas depois.
    """
    arquivos_zip_encontrados = list(diretorio_downloads.glob("*.zip"))
    if not arquivos_zip_encontrados:
        print(f"Nenhum arquivo ZIP encontrado em {diretorio_downloads}")
        return

    arquivos_referencia = []
    arquivos_grandes = []

    for arquivo in arquivos_zip_encontrados:
        ultimo_caractere = arquivo.stem[-1]
        eh_digito = ultimo_caractere.isdigit()

        if not eh_digito:
            arquivos_referencia.append(arquivo)
        else:
            arquivos_grandes.append(arquivo)

    arquivos_referencia.sort(key=lambda obj_arquivo: obj_arquivo.name)
    arquivos_grandes.sort(key=lambda obj_arquivo: obj_arquivo.name)

    print(
        f"Iniciando ingestão de {len(arquivos_referencia)} referências e {len(arquivos_grandes)} arquivos grandes."
    )

    for arquivo_ref in arquivos_referencia:
        ingerir(arquivo_ref)

    for arquivo_gnd in arquivos_grandes:
        ingerir(arquivo_gnd)

    print("Ingestão concluída com sucesso!")
