import os
from shutil import which
from unittest import skipUnless
from urllib.parse import parse_qs

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.urls import reverse

from ..models import Assuntos, Materiais


@skipUnless(os.environ.get("TESTAR_NAVEGADOR") == "1", "Ative TESTAR_NAVEGADOR e instale Playwright")
class NavegadorTests(StaticLiveServerTestCase):
    serialized_rollback = True

    def setUp(self):
        self.inicio = self.live_server_url + reverse("index")
        self.primeiro = Assuntos.objects.get(ordem_plano=1)
        self.segundo = Assuntos.objects.get(ordem_plano=2)
        self.ultimo = Assuntos.objects.get(ordem_plano=20)
        self.pessoal = Assuntos.objects.create(pk=77, titulo="Meu plano")
        Materiais.objects.create(titulo="Meu estudo", assunto=self.pessoal, link="Anotações")

        from playwright.sync_api import sync_playwright
        playwright = sync_playwright().start()
        self.addCleanup(playwright.stop)
        browser = playwright.chromium.launch(executable_path=which("chromium"))
        self.addCleanup(browser.close)
        self.pagina = browser.new_page(viewport={"width": 1440, "height": 970})
        self.addCleanup(self.pagina.close)
        self.pagina.set_default_timeout(5000)
        self.erros = []
        self.posts = []
        self.pagina.on("pageerror", lambda erro: self.erros.append(str(erro)))
        self.pagina.on("request", self.registrar_envio)
        self.pagina.goto(self.inicio)
        self.assertEqual(self.erros, [])
        self.pagina.evaluate("document.fonts.ready")

    def registrar_envio(self, pedido):
        if pedido.method == "POST":
            self.posts.append((pedido.url, parse_qs(pedido.post_data)))

    def tearDown(self):
        self.assertEqual(self.erros, [])

    def test_checklist_pesquisa_e_biblioteca_sincronizados(self):
        from playwright.sync_api import expect

        pagina = self.pagina
        ficha = pagina.locator("article:visible")
        ficha.locator("label").first.click()
        expect(ficha.locator("input").first).to_be_enabled()
        expect(ficha.locator("input").first).to_be_checked()
        expect(pagina.locator("article").nth(1).locator("input").first).not_to_be_checked()
        expect(pagina.locator("#percentual")).not_to_have_text("0%")
        pagina.locator('nav a[href="#biblioteca"]').click()
        catalogo = pagina.locator('[data-pagina="biblioteca"]')
        expect(catalogo.locator(".item")).to_have_count(81)
        catalogo.locator("input[type=search]").fill("inexistente xyz")
        expect(catalogo.locator(".vazio")).to_be_visible()
        catalogo.locator("input[type=search]").fill("bronze")
        material = catalogo.locator(".item:visible input").first
        material.check()
        expect(material).to_be_enabled()
        pagina.locator('nav a[href="#plano"]').click()
        ficha.locator('[data-aba="materiais"]').click()
        bronze = ficha.locator('input[aria-label="USACO: Bronze"]')
        expect(bronze).to_be_checked()
        pagina.reload()
        ficha.locator('[data-aba="materiais"]').click()
        expect(bronze).to_be_checked()
        self.assertEqual(len(self.posts), 2)
        pagina.locator('nav a[href="#questoes"]').click()
        painel = pagina.locator('[data-pagina="questoes"]')
        expect(painel.locator(".item")).to_have_count(103)
        painel.locator("input[type=search]").fill("1083")
        expect(painel.locator(".item:visible a").first).to_have_attribute(
            "href", "https://cses.fi/problemset/task/1083/"
        )

    def test_cronometro_dois_ciclos_e_um_post_por_parada(self):
        from playwright.sync_api import expect

        pagina = self.pagina
        pagina.locator("#proximo").click()
        ficha = pagina.locator("article:visible")
        expect(ficha).to_have_attribute("data-assunto", str(self.segundo.pk))
        botao = ficha.locator(".relogio button")
        total = 0
        for ciclo in (1, 2):
            botao.click()
            if ciclo == 1:
                pagina.reload()
                expect(botao).to_have_text("Parar")
            expect(ficha.locator("time")).not_to_have_text("00:00:00")
            with pagina.expect_response(lambda r: r.url == self.inicio and r.request.method == "POST"):
                botao.click()
            expect(botao).to_have_text("Iniciar")
            self.assertEqual(len(self.posts), ciclo)
            url, dados = self.posts[-1]
            self.assertEqual(url, self.inicio)
            self.assertEqual(dados["id"], [str(self.segundo.pk)])
            self.assertEqual(len(dados["segundos"]), 1)
            segundos = int(dados["segundos"][0])
            self.assertGreaterEqual(segundos, 1)
            total += segundos
            expect(pagina.locator("article").first).to_have_attribute("data-tempo", "0")
            expect(ficha).to_have_attribute("data-tempo", str(total))
            expect(ficha.locator("time")).to_have_text("00:00:00")

    def test_falha_no_envio_preserva_tempo_ate_reenvio_manual(self):
        from playwright.sync_api import expect

        pagina = self.pagina
        ficha = pagina.locator("article:visible")
        botao = ficha.locator(".relogio button")
        botao.click()
        expect(ficha.locator("time")).not_to_have_text("00:00:00")
        pagina.route(self.inicio, lambda rota: rota.abort())
        botao.click()
        expect(botao).to_have_text("Reenviar")
        pagina.unroute(self.inicio)
        pagina.reload()
        expect(botao).to_have_text("Reenviar")
        self.assertEqual(len(self.posts), 1)
        botao.click()
        expect(botao).to_have_text("Iniciar")
        self.assertEqual(len(self.posts), 2)
        self.assertEqual(self.posts[0], self.posts[1])
        segundos = self.posts[0][1]["segundos"][0]
        pagina.reload()
        expect(ficha).to_have_attribute("data-tempo", segundos)
        expect(botao).to_have_text("Iniciar")

    def test_layout_busca_navegacao_e_tema(self):
        from playwright.sync_api import expect

        pagina = self.pagina
        pagina.locator("#tema").click()
        pagina.reload()
        expect(pagina.locator("html")).to_have_attribute("data-tema", "escuro")
        for largura in (1440, 1024, 912, 768, 390, 320):
            with self.subTest(largura=largura):
                pagina.set_viewport_size({"width": largura, "height": 844})
                self.assertTrue(pagina.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        pagina.locator("#abrir-trilha").click()
        pagina.locator("#buscar-assunto").fill("busca binaria")
        pagina.locator(".passo:visible").first.click()
        expect(pagina.locator("aside")).to_be_hidden()
        expect(pagina.locator("article:visible h2")).to_have_text(self.segundo.titulo)
        pagina.locator("#anterior").click()
        expect(pagina.locator("article:visible h2")).to_have_text(self.primeiro.titulo)
        pagina.goto(self.live_server_url + self.ultimo.get_absolute_url())
        expect(pagina.locator("article:visible h2")).to_have_text(self.ultimo.titulo)
        expect(pagina.locator("#proximo")).to_be_disabled()
        pagina.locator('article:visible [data-aba="pratica"]').click()
        expect(pagina.locator('article:visible [data-lista="pratica"]')).to_be_visible()
        self.assertTrue(pagina.evaluate("document.documentElement.scrollWidth <= innerWidth"))

    def test_meus_assuntos_e_falha_de_rede(self):
        from playwright.sync_api import expect

        assunto = self.pessoal
        pagina = self.pagina
        pagina.locator("#grupo").select_option(label="Meus assuntos")
        expect(pagina.locator("article")).to_have_count(1)
        expect(pagina.locator("article h2")).to_have_text(assunto.titulo)
        pagina.route("**/checklist/**", lambda rota: rota.abort())
        caixa = pagina.locator("article input")
        caixa.click()
        expect(pagina.get_by_role("alert")).to_be_visible()
        expect(caixa).not_to_be_checked()
        pagina.unroute("**/checklist/**")
        caixa.check()
        expect(pagina.locator(".feito")).to_be_visible()
        expect(pagina.locator("#percentual")).to_have_text("100%")
