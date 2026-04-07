from downloader.download_arquivos import baixar_mes_mais_recente

arquivos = baixar_mes_mais_recente()
for p in arquivos:
    print(p.name, p.stat().st_size)
