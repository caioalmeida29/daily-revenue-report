"""
Configuração de negócio, a "fonte da verdade" do relatório.

Tudo o que é regra de negócio (quais lojas cada marca deveria ter, o que
excluir, como uma loja nova cai numa marca) vive AQUI, num lugar só, em vez
de espalhado pelo código. Trocar de rede = trocar este arquivo.

Todos os nomes são FICTÍCIOS.
"""

# Roster de lojas esperadas por marca.
# É contra este roster que a trava de completude decide se a base do dia está
# realmente completa, e não apenas "tem alguma linha".
ROSTER = {
    "Aurora": ["Aurora Centro", "Aurora Jardins", "Aurora Park"],
    "Vega": ["Vega Praia", "Vega Shopping"],
}

# Lojas de teste/homologação nunca entram no faturamento reportado.
EXCLUIR_LOJAS_CONTENDO = ["TESTE"]

# Loja recém-incorporada que ainda não tem marca preenchida na base de origem.
# Regra de negócio: cai na marca Aurora até o cadastro ser corrigido.
FALLBACK_MARCA = {
    "Aurora Nova": "Aurora",
}

# Limiar (em %) para classificar a variação vs. mesmo dia da semana anterior.
LIMIAR_VARIACAO_PCT = 8.0
