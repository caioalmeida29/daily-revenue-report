"""
Cálculo do faturamento, determinístico e auditável.

Princípio de projeto: o código calcula tudo; nenhum número é "chutado" nem
gerado por IA. A comparação com a semana anterior é feita SEMPRE por marca
(nunca no total combinado), porque marcas com desempenhos opostos se anulam
e escondem o que importa.

Regra da "mesma base" (requisito de negócio): o ticket médio é calculado
SOMENTE sobre o salão e LÍQUIDO da taxa de serviço. Misturar delivery ou
incluir a taxa distorce a comparação de ticket entre lojas/marcas.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import config


@dataclass
class ResumoMarca:
    marca: str
    salao: float = 0.0
    delivery: float = 0.0
    taxa_salao: float = 0.0        # taxa de serviço, só do salão
    clientes_salao: int = 0        # clientes do salão (base do ticket médio)
    lojas_presentes: set = field(default_factory=set)

    @property
    def total(self) -> float:
        return round(self.salao + self.delivery, 2)


def agregar_por_marca(registros: list[dict]) -> dict[str, ResumoMarca]:
    """Agrega faturamento por marca e canal (salão x delivery)."""
    resumos: dict[str, ResumoMarca] = {}
    for r in registros:
        marca = r["brand"]
        if not marca:
            # Sem marca resolvida: não dá para atribuir. Ignora com segurança.
            continue
        resumo = resumos.setdefault(marca, ResumoMarca(marca=marca))
        if r["channel"] == "salao":
            resumo.salao = round(resumo.salao + r["gross"], 2)
            resumo.taxa_salao = round(resumo.taxa_salao + r["service_fee"], 2)
            resumo.clientes_salao += r["customers"]
        elif r["channel"] == "delivery":
            resumo.delivery = round(resumo.delivery + r["gross"], 2)
        resumo.lojas_presentes.add(r["store"])
    return resumos


def variacao_pct(atual: float, anterior: float):
    """Variação percentual vs. mesmo dia da semana anterior (D-7).

    Devolve None quando não há base anterior para comparar (evita divisão por
    zero e evita inventar um "+100%" sem sentido).
    """
    if anterior == 0:
        return None
    return round((atual - anterior) / anterior * 100, 1)


def classificar_variacao(pct) -> str:
    """Traduz a variação num rótulo de leitura de negócio."""
    if pct is None:
        return "sem base comparável"
    if pct >= config.LIMIAR_VARIACAO_PCT:
        return "forte"
    if pct <= -config.LIMIAR_VARIACAO_PCT:
        return "fraco"
    return "estável"


def ticket_medio_salao(resumo: ResumoMarca) -> float:
    """Ticket médio da MESMA BASE: só salão, líquido da taxa de serviço.

        ticket = (faturamento do salão − taxa de serviço) / clientes do salão

    Devolve 0.0 se não houver clientes de salão (em vez de estourar divisão
    por zero).
    """
    if resumo.clientes_salao == 0:
        return 0.0
    base = resumo.salao - resumo.taxa_salao
    return round(base / resumo.clientes_salao, 2)
