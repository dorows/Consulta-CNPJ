import pandas as pd

from database.connection import get_connection


SITUACAO_CADASTRAL = {
    1: "Nula",
    2: "Ativa",
    3: "Suspensa",
    4: "Inapta",
    8: "Baixada",
}

PORTE_EMPRESA = {
    0: "Não informado",
    1: "Micro Empresa",
    3: "Empresa de Pequeno Porte",
    5: "Demais",
}

TIPO_SOCIO = {
    1: "Pessoa Jurídica",
    2: "Pessoa Física",
    3: "Estrangeiro",
}

MATRIZ_FILIAL = {
    1: "Matriz",
    2: "Filial",
}

RESULTADOS_POR_PAGINA = 50


def _aplicar_filtros_estabelecimento(where: list[str], params: list, filtros: dict) -> None:
    if filtros.get("uf"):
        where.append("e.uf = ?")
        params.append(filtros["uf"])
    if filtros.get("situacao"):
        codigo = next((k for k, v in SITUACAO_CADASTRAL.items() if v == filtros["situacao"]), None)
        if codigo is not None:
            where.append("e.situacao_cadastral = ?")
            params.append(codigo)
    if filtros.get("cnae"):
        where.append("CAST(e.cnae_principal AS VARCHAR) LIKE ?")
        params.append(f"{filtros['cnae']}%")
    if filtros.get("municipio"):
        where.append("m.descricao LIKE ?")
        params.append(f"%{filtros['municipio'].upper()}%")


def buscar_empresas(termo: str, filtros: dict | None = None, pagina: int = 1) -> tuple[pd.DataFrame, int]:
    con = get_connection()
    filtros = filtros or {}

    somente_digitos = "".join(c for c in termo if c.isdigit())
    eh_cnpj = len(somente_digitos) >= 8 and len(somente_digitos) == len(termo.replace(".", "").replace("/", "").replace("-", ""))

    where = []
    params = []

    if eh_cnpj:
        cnpj_basico = somente_digitos[:8]
        where.append("emp.cnpj_basico = ?")
        params.append(cnpj_basico)
    else:
        where.append("emp.razao_social LIKE ?")
        params.append(f"%{termo.upper()}%")

    _aplicar_filtros_estabelecimento(where, params, filtros)

    clausula_where = " AND ".join(where)

    sql_count = f"""
        SELECT COUNT(DISTINCT emp.cnpj_basico)
        FROM empresas emp
        JOIN estabelecimentos e ON emp.cnpj_basico = e.cnpj_basico
        LEFT JOIN municipios m ON e.cod_municipio = m.codigo
        WHERE {clausula_where}
    """
    resultado = con.execute(sql_count, params).fetchone()
    total = resultado[0] if resultado else 0

    offset = (pagina - 1) * RESULTADOS_POR_PAGINA

    sql = f"""
        SELECT DISTINCT
            emp.cnpj_basico AS "CNPJ Basico",
            emp.razao_social AS "Razao Social",
            nat.descricao AS "Natureza Juridica",
            emp.capital_social AS "Capital Social",
            COALESCE(
                CASE e.situacao_cadastral
                    WHEN 1 THEN 'Nula'
                    WHEN 2 THEN 'Ativa'
                    WHEN 3 THEN 'Suspensa'
                    WHEN 4 THEN 'Inapta'
                    WHEN 8 THEN 'Baixada'
                END, 'Desconhecida'
            ) AS "Situacao",
            e.uf AS "UF"
        FROM empresas emp
        JOIN estabelecimentos e ON emp.cnpj_basico = e.cnpj_basico
        LEFT JOIN naturezas nat ON emp.natureza_juridica = nat.codigo
        LEFT JOIN municipios m ON e.cod_municipio = m.codigo
        WHERE {clausula_where}
        ORDER BY emp.razao_social
        LIMIT {RESULTADOS_POR_PAGINA} OFFSET {offset}
    """
    df = con.execute(sql, params).fetchdf()
    return df, total


def obter_dados_cadastrais(cnpj_basico: str) -> dict | None:
    con = get_connection()

    sql = """
        SELECT
            emp.cnpj_basico,
            emp.razao_social,
            nat.descricao AS natureza_juridica,
            emp.capital_social,
            emp.porte,
            emp.ente_federativo,
            s.opcao_simples,
            s.opcao_mei
        FROM empresas emp
        LEFT JOIN naturezas nat ON emp.natureza_juridica = nat.codigo
        LEFT JOIN simples s ON emp.cnpj_basico = s.cnpj_basico
        WHERE emp.cnpj_basico = ?
    """
    row = con.execute(sql, [cnpj_basico]).fetchone()
    if row is None:
        return None

    return {
        "cnpj_basico": row[0],
        "razao_social": row[1],
        "natureza_juridica": row[2] or "Nao informada",
        "capital_social": row[3] or "0",
        "porte": PORTE_EMPRESA.get(row[4], "Nao informado") if row[4] is not None else "Nao informado",
        "ente_federativo": row[5] or "",
        "opcao_simples": "Sim" if row[6] == "S" else "Nao",
        "opcao_mei": "Sim" if row[7] == "S" else "Nao",
    }


def obter_estabelecimentos(cnpj_basico: str) -> pd.DataFrame:
    con = get_connection()

    sql = """
        SELECT
            e.cnpj_basico || '/' || e.ordem || '-' || e.dv AS "CNPJ",
            CASE e.matriz_filial WHEN 1 THEN 'Matriz' WHEN 2 THEN 'Filial' ELSE '?' END AS "Tipo",
            COALESCE(e.nome_fantasia, '') AS "Nome Fantasia",
            CASE e.situacao_cadastral
                WHEN 1 THEN 'Nula'
                WHEN 2 THEN 'Ativa'
                WHEN 3 THEN 'Suspensa'
                WHEN 4 THEN 'Inapta'
                WHEN 8 THEN 'Baixada'
                ELSE 'Desconhecida'
            END AS "Situacao",
            COALESCE(c.descricao, CAST(e.cnae_principal AS VARCHAR)) AS "CNAE Principal",
            e.uf AS "UF",
            COALESCE(m.descricao, '') AS "Municipio",
            COALESCE(e.tipo_logradouro || ' ' || e.logradouro, '') AS "Endereco"
        FROM estabelecimentos e
        LEFT JOIN cnaes c ON e.cnae_principal = c.codigo
        LEFT JOIN municipios m ON e.cod_municipio = m.codigo
        WHERE e.cnpj_basico = ?
        ORDER BY e.matriz_filial, e.ordem
    """
    return con.execute(sql, [cnpj_basico]).fetchdf()


def obter_socios(cnpj_basico: str) -> pd.DataFrame:
    con = get_connection()

    sql = """
        SELECT
            s.nome_socio AS "Nome",
            CASE s.tipo_socio
                WHEN 1 THEN 'Pessoa Juridica'
                WHEN 2 THEN 'Pessoa Fisica'
                WHEN 3 THEN 'Estrangeiro'
                ELSE '?'
            END AS "Tipo",
            COALESCE(q.descricao, '') AS "Qualificacao",
            s.data_entrada AS "Data Entrada",
            COALESCE(s.nome_representante, '') AS "Representante"
        FROM socios s
        LEFT JOIN qualificacoes q ON s.cod_qualificacao = q.codigo
        WHERE s.cnpj_basico = ?
        ORDER BY s.nome_socio
    """
    return con.execute(sql, [cnpj_basico]).fetchdf()


def obter_estatisticas_empresa(cnpj_basico: str) -> dict:
    con = get_connection()

    stats = {}

    row = con.execute("""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN situacao_cadastral = 2 THEN 1 ELSE 0 END) AS ativas,
            SUM(CASE WHEN situacao_cadastral = 8 THEN 1 ELSE 0 END) AS baixadas,
            SUM(CASE WHEN matriz_filial = 2 THEN 1 ELSE 0 END) AS filiais,
            MIN(data_inicio_atividade) AS data_mais_antiga
        FROM estabelecimentos
        WHERE cnpj_basico = ?
    """, [cnpj_basico]).fetchone()

    if row is None:
        return stats

    stats["total_estabelecimentos"] = row[0]
    stats["estabelecimentos_ativos"] = row[1]
    stats["estabelecimentos_baixados"] = row[2]
    stats["filiais"] = row[3]
    stats["data_inicio"] = row[4]

    if row[4] and row[4] != "00000000" and len(row[4]) == 8:
        try:
            ano = int(row[4][:4])
            stats["idade_anos"] = 2026 - ano
        except ValueError:
            stats["idade_anos"] = None
    else:
        stats["idade_anos"] = None

    resultado_socios = con.execute("""
        SELECT COUNT(*) FROM socios WHERE cnpj_basico = ?
    """, [cnpj_basico]).fetchone()
    qtd_socios = resultado_socios[0] if resultado_socios else 0
    stats["total_socios"] = qtd_socios

    ufs = con.execute("""
        SELECT DISTINCT uf FROM estabelecimentos
        WHERE cnpj_basico = ? AND uf IS NOT NULL
        ORDER BY uf
    """, [cnpj_basico]).fetchall()
    stats["ufs"] = [r[0] for r in ufs]

    cnaes = con.execute("""
        SELECT DISTINCT c.descricao
        FROM estabelecimentos e
        JOIN cnaes c ON e.cnae_principal = c.codigo
        WHERE e.cnpj_basico = ?
    """, [cnpj_basico]).fetchall()
    stats["atividades"] = [r[0] for r in cnaes]

    motivo = con.execute("""
        SELECT DISTINCT mot.descricao
        FROM estabelecimentos e
        JOIN motivos mot ON e.motivo_situacao = mot.codigo
        WHERE e.cnpj_basico = ? AND e.situacao_cadastral = 8
    """, [cnpj_basico]).fetchall()
    stats["motivos_baixa"] = [r[0] for r in motivo]

    return stats


def listar_ufs() -> list[str]:
    con = get_connection()
    rows = con.execute("""
        SELECT DISTINCT uf FROM estabelecimentos
        WHERE uf IS NOT NULL AND LENGTH(uf) = 2
        ORDER BY uf
    """).fetchall()
    return [r[0] for r in rows]
