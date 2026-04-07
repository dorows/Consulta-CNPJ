"""Definição de colunas para cada tipo de arquivo do CNPJ.

Fonte: Receita Federal — metadados validados contra dados reais.
Todas as colunas como VARCHAR: os dados têm inconsistências (datas "00000000",
decimais com vírgula, campos vazios) que exigem tratamento posterior.
"""

# ── Tabelas de referência (2 colunas cada) ───────────────────────────────────

CNAES = {"codigo": "VARCHAR", "descricao": "VARCHAR"}
MOTIVOS = {"codigo": "VARCHAR", "descricao": "VARCHAR"}
MUNICIPIOS = {"codigo": "VARCHAR", "descricao": "VARCHAR"}
NATUREZAS = {"codigo": "VARCHAR", "descricao": "VARCHAR"}
PAISES = {"codigo": "VARCHAR", "descricao": "VARCHAR"}
QUALIFICACOES = {"codigo": "VARCHAR", "descricao": "VARCHAR"}

# ── Tabelas principais ────────────────────────────────────────────────────────

# 7 colunas — dados da empresa (não do estabelecimento)
# join com o resto sempre pelo cnpj_basico
EMPRESAS = {
    "cnpj_basico": "VARCHAR",        # chave de join (8 dígitos)
    "razao_social": "VARCHAR",
    "natureza_juridica": "VARCHAR",  # → NATUREZAS
    "qualificacao_responsavel": "VARCHAR",  # → QUALIFICACOES
    "capital_social": "VARCHAR",     # ex: "1000,00" (vírgula como decimal)
    "porte": "VARCHAR",              # 01=ME, 03=EPP, 05=Demais, 00=N/A
    "ente_federativo": "VARCHAR",
}

# 30 colunas — endereço e situação de cada estabelecimento físico
# CNPJ completo = cnpj_basico + ordem + dv
ESTABELECIMENTOS = {
    "cnpj_basico": "VARCHAR",
    "ordem": "VARCHAR",
    "dv": "VARCHAR",
    "matriz_filial": "VARCHAR",             # 1=Matriz, 2=Filial
    "nome_fantasia": "VARCHAR",
    "situacao_cadastral": "VARCHAR",        # 02=Ativa, 08=Baixada...
    "data_situacao_cadastral": "VARCHAR",   # YYYYMMDD ou "00000000"
    "motivo_situacao": "VARCHAR",           # → MOTIVOS
    "cidade_exterior": "VARCHAR",
    "cod_pais": "VARCHAR",                  # → PAISES
    "data_inicio_atividade": "VARCHAR",
    "cnae_principal": "VARCHAR",            # → CNAES
    "cnae_secundarios": "VARCHAR",          # lista separada por vírgula → CNAES
    "tipo_logradouro": "VARCHAR",
    "logradouro": "VARCHAR",
    "numero": "VARCHAR",
    "complemento": "VARCHAR",
    "bairro": "VARCHAR",
    "cep": "VARCHAR",
    "uf": "VARCHAR",
    "cod_municipio": "VARCHAR",             # → MUNICIPIOS (código RF, não IBGE)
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

# 11 colunas — sócios e administradores
SOCIOS = {
    "cnpj_basico": "VARCHAR",
    "tipo_socio": "VARCHAR",                # 1=PJ, 2=PF, 3=Estrangeiro
    "nome_socio": "VARCHAR",
    "cpf_cnpj_socio": "VARCHAR",            # mascarado por LGPD
    "cod_qualificacao": "VARCHAR",          # → QUALIFICACOES
    "data_entrada": "VARCHAR",
    "cod_pais": "VARCHAR",                  # → PAISES (só estrangeiros)
    "cpf_representante": "VARCHAR",         # mascarado
    "nome_representante": "VARCHAR",
    "cod_qualificacao_representante": "VARCHAR",  # → QUALIFICACOES
    "faixa_etaria": "VARCHAR",              # 1=0-12 ... 9=+80
}

# 7 colunas — histórico do Simples Nacional e MEI
SIMPLES = {
    "cnpj_basico": "VARCHAR",
    "opcao_simples": "VARCHAR",         # S/N
    "data_entrada_simples": "VARCHAR",  # YYYYMMDD ou "00000000"
    "data_saida_simples": "VARCHAR",
    "opcao_mei": "VARCHAR",             # S/N
    "data_entrada_mei": "VARCHAR",
    "data_saida_mei": "VARCHAR",
}

# ── Mapeamento nome do tipo → colunas ────────────────────────────────────────
# usado pelo pipeline para detectar o schema pelo nome do arquivo
# ex: "Empresas0.zip" → stem "empresas0" → rstrip digits → "empresas" → EMPRESAS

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
