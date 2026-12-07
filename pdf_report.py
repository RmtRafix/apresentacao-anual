"""PDF da apresentação inteira, uma seção por página."""

from __future__ import annotations

import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
from fpdf import FPDF

from analytics import fmt_brl, fmt_cresc, fmt_mi, fmt_num, fmt_part, fmt_pct, fmt_pp

ROOT = Path(__file__).resolve().parent
LOGO = ROOT / "assets" / "logo.png"
NAVY = "#0B2E6B"
RED = "#E10600"
INK = "#1C2430"

plt.rcParams.update(
    {
        "font.family": "Arial",
        "axes.edgecolor": "#D5DCE6",
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "text.color": INK,
        "axes.titlecolor": NAVY,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.grid": True,
        "grid.color": "#EEF2F7",
        "grid.linewidth": 0.6,
    }
)


def _png(fig) -> io.BytesIO:
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=140, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buffer.seek(0)
    return buffer


def _ylim_zero(ax, values):
    clean = [float(v) for v in values if v is not None and not (isinstance(v, float) and np.isnan(v))]
    if not clean:
        return
    hi = max(clean)
    lo = min(clean)
    span = max(hi - lo, 0.05)
    ax.set_ylim(min(0, lo - span * 0.12), hi + span * 0.18)


def _style(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=8)
    ax.set_axisbelow(True)


def chart_part(labels, part25, part26, cresc, title: str) -> io.BytesIO:
    fig, ax = plt.subplots(figsize=(11.2, 3.25))
    x = np.arange(len(labels))
    width = 0.36
    ax.bar(x - width / 2, part25, width, color=NAVY, label="Participação 2025", zorder=2)
    ax.bar(x + width / 2, part26, width, color=RED, label="Participação 2026", zorder=2)
    ax2 = ax.twinx()
    ax2.plot(x, cresc, color=INK, marker="o", linewidth=1.8, label="Crescimento 2026 vs 2025", zorder=3)
    ax2.spines["top"].set_visible(False)
    shown = list(labels)
    ax.set_xticks(x, shown)
    many = len(shown) > 6 and max(len(str(item)) for item in shown) > 12
    if many:
        plt.setp(ax.get_xticklabels(), rotation=18, ha="right")
    ax.set_ylabel("Participação do faturamento")
    ax2.set_ylabel("Crescimento 2026 vs 2025")
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    _ylim_zero(ax2, list(cresc))
    ax2.grid(False)
    _style(ax)
    handles, labels_ = ax.get_legend_handles_labels()
    handles2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(
        handles + handles2,
        labels_ + labels2,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.42 if many else -0.22),
        ncol=3,
        frameon=False,
        fontsize=8,
    )
    ax.set_title(title, loc="left", fontsize=11, pad=8)
    fig.subplots_adjust(top=0.86, bottom=0.42 if many else 0.28, left=0.08, right=0.92)
    return _png(fig)


def chart_lines(monthly, column: str, title: str) -> io.BytesIO:
    fig, ax = plt.subplots(figsize=(11.2, 3.15))
    ax.plot(monthly["mes"], monthly[f"{column}2025"] / 1e6, color=NAVY, marker="o", label="2025")
    ax.plot(monthly["mes"], monthly[f"{column}2026"] / 1e6, color=RED, marker="o", label="2026")
    ax.set_ylabel("Faturamento (R$ milhões)")
    ax.set_title(title, loc="left", fontsize=11, pad=10)
    ax.legend(frameon=False, ncol=2, fontsize=8)
    _style(ax)
    fig.tight_layout()
    return _png(fig)


def chart_bars(labels, left, right, name_left, name_right, title, ylabel) -> io.BytesIO:
    fig, ax = plt.subplots(figsize=(11.2, 3.15))
    x = np.arange(len(list(labels)))
    width = 0.36
    ax.bar(x - width / 2, list(left), width, color=RED, label=name_left, zorder=2)
    ax.bar(x + width / 2, list(right), width, color=NAVY, label=name_right, zorder=2)
    ax.axhline(0, color="#D5DCE6", linewidth=0.8)
    shown = list(labels)
    ax.set_xticks(x, shown)
    if len(shown) > 6 and max(len(str(item)) for item in shown) > 12:
        plt.setp(ax.get_xticklabels(), rotation=18, ha="right")
    ax.set_ylabel(ylabel)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    ax.set_title(title, loc="left", fontsize=11, pad=8)
    ax.legend(frameon=False, ncol=2, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    _ylim_zero(ax, list(left) + list(right))
    _style(ax)
    fig.subplots_adjust(top=0.86, bottom=0.28, left=0.08, right=0.98)
    return _png(fig)


def chart_hbar(labels, values, title, xlabel, as_percent=False) -> io.BytesIO:
    fig, ax = plt.subplots(figsize=(11.2, 3.4))
    y = np.arange(len(labels))
    ax.barh(y, values, color=NAVY, zorder=2)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel)
    if as_percent:
        ax.xaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    ax.set_title(title, loc="left", fontsize=11, pad=8)
    _style(ax)
    fig.tight_layout()
    return _png(fig)


def chart_share(monthly) -> io.BytesIO:
    fig, ax = plt.subplots(figsize=(11.2, 3.15))
    ax.plot(monthly["mes"], monthly["share2025"], color=NAVY, marker="o", label="Share DC 2025")
    ax.plot(monthly["mes"], monthly["share2026"], color=RED, marker="o", label="Share DC 2026")
    ax.set_ylabel("Faturamento DC / mercado")
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=1))
    ax.set_title("Share de faturamento da Droga Clara", loc="left", fontsize=11, pad=10)
    ax.legend(frameon=False, ncol=2, fontsize=8)
    _style(ax)
    fig.tight_layout()
    return _png(fig)


class Report(FPDF):
    def __init__(self):
        super().__init__(orientation="L", unit="mm", format="A4")
        self.add_font("Arial", "", r"C:\Windows\Fonts\arial.ttf")
        self.add_font("Arial", "B", r"C:\Windows\Fonts\arialbd.ttf")
        self.set_auto_page_break(False)
        self.section = ""
        self.periodo = "2026 vs 2025"
        self.brick = ""

    def footer(self):
        if self.page_no() == 1:
            return
        self.set_xy(14, -10)
        self.set_font("Arial", "", 8)
        self.set_text_color(92, 104, 118)
        self.cell(
            250,
            5,
            "Droga Clara  ·  Área trabalhada  ·  IQVIA  ·  "
            + self.periodo
            + (f"  ·  {self.brick}" if self.brick and len(self.brick) <= 60 else "")
            + ("  ·  recorte parcial" if self.brick and len(self.brick) > 60 else "")
            + "  ·  faturamento = Real CPP",
        )
        self.cell(21, 5, str(self.page_no()), align="R")

    def start(self, title: str, subtitle: str = ""):
        self.section = title
        self.add_page()
        self.set_fill_color(11, 46, 107)
        self.rect(0, 0, 6, 210, "F")
        self.set_fill_color(225, 6, 0)
        self.rect(0, 0, 6, 22, "F")
        if LOGO.exists():
            self.image(str(LOGO), 12, 6, w=52)
        self.set_xy(68, 7)
        self.set_font("Arial", "B", 15)
        self.set_text_color(11, 46, 107)
        self.cell(210, 7, title)
        if subtitle:
            self.set_xy(68, 14)
            self.set_font("Arial", "", 9)
            self.set_text_color(80, 90, 102)
            self.cell(210, 5, subtitle)
        self.set_y(26)

    def paragraph(self, text: str):
        self.set_x(12)
        self.set_font("Arial", "", 10)
        self.set_text_color(28, 36, 48)
        self.multi_cell(273, 4.8, text)
        self.ln(1.5)

    def kpis(self, items: list[tuple[str, str, str]]):
        gap = 3
        width = (273 - gap * (len(items) - 1)) / len(items)
        y = self.get_y()
        for index, (label, value, note) in enumerate(items):
            x = 12 + index * (width + gap)
            self.set_draw_color(220, 226, 234)
            self.set_fill_color(255, 255, 255)
            self.rect(x, y, width, 18, "DF")
            self.set_fill_color(225, 6, 0)
            self.rect(x, y, width, 1.3, "F")
            self.set_xy(x + 2, y + 2.2)
            self.set_font("Arial", "", 7.5)
            self.set_text_color(80, 90, 102)
            self.cell(width - 4, 3.5, label)
            self.set_xy(x + 2, y + 6.2)
            self.set_font("Arial", "B", 11)
            self.set_text_color(11, 46, 107)
            self.cell(width - 4, 5.5, value)
            self.set_xy(x + 2, y + 12.2)
            self.set_font("Arial", "", 7.5)
            if note.startswith("-") or note.startswith("▼"):
                self.set_text_color(180, 35, 24)
            elif note.startswith("+") or note.startswith("▲") or note.startswith("novo"):
                self.set_text_color(14, 122, 69)
            else:
                self.set_text_color(80, 90, 102)
            self.cell(width - 4, 4, note)
        self.set_y(y + 21)

    def chart(self, image: io.BytesIO, height: float = 68):
        if self.get_y() + height > 198:
            self.start(self.section + " (continuação)")
        image.seek(0)
        self.image(image, x=12, y=self.get_y(), w=273, h=height)
        self.set_y(self.get_y() + height + 2)

    def table(self, headers: list[str], rows: list[list], widths: list[float]):
        scale = 273 / sum(widths)
        widths = [w * scale for w in widths]

        def paint_header():
            self.set_x(12)
            self.set_font("Arial", "B", 7.5)
            self.set_fill_color(11, 46, 107)
            self.set_text_color(255, 255, 255)
            for width, header in zip(widths, headers):
                self.cell(width, 6, header, fill=True, align="C", new_x="RIGHT", new_y="TOP")
            self.ln(6)

        if self.get_y() + 12 > 198:
            self.start(self.section + " (continuação)")
        paint_header()
        for index, row in enumerate(rows):
            if self.get_y() + 5.4 > 198:
                self.start(self.section + " (continuação)")
                paint_header()
            self.set_x(12)
            self.set_font("Arial", "", 7.5)
            if index % 2:
                self.set_fill_color(244, 247, 251)
            else:
                self.set_fill_color(255, 255, 255)
            self.set_text_color(28, 36, 48)
            for column, (width, value) in enumerate(zip(widths, row)):
                text = _clip(value, width)
                align = "L" if column == 0 else "R"
                self.cell(width, 5.2, text, fill=True, align=align, new_x="RIGHT", new_y="TOP")
            self.ln(5.2)
        self.ln(2)


def _clip(value, width: float) -> str:
    text = str(value).replace("\n", " ")
    limit = max(6, int(width / 1.55))
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def _rows(frame) -> list[list]:
    return frame.astype(str).values.tolist()


def build_pdf(data: dict) -> bytes:
    total = data["total"]
    linhas = data["linhas"]
    monthly = data["monthly"]
    pdf = Report()
    pdf.periodo = data["periodo"]
    pdf.brick = data.get("brick") or ""
    _cover(pdf, data)
    _legenda(pdf, linhas)
    _mercado(pdf, data)
    _droga_clara(pdf, data)
    _medicamentos(pdf, data)
    _prescricao(pdf, data)
    _rankings(pdf, "Genérico/Similar", "Genéricos e similares", data["gs_lab"], data["gs_prod"], "RX e MIP genérico, mais RX e MIP trade. Ordenado pelo faturamento de mercado em 2026.")
    _rankings(pdf, "Promovidos", "Medicamentos promovidos", data["promo_lab"], data["promo_prod"], "Somente RX Promovido. MIP Marca fica na linha Marca e não entra neste ranking.")
    _nao_med(pdf, data)
    _vitaminas(pdf, data)
    _rankings(
        pdf,
        "Não medicamento sem nutrição",
        "Não medicamento — rankings",
        data["nmed_lab"],
        data["nmed_prod"],
        "Perfumaria, cosméticos e cuidados ao paciente. Vitaminas e nutrição têm páginas próprias.",
    )
    _nutricao(pdf, data)
    _mensal(pdf, data)
    _concorrentes(pdf, data)
    _areas(pdf, data)
    return bytes(pdf.output())


def _cover(pdf: Report, data: dict):
    total = data["total"]
    pdf.add_page()
    pdf.set_fill_color(11, 46, 107)
    pdf.rect(0, 0, 8, 210, "F")
    pdf.set_fill_color(225, 6, 0)
    pdf.rect(8, 0, 289, 3.2, "F")
    if LOGO.exists():
        pdf.image(str(LOGO), 18, 14, w=72)
    pdf.set_xy(18, 42)
    pdf.set_font("Arial", "B", 28)
    pdf.set_text_color(11, 46, 107)
    pdf.cell(0, 12, "Apresentação anual", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(18)
    pdf.set_font("Arial", "", 13)
    pdf.set_text_color(80, 90, 102)
    pdf.cell(0, 7, "Área trabalhada  ·  IQVIA  ·  " + data["periodo"], new_x="LMARGIN", new_y="NEXT")
    if data.get("brick"):
        pdf.set_x(18)
        pdf.set_font("Arial", "", 11)
        pdf.multi_cell(260, 6, data["brick"])
        pdf.set_y(pdf.get_y() + 4)
    else:
        pdf.set_y(64)
    pdf.kpis(
        [
            ("Crescimento Droga Clara", fmt_pct(total["cresc_dc"], 2), f"Unidades {fmt_pct(total['cresc_un_dc'])}"),
            ("Faturamento Droga Clara 2026", fmt_mi(total["dc26"]), f"2025: {fmt_mi(total['dc25'])}"),
            ("Faturamento do mercado 2026", fmt_mi(total["mkt26"]), fmt_pct(total["cresc_mkt"], 2) + " vs 2025"),
            ("Share Droga Clara 2026", fmt_part(total["share26"], 2), f"{fmt_pp(total['share_pp'], 2)} vs 2025"),
        ]
    )
    pdf.ln(2)
    pdf.paragraph(
        "Comparação do mesmo período, ano contra ano. Mercado é Droga Clara mais concorrentes."
    )
    pdf.paragraph(data["insights"]["dc"])


def _legenda(pdf: Report, linhas):
    pdf.start("Linhas de faturamento", "As cinco linhas somam 100% do mercado da área trabalhada.")
    rows = []
    for name, note in linhas["nota"].items():
        rows.append(
            [
                name,
                note,
                fmt_part(linhas.loc[name, "part_mkt26"]),
                fmt_pct(linhas.loc[name, "cresc_mkt"]),
            ]
        )
    pdf.table(
        ["Linha", "O que entra", "Part. mercado 2026", "Cresc. mercado"],
        rows,
        [48, 145, 40, 40],
    )


def _mercado(pdf: Report, data: dict):
    total = data["total"]
    linhas = data["linhas"]
    pdf.start("Mercado da área trabalhada", data["periodo"])
    pdf.paragraph(data["insights"]["mercado"])
    pdf.kpis(
        [
            ("Faturamento 2026", fmt_mi(total["mkt26"]), fmt_pct(total["cresc_mkt"], 2)),
            ("Faturamento 2025", fmt_mi(total["mkt25"]), "base da comparação"),
            ("Unidades 2026", fmt_num(total["un_mkt26"]), fmt_pct(total["cresc_un_mkt"])),
            ("Concorrentes 2026", fmt_mi(total["conc26"]), fmt_pct(total["cresc_conc"], 2)),
        ]
    )
    pdf.chart(
        chart_part(
            linhas.index,
            linhas["part_mkt25"],
            linhas["part_mkt26"],
            linhas["cresc_mkt"],
            "Participação no faturamento do mercado e crescimento da linha",
        ),
        54,
    )
    from analytics import line_display

    table = line_display(linhas, "mkt")
    pdf.table(list(table.columns), _rows(table), [48, 42, 42, 28, 28, 32, 51])
    pdf.chart(chart_lines(data["monthly"], "mkt", "Faturamento mensal do mercado"), 48)


def _droga_clara(pdf: Report, data: dict):
    total = data["total"]
    linhas = data["linhas"]
    pdf.start("Droga Clara", data["periodo"])
    pdf.paragraph(data["insights"]["dc"])
    pdf.kpis(
        [
            ("Faturamento 2026", fmt_mi(total["dc26"]), fmt_pct(total["cresc_dc"], 2)),
            ("Faturamento 2025", fmt_mi(total["dc25"]), "mesmo período"),
            ("Unidades 2026", fmt_num(total["un_dc26"]), fmt_pct(total["cresc_un_dc"])),
            ("Share no mercado", fmt_part(total["share26"], 2), f"2025: {fmt_part(total['share25'], 2)}"),
        ]
    )
    pdf.chart(
        chart_part(
            linhas.index,
            linhas["part_dc25"],
            linhas["part_dc26"],
            linhas["cresc_dc"],
            "Participação no faturamento da Droga Clara e crescimento da linha",
        ),
        54,
    )
    from analytics import line_display

    table = line_display(linhas, "dc")
    pdf.table(list(table.columns), _rows(table), [48, 42, 42, 28, 28, 32, 51])
    pdf.chart(chart_lines(data["monthly"], "dc", "Faturamento mensal da Droga Clara"), 48)


def _medicamentos(pdf: Report, data: dict):
    med = data["med"]
    depts = data["depts"]
    pdf.start("Medicamentos", "RX Promovido, RX Trade, RX Genérico, MIP Marca, MIP Trade e MIP Genérico")
    pdf.paragraph(data["insights"]["med"])
    pdf.kpis(
        [
            ("Mercado 2026", fmt_mi(med["mkt26"]), fmt_pct(med["cresc_mkt"])),
            ("Droga Clara 2026", fmt_mi(med["dc26"]), fmt_pct(med["cresc_dc"])),
            ("Share DC em medicamentos", fmt_part(med["share26"], 2), f"2025: {fmt_part(med['share25'], 2)}"),
            ("Concorrentes", fmt_pct(med["cresc_conc"]), "crescimento 2026 vs 2025"),
        ]
    )
    pdf.chart(
        chart_part(
            depts["area"],
            depts["mkt25"] / med["mkt25"] if med["mkt25"] else 0,
            depts["mkt26"] / med["mkt26"] if med["mkt26"] else 0,
            depts["cresc_mkt"],
            "Participação no faturamento de medicamentos do mercado e crescimento da área",
        ),
        64,
    )
    rows = []
    for _, row in depts.iterrows():
        trio = "–" if row["part_dc_trio"] is None or (isinstance(row["part_dc_trio"], float) and np.isnan(row["part_dc_trio"])) else fmt_part(row["part_dc_trio"])
        rows.append(
            [
                row["area"],
                fmt_mi(row["mkt26"]),
                fmt_pct(row["cresc_mkt"]),
                fmt_mi(row["dc26"]),
                fmt_pct(row["cresc_dc"]),
                fmt_part(row["part_dc"]),
                trio,
                fmt_part(row["share26"], 2),
            ]
        )
    pdf.table(
        ["Departamento", "Mercado 2026", "Cresc. merc.", "DC 2026", "Cresc. DC", "Part. no med. DC", "Part. no trio", "Share DC"],
        rows,
        [48, 32, 30, 30, 28, 36, 32, 28],
    )
    pdf.paragraph(
        "“Part. no trio” considera só Prescrição, MIP e Trat. Dermatológicos. "
        "“Part. no med. DC” reparte todos os medicamentos da Droga Clara, inclusive os de outras áreas."
    )


def _prescricao(pdf: Report, data: dict):
    from analytics import sku_display

    pdf.start("Prescrição — SKUs de maior impacto", "Área Prescrição, ordenado pela variação de faturamento da Droga Clara")
    pdf.paragraph(
        "Top 10 pelo acréscimo de reais da Droga Clara, janeiro a outubro. Cada linha é um SKU (EAN): "
        "a mesma descrição pode existir em mais de um fabricante e não foi somada. "
        "Share DC é o faturamento da rede dividido pelo mercado daquele SKU."
    )
    top = data["top_prescricao"]
    labels = [nome if len(nome) <= 42 else nome[:41] + "…" for nome in top["produto"]]
    pdf.chart(
        chart_hbar(labels, top["delta_dc"] / 1e6, "Variação de faturamento da Droga Clara, R$ milhões", "Δ R$ milhões"),
        70,
    )
    table = sku_display(top)
    pdf.table(list(table.columns), _rows(table), [78, 38, 32, 32, 24, 30, 32])


def _rankings(pdf: Report, section: str, title: str, labs, produtos, intro: str):
    from analytics import ranking_display

    pdf.start(title, section)
    pdf.paragraph(intro)
    labels = list(labs["lab"].head(10))
    pdf.chart(
        chart_hbar(labels, labs["mkt2026"].head(10) / 1e6, "Dez maiores fabricantes no mercado, R$ milhões", "Faturamento 2026 (R$ mi)"),
        62,
    )
    lab_table = ranking_display(labs, "lab", "Fabricante")
    pdf.table(list(lab_table.columns), _rows(lab_table), [70, 46, 26, 42, 42, 32])
    pdf.start(title + " — produtos", section)
    prod_table = ranking_display(produtos, "produto", "Produto")
    pdf.table(list(prod_table.columns), _rows(prod_table), [100, 40, 24, 36, 36, 28])


def _nao_med(pdf: Report, data: dict):
    areas = data["nm_areas"]
    todos = data["nm_todos"]
    pdf.start("Não medicamentos por área", "Perfumaria, cosméticos e cuidados ao paciente.")
    pdf.paragraph(
        f"A linha Não Medicamento faturou {fmt_mi(todos['mkt26'])} "
        f"({fmt_pct(todos['cresc_mkt'])}). Share da Droga Clara: {fmt_part(todos['share26'], 2)}. "
        "Vitaminas e nutrição ficam de fora desta página."
    )
    pdf.chart(
        chart_part(
            areas["area"],
            areas["mkt25"] / areas["mkt25"].sum() if areas["mkt25"].sum() else 0,
            areas["mkt26"] / areas["mkt26"].sum() if areas["mkt26"].sum() else 0,
            areas["cresc_mkt"],
            "Participação da área no não medicamento e crescimento do mercado da área",
        ),
        68,
    )
    rows = []
    for _, row in areas.iterrows():
        rows.append(
            [
                row["area"],
                fmt_mi(row["mkt26"]),
                fmt_part(row["mkt26"] / areas["mkt26"].sum() if areas["mkt26"].sum() else 0),
                fmt_pct(row["cresc_mkt"]),
                fmt_pct(row["cresc_dc"]),
                fmt_part(row["share26"]),
            ]
        )
    pdf.table(
        ["Área", "Mercado 2026", "Part.", "Cresc. mercado", "Cresc. DC", "Share DC"],
        rows,
        [62, 40, 28, 42, 42, 32],
    )


def _vitaminas(pdf: Report, data: dict):
    pdf.start("Vitaminas", "Não medicamento OTC")
    linha = data["linhas"].loc["Vitaminas"]
    pdf.kpis(
        [
            ("Mercado 2026", fmt_mi(linha["mkt26"]), fmt_pct(linha["cresc_mkt"])),
            ("Droga Clara 2026", fmt_mi(linha["dc26"]), fmt_pct(linha["cresc_dc"])),
            ("Share DC", fmt_part(linha["share26"], 2), f"2025: {fmt_part(linha['share25'], 2)}"),
            ("Parte da Droga Clara", fmt_part(linha["part_dc26"]), f"2025: {fmt_part(linha['part_dc25'])}"),
        ]
    )
    _rankings(
        pdf,
        "Vitaminas",
        "Vitaminas — rankings",
        data["vit_lab"],
        data["vit_prod"],
        "Fabricantes e produtos de vitaminas, pelo faturamento de mercado.",
    )


def _nutricao(pdf: Report, data: dict):
    pdf.start("Nutrição", "Fórmula infantil, alimentos, bebidas e snacks")
    pdf.paragraph(data["insights"]["nutricao"])
    linha = data["linhas"].loc["Nutrição"]
    pdf.kpis(
        [
            ("Mercado 2026", fmt_mi(linha["mkt26"]), fmt_pct(linha["cresc_mkt"])),
            ("Droga Clara 2026", fmt_mi(linha["dc26"]), fmt_pct(linha["cresc_dc"])),
            ("Share DC", fmt_part(linha["share26"], 2), f"2025: {fmt_part(linha['share25'], 2)}"),
            ("Parte da Droga Clara", fmt_part(linha["part_dc26"]), f"2025: {fmt_part(linha['part_dc25'])}"),
        ]
    )
    _rankings(
        pdf,
        "Nutrição",
        "Nutrição — rankings",
        data["ntr_lab"],
        data["ntr_prod"],
        "Fabricantes e produtos de nutrição, pelo faturamento de mercado.",
    )


def _mensal(pdf: Report, data: dict):
    monthly = data["monthly"]
    pdf.start("Evolução mensal", "Share e crescimento contra o mesmo mês do ano anterior")
    pdf.paragraph(data["insights"]["mensal"])
    pdf.chart(chart_share(monthly), 62)
    pdf.chart(
        chart_bars(
            monthly["mes"],
            monthly["cresc_dc"],
            monthly["cresc_conc"],
            "Droga Clara",
            "Concorrentes",
            "Crescimento do mês, 2026 vs 2025",
            "Crescimento 2026 vs 2025",
        ),
        62,
    )
    rows = []
    for _, row in monthly.iterrows():
        rows.append(
            [
                row["mes"],
                fmt_mi(row["mkt2025"]),
                fmt_mi(row["mkt2026"]),
                fmt_pct(row["cresc_mkt"]),
                fmt_mi(row["dc2026"]),
                fmt_pct(row["cresc_dc"]),
                fmt_pct(row["cresc_conc"]),
                fmt_part(row["share2025"], 2),
                fmt_part(row["share2026"], 2),
            ]
        )
    pdf.table(
        ["Mês", "Mercado 2025", "Mercado 2026", "Cresc. merc.", "DC 2026", "Cresc. DC", "Cresc. conc.", "Share 2025", "Share 2026"],
        rows,
        [22, 34, 34, 30, 30, 28, 30, 30, 30],
    )


def _concorrentes(pdf: Report, data: dict):
    total = data["total"]
    linhas = data["linhas"]
    pdf.start("Droga Clara x concorrentes", data["periodo"])
    pdf.kpis(
        [
            ("Cresc. Droga Clara", fmt_pct(total["cresc_dc"], 2), f"Unidades {fmt_pct(total['cresc_un_dc'])}"),
            ("Cresc. concorrentes", fmt_pct(total["cresc_conc"], 2), f"Unidades {fmt_pct(total['cresc_un_conc'])}"),
            ("Fat. concorrentes 2026", fmt_mi(total["conc26"]), fmt_num(total["un_conc26"]) + " un."),
            ("Share DC", fmt_part(total["share26"], 2), f"2025: {fmt_part(total['share25'], 2)}"),
        ]
    )
    pdf.chart(
        chart_bars(
            linhas.index,
            linhas["part_dc26"],
            linhas["part_conc26"],
            "Mix Droga Clara 2026",
            "Mix concorrentes 2026",
            "Mix do faturamento em 2026",
            "Participação do faturamento",
        ),
        64,
    )
    pdf.chart(
        chart_bars(
            linhas.index,
            linhas["cresc_dc"],
            linhas["cresc_conc"],
            "Droga Clara",
            "Concorrentes",
            "Crescimento por linha, 2026 vs 2025",
            "Crescimento 2026 vs 2025",
        ),
        64,
    )


def _areas(pdf: Report, data: dict):
    pdf.start("Áreas da farmácia", "Mercado inteiro, medicamento e não medicamento juntos")
    pdf.paragraph(
        "Peso no mercado é o faturamento da área dividido pelo mercado total. "
        "Peso na rede é a mesma conta nas vendas da Droga Clara. "
        "Share DC é o faturamento da Droga Clara dividido pelo mercado daquela área."
    )
    rows = []
    for _, row in data["areas"].iterrows():
        rows.append(
            [
                row["area"],
                fmt_mi(row["mkt26"]),
                fmt_part(row["peso_mkt"]),
                fmt_mi(row["dc26"]),
                fmt_part(row["peso_dc"]),
                fmt_pct(row["cresc_mkt"]),
                fmt_pct(row["cresc_dc"]),
                fmt_part(row["share26"], 2),
            ]
        )
    pdf.table(
        ["Área", "Mercado 2026", "Peso mercado", "DC 2026", "Peso na rede", "Cresc. merc.", "Cresc. DC", "Share DC"],
        rows,
        [52, 34, 30, 32, 28, 30, 28, 26],
    )
    pdf.paragraph(
        "Prescrição, só RX: parte do faturamento desta área (não do mercado inteiro) e crescimento 2026 vs 2025."
    )
    rx_rows = []
    for row in data["rx_prescricao"]:
        rx_rows.append(
            [
                row["setor"],
                fmt_mi(row["mkt26"]),
                fmt_part(row["part_mkt"]),
                fmt_mi(row["dc26"]),
                fmt_part(row["part_dc"]),
                fmt_pct(row["cresc_mkt"]),
                fmt_pct(row["cresc_dc"]),
            ]
        )
    pdf.table(
        ["RX na prescrição", "Mercado", "Part. mercado", "Droga Clara", "Part. DC", "Cresc. mercado", "Cresc. DC"],
        rx_rows,
        [42, 36, 32, 36, 28, 36, 32],
    )
