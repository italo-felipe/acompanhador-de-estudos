import re
from pathlib import Path
from xml.etree import ElementTree

from django.contrib.staticfiles import finders
from django.test import SimpleTestCase


class IdentidadeTests(SimpleTestCase):
    def arquivo(self, nome):
        caminho = finders.find(f"ascende/{nome}")
        self.assertIsNotNone(caminho, nome)
        return Path(caminho)

    def test_ilustracoes_vetoriais_autocontidas(self):
        for nome in ("marca.svg", "serra.svg"):
            raiz = ElementTree.parse(self.arquivo(nome)).getroot()
            self.assertTrue(raiz.get("viewBox"))
            ids = {el.get("id") for el in raiz.iter() if el.get("id")}
            for el in raiz.iter():
                if el.get("href"):
                    self.assertIn(el.get("href"), {"#" + i for i in ids})
                for valor in el.attrib.values():
                    for referencia in re.findall(r"url\(#(.*?)\)", valor):
                        self.assertIn(referencia, ids)

    def test_fontes_locais_e_licencas(self):
        css = self.arquivo("identidade.css").read_text()
        fontes = re.findall(r'url\("(.+?\.woff2)"\)', css)
        self.assertEqual(len(fontes), 2)
        for fonte in fontes:
            self.assertEqual(self.arquivo(fonte).read_bytes()[:4], b"wOF2")
            self.assertIn("OPEN FONT LICENSE", self.arquivo(Path(fonte).stem + "-LICENSE.txt").read_text())

    def test_paletas_com_contraste_de_leitura(self):
        def luminancia(cor):
            def linear(v):
                return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

            rgb = bytes.fromhex(cor)
            return sum(linear(c / 255) * peso for c, peso in zip(rgb, (0.2126, 0.7152, 0.0722)))

        css = self.arquivo("identidade.css").read_text()
        for tema in css.split(":root")[1:]:
            cores = dict(re.findall(r"--([a-z]+): #([a-f0-9]{6})", tema))
            for nome in ("texto", "corpo", "suave", "azul", "verde", "erro"):
                claro, escuro = sorted(map(luminancia, [cores[nome], cores["papel"]]), reverse=True)
                self.assertGreaterEqual((claro + 0.05) / (escuro + 0.05), 4.5, nome)
