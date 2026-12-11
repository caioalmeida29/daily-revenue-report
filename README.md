# Relatório diário de faturamento, com guardrails de confiabilidade

[![testes](https://github.com/caioalmeida29/daily-revenue-report/actions/workflows/testes.yml/badge.svg)](https://github.com/caioalmeida29/daily-revenue-report/actions/workflows/testes.yml)

Um relatório automático de faturamento diário por marca, e os mecanismos que
garantem que o número está certo antes de ser enviado. Reconstrução
demonstrativa de uma solução real de operações, com dados fictícios.

Um relatório automatizado apresentou uma divergência relevante. A investigação
isolou uma falha no critério de completude dos dados. Nesta reconstrução
demonstrativa, a validação foi redesenhada e coberta por testes de regressão.

## O problema

Uma rede com várias marcas e lojas recebe, toda manhã, o faturamento do dia
anterior: agregado por marca, separado em salão × delivery, comparado ao mesmo
dia da semana anterior (D-7). A comparação nunca é feita no total combinado,
porque marcas com desempenhos opostos se anulam e escondem o que importa. O
ticket médio segue a regra da mesma base: só salão, líquido da taxa de serviço.

O detalhe que muda tudo: a base do dia é carregada aos poucos, loja a loja.
Antes de reportar, alguém (ou algo) precisa decidir se a base já está pronta.

## O incidente

Numa manhã, o relatório saiu com uma das marcas muito abaixo do real. No
cenário fictício desta demonstração: R$ 270 contra cerca de R$ 6.380. Um
número parcial e silenciosamente errado: quem lê não tem como perceber que
falta dado.

## O que a investigação revelou

O cálculo estava certo: com a base completa, o resultado bate valor a valor.
O problema estava antes do cálculo, na checagem de completude, que perguntava
apenas "cada marca tem alguma linha na base?".

Uma loja nova passou a carregar mais cedo que as demais da mesma marca. A
presença dela sozinha já marcava a marca como "pronta", e o relatório saía com
as outras lojas ainda vazias.

A lição: ter algum dado não é o mesmo que ter o dado completo.

## Ingênuo × robusto

| | Validação ingênua | Validação robusta |
|---|---|---|
| Pergunta | "a marca tem alguma linha?" | "todas as lojas esperadas chegaram?" |
| Base parcial da manhã | libera (erro silencioso) | bloqueia e lista o que falta |
| Postura | otimista | fail-safe |
| Código | `completo_ingenuo()` | `verificar_completude()` |

A validação robusta é ancorada num roster de lojas esperadas por marca (a
fonte da verdade). Só libera com a base completa; caso contrário, recusa e diz
exatamente o que falta, em vez de mandar um número errado. As duas versões
convivem em `src/dailyreport/completeness.py` para o contraste ficar explícito
e testável.

O diagnóstico completo, passo a passo, está em
[`docs/incident-postmortem.md`](docs/incident-postmortem.md).

## Segundo achado: parsing de número BR/US

Durante a investigação, um risco separado apareceu (ele não causou o
incidente): a coluna de valor mistura formato brasileiro (`10.092,13`) e
americano (`10092.13`). Um parser que assume só um formato corrompe o outro em
silêncio: `"244,00"` vira `24400`, cem vezes maior. O parser desta reconstrução
detecta o formato, e um teste de regressão trava o bug. Os dois problemas ficam
separados de propósito: são causas diferentes de número errado.

## Veja funcionando (2 comandos, sem dependências)

Requer apenas Python 3.10+.

**Cenário normal**, a base do dia está completa e o relatório sai:

```bash
PYTHONPATH=src python -m dailyreport --date 2026-08-07
```

```
Completude: Base completa: todas as lojas esperadas presentes.

*Faturamento do dia 2026-08-07*  (comparado a D-7)

*Aurora*: R$ 6.380,00  (+9.8% vs D-7, forte)
    salão R$ 4.660,00  |  delivery R$ 1.720,00  |  ticket médio R$ 59,07
*Vega*: R$ 4.920,00  (-2.6% vs D-7, estável)
    salão R$ 3.570,00  |  delivery R$ 1.350,00  |  ticket médio R$ 64,26

*Total geral: R$ 11.300,00*
_Ticket médio: só salão, líquido da taxa de serviço (mesma base)._
```

**Cenário de incidente**, a base da manhã está parcial (a loja nova carregou
cedo, as outras ainda não):

```bash
PYTHONPATH=src python -m dailyreport --date 2026-08-07 --scenario incident
```

A saída mostra os dois comportamentos lado a lado:

- **[1] Validação ingênua** (a que deixou o incidente acontecer): LIBERA e
  enviaria a Aurora com R$ 270,00 (-95,4%).
- **[2] Validação robusta**: BLOQUEIA e avisa exatamente o que falta:
  "Aurora: faltam Aurora Centro, Aurora Jardins, Aurora Park".

No Windows PowerShell, use `$env:PYTHONPATH="src"` antes do comando.

## Como funciona (pipeline)

```
  CSV de vendas (dado sujo)
        │
        ▼
  loader.py  ──► normaliza número (BR/US), loja e canal; exclui loja TESTE;
        │         aplica de-para de marca nova
        ▼
  completeness.py ──► TRAVA: todas as lojas esperadas (roster) chegaram?
        │                 ├─ não  ► recusa e diz o que falta  (fim, fail-safe)
        │                 └─ sim  ▼
  calc.py  ──► agrega por marca/canal; variação vs D-7; ticket médio (mesma base)
        │
        ▼
  report.py ──► mensagem final (na solução original: Slack via n8n)
```

A trava vem antes do cálculo: não adianta calcular bem em cima de base
incompleta.

## Testes

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

- Cálculo bate valor a valor; a variação vs D-7 não inventa "%" sem base
  comparável; ticket médio segue a regra da mesma base e não estoura com zero
  clientes.
- Completude: a robusta bloqueia a base parcial e diz o que falta; a ingênua
  libera a mesma base. O teste documenta o incidente.
- Parsing: o robusto trata BR e US; o teste registra o bug de 100x como
  regressão.
- Higiene: loja TESTE é excluída; loja nova sem marca cai no de-para correto.

## Estrutura

```
daily-revenue-report/
├─ README.md
├─ requirements.txt                ← vazio (só biblioteca padrão)
├─ data/                           ← CSVs fictícios
│  ├─ sales_2026-07-31.csv         ← referência D-7
│  ├─ sales_2026-08-07.csv         ← dia normal (base completa)
│  └─ sales_2026-08-07_incident.csv← manhã do incidente (base parcial)
├─ src/dailyreport/
│  ├─ config.py                    ← fonte da verdade: roster, exclusões, de-para
│  ├─ parsing.py                   ← parsing BR/US, normalização de dado sujo
│  ├─ loader.py                    ← CSV → registros limpos
│  ├─ calc.py                      ← agregação por marca/canal, variação D-7
│  ├─ completeness.py              ← a trava: ingênua × robusta
│  ├─ report.py                    ← formatação da mensagem
│  └─ cli.py
├─ tests/                          ← unittest (stdlib), 10 testes
└─ docs/incident-postmortem.md     ← o diagnóstico passo a passo
```

## Nota

Reconstrução independente com dados 100% fictícios; nenhum dado ou artefato
corporativo real. A solução profissional original rodava em n8n com a lógica em
JavaScript, entregando num canal de Slack; aqui a lógica está isolada em Python
para ser fácil de rodar e conferir.
