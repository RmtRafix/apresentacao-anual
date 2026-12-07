"""Apresentação anual Droga Clara — janeiro a outubro, 2026 vs 2025."""

from pathlib import Path

import streamlit as st

from datetime import datetime

from analytics import (
    SOURCE,
    CACHE,
    build_dataset,
    dataset_for_bricks,
    fmt_brl,
    fmt_mi,
    fmt_num,
    fmt_part,
    fmt_pct,
    fmt_pp,
    line_display,
    ranking_display,
    sku_display,
)
from oportunidades import build_oportunidades
from charts import (
    barras_horizontais,
    crescimento_comparado,
    crescimento_mensal,
    faturamento_mensal,
    participacao_e_crescimento,
    share_mensal,
)
from pdf_report import build_pdf

ROOT = Path(__file__).resolve().parent
LOGO = ROOT / "assets" / "logo.png"

st.set_page_config(
    page_title="Droga Clara · Apresentação anual",
    page_icon="❤️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    header[data-testid="stHeader"] {
        background: rgba(255,255,255,.94);
        height: 3rem;
    }
    [data-testid="stAppDeployButton"],
    [data-testid="stToolbarActions"],
    #MainMenu,
    [data-testid="stStatusWidget"] {display: none !important;}
    [data-testid="stExpandSidebarButton"] {
        display: inline-flex !important;
        visibility: visible !important;
    }
    .block-container, [data-testid="stMainBlockContainer"] {
        padding-top: 3.4rem; padding-bottom: 2rem;
        max-width: 1720px; padding-left: 1.4rem; padding-right: 1.4rem;
    }
    div[data-testid="stTabs"] button {font-weight: 650;}
    .chart-title {color: #0B2E6B; font-weight: 700; font-size: 1.05rem; margin: 0.6rem 0 0; line-height: 1.3;}
    .hero {
        background: linear-gradient(100deg, #E10600 0%, #7A2EA8 42%, #0B2E6B 100%);
        color: white; border-radius: 18px; padding: 28px 32px 24px; margin-bottom: 16px;
    }
    .hero h1 {color: white; font-size: 2.1rem; margin: 8px 0 4px; letter-spacing: -0.03em;}
    .hero p {color: rgba(255,255,255,.88); margin: 0; font-size: 1.02rem;}
    .eyebrow {letter-spacing: .14em; font-size: .75rem; font-weight: 700; opacity: .85;}
    .note, .warn {
        border-radius: 12px; padding: 12px 14px; margin: 8px 0 14px;
        line-height: 1.45;
    }
    .note {background: #F4F7FB; border-left: 4px solid #0B2E6B;}
    .warn {background: #FFF6F5; border-left: 4px solid #E10600;}
    .card {
        background: white; border: 1px solid #E6EAF1; border-radius: 14px;
        padding: 14px 14px 12px; margin-bottom: 12px;
        box-shadow: 0 1px 2px rgba(11,46,107,.05); min-height: 168px;
    }
    .card.prescricao {padding: 16px 16px 14px; border-color: #D5DEEE;}
    .card-head {display: flex; align-items: center; gap: 10px; margin-bottom: 10px;}
    .ico {
        width: 36px; height: 36px; flex: none; color: #0B2E6B;
        background: #F4F7FB; border-radius: 10px;
        display: flex; align-items: center; justify-content: center;
    }
    .ico svg {width: 20px; height: 20px;}
    .card .area {color: #0B2E6B; font-weight: 700; font-size: 1rem; line-height: 1.2;}
    .peso-badge {color: #5C6B7A; font-size: .78rem; margin-top: 2px;}
    .figs {display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 8px;}
    .figs div {background: #F7F9FC; border-radius: 8px; padding: 6px 8px;}
    .figs span {display: block; color: #5C6B7A; font-size: .72rem;}
    .figs b {color: #1C2430; font-size: .95rem;}
    .figs em {display: block; color: #0B2E6B; font-style: normal; font-size: .72rem; font-weight: 700;}
    .chips {display: flex; flex-wrap: wrap; gap: 6px 10px; color: #5C6B7A; font-size: .75rem;}
    .rx-mini {margin-top: 10px; padding-top: 8px; border-top: 1px solid #E6EAF1;}
    .rx-h {color: #5C6B7A; font-size: .68rem; font-weight: 700;}
    .rx-line {display: grid; grid-template-columns: 1.15fr .72fr .72fr .78fr .78fr; gap: 2px; font-size: .72rem; padding: 2px 0; color: #1C2430;}
    .rx-line b {font-weight: 650;}
    .pair {display: flex; justify-content: space-between; gap: 12px; font-size: .92rem; padding: 2px 0;}
    .pair span {color: #5C6B7A;}
    .up {color: #0E7A45; font-weight: 700;}
    .down {color: #B42318; font-weight: 700;}
    div[data-testid="stMetric"] {
        background: white; border: 1px solid #E6EAF1; border-top: 3px solid #E10600;
        border-radius: 12px; padding: 10px 14px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Lendo a base e montando os números...")
def get_data(_stamp: tuple) -> dict:
    # Vitaminas é o não medicamento OTC.
    return build_dataset()


@st.cache_data(show_spinner="Filtrando os bricks...")
def get_data_bricks(_stamp: tuple, bricks: tuple[str, ...]) -> dict:
    return dataset_for_bricks(bricks)


def _stamp() -> tuple:
    marks = []
    for path in (SOURCE, CACHE):
        marks.append(path.stat().st_mtime if path.exists() else 0)
    return tuple(marks)


def note(text: str, kind: str = "note"):
    st.markdown(f'<div class="{kind}">{text}</div>', unsafe_allow_html=True)


def tone(value) -> str:
    if value is None:
        return ""
    return "up" if value >= 0 else "down"


_element_seq = 0


def _element_key(prefix: str) -> str:
    global _element_seq
    _element_seq += 1
    return f"{prefix}-{_element_seq}"


def show_chart(fig):
    title = fig.layout.title.text if fig.layout.title and fig.layout.title.text else ""
    if title:
        fig.update_layout(title_text="", margin=dict(t=40, l=12, r=16, b=16))
        st.markdown(f'<p class="chart-title">{title}</p>', unsafe_allow_html=True)
    # Sem bricks, vários gráficos ficam zerados e iguais. O Streamlit exige chave única.
    st.plotly_chart(fig, width="stretch", key=_element_key("chart"))


def show_table(frame, height=480):
    st.dataframe(frame, hide_index=True, width="stretch", height=height, key=_element_key("table"))


def _part(num, den):
    if not den:
        return num * 0
    return num / den


def metric_row(items: list[tuple[str, str, str | None]]):
    columns = st.columns(len(items))
    for column, (label, value, delta) in zip(columns, items):
        column.metric(label, value, delta if delta else None)


def _icon(area_id: str) -> str:
    paths = {
        "PRESCRICAO": '<path d="M6.8 13.4a3.3 3.3 0 0 1 .2-4.6l3.8-3.8a3.3 3.3 0 0 1 4.6 4.6l-3.8 3.8a3.3 3.3 0 0 1-4.8 0z"/><path d="M9.2 8.8l4 4"/><circle cx="17.2" cy="16.6" r="2.5"/><path d="M17.2 14.4v4.4"/>',
        "MIP": '<circle cx="8.2" cy="12" r="3.3"/><path d="M8.2 9.1v5.8"/><circle cx="15.8" cy="12" r="3.3"/><path d="M13.4 12h4.8"/>',
        "HIGIENE PESSOAL, PERFUMARIA E COSMETICOS": '<path d="M12 3s5 5.2 5 9a5 5 0 0 1-10 0c0-3.8 5-9 5-9z"/>',
        "ALIMENTOS, BEBIDAS E CONVENIENCIA": '<path d="M6 8h12l-1 12H7z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>',
        "CUIDADO BEBE/INFANTIL": '<path d="M10 2.5h4"/><path d="M11 2.5v2h2v-2"/><path d="M8 4.6h8v2.2H8z"/><path d="M9.2 6.8h5.6l1.3 2.3v8.2a2 2 0 0 1-2 2h-4.2a2 2 0 0 1-2-2V9.1z"/><path d="M7.6 13.2h8.8"/>',
        "DERMOCOSMETICO": '<path d="M8 9h8v11H8z"/><path d="M10 9V6h4v3"/><path d="M8 13h8"/>',
        "CUIDADOS AO PACIENTE": '<path d="M12 20s-7-4.4-7-9a4 4 0 0 1 7-2 4 4 0 0 1 7 2c0 4.6-7 9-7 9z"/>',
        "SAUDE SEXUAL E SAUDE MASCULINA": '<circle cx="12" cy="7" r="3"/><path d="M5 20v-2a4 4 0 0 1 4-4h6a4 4 0 0 1 4 4v2"/>',
        "TRATAMENTOS DERMATOLOGICOS": '<path d="M8 4h5l3 4v12H8z"/><path d="M8 10h8"/>',
        "NUTRICOSMETICOS": '<path d="M12 20c-5-3-7-6.2-7-9.2C5 8 7 6.5 9 7.2 10 5 14 5 15 7.2 17 6.5 19 8 19 10.8 19 13.8 17 17 12 20z"/>',
        "N/A": '<circle cx="12" cy="12" r="8"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.2 2.4c-.7.3-1.2.8-1.2 1.6"/><path d="M12 17h.01"/>',
    }
    body = paths.get(area_id, paths["N/A"])
    return (
        f'<span class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{body}</svg></span>'
    )


def _rx_lines(rows) -> str:
    lines = []
    for row in rows:
        lines.append(
            '<div class="rx-line">'
            f"<b>{row['setor'].replace('RX ', '')}</b>"
            f"<span>{fmt_part(row['part_mkt'])}</span>"
            f"<span>{fmt_part(row['part_dc'])}</span>"
            f"<span class='{tone(row['cresc_mkt'])}'>{fmt_pct(row['cresc_mkt'])}</span>"
            f"<span class='{tone(row['cresc_dc'])}'>{fmt_pct(row['cresc_dc'])}</span>"
            "</div>"
        )
    return (
        '<div class="rx-mini">'
        '<div class="rx-line rx-h"><span>RX desta área</span><span>% merc.</span><span>% DC</span><span>Cresc.</span><span>Cresc. DC</span></div>'
        + "".join(lines)
        + "</div>"
    )


def _area_card(row, rx_prescricao=None) -> str:
    peso = rede = ""
    if "peso_mkt" in row.index and row.peso_mkt == row.peso_mkt:
        peso = f'<div class="peso-badge">{fmt_part(row.peso_mkt)} do mercado</div>'
        rede = f"<em>{fmt_part(row.peso_dc)} da rede</em>"
    extra = ""
    css = "card"
    if rx_prescricao and row.area_id == "PRESCRICAO":
        extra = _rx_lines(rx_prescricao)
        css = "card prescricao"
    return f"""
        <div class="{css}">
          <div class="card-head">
            {_icon(row.area_id)}
            <div><div class="area">{row.area}</div>{peso}</div>
          </div>
          <div class="figs">
            <div><span>Mercado 2026</span><b>{fmt_mi(row.mkt26)}</b></div>
            <div><span>Droga Clara</span><b>{fmt_mi(row.dc26)}</b>{rede}</div>
          </div>
          <div class="chips">
            <span>Mercado <b class="{tone(row.cresc_mkt)}">{fmt_pct(row.cresc_mkt)}</b></span>
            <span>DC <b class="{tone(row.cresc_dc)}">{fmt_pct(row.cresc_dc)}</b></span>
            <span>Conc. <b class="{tone(row.cresc_conc)}">{fmt_pct(row.cresc_conc)}</b></span>
            <span>Share <b>{fmt_part(row.share26, 2)}</b></span>
          </div>
          {extra}
        </div>
    """


def area_cards(areas, rx_prescricao=None):
    frame = areas.reset_index(drop=True)
    columns = st.columns(3)
    for index, (_, row) in enumerate(frame.iterrows()):
        with columns[index % 3]:
            st.markdown(_area_card(row, rx_prescricao), unsafe_allow_html=True)


def page_capa(data):
    total = data["total"]
    left, right = st.columns([1.3, 1])
    with left:
        st.markdown(
            f"""
            <div class="hero">
              <div class="eyebrow">DROGA CLARA · IQVIA · ÁREA TRABALHADA</div>
              <h1>Apresentação anual</h1>
              <p>{data["periodo"]}. Mercado = Droga Clara + concorrentes.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        if LOGO.exists():
            st.image(str(LOGO), width=420)
    metric_row(
        [
            ("Crescimento Droga Clara", fmt_pct(total["cresc_dc"], 2), fmt_pct(total["cresc_un_dc"]) + " un."),
            ("Faturamento Droga Clara", fmt_mi(total["dc26"]), None),
            ("Faturamento do mercado", fmt_mi(total["mkt26"]), fmt_pct(total["cresc_mkt"], 2)),
            ("Share Droga Clara", fmt_part(total["share26"], 2), fmt_pp(total["share_pp"], 2)),
        ]
    )
    note(data["insights"]["dc"])
    linhas = data["linhas"].reset_index()
    tabela = linhas[["linha", "nota", "part_mkt26", "cresc_mkt"]].rename(
        columns={
            "linha": "Linha",
            "nota": "O que entra",
            "part_mkt26": "Part. mercado 2026",
            "cresc_mkt": "Cresc. mercado",
        }
    )
    tabela["Part. mercado 2026"] = tabela["Part. mercado 2026"].map(fmt_part)
    tabela["Cresc. mercado"] = tabela["Cresc. mercado"].map(fmt_pct)
    show_table(tabela, 220)


def page_mercado(data):
    total = data["total"]
    linhas = data["linhas"]
    st.subheader("Mercado da área trabalhada")
    note(data["insights"]["mercado"])
    metric_row(
        [
            ("Faturamento 2026", fmt_mi(total["mkt26"]), fmt_pct(total["cresc_mkt"], 2)),
            ("Faturamento 2025", fmt_mi(total["mkt25"]), None),
            ("Unidades 2026", fmt_num(total["un_mkt26"]), fmt_pct(total["cresc_un_mkt"])),
            ("Concorrentes 2026", fmt_mi(total["conc26"]), fmt_pct(total["cresc_conc"], 2)),
        ]
    )
    left, right = st.columns(2)
    with left:
        show_chart(
            participacao_e_crescimento(
                linhas.index,
                linhas["part_mkt25"],
                linhas["part_mkt26"],
                linhas["cresc_mkt"],
                "Participação no mercado e crescimento da linha",
            )
        )
        note("Barras: participação da linha no faturamento do mercado. Linha preta, no eixo da direita: crescimento 2026 vs 2025.")
    with right:
        show_chart(faturamento_mensal(data["monthly"], "Faturamento mensal do mercado", "mkt"))
    show_table(line_display(linhas, "mkt"), 220)


def page_dc(data):
    total = data["total"]
    linhas = data["linhas"]
    st.subheader("Droga Clara")
    note(data["insights"]["dc"])
    metric_row(
        [
            ("Faturamento 2026", fmt_mi(total["dc26"]), fmt_pct(total["cresc_dc"], 2)),
            ("Faturamento 2025", fmt_mi(total["dc25"]), None),
            ("Unidades 2026", fmt_num(total["un_dc26"]), fmt_pct(total["cresc_un_dc"])),
            ("Share no mercado", fmt_part(total["share26"], 2), fmt_pp(total["share_pp"], 2)),
        ]
    )
    left, right = st.columns(2)
    with left:
        show_chart(
            participacao_e_crescimento(
                linhas.index,
                linhas["part_dc25"],
                linhas["part_dc26"],
                linhas["cresc_dc"],
                "Participação na Droga Clara e crescimento da linha",
            )
        )
        note("Barras: participação da linha no faturamento da Droga Clara. Linha preta: crescimento da Droga Clara naquela linha.")
    with right:
        show_chart(faturamento_mensal(data["monthly"], "Faturamento mensal da Droga Clara", "dc"))
    show_table(line_display(linhas, "dc"), 220)


def page_med(data):
    med = data["med"]
    depts = data["depts"]
    st.subheader("Medicamentos")
    note(
        "Recorte dos seis setores de medicamento: RX Promovido, RX Trade, RX Genérico, MIP Marca, MIP Trade e MIP Genérico. "
        + data["insights"]["med"]
    )
    metric_row(
        [
            ("Mercado 2026", fmt_mi(med["mkt26"]), fmt_pct(med["cresc_mkt"])),
            ("Droga Clara 2026", fmt_mi(med["dc26"]), fmt_pct(med["cresc_dc"])),
            ("Share DC em medicamentos", fmt_part(med["share26"], 2), fmt_pp(med["share_pp"], 2)),
            ("Cresc. concorrentes", fmt_pct(med["cresc_conc"]), None),
        ]
    )
    left, right = st.columns(2)
    with left:
        show_chart(
            participacao_e_crescimento(
                depts["area"],
                _part(depts["mkt25"], med["mkt25"]),
                _part(depts["mkt26"], med["mkt26"]),
                depts["cresc_mkt"],
                "Participação no mercado de medicamentos",
            )
        )
    with right:
        show_chart(
            participacao_e_crescimento(
                depts["area"],
                _part(depts["dc25"], med["dc25"]),
                _part(depts["dc26"], med["dc26"]),
                depts["cresc_dc"],
                "Participação nos medicamentos da Droga Clara",
            )
        )
    note(
        "“Outras áreas” é medicamento vendido fora de Prescrição, MIP e Trat. Dermatológicos. "
        "A participação reparte todos os medicamentos da Droga Clara."
    )
    tabela = depts.copy()
    view = {
        "Departamento": tabela["area"],
        "Mercado 2026": tabela["mkt26"].map(fmt_mi),
        "Cresc. mercado": tabela["cresc_mkt"].map(fmt_pct),
        "DC 2026": tabela["dc26"].map(fmt_mi),
        "Cresc. DC": tabela["cresc_dc"].map(fmt_pct),
        "Part. no med. DC": tabela["part_dc"].map(fmt_part),
        "Part. no trio": [
            "–" if value != value or value is None else fmt_part(value) for value in tabela["part_dc_trio"]
        ],
        "Share DC": tabela["share26"].map(lambda v: fmt_part(v, 2)),
    }
    import pandas as pd

    show_table(pd.DataFrame(view), 240)


def page_prescricao(data):
    st.subheader("Prescrição — SKUs que mais acrescentaram reais")
    note(
        "Top 10 da área Prescrição pela variação de faturamento da Droga Clara. "
        "Cada linha é um SKU (EAN): a mesma descrição pode existir em mais de um fabricante e não foi somada. "
        "Share DC = faturamento da rede ÷ mercado daquele SKU."
    )
    top = data["top_prescricao"]
    if top.empty:
        st.info("Não há venda de prescrição neste recorte.")
        return
    labels = [nome if len(nome) <= 46 else nome[:45] + "…" for nome in top["produto"]]
    show_chart(
        barras_horizontais(
            labels,
            top["delta_dc"] / 1e6,
            "Variação de faturamento da Droga Clara, R$ milhões",
            "Δ R$ milhões vs 2025",
            "%{y}<br>Δ R$ %{x:.2f} mi<extra></extra>",
            "#E10600",
        )
    )
    show_table(sku_display(top), 420)


def page_ranking(title, intro, labs, produtos):
    st.subheader(title)
    note(intro)
    if labs.empty:
        st.info("Não há venda neste recorte.")
        return
    labels = list(labs["lab"].head(10))
    show_chart(
        barras_horizontais(
            labels,
            labs["mkt2026"].head(10) / 1e6,
            "Dez maiores fabricantes no mercado",
            "Faturamento 2026 (R$ milhões)",
            "%{y}<br>R$ %{x:.1f} mi<extra></extra>",
        )
    )
    left, right = st.columns(2)
    with left:
        st.markdown("**Fabricantes**")
        show_table(ranking_display(labs, "lab", "Fabricante"), 560)
    with right:
        st.markdown("**Produtos**")
        show_table(ranking_display(produtos, "produto", "Produto"), 560)


def page_nao_med(data):
    areas = data["nm_areas"]
    todos = data["nm_todos"]
    st.subheader("Não medicamentos por área")
    note(
        f"Perfumaria, cosméticos e cuidados ao paciente. Mercado {fmt_mi(todos['mkt26'])} "
        f"({fmt_pct(todos['cresc_mkt'])}), share DC {fmt_part(todos['share26'], 2)}. "
        "Vitaminas e nutrição ficam nas abas próprias. Não classificado fica de fora do gráfico."
    )
    base25 = float(areas["mkt25"].sum())
    base26 = float(areas["mkt26"].sum())
    if areas.empty or not base26:
        st.info("Não há venda de não medicamento neste recorte.")
        return
    fig = participacao_e_crescimento(
        areas["area"],
        _part(areas["mkt25"], base25),
        areas["mkt26"] / base26,
        areas["cresc_mkt"],
        "Participação da área no não medicamento e crescimento do mercado",
    )
    fig.update_xaxes(tickangle=-25)
    show_chart(fig)
    area_cards(areas)


def page_vitaminas(data):
    linha = data["linhas"].loc["Vitaminas"]
    st.subheader("Vitaminas")
    note("Vitaminas é o não medicamento OTC.")
    metric_row(
        [
            ("Mercado 2026", fmt_mi(linha["mkt26"]), fmt_pct(linha["cresc_mkt"])),
            ("Droga Clara 2026", fmt_mi(linha["dc26"]), fmt_pct(linha["cresc_dc"])),
            ("Share DC em vitaminas", fmt_part(linha["share26"], 2), fmt_pp(linha["share_pp"], 2)),
            ("Parte das vendas da rede", fmt_part(linha["part_dc26"]), None),
        ]
    )
    page_ranking(
        "Ranking de vitaminas",
        "Fabricantes e produtos de vitaminas, pelo faturamento de mercado em 2026.",
        data["vit_lab"],
        data["vit_prod"],
    )


def page_nutricao(data):
    linha = data["linhas"].loc["Nutrição"]
    st.subheader("Nutrição")
    note(data["insights"]["nutricao"])
    metric_row(
        [
            ("Mercado 2026", fmt_mi(linha["mkt26"]), fmt_pct(linha["cresc_mkt"])),
            ("Droga Clara 2026", fmt_mi(linha["dc26"]), fmt_pct(linha["cresc_dc"])),
            ("Share DC na nutrição", fmt_part(linha["share26"], 2), fmt_pp(linha["share_pp"], 2)),
            ("Parte das vendas da rede", fmt_part(linha["part_dc26"]), None),
        ]
    )
    page_ranking(
        "Ranking de nutrição",
        "Fabricantes e produtos de nutrição, pelo faturamento de mercado em 2026.",
        data["ntr_lab"],
        data["ntr_prod"],
    )


def page_mensal(data):
    st.subheader("Evolução mensal")
    note(data["insights"]["mensal"])
    left, right = st.columns(2)
    with left:
        show_chart(share_mensal(data["monthly"]))
        note("Share = faturamento da Droga Clara no mês ÷ faturamento do mercado no mês.")
    with right:
        show_chart(crescimento_mensal(data["monthly"]))
        note("Barras: crescimento da Droga Clara contra o mesmo mês de 2025. Linha azul: concorrentes.")
    monthly = data["monthly"]
    import pandas as pd

    view = pd.DataFrame(
        {
            "Mês": monthly["mes"],
            "Mercado 2025": monthly["mkt2025"].map(fmt_mi),
            "Mercado 2026": monthly["mkt2026"].map(fmt_mi),
            "Cresc. mercado": monthly["cresc_mkt"].map(fmt_pct),
            "DC 2026": monthly["dc2026"].map(fmt_mi),
            "Cresc. DC": monthly["cresc_dc"].map(fmt_pct),
            "Cresc. concorrentes": monthly["cresc_conc"].map(fmt_pct),
            "Share 2025": monthly["share2025"].map(lambda v: fmt_part(v, 2)),
            "Share 2026": monthly["share2026"].map(lambda v: fmt_part(v, 2)),
        }
    )
    show_table(view, 420)


def page_versus(data):
    total = data["total"]
    linhas = data["linhas"]
    st.subheader("Droga Clara x concorrentes")
    metric_row(
        [
            ("Cresc. Droga Clara", fmt_pct(total["cresc_dc"], 2), fmt_pct(total["cresc_un_dc"]) + " un."),
            ("Cresc. concorrentes", fmt_pct(total["cresc_conc"], 2), fmt_pct(total["cresc_un_conc"]) + " un."),
            ("Fat. concorrentes 2026", fmt_mi(total["conc26"]), None),
            ("Share DC", fmt_part(total["share26"], 2), fmt_pp(total["share_pp"], 2)),
        ]
    )
    left, right = st.columns(2)
    with left:
        show_chart(
            crescimento_comparado(
                linhas.index,
                linhas["part_dc26"],
                linhas["part_conc26"],
                "Mix Droga Clara 2026",
                "Mix concorrentes 2026",
                "Mix do faturamento em 2026",
                "Participação do faturamento em 2026",
            )
        )
        note("As duas séries são participação dentro de cada um. Não é crescimento.")
    with right:
        show_chart(
            crescimento_comparado(
                linhas.index,
                linhas["cresc_dc"],
                linhas["cresc_conc"],
                "Droga Clara",
                "Concorrentes",
                "Crescimento por linha, 2026 vs 2025",
            )
        )
    st.caption(f"Concorrentes: {fmt_brl(total['conc26'])} e {fmt_num(total['un_conc26'])} unidades em 2026.")


def page_areas(data):
    st.subheader("Áreas da farmácia")
    note(
        "Mercado inteiro da área, medicamento e não medicamento juntos. "
        "O percentual ao lado do faturamento é o peso da área no mercado total e nas vendas da Droga Clara. "
        "Share DC = faturamento da Droga Clara ÷ mercado da área. "
        "No card de Prescrição, as três linhas de baixo repartem o RX dessa área: genérico, trade e promovido."
    )
    area_cards(data["areas"], data["rx_prescricao"])


def main():
    global _element_seq
    _element_seq = 0
    stamp = _stamp()
    completo = get_data(stamp)
    with st.sidebar:
        if LOGO.exists():
            st.image(str(LOGO), width="stretch")
        st.markdown(f"**{completo['periodo']}**")
        opcoes = completo["bricks"]
        conhecidos = set(opcoes)
        if "bricks" not in st.session_state:
            st.session_state["bricks"] = list(opcoes)
        else:
            atuais = [nome for nome in st.session_state["bricks"] if nome in conhecidos]
            if atuais != list(st.session_state["bricks"]):
                st.session_state["bricks"] = atuais
        escolhidos = st.multiselect(
            "Brick",
            opcoes,
            key="bricks",
            placeholder="Nenhum brick selecionado",
        )
        st.caption("Desmarque o brick que sai do recorte.")
        recorte = tuple(nome for nome in opcoes if nome in set(escolhidos))
        if st.session_state.get("brick_pdf") != recorte:
            st.session_state.pop("pdf", None)
            st.session_state["brick_pdf"] = recorte
        if len(recorte) == len(opcoes):
            data = completo
        else:
            data = get_data_bricks(stamp, recorte)
            st.caption("Abas e PDF neste recorte. O Excel continua com o mercado inteiro.")
        if SOURCE.exists():
            changed = datetime.fromtimestamp(SOURCE.stat().st_mtime)
            st.caption(f"Base alterada em {changed:%d/%m/%Y %H:%M}.")
        st.caption("Substitua VENDA_ANO_BRICK.csv, com o mesmo nome e formato, e atualize.")
        if st.button("Atualizar dados", width="stretch"):
            if CACHE.exists():
                CACHE.unlink()
            get_data.clear()
            get_data_bricks.clear()
            st.session_state.pop("pdf", None)
            st.session_state.pop("xlsx", None)
            st.rerun()
        st.divider()
        if st.button("Gerar PDF de todas as páginas", type="primary", width="stretch"):
            with st.spinner("Montando o PDF..."):
                st.session_state["pdf"] = build_pdf(data)
        if "pdf" in st.session_state:
            st.download_button(
                "Baixar PDF",
                data=st.session_state["pdf"],
                file_name="Droga_Clara_Apresentacao_Anual_2026.pdf",
                mime="application/pdf",
                width="stretch",
            )
        if st.button("Gerar Excel de oportunidades", width="stretch"):
            with st.spinner("Montando o Excel..."):
                st.session_state["xlsx"] = build_oportunidades()
        if "xlsx" in st.session_state:
            st.download_button(
                "Baixar Excel",
                data=st.session_state["xlsx"],
                file_name="Droga_Clara_Oportunidades.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
            )
        st.divider()
        st.caption(
            "Marca = RX Promovido + MIP Marca. "
            "Genérico/Similar = genérico e trade. "
            "Não Medicamento = perfumaria, cosméticos e cuidados ao paciente. "
            "Vitaminas = não medicamento OTC. "
            "Nutrição = fórmula, alimentos, bebidas e snacks."
        )

    if data.get("brick"):
        st.info(data["brick"] + ".")
    tabs = st.tabs(
        [
            "Capa",
            "Mercado",
            "Droga Clara",
            "Medicamentos",
            "Prescrição",
            "Genéricos",
            "Promovidos",
            "Não medicamentos",
            "Ranking NM",
            "Vitaminas",
            "Nutrição",
            "Mensal",
            "vs Concorrentes",
            "Áreas",
        ]
    )
    with tabs[0]:
        page_capa(data)
    with tabs[1]:
        page_mercado(data)
    with tabs[2]:
        page_dc(data)
    with tabs[3]:
        page_med(data)
    with tabs[4]:
        page_prescricao(data)
    with tabs[5]:
        page_ranking(
            "Genéricos e similares",
            "RX e MIP genérico, mais RX e MIP trade. Ordenado pelo faturamento de mercado em 2026. Part. é a fatia dentro deste recorte.",
            data["gs_lab"],
            data["gs_prod"],
        )
    with tabs[6]:
        page_ranking(
            "Medicamentos promovidos",
            "Somente RX Promovido. MIP Marca fica na linha Marca e não entra neste ranking.",
            data["promo_lab"],
            data["promo_prod"],
        )
    with tabs[7]:
        page_nao_med(data)
    with tabs[8]:
        page_ranking(
            "Não medicamento",
            "Perfumaria, cosméticos e cuidados ao paciente. Vitaminas e nutrição estão nas abas próprias.",
            data["nmed_lab"],
            data["nmed_prod"],
        )
    with tabs[9]:
        page_vitaminas(data)
    with tabs[10]:
        page_nutricao(data)
    with tabs[11]:
        page_mensal(data)
    with tabs[12]:
        page_versus(data)
    with tabs[13]:
        page_areas(data)


if __name__ == "__main__":
    main()
