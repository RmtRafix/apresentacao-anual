"""Lê o CSV local e grava o datalake leve que o app publica.

O CSV aberto fica nesta máquina. O que vai para o GitHub são Parquets
já somados: um arquivo de SKU por brick e a série mensal.
"""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parent
LAKE = ROOT / "datalake"
SKU_DIR = LAKE / "sku"

METRICS = (
    (2025, "DROGA_CLARA", "Real_CPP", "dc2025"),
    (2025, "CONCORRENTES", "Real_CPP", "conc2025"),
    (2026, "DROGA_CLARA", "Real_CPP", "dc2026"),
    (2026, "CONCORRENTES", "Real_CPP", "conc2026"),
    (2025, "DROGA_CLARA", "Unidades", "un_dc2025"),
    (2025, "CONCORRENTES", "Unidades", "un_conc2025"),
    (2026, "DROGA_CLARA", "Unidades", "un_dc2026"),
    (2026, "CONCORRENTES", "Unidades", "un_conc2026"),
)
VALUE_NAMES = [name for *_, name in METRICS]


def source_csv() -> Path:
    for name in ("VENDA_ANO_BRICK.csv", "VENDA_ANO_BRICK.CSV"):
        path = ROOT / name
        if path.exists():
            return path
    raise FileNotFoundError("Não encontrei VENDA_ANO_BRICK.csv na pasta da apresentação.")


def _blank(column: str, missing: str) -> pl.Expr:
    cleaned = (
        pl.col(column)
        .cast(pl.Utf8)
        .fill_null("")
        .str.replace_all("\x00", "")
        .str.strip_chars()
    )
    return (
        pl.when(cleaned.is_in(["", "nan", "None", "<NA>", "NaN"]))
        .then(pl.lit(missing))
        .otherwise(cleaned)
    )


def _metric_columns(columns: list[str]) -> list[str]:
    return [column for column in columns if column.startswith("Mes_")]


def _pick(columns: list[str], year: int, who: str, metric: str) -> list[str]:
    token = f"Bandeira_{who}_{metric}"
    prefix = f"Mes_{year}"
    return [column for column in columns if column.startswith(prefix) and token in column]


def _sum_cols(columns: list[str]) -> pl.Expr:
    if not columns:
        return pl.lit(0.0)
    return pl.sum_horizontal([pl.col(column) for column in columns])


def _file_stem(brick: str, used: set[str]) -> str:
    code = brick.split("-", 1)[0].strip()
    stem = "".join(char if char.isalnum() else "_" for char in code) or "brick"
    base = stem
    number = 2
    while stem in used:
        stem = f"{base}_{number}"
        number += 1
    used.add(stem)
    return stem


def build() -> None:
    path = source_csv()
    print(f"Lendo {path.name} ({path.stat().st_size / 1e6:.0f} MB)...")
    frame = pl.read_csv(
        path,
        separator=";",
        decimal_comma=True,
        infer_schema_length=50_000,
        schema_overrides={"Ean": pl.Utf8, "Brick_rpe": pl.Utf8},
    )
    metric_columns = _metric_columns(frame.columns)
    if not metric_columns:
        raise ValueError("O CSV não tem colunas Mes_AAAAMM_Bandeira_...")
    frame = frame.with_columns(
        [pl.col(column).cast(pl.Float64, strict=False).fill_null(0.0) for column in metric_columns]
    )
    frame = frame.filter(pl.sum_horizontal([pl.col(column) for column in metric_columns]) != 0)
    frame = frame.with_columns(
        _blank("Produto_Desc_Longa", "Sem descrição").alias("produto"),
        _blank("Setor_nec_Aberto", "N/A").alias("setor"),
        _blank("Areas_da_Farmacia", "N/A").alias("area"),
        _blank("Laboratorio", "Não informado").alias("lab"),
        _blank("Ean", "Sem EAN").alias("ean"),
        _blank("Brick_rpe", "Não informado").alias("brick"),
        *[_sum_cols(_pick(metric_columns, year, who, metric)).alias(name) for year, who, metric, name in METRICS],
    )

    sku = frame.group_by(["brick", "setor", "area", "lab", "produto", "ean"]).agg(
        [pl.col(name).sum() for name in VALUE_NAMES]
    )
    sku = sku.filter(pl.sum_horizontal([pl.col(name) for name in VALUE_NAMES]) != 0)

    wide = frame.group_by("brick").agg([pl.col(column).sum() for column in metric_columns])
    long = wide.unpivot(index="brick", on=metric_columns, variable_name="coluna", value_name="valor")
    parsed = long.with_columns(
        pl.col("coluna").str.extract(r"Mes_(\d{4})", 1).cast(pl.Int16).alias("ano"),
        pl.col("coluna").str.extract(r"Mes_\d{4}(\d{2})", 1).cast(pl.Int8).alias("mes"),
        pl.col("coluna").str.contains("DROGA_CLARA").alias("eh_dc"),
        pl.col("coluna").str.contains("Real_CPP").alias("eh_cpp"),
    )
    mensal = parsed.group_by(["brick", "ano", "mes"]).agg(
        pl.col("valor").filter(pl.col("eh_dc") & pl.col("eh_cpp")).sum().alias("dc"),
        pl.col("valor").filter(~pl.col("eh_dc") & pl.col("eh_cpp")).sum().alias("conc"),
        pl.col("valor").filter(pl.col("eh_dc") & ~pl.col("eh_cpp")).sum().alias("un_dc"),
        pl.col("valor").filter(~pl.col("eh_dc") & ~pl.col("eh_cpp")).sum().alias("un_conc"),
    )
    mensal = mensal.filter(pl.sum_horizontal(["dc", "conc", "un_dc", "un_conc"]) != 0)

    if SKU_DIR.exists():
        shutil.rmtree(SKU_DIR)
    SKU_DIR.mkdir(parents=True)
    LAKE.mkdir(exist_ok=True)

    used: set[str] = set()
    files = []
    parts = sku.partition_by("brick", as_dict=True)
    for key, part in sorted(parts.items(), key=lambda item: str(item[0])):
        brick_name = key[0] if isinstance(key, tuple) else key
        stem = _file_stem(str(brick_name), used)
        destination = SKU_DIR / f"{stem}.parquet"
        part.write_parquet(destination, compression="zstd")
        files.append(
            {
                "arquivo": f"sku/{stem}.parquet",
                "brick": str(brick_name),
                "linhas": part.height,
                "bytes": destination.stat().st_size,
            }
        )
        print(f"  {stem}.parquet  {destination.stat().st_size / 1e6:.1f} MB  {part.height} linhas")

    mensal_path = LAKE / "mensal.parquet"
    mensal.write_parquet(mensal_path, compression="zstd")
    months = sorted(int(month) for month in mensal.get_column("mes").unique().to_list())
    manifest = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "origem": path.name,
        "meses": months,
        "sku_linhas": sku.height,
        "mensal_bytes": mensal_path.stat().st_size,
        "arquivos": files,
    }
    (LAKE / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    total_bytes = mensal_path.stat().st_size + sum(item["bytes"] for item in files)
    market = float(sku.get_column("dc2026").sum() + sku.get_column("conc2026").sum())
    dc = float(sku.get_column("dc2026").sum())
    print(f"Mercado 2026: {market:,.2f}")
    print(f"Droga Clara 2026: {dc:,.2f}")
    print(f"Datalake: {total_bytes / 1e6:.1f} MB em {LAKE}")


if __name__ == "__main__":
    build()
