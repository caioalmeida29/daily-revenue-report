"""
Linha de comando da demonstração.

Uso:
    python -m dailyreport --date 2026-08-07
    python -m dailyreport --date 2026-08-07 --scenario incident

O cenário 'incident' reproduz o estado da base na manhã do dia em que o
relatório saiu errado: uma loja nova (Aurora Nova) já carregou, mas as demais
lojas da marca Aurora ainda não. A saída mostra, lado a lado, o que a trava
INGÊNUA teria liberado (relatório errado) e o que a trava ROBUSTA faz (recusa).
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date, timedelta

from . import completeness
from .calc import agregar_por_marca
from .loader import carregar_vendas
from .report import montar_relatorio

AQUI = os.path.dirname(os.path.abspath(__file__))
DATA_PADRAO = os.path.normpath(os.path.join(AQUI, "..", "..", "data"))

LINHA = "=" * 68


def _d7(data_str: str) -> str:
    d = date.fromisoformat(data_str)
    return (d - timedelta(days=7)).isoformat()


def _caminho_hoje(data_dir: str, data_str: str, scenario: str) -> str:
    if scenario == "incident":
        return os.path.join(data_dir, f"sales_{data_str}_incident.csv")
    return os.path.join(data_dir, f"sales_{data_str}.csv")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Relatório diário de faturamento multi-marca.")
    p.add_argument("--date", required=True, help="Data do relatório (YYYY-MM-DD).")
    p.add_argument("--data", default=DATA_PADRAO, help="Pasta com os CSVs de vendas.")
    p.add_argument(
        "--scenario",
        choices=["normal", "incident"],
        default="normal",
        help="'normal' = base completa; 'incident' = base parcial da manhã.",
    )
    args = p.parse_args(argv)

    # A saída tem acentos e '·'; garante UTF-8 mesmo em consoles legados (Windows cp1252).
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    caminho_hoje = _caminho_hoje(args.data, args.date, args.scenario)
    caminho_d7 = os.path.join(args.data, f"sales_{_d7(args.date)}.csv")

    registros_hoje = carregar_vendas(caminho_hoje)
    registros_d7 = carregar_vendas(caminho_d7) if os.path.exists(caminho_d7) else []

    resumos_d7 = agregar_por_marca(registros_d7)

    print(LINHA)
    print(f"  Relatório de faturamento | {args.date}  (cenário: {args.scenario})")
    print(LINHA)

    if args.scenario == "incident":
        # 1) O que a trava INGÊNUA teria feito: liberar e mandar o número errado.
        print("\n[1] Validação INGÊNUA (a que causou o incidente)")
        print("    Pergunta: 'toda marca tem ao menos 1 linha?'")
        ingenuo_ok = completeness.completo_ingenuo(registros_hoje)
        print(f"    Veredito: {'LIBERADO' if ingenuo_ok else 'BLOQUEADO'}")
        if ingenuo_ok:
            print("    -> Relatório que TERIA sido enviado (ERRADO, base parcial):\n")
            resumos_parcial = agregar_por_marca(registros_hoje)
            print(_indent(montar_relatorio(args.date, resumos_parcial, resumos_d7)))

        # 2) O que a trava ROBUSTA faz: comparar com o roster e recusar.
        print("\n[2] Validação ROBUSTA (solução)")
        print("    Pergunta: 'todas as lojas esperadas de cada marca chegaram?'")
        veredito = completeness.verificar_completude(registros_hoje)
        print(f"    Veredito: {'LIBERADO' if veredito.completo else 'BLOQUEADO'}")
        print(f"    {veredito.resumo()}")
        if not veredito.completo:
            print("\n    -> Relatório NÃO enviado. A operação é avisada do que falta")
            print("       em vez de receber um número silenciosamente errado.")
        print()
        return 0

    # Cenário normal: a trava robusta decide se libera.
    veredito = completeness.verificar_completude(registros_hoje)
    print(f"\nCompletude: {veredito.resumo()}\n")
    if not veredito.completo:
        print("Relatório NÃO gerado (base incompleta).\n")
        return 1

    resumos_hoje = agregar_por_marca(registros_hoje)
    print(montar_relatorio(args.date, resumos_hoje, resumos_d7))
    print()
    return 0


def _indent(texto: str, espacos: int = 8) -> str:
    pad = " " * espacos
    return "\n".join(pad + linha for linha in texto.splitlines())


if __name__ == "__main__":
    raise SystemExit(main())
