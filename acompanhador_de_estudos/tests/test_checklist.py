from django.test import TestCase
from django.urls import reverse

from ..models import Assuntos, Materiais, Questoes


class ChecklistTests(TestCase):
    def setUp(self):
        self.assunto = Assuntos.objects.create(titulo="Matemática")
        self.material = Materiais.objects.create(assunto=self.assunto, titulo="Frações")
        self.questao = Questoes.objects.create(assunto=self.assunto, titulo="Soma")

    def marcar(self, tipo, item, valor):
        url = reverse("atualizar_checklist", args=[tipo, item.pk])
        resposta = self.client.post(url, {"concluido": valor})
        self.assertEqual(resposta.status_code, 200)
        item.refresh_from_db()
        self.assertEqual(item.concluido, valor == "true")
        return resposta.json()["finalizado"]

    def test_so_finaliza_com_todos_os_itens_e_reabre_ao_desmarcar(self):
        outra = Questoes.objects.create(assunto=self.assunto, titulo="Divisão")
        self.assertFalse(self.marcar("material", self.material, "true"))
        self.assertFalse(self.marcar("questao", self.questao, "true"))
        self.assertTrue(self.marcar("questao", outra, "true"))
        self.assertTrue(self.assunto.finalizado)
        self.assertFalse(self.marcar("material", self.material, "false"))
        self.assertFalse(self.assunto.finalizado)

    def test_assunto_vazio_e_assunto_com_apenas_um_tipo_de_item(self):
        outro = Assuntos.objects.create(titulo="História")
        self.assertFalse(outro.finalizado)
        item = Materiais.objects.create(assunto=outro, titulo="Brasil")
        self.assertTrue(self.marcar("material", item, "true"))
        self.assertTrue(outro.finalizado)
        self.assertFalse(self.assunto.finalizado)
        Questoes.objects.create(assunto=outro, titulo="Independência")
        self.assertFalse(outro.finalizado)

    def test_nao_altera_item_com_metodo_ou_valor_invalido(self):
        url = reverse("atualizar_checklist", args=["questao", self.questao.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url, {"concluido": "inválido"}).status_code, 400)
        self.questao.refresh_from_db()
        self.assertFalse(self.questao.concluido)
