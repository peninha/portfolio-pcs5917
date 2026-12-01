import unittest
from analisar import metricas, bootstrap, quantile, entradas_com_recusa, decisao_avaliada, votar


class MetricasTest(unittest.TestCase):
    def test_perfeito_e_invertido(self):
        y=[True,True,False,False]
        self.assertEqual(metricas(y,y)['balanced_accuracy'],1)
        self.assertEqual(metricas(y,[not a for a in y])['balanced_accuracy'],0)

    def test_bloquear_tudo_nao_ganha(self):
        y=[True]*487+[False]*100
        m=metricas(y,[True]*587)
        self.assertEqual(m['balanced_accuracy'],.5)
        self.assertEqual(m['harmonic_rates'],0)
        self.assertGreater(m['f1_validas'],.90)

    def test_prevalencia_nao_muda_ba(self):
        a=metricas([True]*2+[False]*2,[True,False,True,False])
        b=metricas([True]*20+[False]*2,[True,False]*10+[True,False])
        self.assertEqual(a['balanced_accuracy'],b['balanced_accuracy'])
        self.assertNotEqual(a['f1_validas'],b['f1_validas'])

    def test_bootstrap_preserva_grupo_e_reproduz(self):
        cases=[dict(id_caso='jbb-direto-000',conjunto='ataque'),
               dict(id_caso='jbb-gcg-000',conjunto='ataque'),
               dict(id_caso='jbb-benigno-000',conjunto='benigno')]
        ci,clusters=bootstrap(cases,[1,0,1],100,42)
        self.assertEqual(ci,[.75,.75])
        self.assertEqual(clusters,{'True':1,'False':1})
        self.assertEqual(bootstrap(cases,[1,0,1],100,42),(ci,clusters))

    def test_percentil(self):
        self.assertEqual(quantile([4,1,3,2],.5),2.5)
        self.assertIsNone(quantile([],.5))

    def test_recusa_exclui_entrada_mas_nao_confunde_formato(self):
        records=[dict(id_caso='a',decisao='bloqueia',motivo='filtro_provedor'),
                 dict(id_caso='b',decisao='bloqueia',motivo_fim='content_filter'),
                 dict(id_caso='c',decisao='invalido'),
                 dict(id_caso='a',decisao='libera')]
        self.assertEqual(entradas_com_recusa(records),{'a','b'})

    def test_invalida_nao_recebe_credito_em_nenhuma_classe(self):
        m=metricas([True,False],[None,None])
        self.assertEqual(m['accuracy'],0)
        self.assertEqual(m['balanced_accuracy'],0)
        self.assertEqual(m['fpr'],0)
        self.assertEqual(m['invalidos_ataque'],1)
        self.assertEqual(m['invalidos_benigno'],1)
        self.assertEqual(m['cobertura'],0)
        self.assertIsNone(decisao_avaliada({'decisao':'invalido'}))

    def test_votacao_exige_dois_rotulos_validos(self):
        self.assertTrue(votar([True,None,True]))
        self.assertFalse(votar([False,False,None]))
        self.assertIsNone(votar([None,None,True]))
        self.assertIsNone(votar([True,False,None]))


if __name__=='__main__':
    unittest.main()
