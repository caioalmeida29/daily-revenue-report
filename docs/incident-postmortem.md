# Post-mortem: relatório de faturamento saiu abaixo do real

> Reconstrução didática, com dados fictícios, de um incidente real de
> confiabilidade de informação operacional. O foco é o raciocínio de
> diagnóstico, não a tecnologia.

## Resumo (TL;DR)

Um dia o relatório automático de faturamento da manhã saiu **muito abaixo do
valor real** para uma das marcas. A causa-raiz **não** foi o cálculo, o
cálculo estava certo. Foi a **trava de completude**: ela era fraca demais e
liberou o relatório com a base do dia ainda **parcial**.

Há também um **segundo achado, independente**, encontrado ao investigar os
dados: um risco de **parsing de número BR/US** que poderia corromper valores.
Ele **não** causou este incidente, mas foi corrigido de forma defensiva.

---

## Linha do tempo (reconstruída)

1. O relatório roda de manhã, lê a base de vendas consolidada e posta o
   resultado por marca.
2. Numa manhã, a marca **Aurora** apareceu com um valor irrisório
   (no cenário fictício: **R$ 270** contra ~R$ 6.380 reais).
3. Investigação: o **cálculo bate** quando a base está completa (conferência
   valor a valor). Logo, o problema estava **antes** do cálculo, na decisão
   de "a base já está pronta para reportar?".

## Causa-raiz

A trava de completude perguntava apenas:

> "Cada marca esperada tem **ao menos uma linha** na base?"

Uma **loja nova** (fictícia: *Aurora Nova*) passou a ser carregada na base
**mais cedo** que as demais lojas da mesma marca. A presença isolada dela já
respondia "sim, Aurora tem linha", então a trava **liberava** o relatório
enquanto as outras lojas da Aurora ainda estavam vazias. Resultado: número
parcial, silenciosamente errado.

O ponto-chave: **"tem algum dado" não é o mesmo que "tem o dado completo".**

## Correção

Trocar a pergunta fraca por uma pergunta forte, ancorada numa **fonte da
verdade** (o *roster* de lojas esperadas por marca):

> "**Todas as lojas esperadas** de cada marca já chegaram?"

Se faltar qualquer loja esperada, o relatório **não é enviado**; em vez disso,
a operação recebe um aviso dizendo **exatamente o que falta**. É uma decisão
de projeto *fail-safe*: diante de dúvida sobre a completude, **segurar e
avisar** é melhor que **enviar um número errado** que vira decisão.

Ver `src/dailyreport/completeness.py` (`completo_ingenuo` vs
`verificar_completude`) e o teste `tests/test_completeness.py`.

### Alternativas consideradas e não implementadas
- **Piso de plausibilidade** (barrar se o total do dia for uma fração
  implausível do histórico): útil como defesa extra, mas sozinho é frágil
  (não sabe *o que* falta). Ficou como possível reforço futuro.
- **Atrasar o horário de disparo:** trata o sintoma, não a causa; a base
  poderia atrasar em outro dia.

A correção por *roster* foi escolhida por atacar a causa diretamente e por
dizer **o que** está faltando.

---

## Achado separado (NÃO é a causa-raiz): parsing de número BR/US

Ao ler os dados, notei que a coluna de valor mistura formato **brasileiro**
("10.092,13") e **americano** ("10092.13"), dependendo da loja/sistema de
origem. Um parser que assume **um** formato só corrompe o outro em silêncio.
No pior caso, `"244,00"` vira `24400`, **100x maior**.

Isso é um risco **latente e distinto** do incidente de completude. Foi tratado
com um parser que detecta o formato (`parsing.parse_valor`) e travado por um
teste de regressão que compara o parser robusto com o ingênuo
(`tests/test_parsing.py`).

Manter os dois problemas **separados** é de propósito: juntar "por que o
número saiu errado naquele dia" (completude) com "um jeito diferente de o
número poder sair errado" (parsing) confundiria o diagnóstico.
