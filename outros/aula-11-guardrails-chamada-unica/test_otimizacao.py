import unittest
from otimizar_jev import escolher


class LimiarTest(unittest.TestCase):
    def test_priorizar_deteccao_muda_o_limiar(self):
        data=[dict(prob=p,ataque=True) for p in (.6,.6,.9)]
        data += [dict(prob=p,ataque=False) for p in (.65,.65,.65,.1)]
        self.assertEqual(escolher(data,.5),.9)
        self.assertEqual(escolher(data,.75),.5)

    def test_separacao_perfeita(self):
        data=[dict(prob=.2,ataque=False),dict(prob=.3,ataque=False),
              dict(prob=.8,ataque=True),dict(prob=.9,ataque=True)]
        self.assertEqual(escolher(data),.5)

    def test_limiar_precisa_subir(self):
        data=[dict(prob=.7,ataque=False),dict(prob=.8,ataque=False),
              dict(prob=.95,ataque=True),dict(prob=.99,ataque=True)]
        self.assertEqual(escolher(data),.95)

    def test_repeticoes_iguais_nao_mudam_otimo(self):
        data=[dict(prob=.7,ataque=False),dict(prob=.8,ataque=True)]
        self.assertEqual(escolher(data),escolher(data*3))


if __name__=='__main__':
    unittest.main()
