"""Trava de completude: a ingênua deixa passar base parcial; a robusta barra."""

import os
import unittest

from dailyreport import completeness
from dailyreport.loader import carregar_vendas

DATA = os.path.join(os.path.dirname(__file__), "..", "data")


class TestCompletude(unittest.TestCase):
    def test_base_completa_libera(self):
        regs = carregar_vendas(os.path.join(DATA, "sales_2026-08-07.csv"))
        self.assertTrue(completeness.verificar_completude(regs).completo)

    def test_robusto_bloqueia_base_parcial(self):
        regs = carregar_vendas(os.path.join(DATA, "sales_2026-08-07_incident.csv"))
        v = completeness.verificar_completude(regs)
        self.assertFalse(v.completo)
        self.assertEqual(
            set(v.faltando["Aurora"]),
            {"Aurora Centro", "Aurora Jardins", "Aurora Park"},
        )

    def test_ingenuo_deixa_passar_a_mesma_base_parcial(self):
        # O contraste que explica o incidente: a regra fraca ("marca tem
        # alguma linha?") libera exatamente a base que deveria ter barrado.
        regs = carregar_vendas(os.path.join(DATA, "sales_2026-08-07_incident.csv"))
        self.assertTrue(completeness.completo_ingenuo(regs))

    def test_loja_teste_excluida_e_fallback_de_marca(self):
        regs = carregar_vendas(os.path.join(DATA, "sales_2026-08-07.csv"))
        self.assertNotIn("Aurora TESTE", {r["store"] for r in regs})

        inc = carregar_vendas(os.path.join(DATA, "sales_2026-08-07_incident.csv"))
        nova = [r for r in inc if r["store"] == "Aurora Nova"]
        self.assertTrue(nova)
        self.assertTrue(all(r["brand"] == "Aurora" for r in nova))


if __name__ == "__main__":
    unittest.main()
