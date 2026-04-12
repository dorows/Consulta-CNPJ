import time
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DOWNLOADS_DIR
from database.connection import get_connection
from downloader.download_arquivos import baixar_mes_mais_recente
from ingestor.ingestor import ingerir_todos


def executar() -> None:
    print("Etapa 1: Download dos arquivos")
    inicio_download = time.time()
    baixar_mes_mais_recente()
    tempo_download = time.time() - inicio_download
    print(f"Tempo de download: {tempo_download:.2f}s ({tempo_download / 60:.1f} min)")

    print("\nEtapa 2: Ingestão no DuckDB")
    inicio_ingestao = time.time()
    ingerir_todos(DOWNLOADS_DIR)
    fim_ingestao = time.time()

    tempo_total = fim_ingestao - inicio_ingestao
    print(f"Tempo total de ingestão: {tempo_total:.2f} segundos ({tempo_total / 60:.2f} minutos)")

    print("\nEtapa 3: Verificação de integridade")
    con = get_connection()
    tabelas = con.execute("SELECT table_name FROM information_schema.tables").fetchall()

    if not tabelas:
        print("Nenhuma tabela encontrada no banco de dados!")
    else:
        for (nome_tabela,) in tabelas:
            resultado = con.execute(f"SELECT COUNT(*) FROM {nome_tabela}").fetchone()
            qtd = resultado[0] if resultado else 0
            print(f"Tabela '{nome_tabela}': {qtd:,} registros")
