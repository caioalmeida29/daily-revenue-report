"""Parsing de valores: o robusto trata BR e US; o ingênuo corrompe BR."""

import unittest

from dailyreport.parsing import parse_valor, parse_valor_ingenuo


class TestParsing(unittest.TestCase):
    def test_robusto_trata_formato_br_e_us(self):
        casos = {
            "R$ 1.250,00": 1250.00,   # BR com símbolo e milhar
            "980,50": 980.50,          # BR só com decimal
            "10.092,13": 10092.13,     # BR com milhar
            "1,520.00": 1520.00,       # US com milhar
            "1234.56": 1234.56,        # US decimal
            "244,00": 244.00,          # BR decimal (a armadilha clássica)
            "1.234": 1234.0,           # BR milhar sem decimais
            "": 0.0,                   # vazio não estoura
        }
        for cru, esperado in casos.items():
            with self.subTest(entrada=cru):
                self.assertAlmostEqual(parse_valor(cru), esperado, places=2)

    def test_parser_ingenuo_corrompe_formato_br(self):
        # Regressão do incidente de parsing: o parser ingênuo (assume US) lê
        # "244,00" como 24400 -> 100x maior. É por isso que validar o formato
        # do número importa. O robusto acerta.
        self.assertEqual(parse_valor_ingenuo("244,00"), 24400.0)
        self.assertAlmostEqual(parse_valor("244,00"), 244.00, places=2)
        self.assertNotEqual(parse_valor_ingenuo("244,00"), parse_valor("244,00"))


if __name__ == "__main__":
    unittest.main()
