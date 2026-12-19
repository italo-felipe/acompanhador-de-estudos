import os
from collections import Counter
from importlib import import_module
from types import SimpleNamespace
from unittest import skipUnless

from django.apps import apps
from django.core.validators import URLValidator
from django.db import connection
from django.test import TestCase

from ..models import Assuntos, Conteudo, Materiais, Questoes, Referencia, Tempo


class PlanoTests(TestCase):
    def setUp(self):
        self.plano = Assuntos.objects.exclude(ordem_plano=None).order_by("ordem_plano")

    def test_blocos_e_recursos_do_pdf(self):
        self.assertEqual([a.ordem_plano for a in self.plano], list(range(1, 21)))
        self.assertEqual(sum(a.horas for a in self.plano[:10]), 176)
        self.assertEqual(Tempo.objects.filter(assunto__in=self.plano, segundos=0).count(), 20)
        self.assertEqual(Conteudo.objects.filter(pratica=False).count(), 108)
        self.assertEqual(Conteudo.objects.filter(pratica=True).count(), 6)
        self.assertEqual(Materiais.objects.count(), 72)
        self.assertEqual(Questoes.objects.count(), 103)
        self.assertEqual(Questoes.objects.filter(opcional=True).count(), 9)
        self.assertEqual(Referencia.objects.count(), 9)
        self.assertEqual(len(set(self.links())), 150)
        validar = URLValidator(schemes=["https", "http"])
        for link in self.links():
            validar(link)
        for a in self.plano:
            self.assertTrue(a.periodo and a.meta and a.horas)
            self.assertTrue(a.get_absolute_url().endswith(f"#assunto-{a.pk}"))
            self.assertFalse(a.finalizado)
        self.assertEqual(self.plano[0].questoes_set.first().link, "https://cses.fi/problemset/task/1083/")
        self.assertEqual(Questoes.objects.filter(link="https://cses.fi/problemset/task/1676/").count(), 3)

    @staticmethod
    def links():
        return [link for modelo in (Materiais, Questoes, Referencia)
                for link in modelo.objects.values_list("link", flat=True)]

    @skipUnless(os.environ.get("PLANO_PDF"), "Defina PLANO_PDF para comparar com o anexo (PyMuPDF)")
    def test_todas_as_ocorrencias_do_pdf(self):
        import pymupdf

        with pymupdf.open(os.environ["PLANO_PDF"]) as pdf:
            links = [anotacao["uri"] for pagina in pdf for anotacao in pagina.get_links()]
            self.assertEqual(Counter(links), Counter(self.links()))
            for a in self.plano:
                indice = a.ordem_plano - 1
                pagina = pdf[4 + indice // 2]
                for direita, itens in [(False, a.materiais_set), (True, a.questoes_set)]:
                    urls = [l["uri"] for l in pagina.get_links()
                            if (l["from"].x0 > 300) == direita and (l["from"].y0 > 425) == bool(indice % 2)]
                    self.assertEqual(list(itens.order_by("pk").values_list("link", flat=True)), urls)

    def test_reimportacao_mantem_progresso_e_dados_pessoais(self):
        pessoal = Assuntos.objects.create(titulo=self.plano[0].titulo)
        tempo = Tempo.objects.create(assunto=pessoal, segundos=15)
        self.plano[0].materiais_set.update(concluido=True)
        migracao = import_module("acompanhador_de_estudos.migrations.0004_plano_icpc")
        migracao.importar_plano(apps, SimpleNamespace(connection=connection))
        self.assertEqual(Assuntos.objects.count(), 21)
        self.assertEqual(Tempo.objects.get(pk=tempo.pk).segundos, 15)
        self.assertEqual(len(self.links()), 184)
        self.assertEqual(self.plano[0].materiais_set.filter(concluido=True).count(), 3)

    def test_extras_nao_impedem_conclusao(self):
        a = self.plano[0]
        a.conteudos.update(concluido=True)
        a.materiais_set.update(concluido=True)
        a.questoes_set.filter(opcional=False).update(concluido=True)
        self.assertTrue(a.finalizado)
        self.assertTrue(a.questoes_set.filter(opcional=True, concluido=False).exists())
        a.conteudos.update(concluido=False)
        self.assertFalse(a.finalizado)
