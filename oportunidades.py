"""Excel de oportunidades: mercado anda e a Droga Clara não acompanha."""

from __future__ import annotations

import io

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from analytics import AREA_LABEL, load_prepared

# Marcas próprias de redes concorrentes. Mió está em Araújo; Needs, em Raia Drogasil;
# Pacheco está no Grupo DPSP.
MARCAS_PROPRIAS = {
    "DROGARIA ARAUJO SA": "Drogaria Araújo / Mió",
    "GRUPO DPSP LAB": "Drogaria Pacheco / DPSP",
    "RAIA DROGASIL": "Needs e marcas Raia Drogasil",
    "PAGUE MENOS": "Pague Menos",
    "ULTRAFARMA": "Ultrafarma",
    "PANVEL": "Panvel",
    "NISSEI": "Nissei",
    "FARMACIA SAO JOAO": "Farmácia São João",
    "DROGA CATARINENSE": "Droga Catarinense",
}

PISO_LAB = 100_000
PISO_SKU = 40_000
TOP_LAB = 20
TOP_SKU = 100

NAVY = "0B2E6B"
RED = "E10600"
HEADER_FONT = Font(name="Arial", bold=True, color="FFFFFF", size=10)
TITLE_FONT = Font(name="Arial", bold=True, color=NAVY, size=14)
TEXT = Font(name="Arial", size=10)
THIN = Border(
    left=Side(style="thin", color="E6EAF1"),
    right=Side(style="thin", color="E6EAF1"),
    top=Side(style="thin", color="E6EAF1"),
    bottom=Side(style="thin", color="E6EAF1"),
)


def _own_mask(frame: pd.DataFrame) -> pd.Series:
    name = frame["produto"].fillna("").astype(str).str.upper()
    token = name.str.split(" ", n=1).str[0].fillna("")
    return (
        frame["lab"].isin(MARCAS_PROPRIAS)
        | name.str.contains("NEEDS", regex=False)
        | token.eq("MIO")
        | name.str.contains("DROGARIA PACHECO", regex=False)
    )


def _gap(market: float, dc: float, area_share: float) -> float:
    if not market or area_share is None:
        return 0.0
    return max(0.0, market * area_share - dc)


def _opportunities(frame: pd.DataFrame, keys: list[str], floor: float, limit: int) -> pd.DataFrame:
    grouped = frame.groupby(keys, sort=False)[["mkt2025", "mkt2026", "dc2025", "dc2026"]].sum()
    area_market = float(frame["mkt2026"].sum())
    area_dc = float(frame["dc2026"].sum())
    area_share = area_dc / area_market if area_market else 0.0
    grouped = grouped.reset_index()
    grouped["share"] = [
        (dc / mkt) if mkt else None for dc, mkt in zip(grouped["dc2026"], grouped["mkt2026"])
    ]
    grouped["cresc_mkt"] = [
        (m26 / m25 - 1) if m25 else None for m26, m25 in zip(grouped["mkt2026"], grouped["mkt2025"])
    ]
    grouped["cresc_dc"] = [
        (d26 / d25 - 1) if d25 else None for d26, d25 in zip(grouped["dc2026"], grouped["dc2025"])
    ]
    grouped["oportunidade"] = [
        _gap(mkt, dc, area_share) for mkt, dc in zip(grouped["mkt2026"], grouped["dc2026"])
    ]
    grouped["share_area"] = area_share
    market_ok = grouped["cresc_mkt"].isna() | (grouped["cresc_mkt"] >= 0)
    dc_started = (grouped["dc2025"] <= 0) & (grouped["dc2026"] > 0)
    dc_absent = grouped["dc2026"] <= 0
    dc_falling = grouped["cresc_dc"].notna() & (grouped["cresc_dc"] < 0)
    dc_lagging = (
        grouped["cresc_dc"].notna()
        & grouped["cresc_mkt"].notna()
        & (grouped["cresc_dc"] + 0.10 < grouped["cresc_mkt"])
    )
    dc_weak = (dc_absent | dc_falling | dc_lagging) & ~dc_started
    below_area = grouped["share"].isna() | (grouped["share"] < area_share)
    chosen = grouped[
        (grouped["mkt2026"] >= floor)
        & (grouped["oportunidade"] > 0)
        & market_ok
        & dc_weak
        & below_area
    ]
    return chosen.sort_values("oportunidade", ascending=False).head(limit)


def _sheet_title(name: str, used: set[str]) -> str:
    clean = (
        name.replace("/", " ")
        .replace("\\", " ")
        .replace("*", " ")
        .replace("?", " ")
        .replace("[", " ")
        .replace("]", " ")
        .replace(":", " ")
    )
    clean = clean[:31] or "Area"
    base = clean
    suffix = 2
    while clean in used:
        extra = f" {suffix}"
        clean = base[: 31 - len(extra)] + extra
        suffix += 1
    used.add(clean)
    return clean


def _write_table(sheet, start_row: int, title: str, frame: pd.DataFrame, columns: list[tuple[str, str]]) -> int:
    sheet.cell(start_row, 1, title).font = Font(name="Arial", bold=True, color=NAVY, size=12)
    header_row = start_row + 1
    for index, (label, _) in enumerate(columns, start=1):
        cell = sheet.cell(header_row, index, label)
        cell.font = HEADER_FONT
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
    money = {"mkt2026", "mkt2025", "dc2026", "dc2025", "oportunidade"}
    percent = {"cresc_mkt", "cresc_dc", "share", "share_area"}
    for offset, record in enumerate(frame.itertuples(index=False), start=1):
        source = record._asdict() if hasattr(record, "_asdict") else None
        row = header_row + offset
        values = frame.iloc[offset - 1]
        for index, (_, key) in enumerate(columns, start=1):
            value = values[key]
            if pd.isna(value):
                value = None
            cell = sheet.cell(row, index, value)
            cell.font = TEXT
            cell.border = THIN
            if key in money and value is not None:
                cell.number_format = 'R$ #,##0'
            elif key in percent and value is not None:
                cell.number_format = '0.0%'
            elif key == "ean" and value is not None:
                cell.number_format = "@"
                cell.value = str(value)
    width = {
        "produto": 46,
        "lab": 28,
        "ean": 18,
        "grupo": 28,
        "area": 28,
    }
    for index, (_, key) in enumerate(columns, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width.get(key, 18)
    return header_row + len(frame) + 2


def _intro(sheet, title: str, lines: list[str]) -> int:
    sheet.sheet_view.showGridLines = False
    sheet.cell(1, 1, title).font = TITLE_FONT
    row = 2
    for line in lines:
        sheet.cell(row, 1, line).font = Font(name="Arial", size=9, color="5C6B7A")
        row += 1
    return row + 1


def build_oportunidades() -> bytes:
    frame, months = load_prepared()
    from analytics import period_label

    period = period_label(months)
    own = _own_mask(frame)
    market = frame.loc[~own].copy()
    brands = frame.loc[own].copy()

    book = Workbook()
    used = set()
    intro = book.active
    intro.title = _sheet_title("Leia-me", used)
    _intro(
        intro,
        "Oportunidades Droga Clara",
        [
            period + ". Faturamento = Real CPP.",
            "Oportunidade é fabricante ou SKU com mercado estável ou em alta e participação da Droga Clara abaixo da participação dela na área.",
            "Oportunidade R$ é o quanto a Droga Clara venderia a mais naquele item se alcançasse o share que já tem na área.",
            "Marcas próprias de concorrente ficam só na última aba: Araújo/Mió, Pacheco/DPSP, Needs/Raia Drogasil, Pague Menos, Ultrafarma, Panvel, Nissei, São João e Droga Catarinense.",
        ],
    )
    intro.column_dimensions["A"].width = 120

    area_order = (
        market.groupby("area")["mkt2026"].sum().sort_values(ascending=False).index.tolist()
    )
    lab_columns = [
        ("Fabricante", "lab"),
        ("Fat. mercado 2026", "mkt2026"),
        ("Fat. mercado 2025", "mkt2025"),
        ("Cresc. mercado", "cresc_mkt"),
        ("Fat. DC 2026", "dc2026"),
        ("Fat. DC 2025", "dc2025"),
        ("Cresc. DC", "cresc_dc"),
        ("Share DC", "share"),
        ("Share da área", "share_area"),
        ("Oportunidade R$", "oportunidade"),
    ]
    sku_columns = [("Produto", "produto"), ("Fabricante", "lab"), ("EAN", "ean"), *lab_columns[1:]]

    for area_id in area_order:
        subset = market[market["area"].eq(area_id)]
        label = AREA_LABEL.get(area_id, area_id)
        sheet = book.create_sheet(_sheet_title(label, used))
        cursor = _intro(
            sheet,
            label,
            ["Parte mercado e parte DC são a participação dentro desta área. Crescimento é 2026 vs 2025."],
        )
        labs = _opportunities(subset, ["lab"], PISO_LAB, TOP_LAB)
        skus = _opportunities(subset, ["produto", "lab", "ean"], PISO_SKU, TOP_SKU)
        cursor = _write_table(sheet, cursor, "Fabricantes", labs, lab_columns)
        _write_table(sheet, cursor, "SKUs", skus, sku_columns)
        sheet.auto_filter.ref = None
        sheet.freeze_panes = "A5"
        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.fitToPage = True
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
        sheet.oddHeader.left.text = "Droga Clara · Oportunidades"
        sheet.oddFooter.left.text = period
        sheet.oddFooter.right.text = "Página &P de &N"
        sheet.print_title_rows = "1:4"
        sheet.page_setup.horizontalCentered = True
        sheet.sheet_view.view = "pageBreakPreview"

    own_sheet = book.create_sheet(_sheet_title("Marcas próprias", used))
    cursor = _intro(
        own_sheet,
        "Marcas próprias de concorrentes",
        [
            "Estes fabricantes saíram das abas de oportunidade. Mió entra por Drogaria Araújo; Needs, por Raia Drogasil; Pacheco, pelo Grupo DPSP.",
            "A lista mostra o tamanho deles no mercado, não uma recomendação de compra.",
        ],
    )
    if brands.empty:
        own_sheet.cell(cursor, 1, "Nenhuma marca própria encontrada nesta base.").font = TEXT
    else:
        summary = (
            brands.groupby("lab", sort=False)[["mkt2025", "mkt2026", "dc2025", "dc2026"]]
            .sum()
            .reset_index()
            .sort_values("mkt2026", ascending=False)
        )
        summary["grupo"] = summary["lab"].map(lambda lab: MARCAS_PROPRIAS.get(lab, "Marca própria"))
        summary["share"] = [
            (dc / mkt) if mkt else None for dc, mkt in zip(summary["dc2026"], summary["mkt2026"])
        ]
        summary["cresc_mkt"] = [
            (m26 / m25 - 1) if m25 else None for m26, m25 in zip(summary["mkt2026"], summary["mkt2025"])
        ]
        summary["cresc_dc"] = [
            (d26 / d25 - 1) if d25 else None for d26, d25 in zip(summary["dc2026"], summary["dc2025"])
        ]
        cursor = _write_table(
            own_sheet,
            cursor,
            "Fabricantes",
            summary,
            [
                ("Grupo", "grupo"),
                ("Fabricante na base", "lab"),
                ("Fat. mercado 2026", "mkt2026"),
                ("Fat. mercado 2025", "mkt2025"),
                ("Cresc. mercado", "cresc_mkt"),
                ("Fat. DC 2026", "dc2026"),
                ("Cresc. DC", "cresc_dc"),
                ("Share DC", "share"),
            ],
        )
        top_skus = (
            brands.groupby(["area", "produto", "lab", "ean"], sort=False)[["mkt2026", "dc2026"]]
            .sum()
            .reset_index()
            .sort_values("mkt2026", ascending=False)
            .head(80)
        )
        top_skus["area"] = top_skus["area"].map(lambda area: AREA_LABEL.get(area, area))
        _write_table(
            own_sheet,
            cursor,
            "Maiores SKUs dessas marcas",
            top_skus,
            [
                ("Área", "area"),
                ("Produto", "produto"),
                ("Fabricante", "lab"),
                ("EAN", "ean"),
                ("Fat. mercado 2026", "mkt2026"),
                ("Fat. DC 2026", "dc2026"),
            ],
        )
    own_sheet.page_setup.orientation = "landscape"
    own_sheet.page_setup.fitToPage = True
    own_sheet.page_setup.fitToWidth = 1
    own_sheet.page_setup.fitToHeight = 0
    own_sheet.sheet_properties.pageSetUpPr.fitToPage = True
    own_sheet.page_setup.paperSize = own_sheet.PAPERSIZE_A4
    own_sheet.oddHeader.left.text = "Droga Clara · Marcas próprias"
    own_sheet.oddFooter.right.text = "Página &P de &N"
    own_sheet.freeze_panes = "A5"

    intro.page_setup.orientation = "landscape"
    intro.page_setup.fitToPage = True
    intro.page_setup.fitToWidth = 1
    intro.page_setup.fitToHeight = 1
    intro.page_setup.paperSize = intro.PAPERSIZE_A4
    intro.oddFooter.right.text = "Página &P de &N"

    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()
