"""
Formatação do relatório "estilo Slack" em texto/markdown.

Na solução profissional original a entrega final caía num canal de Slack via
n8n. Aqui a mesma mensagem é renderizada em texto, para a demonstração rodar
offline e sem nenhuma integração externa.
"""

from __future__ import annotations

from . import calc
from .calc import ResumoMarca


def _moeda(v: float) -> str:
    # Formata em padrão brasileiro: 1.234,56
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def montar_relatorio(
    data: str,
    resumos_hoje: dict[str, ResumoMarca],
    resumos_d7: dict[str, ResumoMarca],
) -> str:
    linhas = []
    linhas.append(f"*Faturamento do dia {data}*  (comparado a D-7)")
    linhas.append("")

    total_geral = 0.0
    for marca in sorted(resumos_hoje.keys()):
        hoje = resumos_hoje[marca]
        anterior = resumos_d7.get(marca)
        total_geral += hoje.total

        base_ant = anterior.total if anterior else 0.0
        pct = calc.variacao_pct(hoje.total, base_ant)
        rotulo = calc.classificar_variacao(pct)
        pct_txt = "-" if pct is None else f"{pct:+.1f}%"

        linhas.append(f"*{marca}*: {_moeda(hoje.total)}  ({pct_txt} vs D-7, {rotulo})")
        linhas.append(
            f"    salão {_moeda(hoje.salao)}  |  delivery {_moeda(hoje.delivery)}"
            f"  |  ticket médio {_moeda(calc.ticket_medio_salao(hoje))}"
        )

    linhas.append("")
    linhas.append(f"*Total geral: {_moeda(round(total_geral, 2))}*")
    linhas.append("_Ticket médio: só salão, líquido da taxa de serviço (mesma base)._")
    return "\n".join(linhas)
