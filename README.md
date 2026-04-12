# Consulta CNPJ - Receita Federal

Aplicacao para consulta de dados publicos do CNPJ, com dados da Receita Federal armazenados em DuckDB e interface web em Streamlit.

## O que faz

- Baixa os dados publicos de CNPJ direto do site da Receita Federal
- Armazena tudo em um banco DuckDB local
- Interface web para buscar empresas por razao social, CNPJ, UF, situacao cadastral e CNAE
- Mostra dados cadastrais, estabelecimentos, socios e estatisticas da empresa

## Como rodar

### Com pip

```bash
git clone https://github.com/dorows/desafio-ceos.git
cd desafio-ceos
pip install -r requirements.txt
streamlit run web/app.py
```

### Com uv

```bash
git clone https://github.com/dorows/desafio-ceos.git
cd desafio-ceos
uv sync
uv run streamlit run web/app.py
```

A interface abre automaticamente no navegador.

## Pipeline de ingestao (opcional)

O banco de dados ja vem pre-carregado com dados de Santa Catarina. Se quiser rodar a ingestao completa com todos os estados (~6.9GB de download, ~60 milhoes de registros):

```bash
python main.py
```

Isso baixa os arquivos da Receita Federal e carrega no DuckDB. Demora bastante.

## Estrutura do projeto

```
├── main.py                  # Roda o pipeline completo (download + ingestao)
├── config.py                # Configuracoes (paths, URLs, constantes)
├── downloader/              # Download dos arquivos da Receita Federal
├── ingestor/                # Leitura dos CSVs e carga no DuckDB
├── schema/                  # Definicao das colunas de cada tabela
├── database/                # Conexao com DuckDB e queries da interface
├── web/app.py               # Interface Streamlit
└── data/                    # Banco DuckDB e arquivos temporarios
```

## Tecnologias

- Python
- DuckDB
- Streamlit
- Dados: Receita Federal (https://dados.gov.br/dados/conjuntos-dados/cadastro-nacional-da-pessoa-juridica---cnpj)
