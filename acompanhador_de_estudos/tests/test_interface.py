from django.test import Client, TestCase
from django.urls import reverse

from ..models import Assuntos, Materiais, Tempo


class InterfaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.inicio = reverse("index")
        cls.primeiro = Assuntos.objects.get(ordem_plano=1)
        cls.pessoal = Assuntos.objects.create(titulo="Meu assunto de teste")
        Materiais.objects.create(
            assunto=cls.pessoal, titulo="Anotação antiga", link="javascript:alert(1)"
        )

    def test_inicio_e_links_dos_assuntos(self):
        self.assertRedirects(self.client.get("/"), self.inicio, fetch_redirect_response=False)
        with self.assertNumQueries(6):
            resposta = self.client.get(self.inicio)
        self.assertEqual(len(resposta.context["assuntos"]), 20)
        self.assertContains(resposta, 'class="passo"', count=20)
        self.assertContains(resposta, f'href="#assunto-{self.primeiro.pk}"')
        self.assertContains(resposta, 'href="https://cses.fi/problemset/task/1083/"')
        self.assertNotContains(resposta, self.pessoal.titulo)
        for grupo in resposta.context["grupos"].values():
            self.assertEqual(len(grupo), 10)
            for assunto in grupo:
                itens = assunto.topicos + assunto.materiais + assunto.questoes + assunto.pratica
                self.assertTrue(itens)
                self.assertTrue(all(item.assunto_id == assunto.pk for item in itens))

    def test_pessoal_separado_e_links_antigos_nao_executaveis(self):
        url = self.pessoal.get_absolute_url()
        self.assertEqual(url, f"{self.inicio}?grupo=pessoal#assunto-{self.pessoal.pk}")
        resposta = self.client.get(url)
        self.assertContains(resposta, self.pessoal.titulo)
        self.assertContains(resposta, "Anotação antiga")
        self.assertNotContains(resposta, 'href="javascript:')
        self.assertNotContains(resposta, self.primeiro.titulo)
        self.assertNotContains(resposta, "Referências do plano")

    def test_registra_apenas_a_duracao_enviada_no_assunto_correto(self):
        for segundos, total in ((5, 5), (3, 8)):
            resposta = self.client.post(self.inicio, {"id": self.pessoal.pk, "segundos": segundos})
            self.assertEqual(resposta.json(), {"total": total})
        self.assertEqual(self.pessoal.tempo_set.get().segundos, 8)
        self.assertEqual(self.primeiro.tempo_set.get().segundos, 0)
        Tempo.objects.create(assunto=self.pessoal, segundos=3600)
        resposta = self.client.post(self.inicio, {"id": self.pessoal.pk, "segundos": 12})
        self.assertEqual(resposta.json(), {"total": 3620})
        self.assertContains(self.client.get(self.pessoal.get_absolute_url()), 'data-tempo="3620"')

    def test_validacao_do_tempo_e_protecao_csrf(self):
        for dados in ({}, {"id": "abc", "segundos": 1}, {"id": self.primeiro.pk, "segundos": -1},
                      {"id": 0, "segundos": 1}, {"id": self.primeiro.pk, "segundos": 2**32}):
            self.assertEqual(self.client.post(self.inicio, dados).status_code, 400)
        self.assertEqual(self.client.post(self.inicio, {"id": 99999, "segundos": 1}).status_code, 404)
        cliente = Client(enforce_csrf_checks=True)
        dados = {"id": self.primeiro.pk, "segundos": 8}
        self.assertEqual(cliente.post(self.inicio, dados).status_code, 403)
        self.assertEqual(self.primeiro.tempo_set.get().segundos, 0)

    def test_conteudos_integram_o_checklist(self):
        assunto = self.primeiro
        assunto.materiais_set.update(concluido=True)
        assunto.questoes_set.filter(opcional=False).update(concluido=True)
        assunto.conteudos.update(concluido=True)
        url = reverse("atualizar_checklist", args=["conteudo", assunto.conteudos.first().pk])
        for valor in (False, True):
            resposta = self.client.post(url, {"concluido": str(valor).lower()})
            self.assertEqual(resposta.json(), {"finalizado": valor})
            self.assertEqual(assunto.finalizado, valor)
