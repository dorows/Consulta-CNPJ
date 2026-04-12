# Consulta CNPJ - Receita Federal

Aplicacao para consulta de dados publicos do CNPJ, com dados da Receita Federal armazenados em DuckDB e interface web em Streamlit.

## O que faz

- Baixa os dados publicos de CNPJ direto do site da Receita Federal
- Armazena tudo em um banco DuckDB local
- Interface web para buscar empresas por razao social, CNPJ, UF, situacao cadastral e CNAE
- Mostra dados cadastrais, estabelecimentos, socios e estatisticas da empresa

## Requisitos

- Python 3.14+

## Como rodar

### Com pip

```bash
git clone https://github.com/dorows/desafio-ceos.git
cd desafio-ceos
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py            # faz download e ingestao dos dados
streamlit run web/app.py  # roda a pagina web
```

### Com uv

```bash
git clone https://github.com/dorows/desafio-ceos.git
cd desafio-ceos
uv sync
uv run main.py
uv run streamlit run web/app.py
```

### Tempo estimado do pipeline

O `main.py` baixa ~7GB de dados da Receita Federal e carrega no DuckDB. E um processo pesado:

- **Download**: ~15 min (depende da conexao)
- **Ingestao**: ~5 min (depende do hardware, usa bastante CPU e disco)

Se você já possui os arquivos `.zip` do mês mais recente da Receita Federal, basta colocá-los em `data/downloads/` antes de rodar o `main.py`. O pipeline detecta os arquivos já presentes e pula o download, fazendo apenas a ingestão.

Para rodar o pipeline novamente, é necessário deletar o arquivo do banco manualmente (`data/cnpj.duckdb`) antes de executar o `main.py`.

Após concluir, rode o Streamlit e a interface abre automaticamente no navegador.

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

## Uso de IA

Foram utilizados os modelos Claude Opus 4.6 (via Claude Code) e Gemini 3.1 Preview para auxiliar no entendimento do funcionamento da base de dados da Receita Federal e na assistência à escrita do código.

## Vídeo de apresentação

[Assistir no YouTube](https://youtu.be/3C-nRRgT2Zc)
