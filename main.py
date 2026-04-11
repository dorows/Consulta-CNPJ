import time
from config import DOWNLOADS_DIR
from database.connection import get_connection
from downloader.download_arquivos import baixar_mes_mais_recente
from ingestor.ingestor import ingerir_todos


def main():
    # print("=== Etapa 1: Download dos arquivos ===")
    # baixar_mes_mais_recente()

    print("\n=== Etapa 2: Ingestão no DuckDB ===")
    inicio_ingestao = time.time()
    ingerir_todos(DOWNLOADS_DIR)
    fim_ingestao = time.time()
    
    tempo_total = fim_ingestao - inicio_ingestao
    print(f"Tempo total de ingestão: {tempo_total:.2f} segundos ({tempo_total / 60:.2f} minutos)")

    print("\n=== Etapa 3: Verificação de integridade ===")
    con = get_connection()
    tabelas = con.execute("SELECT table_name FROM information_schema.tables").fetchall()

    if not tabelas:
        print("Nenhuma tabela encontrada no banco de dados!")
    else:
        for (nome_tabela,) in tabelas:
            qtd = con.execute(f"SELECT COUNT(*) FROM {nome_tabela}").fetchone()[0]
            print(f"Tabela '{nome_tabela}': {qtd:,} registros")


if __name__ == "__main__":
    main()
