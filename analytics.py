"""Agregações da apresentação anual Droga Clara — jan–out 2026 vs 2025."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "vendas.pkl"


def source_path() -> Path:
    for name in ("VENDA_ANO_BRICK.csv", "VENDA_ANO_BRICK.CSV", "VENDA_ANO_BRICK.csv.gz"):
        path = ROOT / name
        if path.exists():
            return path
    return ROOT / "VENDA_ANO_BRICK.csv.gz"


SOURCE = source_path()

MONTHS = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
MONTHS_LONG = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]
YEARS = (2025, 2026)

LINHAS = {
    "Marca": ["RX_PROMOVIDO", "MIP_MARCA"],
    "Genérico/Similar": ["RX_GENERICO", "MIP_GENERICO", "RX_TRADE", "MIP_TRADE"],
    "Não Medicamento": ["NAO_MEDICAMENTO_PEC", "NAO_MEDICAMENTO_PAC"],
    "Vitaminas": ["NAO_MEDICAMENTO_OTC"],
    "Nutrição": ["NAO_MEDICAMENTO_NTR"],
}
LINHA_NOTA = {
    "Marca": "RX Promovido e MIP Marca.",
    "Genérico/Similar": "RX e MIP genérico, mais RX e MIP trade.",
    "Não Medicamento": "Perfumaria, cosméticos e cuidados ao paciente.",
    "Vitaminas": "Não medicamento OTC.",
    "Nutrição": "Fórmula infantil, alimentos, bebidas e snacks.",
}
MEDICAMENTOS = [
    "RX_PROMOVIDO",
    "RX_TRADE",
    "RX_GENERICO",
    "MIP_MARCA",
    "MIP_TRADE",
    "MIP_GENERICO",
]
PROMOVIDOS = ["RX_PROMOVIDO"]
NAO_MED_TODOS = [
    "NAO_MEDICAMENTO_PEC",
    "NAO_MEDICAMENTO_PAC",
    "NAO_MEDICAMENTO_OTC",
    "NAO_MEDICAMENTO_NTR",
]
DEPT_MED = ["PRESCRICAO", "MIP", "TRATAMENTOS DERMATOLOGICOS"]

AREA_LABEL = {
    "PRESCRICAO": "Prescrição",
    "MIP": "MIP",
    "HIGIENE PESSOAL, PERFUMARIA E COSMETICOS": "Higiene, Perf. e Cosm.",
    "ALIMENTOS, BEBIDAS E CONVENIENCIA": "Alimentos e Conveniência",
    "CUIDADO BEBE/INFANTIL": "Bebê/Infantil",
    "DERMOCOSMETICO": "Dermocosmético",
    "CUIDADOS AO PACIENTE": "Cuidados ao Paciente",
    "SAUDE SEXUAL E SAUDE MASCULINA": "Saúde Sexual e Masc.",
    "TRATAMENTOS DERMATOLOGICOS": "Trat. Dermatológicos",
    "NUTRICOSMETICOS": "Nutricosméticos",
    "N/A": "Não classificado",
}


def fmt_num(value, digits=0) -> str:
    if value is None or pd.isna(value):
        return "–"
    text = f"{float(value):,.{digits}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_brl(value, digits=0) -> str:
    if value is None or pd.isna(value):
        return "–"
    return "R$ " + fmt_num(value, digits)


def fmt_mi(value) -> str:
    if value is None or pd.isna(value):
        return "–"
    value = float(value)
    if abs(value) >= 1_000_000_000:
        return "R$ " + fmt_num(value / 1e9, 2) + " bi"
    return "R$ " + fmt_num(value / 1e6, 1) + " mi"


def fmt_pct(value, digits=1) -> str:
    if value is None or pd.isna(value):
        return "–"
    number = f"{abs(float(value)) * 100:.{digits}f}".replace(".", ",")
    if value < 0:
        return f"-{number}%"
    if value > 0:
        return f"+{number}%"
    return f"{number}%"


def fmt_part(value, digits=1) -> str:
    if value is None or pd.isna(value):
        return "–"
    return f"{float(value) * 100:.{digits}f}%".replace(".", ",")


def fmt_pp(value, digits=1) -> str:
    if value is None or pd.isna(value):
        return "–"
    number = f"{abs(float(value)) * 100:.{digits}f}".replace(".", ",")
    if value > 0:
        return f"+{number} p.p."
    if value < 0:
        return f"-{number} p.p."
    return f"{number} p.p."


def fmt_cresc(num, den, digits=1) -> str:
    if den is None or pd.isna(den) or den == 0:
        if num is not None and not pd.isna(num) and num > 0:
            return "novo"
        return "–"
    return fmt_pct(num / den - 1, digits)


def _month_col(year: int, month: int, who: str, metric: str) -> str:
    return f"Mes {year}{month:02d} Bandeira {who} {metric}"


def months_present(columns) -> list[int]:
    found = set()
    for column in columns:
        text = str(column)
        if not text.startswith("Mes "):
            continue
        token = text.split(" ")[1]
        if len(token) == 6 and token.isdigit():
            month = int(token[4:6])
            if 1 <= month <= 12:
                found.add(month)
    return sorted(found)


def period_label(months: list[int]) -> str:
    if not months:
        return "2026 vs 2025"
    if months == list(range(1, months[-1] + 1)):
        return f"Janeiro a {MONTHS_LONG[months[-1] - 1]} · 2026 vs 2025"
    names = ", ".join(MONTHS[month - 1] for month in months)
    return f"{names} · 2026 vs 2025"


def _sum_months(frame: pd.DataFrame, year: int, months: list[int], who: str, metric: str) -> pd.Series:
    columns = [
        _month_col(year, month, who, metric)
        for month in months
        if _month_col(year, month, who, metric) in frame.columns
    ]
    if not columns:
        return pd.Series(0.0, index=frame.index)
    return frame[columns].sum(axis=1)


def _canonical(name: str) -> str:
    name = str(name).strip().lstrip("\ufeff")
    aliases = {
        "Produto_Desc_Longa": "Produto Desc Longa",
        "Setor_nec_Aberto": "Setor nec Aberto",
        "Areas_da_Farmacia": "Areas da Farmacia",
        "Brick_rpe": "Brick",
    }
    if name in aliases:
        return aliases[name]
    if name.startswith("Mes_") and "_Bandeira_" in name:
        yyyymm = name[4:10]
        rest = name.split("_Bandeira_", 1)[1]
        rest = rest.replace("DROGA_CLARA", "DROGA CLARA").replace("Real_CPP", "Real CPP").replace("_", " ")
        return f"Mes {yyyymm} Bandeira {rest}"
    return name


def _cache_current(frame: pd.DataFrame) -> bool:
    columns = set(frame.columns)
    return "Brick" in columns and any(str(column).startswith("Mes ") for column in columns)


def _read_raw() -> pd.DataFrame:
    source = source_path()
    if not source.exists():
        raise FileNotFoundError(
            "Não encontrei VENDA_ANO_BRICK.csv nem VENDA_ANO_BRICK.csv.gz na pasta da apresentação."
        )
    if CACHE.exists() and CACHE.stat().st_mtime >= source.stat().st_mtime:
        frame = pd.read_pickle(CACHE)
        if _cache_current(frame):
            return frame
    frame = pd.read_csv(
        source,
        sep=";",
        decimal=",",
        encoding="utf-8",
        dtype={"Ean": "string", "Brick_rpe": "string"},
        low_memory=False,
    )
    frame = frame.drop(columns=["*Row*"], errors="ignore")
    frame = frame.rename(columns={column: _canonical(column) for column in frame.columns})
    CACHE.parent.mkdir(exist_ok=True)
    frame.to_pickle(CACHE)
    return frame


def _text(series: pd.Series, blank: str) -> pd.Series:
    text = series.fillna("").astype(str).str.replace("\x00", "", regex=False).str.strip()
    return text.replace({"": blank, "nan": blank, "None": blank, "<NA>": blank, "NaN": blank})


def _prepare(raw: pd.DataFrame, months: list[int]) -> pd.DataFrame:
    frame = raw.rename(
        columns={
            "Produto Desc Longa": "produto",
            "Setor nec Aberto": "setor",
            "Areas da Farmacia": "area",
            "Laboratorio": "lab",
            "Ean": "ean",
            "Brick": "brick",
        }
    )
    frame["produto"] = _text(frame["produto"], "Sem descrição")
    frame["lab"] = _text(frame["lab"], "Não informado")
    frame["area"] = _text(frame["area"], "N/A")
    frame["setor"] = _text(frame["setor"], "N/A")
    frame["ean"] = _text(frame["ean"], "Sem EAN")
    frame["brick"] = _text(frame["brick"], "Não informado")
    value_cols = [col for col in frame.columns if col.startswith("Mes ")]
    frame[value_cols] = frame[value_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    for year in YEARS:
        frame[f"dc{year}"] = _sum_months(frame, year, months, "DROGA CLARA", "Real CPP")
        frame[f"conc{year}"] = _sum_months(frame, year, months, "CONCORRENTES", "Real CPP")
        frame[f"mkt{year}"] = frame[f"dc{year}"] + frame[f"conc{year}"]
        frame[f"un_dc{year}"] = _sum_months(frame, year, months, "DROGA CLARA", "Unidades")
        frame[f"un_conc{year}"] = _sum_months(frame, year, months, "CONCORRENTES", "Unidades")
        frame[f"un_mkt{year}"] = frame[f"un_dc{year}"] + frame[f"un_conc{year}"]
    return frame


def load_prepared() -> tuple[pd.DataFrame, list[int]]:
    raw = _read_raw()
    months = months_present(raw.columns)
    if not months:
        raise ValueError("A planilha não tem colunas de mês no formato Mes AAAAMM.")
    return _prepare(raw, months), months


def _safe_div(num, den):
    if den is None or den == 0 or pd.isna(den):
        return None
    return num / den


def summarize(frame: pd.DataFrame) -> dict:
    m25 = float(frame["mkt2025"].sum())
    m26 = float(frame["mkt2026"].sum())
    d25 = float(frame["dc2025"].sum())
    d26 = float(frame["dc2026"].sum())
    c25 = m25 - d25
    c26 = m26 - d26
    um25 = float(frame["un_mkt2025"].sum())
    um26 = float(frame["un_mkt2026"].sum())
    ud25 = float(frame["un_dc2025"].sum())
    ud26 = float(frame["un_dc2026"].sum())
    uc25 = um25 - ud25
    uc26 = um26 - ud26
    share25 = _safe_div(d25, m25)
    share26 = _safe_div(d26, m26)
    return {
        "mkt25": m25,
        "mkt26": m26,
        "dc25": d25,
        "dc26": d26,
        "conc25": c25,
        "conc26": c26,
        "un_mkt25": um25,
        "un_mkt26": um26,
        "un_dc25": ud25,
        "un_dc26": ud26,
        "un_conc25": uc25,
        "un_conc26": uc26,
        "cresc_mkt": _safe_div(m26, m25) - 1 if m25 else None,
        "cresc_dc": _safe_div(d26, d25) - 1 if d25 else None,
        "cresc_conc": _safe_div(c26, c25) - 1 if c25 else None,
        "cresc_un_mkt": _safe_div(um26, um25) - 1 if um25 else None,
        "cresc_un_dc": _safe_div(ud26, ud25) - 1 if ud25 else None,
        "cresc_un_conc": _safe_div(uc26, uc25) - 1 if uc25 else None,
        "share25": share25,
        "share26": share26,
        "share_pp": (share26 - share25) if share25 is not None and share26 is not None else None,
        "delta_mkt": m26 - m25,
        "delta_dc": d26 - d25,
        "delta_conc": c26 - c25,
    }


def _linhas(frame: pd.DataFrame, total: dict) -> pd.DataFrame:
    rows = []
    for name, setores in LINHAS.items():
        stats = summarize(frame[frame["setor"].isin(setores)])
        stats["linha"] = name
        stats["nota"] = LINHA_NOTA[name]
        rows.append(stats)
    linhas = pd.DataFrame(rows).set_index("linha")
    linhas["part_mkt25"] = linhas["mkt25"].apply(lambda value: _safe_div(value, total["mkt25"]) or 0)
    linhas["part_mkt26"] = linhas["mkt26"].apply(lambda value: _safe_div(value, total["mkt26"]) or 0)
    linhas["part_dc25"] = linhas["dc25"].apply(lambda value: _safe_div(value, total["dc25"]) or 0)
    linhas["part_dc26"] = linhas["dc26"].apply(lambda value: _safe_div(value, total["dc26"]) or 0)
    linhas["part_conc25"] = linhas["conc25"].apply(lambda value: _safe_div(value, total["conc25"]) or 0)
    linhas["part_conc26"] = linhas["conc26"].apply(lambda value: _safe_div(value, total["conc26"]) or 0)
    gap = abs(linhas["mkt26"].sum() - total["mkt26"])
    if gap > 1:
        raise ValueError(f"As linhas não fecham com o total do mercado ({gap:.2f}).")
    return linhas


def _yoy(current: float, previous: float):
    if not previous:
        return None
    return current / previous - 1


def _month_total(frame: pd.DataFrame, year: int, month: int, who: str, metric: str) -> float:
    column = _month_col(year, month, who, metric)
    if column not in frame.columns:
        return 0.0
    return float(frame[column].sum())


def _monthly(frame: pd.DataFrame, months: list[int]) -> pd.DataFrame:
    rows = []
    for month in months:
        record = {"mes": MONTHS[month - 1], "mes_n": month}
        for year in YEARS:
            dc = _month_total(frame, year, month, "DROGA CLARA", "Real CPP")
            conc = _month_total(frame, year, month, "CONCORRENTES", "Real CPP")
            un_dc = _month_total(frame, year, month, "DROGA CLARA", "Unidades")
            record[f"dc{year}"] = dc
            record[f"conc{year}"] = conc
            record[f"mkt{year}"] = dc + conc
            record[f"un_dc{year}"] = un_dc
            record[f"share{year}"] = dc / (dc + conc) if (dc + conc) else None
        record["cresc_mkt"] = _yoy(record["mkt2026"], record["mkt2025"])
        record["cresc_dc"] = _yoy(record["dc2026"], record["dc2025"])
        record["cresc_conc"] = _yoy(record["conc2026"], record["conc2025"])
        rows.append(record)
    return pd.DataFrame(rows)


def _by_area(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        blank = summarize(frame)
        blank["area_id"] = None
        blank["area"] = None
        return pd.DataFrame([blank]).iloc[0:0].reset_index(drop=True)
    rows = []
    for area, subset in frame.groupby("area", sort=False):
        stats = summarize(subset)
        stats["area_id"] = area
        stats["area"] = AREA_LABEL.get(area, area)
        rows.append(stats)
    areas = pd.DataFrame(rows)
    areas["_last"] = areas["area_id"].eq("N/A")
    return areas.sort_values(["_last", "mkt26"], ascending=[True, False]).drop(columns="_last").reset_index(drop=True)


RX_PRESCRICAO = (
    ("RX_GENERICO", "RX Genérico"),
    ("RX_TRADE", "RX Trade"),
    ("RX_PROMOVIDO", "RX Promovido"),
)


def _rx_prescricao(frame: pd.DataFrame) -> list[dict]:
    """Mix e crescimento de RX dentro da área Prescrição."""
    base = frame[frame["area"].eq("PRESCRICAO")]
    total = summarize(base)
    rows = []
    for setor, label in RX_PRESCRICAO:
        stats = summarize(base[base["setor"].eq(setor)])
        stats["setor"] = label
        stats["part_mkt"] = _safe_div(stats["mkt26"], total["mkt26"])
        stats["part_dc"] = _safe_div(stats["dc26"], total["dc26"])
        rows.append(stats)
    return rows


def _ranking(frame: pd.DataFrame, column: str, n: int = 15) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(
            columns=[column, "mkt2025", "mkt2026", "dc2025", "dc2026", "part", "share", "delta_dc"]
        )
    grouped = frame.groupby(column, sort=False)[
        ["mkt2025", "mkt2026", "dc2025", "dc2026"]
    ].sum()
    total = grouped["mkt2026"].sum()
    grouped = grouped.reset_index()
    grouped["part"] = grouped["mkt2026"] / total if total else 0
    grouped["share"] = [
        _safe_div(dc, mkt) for dc, mkt in zip(grouped["dc2026"], grouped["mkt2026"])
    ]
    grouped["delta_dc"] = grouped["dc2026"] - grouped["dc2025"]
    grouped = grouped.sort_values("mkt2026", ascending=False).head(n)
    return grouped.reset_index(drop=True)


def _top_impacto(frame: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    # Um EAN é um SKU. A descrição se repete entre fabricantes e não pode ser somada.
    # A base vem aberta por brick: o mesmo EAN soma os bricks do recorte.
    columns = ["produto", "lab", "mkt2025", "mkt2026", "dc2025", "dc2026", "delta_dc", "share"]
    if frame.empty:
        return pd.DataFrame(columns=columns)
    keys = ["produto", "lab", "ean"]
    skus = (
        frame.groupby(keys, sort=False, dropna=False)[["mkt2025", "mkt2026", "dc2025", "dc2026"]]
        .sum()
        .reset_index()
    )
    skus["delta_dc"] = skus["dc2026"] - skus["dc2025"]
    skus["share"] = [_safe_div(dc, mkt) for dc, mkt in zip(skus["dc2026"], skus["mkt2026"])]
    return skus.sort_values("delta_dc", ascending=False).head(n).reset_index(drop=True)


def ranking_display(frame: pd.DataFrame, name_col: str, name_label: str) -> pd.DataFrame:
    return pd.DataFrame(
        {
            name_label: frame[name_col],
            "Fat. mercado 2026": frame["mkt2026"].map(fmt_brl),
            "Part.": frame["part"].map(fmt_part),
            "Cresc. mercado": [
                fmt_cresc(a, b) for a, b in zip(frame["mkt2026"], frame["mkt2025"])
            ],
            "Cresc. DC": [fmt_cresc(a, b) for a, b in zip(frame["dc2026"], frame["dc2025"])],
            "Share DC": [fmt_part(v) if v is not None else "–" for v in frame["share"]],
        }
    )


def sku_display(frame: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Produto": frame["produto"],
            "Fabricante": frame["lab"],
            "Fat. DC 2026": frame["dc2026"].map(fmt_brl),
            "Δ R$ vs 2025": frame["delta_dc"].map(lambda v: fmt_brl(v, 0)),
            "Share DC": [fmt_part(v, 2) if v is not None else "–" for v in frame["share"]],
            "Cresc. DC": [fmt_cresc(a, b) for a, b in zip(frame["dc2026"], frame["dc2025"])],
            "Cresc. mercado": [
                fmt_cresc(a, b) for a, b in zip(frame["mkt2026"], frame["mkt2025"])
            ],
        }
    )


def line_display(linhas: pd.DataFrame, scope: str) -> pd.DataFrame:
    if scope == "mkt":
        fat25, fat26, part25, part26, cresc, delta = (
            "mkt25",
            "mkt26",
            "part_mkt25",
            "part_mkt26",
            "cresc_mkt",
            "delta_mkt",
        )
    else:
        fat25, fat26, part25, part26, cresc, delta = (
            "dc25",
            "dc26",
            "part_dc25",
            "part_dc26",
            "cresc_dc",
            "delta_dc",
        )
    return pd.DataFrame(
        {
            "Linha": linhas.index,
            "Faturamento 2025": linhas[fat25].map(fmt_brl),
            "Faturamento 2026": linhas[fat26].map(fmt_brl),
            "Part. 2025": linhas[part25].map(fmt_part),
            "Part. 2026": linhas[part26].map(fmt_part),
            "Crescimento": linhas[cresc].map(fmt_pct),
            "Δ R$": linhas[delta].map(fmt_brl),
        }
    )


def _extreme(series: pd.Series, choose_max: bool):
    valid = series.dropna()
    if valid.empty:
        return series.index[0]
    return valid.idxmax() if choose_max else valid.idxmin()


def _insights(total: dict, linhas: pd.DataFrame, med: dict, depts: pd.DataFrame) -> dict:
    leader = _extreme(linhas["delta_mkt"], True)
    fast = _extreme(linhas["cresc_dc"], True)
    slow = _extreme(linhas["cresc_dc"], False)
    mix = _extreme(linhas["part_dc26"], True)
    if total["cresc_dc"] is None or total["cresc_mkt"] is None:
        ritmo = "sem comparação com 2025"
    elif total["cresc_dc"] < total["cresc_mkt"]:
        ritmo = "abaixo do mercado"
    else:
        ritmo = "acima do mercado"
    presc = depts[depts["area"] == "Prescrição"].iloc[0]
    return {
        "mercado": (
            f"O mercado da área trabalhada faturou {fmt_mi(total['mkt26'])} de janeiro a outubro de 2026, "
            f"{fmt_pct(total['cresc_mkt'])} contra {fmt_mi(total['mkt25'])} no mesmo período de 2025. "
            f"Em reais, a linha que mais acrescentou faturamento foi {leader} "
            f"({fmt_pct(linhas.loc[leader, 'cresc_mkt'])}, {fmt_mi(linhas.loc[leader, 'delta_mkt'])})."
        ),
        "dc": (
            f"A Droga Clara faturou {fmt_mi(total['dc26'])}, {fmt_pct(total['cresc_dc'])} contra 2025, "
            f"{ritmo} ({fmt_pct(total['cresc_mkt'])}). "
            f"O maior ritmo foi {fast} ({fmt_pct(linhas.loc[fast, 'cresc_dc'])}) e o menor foi {slow} "
            f"({fmt_pct(linhas.loc[slow, 'cresc_dc'])}). "
            f"{mix} concentra {fmt_part(linhas.loc[mix, 'part_dc26'])} das vendas da rede."
        ),
        "med": (
            f"Medicamentos são {fmt_part(_safe_div(med['mkt26'], total['mkt26']))} do mercado e cresceram "
            f"{fmt_pct(med['cresc_mkt'])}. A Droga Clara caiu para {fmt_part(med['share26'], 2)} de share "
            f"({fmt_part(med['share25'], 2)} em 2025). "
            f"Prescrição, no recorte de medicamentos, fez {fmt_mi(presc['mkt26'])} "
            f"({fmt_pct(presc['cresc_mkt'])} no mercado e {fmt_pct(presc['cresc_dc'])} na Droga Clara)."
        ),
        "mensal": "Cada mês de 2026 é comparado com o mesmo mês de 2025.",
        "nutricao": (
            "Nutrição reúne fórmula infantil, alimentos, bebidas e snacks."
        ),
    }


def assemble(frame: pd.DataFrame, months: list[int]) -> dict:
    total = summarize(frame)
    linhas = _linhas(frame, total)
    monthly = _monthly(frame, months)
    areas = _by_area(frame)
    areas["peso_mkt"] = areas["mkt26"].apply(lambda value: _safe_div(value, total["mkt26"]) or 0)
    areas["peso_dc"] = areas["dc26"].apply(lambda value: _safe_div(value, total["dc26"]) or 0)

    med_frame = frame[frame["setor"].isin(MEDICAMENTOS)]
    med = summarize(med_frame)
    dept_rows = []
    for area_id in DEPT_MED:
        stats = summarize(med_frame[med_frame["area"].eq(area_id)])
        stats["area"] = AREA_LABEL[area_id]
        dept_rows.append(stats)
    outras = summarize(med_frame[~med_frame["area"].isin(DEPT_MED)])
    outras["area"] = "Outras áreas"
    dept_rows.append(outras)
    depts = pd.DataFrame(dept_rows)
    depts["part_dc"] = depts["dc26"].apply(lambda value: _safe_div(value, med["dc26"]) or 0)
    trio = depts[depts["area"] != "Outras áreas"]
    trio_total = float(trio["dc26"].sum())
    depts["part_dc_trio"] = depts["dc26"].apply(lambda value: _safe_div(value, trio_total))
    depts.loc[depts["area"].eq("Outras áreas"), "part_dc_trio"] = None

    nm_setores = LINHAS["Não Medicamento"]
    nm_frame = frame[frame["setor"].isin(nm_setores) & frame["area"].ne("N/A")]
    nm_areas = _by_area(nm_frame)
    nm_todos = summarize(frame[frame["setor"].isin(nm_setores)])

    gs = frame[frame["setor"].isin(LINHAS["Genérico/Similar"])]
    promo = frame[frame["setor"].isin(PROMOVIDOS)]
    nmed = frame[frame["setor"].isin(LINHAS["Não Medicamento"])]
    vit = frame[frame["setor"].isin(LINHAS["Vitaminas"])]
    ntr = frame[frame["setor"].isin(LINHAS["Nutrição"])]
    prescricao = frame[frame["area"].eq("PRESCRICAO")]

    return {
        "total": total,
        "linhas": linhas,
        "monthly": monthly,
        "areas": areas,
        "rx_prescricao": _rx_prescricao(frame),
        "med": med,
        "depts": depts,
        "nm_areas": nm_areas,
        "nm_todos": nm_todos,
        "top_prescricao": _top_impacto(prescricao, 10),
        "gs_lab": _ranking(gs, "lab"),
        "gs_prod": _ranking(gs, "produto"),
        "promo_lab": _ranking(promo, "lab"),
        "promo_prod": _ranking(promo, "produto"),
        "nmed_lab": _ranking(nmed, "lab"),
        "nmed_prod": _ranking(nmed, "produto"),
        "vit_lab": _ranking(vit, "lab"),
        "vit_prod": _ranking(vit, "produto"),
        "ntr_lab": _ranking(ntr, "lab"),
        "ntr_prod": _ranking(ntr, "produto"),
        "insights": _insights(total, linhas, med, depts),
        "periodo": period_label(months),
        "meses": months,
    }


def build_dataset() -> dict:
    frame, months = load_prepared()
    data = assemble(frame, months)
    data["bricks"] = sorted(frame["brick"].unique(), key=str.upper)
    return data


def brick_label(selected: tuple[str, ...], all_bricks: list[str]) -> str:
    chosen = set(selected)
    if not chosen:
        return "Nenhum brick selecionado"
    left_out = [name for name in all_bricks if name not in chosen]
    if not left_out:
        return ""
    if len(left_out) <= len(chosen):
        return "Sem " + "; ".join(left_out)
    kept = [name for name in all_bricks if name in chosen]
    return "; ".join(kept)


def dataset_for_bricks(bricks: tuple[str, ...]) -> dict:
    frame, months = load_prepared()
    all_bricks = sorted(frame["brick"].unique(), key=str.upper)
    subset = frame.loc[frame["brick"].isin(bricks)].copy()
    data = assemble(subset, months)
    data["brick"] = brick_label(bricks, all_bricks)
    return data


if __name__ == "__main__":
    data = build_dataset()
    total = data["total"]
    print("mercado", fmt_brl(total["mkt26"]), fmt_pct(total["cresc_mkt"]))
    print("dc", fmt_brl(total["dc26"]), fmt_pct(total["cresc_dc"]), "share", fmt_part(total["share26"], 2))
    print(data["linhas"][["mkt26", "part_mkt26", "cresc_mkt", "dc26", "cresc_dc", "share26"]].to_string())
    print(data["insights"]["mercado"])
    print(data["insights"]["dc"])
    print(data["insights"]["nutricao"])
