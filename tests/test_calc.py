"""Cálculo: agregação por marca/canal, variação vs D-7 e ticket médio."""

import unittest

from dailyreport.calc import (
    ResumoMarca,
    agregar_por_marca,
    classificar_variacao,
    ticket_medio_salao,
    variacao_pct,
)


def rec(brand, store, channel, gross, cust=0, fee=0.0):
    return {
        "date": "2026-08-07",
        "brand": brand,
        "store": store,
        "channel": channel,
        "gross": gross,
        "service_fee": fee,
        "customers": cust,
    }


class TestCalc(unittest.TestCase):
    def test_agrega_por_marca_e_canal(self):
        regs = [
            rec("Aurora", "Aurora Centro", "salao", 1000, 10),
            rec("Aurora", "Aurora Centro", "delivery", 500, 5),
            rec("Aurora", "Aurora Jardins", "salao", 200, 4),
            rec("Vega", "Vega Praia", "salao", 300, 3),
        ]
        r = agregar_por_marca(regs)
        self.assertAlmostEqual(r["Aurora"].salao, 1200, places=2)
        self.assertAlmostEqual(r["Aurora"].delivery, 500, places=2)
        self.assertAlmostEqual(r["Aurora"].total, 1700, places=2)
        self.assertEqual(r["Aurora"].clientes_salao, 14)  # só clientes de salão
        self.assertAlmostEqual(r["Vega"].total, 300, places=2)

    def test_variacao_e_classificacao(self):
        self.assertEqual(variacao_pct(110, 100), 10.0)
        self.assertIsNone(variacao_pct(100, 0))  # sem base -> não inventa %
        self.assertEqual(classificar_variacao(10.0), "forte")
        self.assertEqual(classificar_variacao(-10.0), "fraco")
        self.assertEqual(classificar_variacao(2.0), "estável")
        self.assertEqual(classificar_variacao(None), "sem base comparável")

    def test_ticket_medio_salao_liquido_de_taxa(self):
        # Regra da mesma base: (salão − taxa) / clientes de salão; delivery fora.
        regs = [
            rec("Aurora", "Aurora Centro", "salao", 1000, cust=10, fee=100),
            rec("Aurora", "Aurora Centro", "delivery", 500, cust=5, fee=0),
        ]
        r = agregar_por_marca(regs)
        self.assertAlmostEqual(ticket_medio_salao(r["Aurora"]), 90.0, places=2)

    def test_ticket_medio_sem_clientes_nao_estoura(self):
        self.assertEqual(ticket_medio_salao(ResumoMarca(marca="X", salao=100.0)), 0.0)


if __name__ == "__main__":
    unittest.main()
