import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st

from database import queries

st.set_page_config(page_title="Consulta CNPJ", layout="wide")
st.title("Consulta CNPJ - Receita Federal")


def renderizar_filtros() -> tuple[str, dict]:
    col_busca, col_uf, col_sit, col_cnae = st.columns([3, 1, 1, 1])

    with col_busca:
        termo = st.text_input(
            "Razao Social ou CNPJ",
            placeholder="Ex: PETROBRAS ou 33000167",
        )

    with col_uf:
        try:
            opcoes_uf = [""] + queries.listar_ufs()
        except Exception:
            opcoes_uf = [""]
        uf_selecionada = st.selectbox("UF", opcoes_uf)

    with col_sit:
        situacao_selecionada = st.selectbox(
            "Situacao",
            ["", "Ativa", "Baixada", "Suspensa", "Inapta", "Nula"],
        )

    with col_cnae:
        cnae_digitado = st.text_input("CNAE", placeholder="Ex: 6204")

    filtros = {
        "uf": uf_selecionada or None,
        "situacao": situacao_selecionada or None,
        "cnae": cnae_digitado or None,
    }

    return termo.strip(), filtros


def renderizar_paginacao(pagina_atual: int, total_resultados: int) -> None:
    total_paginas = (
        total_resultados + queries.RESULTADOS_POR_PAGINA - 1
    ) // queries.RESULTADOS_POR_PAGINA

    if total_paginas <= 1:
        return

    col_anterior, col_info, col_proxima = st.columns([1, 2, 1])

    with col_info:
        st.caption(f"Pagina {pagina_atual} de {total_paginas}")
    with col_anterior:
        if pagina_atual > 1 and st.button("< Anterior"):
            st.session_state["pagina"] = pagina_atual - 1
            st.rerun()
    with col_proxima:
        if pagina_atual < total_paginas and st.button("Proxima >"):
            st.session_state["pagina"] = pagina_atual + 1
            st.rerun()


def extrair_cnpj_selecionado(df: pd.DataFrame, selecao: Any, total: int) -> str | None:
    if total == 1:
        return df.iloc[0]["CNPJ Basico"]

    linhas_selecionadas = selecao.get("selection", {}).get("rows", [])
    if linhas_selecionadas:
        return df.iloc[linhas_selecionadas[0]]["CNPJ Basico"]

    return None


def renderizar_dados_cadastrais(cnpj_basico: str) -> None:
    dados = queries.obter_dados_cadastrais(cnpj_basico)
    if not dados:
        return

    st.subheader(dados["razao_social"])

    col_cnpj, col_porte, col_simples, col_mei = st.columns(4)
    col_cnpj.metric("CNPJ Basico", dados["cnpj_basico"])
    col_porte.metric("Porte", dados["porte"])
    col_simples.metric("Simples Nacional", dados["opcao_simples"])
    col_mei.metric("MEI", dados["opcao_mei"])

    col_natureza, col_capital = st.columns(2)
    col_natureza.markdown(f"**Natureza Juridica:** {dados['natureza_juridica']}")
    col_capital.markdown(f"**Capital Social:** R$ {dados['capital_social']}")


def renderizar_resumo_empresa(cnpj_basico: str) -> None:
    estatisticas = queries.obter_estatisticas_empresa(cnpj_basico)

    st.subheader("Resumo")

    col_estab, col_ativos, col_filiais, col_socios = st.columns(4)
    col_estab.metric("Estabelecimentos", estatisticas["total_estabelecimentos"])
    col_ativos.metric("Ativos", estatisticas["estabelecimentos_ativos"])
    col_filiais.metric("Filiais", estatisticas["filiais"])
    col_socios.metric("Socios", estatisticas["total_socios"])

    col_idade, col_ufs, col_atividades = st.columns(3)
    if estatisticas["idade_anos"] is not None:
        col_idade.metric("Idade", f"{estatisticas['idade_anos']} anos")
    if estatisticas["ufs"]:
        col_ufs.markdown(f"**UFs:** {', '.join(estatisticas['ufs'])}")
    if estatisticas["atividades"]:
        col_atividades.markdown(
            f"**Atividades:** {', '.join(estatisticas['atividades'][:3])}"
        )

    if estatisticas["motivos_baixa"]:
        st.warning(f"Motivo(s) de baixa: {', '.join(estatisticas['motivos_baixa'])}")


def renderizar_estabelecimentos_e_socios(cnpj_basico: str) -> None:
    col_estab, col_socios = st.columns(2)

    with col_estab:
        st.subheader("Estabelecimentos")
        df_estabelecimentos = queries.obter_estabelecimentos(cnpj_basico)
        if df_estabelecimentos.empty:
            st.info("Nenhum estabelecimento encontrado.")
        else:
            st.dataframe(df_estabelecimentos, use_container_width=True, hide_index=True)

    with col_socios:
        st.subheader("Socios")
        df_socios = queries.obter_socios(cnpj_basico)
        if df_socios.empty:
            st.info("Nenhum socio encontrado.")
        else:
            st.dataframe(df_socios, use_container_width=True, hide_index=True)


def renderizar_detalhes_empresa(cnpj_basico: str) -> None:
    st.divider()
    renderizar_dados_cadastrais(cnpj_basico)
    renderizar_resumo_empresa(cnpj_basico)
    renderizar_estabelecimentos_e_socios(cnpj_basico)


# Fluxo principal

termo_busca, filtros_ativos = renderizar_filtros()

if not termo_busca:
    st.info("Digite uma razao social ou CNPJ para buscar.")
    st.stop()

pagina = st.session_state.get("pagina", 1)

try:
    df_resultados, total_resultados = queries.buscar_empresas(
        termo_busca, filtros_ativos, pagina
    )
except Exception as e:
    st.error(f"Erro na busca: {e}")
    st.stop()

if total_resultados == 0:
    st.warning("Nenhum resultado encontrado.")
    st.stop()

st.caption(f"{total_resultados} empresa(s) encontrada(s)")

selecao = st.dataframe(
    df_resultados,
    use_container_width=True,
    hide_index=True,
    on_select="rerun",
    selection_mode="single-row",
)

renderizar_paginacao(pagina, total_resultados)

cnpj_selecionado = extrair_cnpj_selecionado(df_resultados, selecao, total_resultados)

if cnpj_selecionado:
    renderizar_detalhes_empresa(cnpj_selecionado)
