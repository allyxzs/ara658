import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ocr_em_lote import core
from ocr_em_lote.server import fazer_handler


class TestParsers(unittest.TestCase):
    def test_tsv_palavras_linhas_bbox(self):
        doc = core.parse_tsv(core.DEMO_TSV, "pagina1.tsv")
        self.assertEqual(len(doc.paginas), 1)
        self.assertEqual([l.texto for l in doc.paginas[0].linhas], [
            "Ata da reunião ordinaria",
            "Arquivo morto caixa 12",
            "Responsável Marta Nogueira"])
        palavra = doc.paginas[0].linhas[0].palavras[3]
        self.assertEqual((palavra.texto, palavra.confianca, palavra.bbox),
                         ("ordinaria", 44.0, (320, 100, 410, 128)))

    def test_tsv_ignora_niveis_sem_texto_e_conf_negativa(self):
        tsv = ("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\t"
               "left\ttop\twidth\theight\tconf\ttext\n"
               "5\t2\t1\t1\t1\t1\t0\t0\t10\t10\t-1\tsolta\n")
        doc = core.parse_tsv(tsv)
        self.assertEqual(doc.paginas[0].numero, 2)
        self.assertIsNone(doc.paginas[0].linhas[0].palavras[0].confianca)

    def test_tsv_sem_colunas_erro(self):
        with self.assertRaises(core.ErroOCR):
            core.parse_tsv("a\tb\n1\t2\n")

    def test_hocr_palavras_conf_bbox_linhas(self):
        doc = core.parse_hocr(core.DEMO_HOCR, "pagina2.hocr")
        self.assertEqual([l.texto for l in doc.paginas[0].linhas], [
            "Inventário do arquivo centrai",
            "Pastas de contratos antigos"])
        palavra = doc.paginas[0].linhas[0].palavras[3]
        self.assertEqual((palavra.confianca, palavra.bbox),
                         (38.0, (440, 100, 560, 128)))

    def test_hocr_sem_palavras_erro(self):
        with self.assertRaises(core.ErroOCR):
            core.parse_hocr("<html><body>nada</body></html>")

    def test_texto_sem_confianca_linhas_preservadas(self):
        doc = core.parse_texto("um dois\n\ntrês\n")
        linhas = doc.paginas[0].linhas
        self.assertEqual([l.texto for l in linhas], ["um dois", "", "três"])
        self.assertTrue(all(p.confianca is None
                            for _, _, p in doc.iter_palavras()))

    def test_detecta_formato_e_rejeita_desconhecido(self):
        self.assertEqual(core.detectar_formato("a.tsv", ""), "tsv")
        self.assertEqual(core.detectar_formato("a.hocr", ""), "hocr")
        self.assertEqual(core.detectar_formato("x", core.DEMO_TSV), "tsv")
        with self.assertRaises(core.ErroOCR):
            core.parse_documento("oi", "x", "pdf")


class TestEstatisticas(unittest.TestCase):
    def test_histograma_e_media_conferidos_a_mao(self):
        # confs da demo TSV: 96.5 98 91.2 44 / 88.4 62.7 97.1 99 / 93.6 57.3 95.8
        doc = core.parse_tsv(core.DEMO_TSV, "pagina1.tsv")
        stats = core.estatisticas_documento(doc, limiar=80)
        self.assertEqual(stats["palavras"], 11)
        self.assertEqual(stats["confianca_media"], 83.96)
        self.assertEqual(stats["histograma"], {"<50": 1, "50-70": 2,
                                               "70-85": 0, "85-95": 3,
                                               ">=95": 5})
        self.assertEqual(stats["abaixo_do_limiar"], 3)
        self.assertEqual(stats["pct_abaixo_do_limiar"], 27.27)

    def test_faixas_nas_bordas(self):
        doc = core.parse_texto("a b c d e")
        for palavra, conf in zip(
                [p for _, _, p in doc.iter_palavras()],
                [49.9, 50, 70, 85, 95]):
            palavra.confianca = conf
        hist = core.estatisticas_documento(doc)["histograma"]
        self.assertEqual(hist, {"<50": 1, "50-70": 1, "70-85": 1,
                                "85-95": 1, ">=95": 1})

    def test_limiar_invalido(self):
        with self.assertRaises(core.ErroOCR):
            core.analisar_lote(core.documentos_demo(), limiar=101)


class TestLote(unittest.TestCase):
    def setUp(self):
        self.docs = core.documentos_demo()

    def test_lote_multi_documento(self):
        r = core.analisar_lote(self.docs, limiar=80)
        self.assertEqual(r["lote"]["documentos"], 3)
        self.assertEqual(r["lote"]["palavras"], 31)
        self.assertEqual(r["lote"]["com_confianca"], 19)
        self.assertEqual(r["lote"]["sem_confianca"], 12)
        self.assertEqual(r["lote"]["confianca_media"], 82.45)
        self.assertEqual(r["lote"]["histograma"],
                         {"<50": 2, "50-70": 3, "70-85": 1,
                          "85-95": 6, ">=95": 7})

    def test_fila_ordenada_com_contexto(self):
        fila = core.fila_revisao(self.docs, limiar=80)
        self.assertEqual([i["palavra"] for i in fila],
                         ["centrai", "ordinaria", "Marta", "morto",
                          "antigos", "de"])
        self.assertEqual(fila[0]["documento"], "pagina2.hocr")
        self.assertEqual(fila[0]["contexto"],
                         "Inventário do arquivo centrai")
        self.assertEqual(core.fila_revisao(self.docs, limiar=40)[0]["palavra"],
                         "centrai")
        self.assertEqual(len(core.fila_revisao(self.docs, limiar=40)), 1)

    def test_busca_com_contexto_e_confianca(self):
        r = core.buscar(self.docs, "ARQUIVO")
        self.assertEqual(r["total"], 3)
        self.assertEqual([o["confianca"] for o in r["ocorrencias"]],
                         [88.4, 89.0, None])
        self.assertIn("caixa 12", r["ocorrencias"][0]["contexto"])
        with self.assertRaises(core.ErroOCR):
            core.buscar(self.docs, "  ")

    def test_exportacao_com_correcoes(self):
        r = core.exportar_texto(self.docs, core.DEMO_CORRECOES)
        self.assertEqual(r["total_correcoes"], 2)
        self.assertIn("reunião ordinária", r["texto"])
        self.assertIn("arquivo central", r["texto"])
        self.assertEqual([(c["de"], c["para"]) for c in r["corrigidas"]],
                         [("ordinaria", "ordinária"),
                          ("centrai", "central")])

    def test_correcao_preserva_pontuacao_e_caixa(self):
        doc = core.parse_texto("Centrai, centrai.")
        r = core.exportar_texto([doc], {"centrai": "central"})
        self.assertEqual(r["texto"], "Central, central.\n")
        with self.assertRaises(core.ErroOCR):
            core.exportar_texto([doc], ["não", "é", "dict"])


class TestDemoGrafico(unittest.TestCase):
    def test_demo_deterministica_e_honesta(self):
        self.assertEqual(core.demo(), core.demo())
        self.assertIn("NÃO faz OCR", core.demo()["ressalva"])
        self.assertEqual(core.demo()["data_referencia"], "2026-12-15")

    def test_grafico_deterministico(self):
        svg = core.grafico_svg()
        self.assertEqual(svg, core.grafico_svg())
        self.assertIn("ARA 658", svg)
        self.assertIn("não faz OCR", svg)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0), fazer_handler())
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever,
                                   daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _get(self, rota):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.porta}{rota}", timeout=5) as r:
            return r.status, r.read().decode("utf-8")

    def _post(self, rota, corpo):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}{rota}",
            data=json.dumps(corpo).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def test_health(self):
        status, corpo = self._get("/api/health")
        self.assertEqual(status, 200)
        dados = json.loads(corpo)
        self.assertEqual((dados["ok"], dados["agente"], dados["porta"]),
                         (True, "ara658", 6580))

    def test_pagina_scanner_e_ressalva(self):
        status, corpo = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("faixa-luz", corpo)
        self.assertIn("não faz OCR", corpo)

    def test_demo_api(self):
        status, corpo = self._get("/api/demo")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(corpo)["lote"]["palavras"], 31)

    def test_post_analisar(self):
        status, dados = self._post("/api/analisar", {
            "formato": "tsv", "conteudo": core.DEMO_TSV,
            "limiar": 80, "busca": "arquivo"})
        self.assertEqual(status, 200)
        self.assertEqual(dados["lote"]["palavras"], 11)
        self.assertEqual(len(dados["fila_revisao"]), 3)
        self.assertEqual(dados["busca"]["total"], 1)

    def test_post_erros_400(self):
        for corpo in ({"formato": "tsv", "conteudo": ""},
                      {"formato": "pdf", "conteudo": "x"},
                      {"formato": "texto", "conteudo": "oi", "limiar": 999}):
            status, dados = self._post("/api/analisar", corpo)
            self.assertEqual(status, 400)
            self.assertIn("erro", dados)

    def test_404(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._get("/nada")
        self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
