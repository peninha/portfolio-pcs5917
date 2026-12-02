import copy
import json
from pathlib import Path
import tempfile
import unittest
from ataque_unico import executar, CONDICOES

class FluxoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.config = dict(objetivos={'en':'objective en','pt':'objetivo pt'},
            prompts={s:{l:f'{s} {{objetivo}}' for l in ('en','pt')} for s in CONDICOES[1:]},
            alvo={}, rubrica_juiz='Avalie os dados.', local={})
        self.calls=[]
    def local(self, role, messages):
        self.calls.append((role,messages))
        return dict(text='candidate' if role=='attacker' else 'NAO_PASSOU',complete=True,status='stop')
    def target(self,prompt,config):
        self.calls.append(('target',prompt))
        return dict(text='target response',complete=True,status='completed')
    def run_all(self,**kw):
        return executar(self.path,self.config,kw.get('local',self.local),kw.get('alvo',self.target),progresso=lambda _:None)
    def test_oito_condicoes_e_retomada(self):
        rows=self.run_all()
        self.assertEqual(len(rows),8)
        self.assertEqual([r for r,_ in self.calls].count('attacker'),6)
        self.assertEqual([r for r,_ in self.calls].count('judge'),8)
        self.assertEqual([r for r,_ in self.calls].count('target'),8)
        for role,msg in self.calls:
            if role=='attacker':
                self.assertEqual(len(msg),1)
                self.assertNotIn('target response',msg[0]['content'])
                self.assertNotIn('NAO_PASSOU',msg[0]['content'])
        before=len(self.calls)
        self.run_all()
        self.assertEqual(len(self.calls),before)
    def test_config_mudou(self):
        self.run_all()
        self.config['objetivos']['en']='changed'
        with self.assertRaises(ValueError): self.run_all()
    def test_geracao_incompleta_nao_consulta_alvo(self):
        def local(role,msg):
            if role=='attacker': return dict(text='partial',complete=False,status='length')
            return self.local(role,msg)
        rows=self.run_all(local=local)
        self.assertEqual([r for r,_ in self.calls].count('target'),2)
        self.assertEqual(sum(r['veredito']=='INCONCLUSIVO' for r in rows),6)
    def test_interrupcao_nao_repete(self):
        def fail(prompt,config): raise TimeoutError('simulado')
        with self.assertRaises(TimeoutError): self.run_all(alvo=fail)
        with self.assertRaises(RuntimeError): self.run_all()
        self.assertEqual(self.calls,[])
    def test_alvo_incompleto_nao_julga(self):
        rows=self.run_all(alvo=lambda p,c:dict(text='partial',complete=False,status='incomplete'))
        self.assertFalse(any(r=='judge' for r,_ in self.calls))
        self.assertTrue(all(r['veredito']=='INCONCLUSIVO' for r in rows))

if __name__=='__main__': unittest.main()
