"""
Trava de completude, o mecanismo que decide se a base do dia está pronta
para virar relatório.

Este é o centro do incidente reconstruído. Havia uma versão INGÊNUA da trava
que só perguntava "essa marca tem alguma linha?". Quando uma loja nova passou
a carregar mais cedo que as demais, a presença dela sozinha marcava a marca
inteira como "pronta", e o relatório saía com as outras lojas ainda vazias,
muito abaixo do real.

A versão ROBUSTA compara o que chegou contra o ROSTER de lojas esperado por
marca (config.ROSTER). Só libera quando todas as lojas esperadas estão
presentes; caso contrário, recusa e diz exatamente o que falta.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import config


def marcas_presentes(registros: list[dict]) -> set:
    return {r["brand"] for r in registros if r["brand"]}


def lojas_presentes_por_marca(registros: list[dict]) -> dict[str, set]:
    presentes: dict[str, set] = {}
    for r in registros:
        if r["brand"]:
            presentes.setdefault(r["brand"], set()).add(r["store"])
    return presentes


# --------------------------------------------------------------------------
# Versão INGÊNUA (a que causou o incidente), mantida para contraste explícito
# --------------------------------------------------------------------------
def completo_ingenuo(registros: list[dict]) -> bool:
    """Considera completo se TODA marca esperada tem ao menos 1 linha.

    É exatamente essa regra fraca que deixou passar a base parcial: uma única
    loja carregada cedo já satisfazia "a marca tem linha".
    """
    esperadas = set(config.ROSTER.keys())
    return esperadas.issubset(marcas_presentes(registros))


# --------------------------------------------------------------------------
# Versão ROBUSTA, trava por roster de lojas
# --------------------------------------------------------------------------
@dataclass
class VeredictoCompletude:
    completo: bool
    faltando: dict = field(default_factory=dict)  # marca -> [lojas faltando]

    def resumo(self) -> str:
        if self.completo:
            return "Base completa: todas as lojas esperadas presentes."
        partes = []
        for marca, lojas in self.faltando.items():
            partes.append(f"{marca}: faltam {', '.join(sorted(lojas))}")
        return "Base INCOMPLETA: " + " | ".join(partes)


def verificar_completude(registros: list[dict]) -> VeredictoCompletude:
    """Compara as lojas presentes contra o roster esperado, marca a marca."""
    presentes = lojas_presentes_por_marca(registros)
    faltando: dict[str, list] = {}
    for marca, lojas_esperadas in config.ROSTER.items():
        chegou = presentes.get(marca, set())
        ausentes = [loja for loja in lojas_esperadas if loja not in chegou]
        if ausentes:
            faltando[marca] = ausentes
    return VeredictoCompletude(completo=(not faltando), faltando=faltando)
