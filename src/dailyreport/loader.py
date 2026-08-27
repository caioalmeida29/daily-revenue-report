"""
Leitura das planilhas de vendas (CSV) para registros normalizados.

Responsabilidade única: transformar linhas cruas e possivelmente sujas num
formato limpo e confiável para o resto do pipeline. Toda a "sujeira" (formato
de número, nome de loja, canal, loja de teste, marca ausente) é tratada aqui.
"""

from __future__ import annotations

import csv
import os

from . import config
from .parsing import (
    normalizar_canal,
    normalizar_loja,
    parse_valor,
)


def _excluir(loja: str) -> bool:
    up = loja.upper()
    return any(marca in up for marca in config.EXCLUIR_LOJAS_CONTENDO)


def _resolver_marca(marca_bruta: str, loja: str) -> str:
    marca = str(marca_bruta).strip()
    if marca:
        return marca
    # Marca em branco: aplica o de-para de loja nova.
    return config.FALLBACK_MARCA.get(loja, "")


def carregar_vendas(caminho_csv: str) -> list[dict]:
    """Lê um CSV de vendas e devolve registros normalizados.

    Cada registro: {date, brand, store, channel, gross, service_fee, customers}
    Linhas de loja de teste são descartadas.
    """
    if not os.path.exists(caminho_csv):
        raise FileNotFoundError(f"Arquivo de vendas não encontrado: {caminho_csv}")

    registros: list[dict] = []
    with open(caminho_csv, newline="", encoding="utf-8") as f:
        leitor = csv.DictReader(f)
        for linha in leitor:
            loja = normalizar_loja(linha.get("store", ""))
            if not loja or _excluir(loja):
                continue
            registros.append(
                {
                    "date": (linha.get("date") or "").strip(),
                    "brand": _resolver_marca(linha.get("brand", ""), loja),
                    "store": loja,
                    "channel": normalizar_canal(linha.get("channel", "")),
                    "gross": parse_valor(linha.get("gross_value", "0")),
                    "service_fee": parse_valor(linha.get("service_fee", "0")),
                    "customers": int(float(str(linha.get("customers", "0") or "0"))),
                }
            )
    return registros
