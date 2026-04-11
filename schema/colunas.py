"""Colunas por tipo de arquivo do CNPJ (Receita Federal).

Todas as colunas usam tipos otimizados para DuckDB (SMALLINT/INTEGER para códigos,
VARCHAR para texto e campos com zeros à esquerda ou datas inválidas como "00000000").

COLUNAS_DESCARTADAS: colunas lidas do CSV (posicional) mas não armazenadas no banco.
Para restaurar uma coluna, remova-a do set correspondente.
"""

# tabelas de referência (2 colunas cada)

CNAES = {"codigo": "INTEGER", "descricao": "VARCHAR"}
MOTIVOS = {"codigo": "SMALLINT", "descricao": "VARCHAR"}
MUNICIPIOS = {"codigo": "INTEGER", "descricao": "VARCHAR"}
NATUREZAS = {"codigo": "SMALLINT", "descricao": "VARCHAR"}
PAISES = {"codigo": "SMALLINT", "descricao": "VARCHAR"}
QUALIFICACOES = {"codigo": "SMALLINT", "descricao": "VARCHAR"}

# tabelas principais

# join com o resto sempre pelo cnpj_basico
EMPRESAS = {
    "cnpj_basico": "VARCHAR",  # chave de join (8 dígitos, zeros à esquerda)
    "razao_social": "VARCHAR",
    "natureza_juridica": "SMALLINT",  # → NATUREZAS
    "qualificacao_responsavel": "SMALLINT",  # → QUALIFICACOES
    "capital_social": "VARCHAR",  # ex: "1000,00" (vírgula como decimal)
    "porte": "SMALLINT",  # 01=ME, 03=EPP, 05=Demais, 00=N/A
    "ente_federativo": "VARCHAR",
}

# CNPJ completo = cnpj_basico + ordem + dv
ESTABELECIMENTOS = {
    "cnpj_basico": "VARCHAR",  # zeros à esquerda
    "ordem": "VARCHAR",  # zeros à esquerda
    "dv": "VARCHAR",  # zeros à esquerda
    "matriz_filial": "SMALLINT",  # 1=Matriz, 2=Filial
    "nome_fantasia": "VARCHAR",
    "situacao_cadastral": "SMALLINT",  # 02=Ativa, 08=Baixada...
    "data_situacao_cadastral": "VARCHAR",  # YYYYMMDD ou "00000000"
    "motivo_situacao": "SMALLINT",  # → MOTIVOS
    "cidade_exterior": "VARCHAR",
    "cod_pais": "SMALLINT",  # → PAISES
    "data_inicio_atividade": "VARCHAR",  # YYYYMMDD ou "00000000"
    "cnae_principal": "INTEGER",  # → CNAES
    "cnae_secundarios": "VARCHAR",  # lista separada por vírgula
    "tipo_logradouro": "VARCHAR",
    "logradouro": "VARCHAR",
    "numero": "VARCHAR",
    "complemento": "VARCHAR",
    "bairro": "VARCHAR",
    "cep": "VARCHAR",  # zeros à esquerda
    "uf": "VARCHAR",
    "cod_municipio": "INTEGER",  # → MUNICIPIOS (código RF, não IBGE)
    "ddd1": "VARCHAR",
    "telefone1": "VARCHAR",
    "ddd2": "VARCHAR",
    "telefone2": "VARCHAR",
    "ddd_fax": "VARCHAR",
    "fax": "VARCHAR",
    "email": "VARCHAR",
    "situacao_especial": "VARCHAR",
    "data_situacao_especial": "VARCHAR",
}

SOCIOS = {
    "cnpj_basico": "VARCHAR",  # zeros à esquerda
    "tipo_socio": "SMALLINT",  # 1=PJ, 2=PF, 3=Estrangeiro
    "nome_socio": "VARCHAR",
    "cpf_cnpj_socio": "VARCHAR",  # mascarado por LGPD
    "cod_qualificacao": "SMALLINT",  # → QUALIFICACOES
    "data_entrada": "VARCHAR",  # YYYYMMDD ou "00000000"
    "cod_pais": "SMALLINT",  # → PAISES (só estrangeiros)
    "cpf_representante": "VARCHAR",  # mascarado
    "nome_representante": "VARCHAR",
    "cod_qualificacao_representante": "SMALLINT",  # → QUALIFICACOES
    "faixa_etaria": "SMALLINT",  # 1=0-12 ... 9=+80
}

SIMPLES = {
    "cnpj_basico": "VARCHAR",  # zeros à esquerda
    "opcao_simples": "VARCHAR",  # S/N
    "data_entrada_simples": "VARCHAR",  # YYYYMMDD ou "00000000"
    "data_saida_simples": "VARCHAR",
    "opcao_mei": "VARCHAR",  # S/N
    "data_entrada_mei": "VARCHAR",
    "data_saida_mei": "VARCHAR",
}

# Colunas lidas do CSV mas não armazenadas. Para restaurar: remova do set.

COLUNAS_DESCARTADAS: dict[str, set[str]] = {
    "estabelecimentos": {
        "data_situacao_cadastral",  # não exibida na UI
        "cnae_secundarios",  # lista longa, não exibida na UI
        "numero",  # endereço detalhado não exibido
        "complemento",  # endereço detalhado não exibido
        "bairro",  # endereço detalhado não exibido
        "cep",  # endereço detalhado não exibido
        "cidade_exterior",  # irrelevante para empresas nacionais
        "cod_pais",  # irrelevante para empresas nacionais
        "ddd1",
        "telefone1",
        "ddd2",
        "telefone2",
        "ddd_fax",
        "fax",
        "situacao_especial",  # evento raro
        "data_situacao_especial",  # evento raro
    },
    "socios": {
        "cpf_cnpj_socio",  # mascarado por LGPD, não exibido
        "cpf_representante",  # mascarado por LGPD, não exibido
        "cod_qualificacao_representante",  # não exibido na UI
        "faixa_etaria",  # não exibido na UI
    },
}

# nome do tipo → schema (ex: "empresas0" → rstrip digits → "empresas" → EMPRESAS)

COLUNAS_POR_TIPO: dict[str, dict[str, str]] = {
    "cnaes": CNAES,
    "motivos": MOTIVOS,
    "municipios": MUNICIPIOS,
    "naturezas": NATUREZAS,
    "paises": PAISES,
    "qualificacoes": QUALIFICACOES,
    "empresas": EMPRESAS,
    "estabelecimentos": ESTABELECIMENTOS,
    "socios": SOCIOS,
    "simples": SIMPLES,
}
