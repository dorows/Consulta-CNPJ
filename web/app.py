"""Interface web Streamlit para consulta de dados CNPJ."""

import sys
from pathlib import Path

# Adiciona raiz do projeto ao path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
from database import queries

st.set_page_config(
    page_title="Consulta CNPJ",
    page_icon="🏢",
    layout="wide",
)

# ── Busca ────────────────────────────────────────────────────────────────────

st.title("Consulta CNPJ - Receita Federal")

col_busca, col_uf, col_sit, col_cnae = st.columns([3, 1, 1, 1])

with col_busca:
    termo = st.text_input(
        "Razao Social ou CNPJ",
        placeholder="Ex: PETROBRAS ou 33000167",
    )

with col_uf:
    try:
        ufs = [""] + queries.listar_ufs()
    except Exception:
        ufs = [""]
    filtro_uf = st.selectbox("UF", ufs)

with col_sit:
    filtro_situacao = st.selectbox(
        "Situacao",
        ["", "Ativa", "Baixada", "Suspensa", "Inapta", "Nula"],
    )

with col_cnae:
    filtro_cnae = st.text_input("CNAE", placeholder="Ex: 6204")

filtros = {
    "uf": filtro_uf or None,
    "situacao": filtro_situacao or None,
    "cnae": filtro_cnae or None,
}

# ── Resultados ───────────────────────────────────────────────────────────────

if termo.strip():
    pagina = st.session_state.get("pagina", 1)

    try:
        df, total = queries.buscar_empresas(termo.strip(), filtros, pagina)
    except Exception as e:
        st.error(f"Erro na busca: {e}")
        st.stop()

    if total == 0:
        st.warning("Nenhum resultado encontrado.")
        st.stop()

    st.caption(f"{total} empresa(s) encontrada(s)")

    # Tabela de resultados
    selecao = st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
    )

    # Paginacao
    total_paginas = (total + queries.RESULTADOS_POR_PAGINA - 1) // queries.RESULTADOS_POR_PAGINA
    if total_paginas > 1:
        col_ant, col_info, col_prox = st.columns([1, 2, 1])
        with col_info:
            st.caption(f"Pagina {pagina} de {total_paginas}")
        with col_ant:
            if pagina > 1 and st.button("< Anterior"):
                st.session_state["pagina"] = pagina - 1
                st.rerun()
        with col_prox:
            if pagina < total_paginas and st.button("Proxima >"):
                st.session_state["pagina"] = pagina + 1
                st.rerun()

    # ── Detalhe da empresa selecionada ───────────────────────────────────────

    linhas_selecionadas = selecao.get("selection", {}).get("rows", [])
    if linhas_selecionadas:
        idx = linhas_selecionadas[0]
        cnpj_basico = df.iloc[idx]["CNPJ Basico"]

        st.divider()

        # Dados cadastrais
        dados = queries.obter_dados_cadastrais(cnpj_basico)
        if dados:
            st.subheader(f"{dados['razao_social']}")

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("CNPJ Basico", dados["cnpj_basico"])
            c2.metric("Porte", dados["porte"])
            c3.metric("Simples Nacional", dados["opcao_simples"])
            c4.metric("MEI", dados["opcao_mei"])

            c5, c6 = st.columns(2)
            c5.markdown(f"**Natureza Juridica:** {dados['natureza_juridica']}")
            c6.markdown(f"**Capital Social:** R$ {dados['capital_social']}")

        # Estabelecimentos e Socios lado a lado
        col_estab, col_socios = st.columns(2)

        with col_estab:
            st.subheader("Estabelecimentos")
            df_estab = queries.obter_estabelecimentos(cnpj_basico)
            if df_estab.empty:
                st.info("Nenhum estabelecimento encontrado.")
            else:
                st.dataframe(df_estab, use_container_width=True, hide_index=True)

        with col_socios:
            st.subheader("Socios")
            df_socios = queries.obter_socios(cnpj_basico)
            if df_socios.empty:
                st.info("Nenhum socio encontrado.")
            else:
                st.dataframe(df_socios, use_container_width=True, hide_index=True)
else:
    st.info("Digite uma razao social ou CNPJ para buscar.")
