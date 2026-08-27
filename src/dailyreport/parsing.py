"""
Parsing defensivo de dados operacionais "sujos".

Contexto: as planilhas de origem misturam formato de número brasileiro
("10.092,13") e americano ("10092.13") na mesma coluna, dependendo de qual
loja/sistema exportou a linha. Um parser ingênuo que assume UM formato só
corrompe silenciosamente os valores do outro formato.

Este módulo isola essa lógica e deixa explícito, lado a lado, o parser
ingênuo (que quebra) e o parser robusto (que trata os dois formatos).

Observação de escopo: BR/US parsing é um RISCO SEPARADO, descoberto ao
investigar os dados; NÃO é a causa-raiz do incidente de completude. Ver
docs/incident-postmortem.md.
"""

from __future__ import annotations


def parse_valor_ingenuo(raw) -> float:
    """Parser INGÊNUO, mantido apenas para contraste e teste.

    Assume formato americano: vírgula é separador de milhar, ponto é decimal.
    Funciona para "1234.56", mas corrompe qualquer valor em formato BR:

        "244,00"     -> 24400.0     (100x maior!)
        "10.092,13"  -> 10.09213    (~1000x menor)

    NÃO USE em produção. Existe aqui só para demonstrar por que a validação
    de formato importa.
    """
    return float(str(raw).replace(",", ""))


def parse_valor(raw) -> float:
    """Parser ROBUSTO, trata formato brasileiro e americano.

    Regra: quando há ponto e vírgula, o separador que aparece por ÚLTIMO é o
    decimal; o outro é separador de milhar. Quando há só um deles, aplica-se
    uma heurística documentada abaixo.

    Casos cobertos:
        "R$ 1.234,56" -> 1234.56    (BR)
        "10.092,13"   -> 10092.13   (BR)
        "1,234.56"    -> 1234.56    (US)
        "1234.56"     -> 1234.56    (US decimal)
        "244,00"      -> 244.0      (BR decimal)
        "1.234"       -> 1234.0     (BR milhar, sem decimais)
        ""            -> 0.0
    """
    s = str(raw).strip()
    for lixo in ("R$", "r$", " ", " "):
        s = s.replace(lixo, "")
    if s == "":
        return 0.0

    tem_ponto = "." in s
    tem_virgula = "," in s

    if tem_ponto and tem_virgula:
        if s.rfind(",") > s.rfind("."):
            # BR: ponto = milhar, vírgula = decimal
            s = s.replace(".", "").replace(",", ".")
        else:
            # US: vírgula = milhar, ponto = decimal
            s = s.replace(",", "")
    elif tem_virgula:
        # só vírgula -> decimal brasileiro
        s = s.replace(",", ".")
    elif tem_ponto:
        # só ponto -> ambíguo. Heurística: se houver exatamente 3 dígitos
        # depois do ponto e nada mais, é separador de milhar (ex.: "1.234");
        # caso contrário é decimal (ex.: "1234.56", "244.00").
        inteiro, _, frac = s.rpartition(".")
        if len(frac) == 3 and inteiro.isdigit():
            s = s.replace(".", "")
    return float(s)


def normalizar_loja(nome) -> str:
    """Normaliza o nome da loja: remove espaços nas pontas e espaços duplos.

    Nomes vindos de planilha costumam ter espaço invisível no fim ou duplo
    no meio, o que quebra agrupamento e de-para de forma silenciosa.
    """
    return " ".join(str(nome).split())


def normalizar_canal(canal) -> str:
    """Padroniza o canal para 'salao' ou 'delivery'."""
    c = str(canal).strip().lower()
    if c in ("salao", "salão", "salao/mesa", "mesa", "balcao", "balcão"):
        return "salao"
    if c in ("delivery", "entrega", "app", "app/delivery"):
        return "delivery"
    return c
