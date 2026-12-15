"""Servidor local 127.0.0.1:6580 — nunca acessa rede externa nem grava arquivo."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import core
from .web import PAGINA

LIMITE_CORPO = 2_000_000  # bytes


def fazer_handler():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def _erro(self, codigo, mensagem):
            self._enviar(codigo, json.dumps({"erro": mensagem},
                                            ensure_ascii=False))

        def do_GET(self):
            rota = self.path.split("?")[0]
            if rota == "/":
                self._enviar(200, PAGINA, "text/html; charset=utf-8")
            elif rota == "/api/health":
                self._enviar(200, json.dumps(
                    {"ok": True, "agente": "ara658", "porta": core.PORTA,
                     "versao": core.VERSAO}, ensure_ascii=False))
            elif rota == "/api/demo":
                self._enviar(200, json.dumps(core.demo(), ensure_ascii=False))
            else:
                self._erro(404, "rota não encontrada")

        def do_POST(self):
            if self.path.split("?")[0] != "/api/analisar":
                self._erro(404, "rota não encontrada")
                return
            try:
                tamanho = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                self._erro(400, "Content-Length inválido")
                return
            if tamanho > LIMITE_CORPO:
                self._erro(400, "corpo grande demais (limite de 2 MB)")
                return
            try:
                corpo = json.loads(self.rfile.read(tamanho) or b"{}")
                if not isinstance(corpo, dict):
                    raise core.ErroOCR("corpo precisa ser um objeto JSON")
                conteudo = corpo.get("conteudo", "")
                if not isinstance(conteudo, str) or not conteudo.strip():
                    raise core.ErroOCR(
                        "cole uma saída de OCR (texto, hOCR ou TSV) primeiro")
                formato = corpo.get("formato") or None
                limiar = corpo.get("limiar", 80)
                busca = corpo.get("busca") or None
                doc = core.parse_documento(conteudo, "colado", formato)
                resultado = core.analisar_lote([doc], limiar=limiar,
                                               termo=busca)
                resultado["ressalva"] = core.RESSALVA
                self._enviar(200, json.dumps(resultado, ensure_ascii=False))
            except json.JSONDecodeError:
                self._erro(400, "JSON inválido no corpo da requisição")
            except core.ErroOCR as e:
                self._erro(400, str(e))

    return Handler


def servir(porta=core.PORTA):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), fazer_handler())
    print(f"ARA 658 · OCR em Lote em http://127.0.0.1:{porta} "
          "(Ctrl+C para parar)")
    print(core.RESSALVA)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
