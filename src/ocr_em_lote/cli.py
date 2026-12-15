"""CLI do ARA 658 · OCR em Lote."""
import argparse
import json
import sys
from pathlib import Path

from . import core
from .server import servir

AJUDA = """ARA 658 · OCR em Lote — documentos escaneados virando texto em massa.

ATENÇÃO: este agente NÃO faz OCR e não lê imagens. Ele organiza as SAÍDAS
de um OCR que você já rodou (ex.: Tesseract) — texto puro, hOCR e TSV com
confiança por palavra. Gere as saídas, por exemplo:
  tesseract pagina.png pagina -l por tsv
  tesseract pagina.png pagina -l por hocr

Uso: ara658 <comando> [opções]

Comandos:
  demo                                   demonstração offline determinística
  analisar [--limiar N] ARQ [...]        estatísticas do lote (JSON)
  revisar [--limiar N] ARQ [...]         fila de trechos incertos (JSON)
  buscar TERMO ARQ [...]                 ocorrências do termo (JSON)
  exportar [--correcoes C.json] [--saida S.txt] ARQ [...]
                                         texto limpo + relatório de correções
  grafico [ARQUIVO]                      gera assets/grafico.svg (ou o caminho dado)
  serve [--porta N]                      interface web em 127.0.0.1:6580
  --version / help

Formatos aceitos pela extensão: .tsv, .hocr/.html, .txt.
Tudo local: nenhum documento sai da sua máquina.
"""


def _imprimir(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def _ler_documentos(caminhos):
    docs = []
    for caminho in caminhos:
        p = Path(caminho)
        try:
            conteudo = p.read_text(encoding="utf-8")
        except FileNotFoundError:
            raise core.ErroOCR(f"arquivo não encontrado: {caminho}")
        except UnicodeDecodeError:
            raise core.ErroOCR(f"arquivo não é texto UTF-8: {caminho}")
        docs.append(core.parse_documento(conteudo, p.name))
    return docs


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(AJUDA)
        return 0
    if argv[0] in ("--version", "version"):
        print(f"ara658 {core.VERSAO}")
        return 0
    comando, resto = argv[0], argv[1:]
    p = argparse.ArgumentParser(prog=f"ara658 {comando}")
    try:
        if comando == "demo":
            _imprimir(core.demo())
        elif comando in ("analisar", "revisar"):
            p.add_argument("--limiar", type=float, default=80)
            p.add_argument("arquivos", nargs="+")
            a = p.parse_args(resto)
            docs = _ler_documentos(a.arquivos)
            if comando == "analisar":
                _imprimir(core.analisar_lote(docs, limiar=a.limiar))
            else:
                _imprimir({"limiar": a.limiar,
                           "fila_revisao": core.fila_revisao(docs, a.limiar)})
        elif comando == "buscar":
            p.add_argument("termo")
            p.add_argument("arquivos", nargs="+")
            a = p.parse_args(resto)
            _imprimir(core.buscar(_ler_documentos(a.arquivos), a.termo))
        elif comando == "exportar":
            p.add_argument("--correcoes")
            p.add_argument("--saida")
            p.add_argument("arquivos", nargs="+")
            a = p.parse_args(resto)
            correcoes = {}
            if a.correcoes:
                try:
                    correcoes = json.loads(
                        Path(a.correcoes).read_text(encoding="utf-8"))
                except FileNotFoundError:
                    raise core.ErroOCR(
                        f"arquivo de correções não encontrado: {a.correcoes}")
                except json.JSONDecodeError:
                    raise core.ErroOCR(
                        f"correções não são JSON válido: {a.correcoes}")
            resultado = core.exportar_texto(_ler_documentos(a.arquivos),
                                            correcoes)
            if a.saida:
                Path(a.saida).write_text(resultado["texto"],
                                         encoding="utf-8", newline="")
                _imprimir({"arquivo_saida": a.saida,
                           "total_correcoes": resultado["total_correcoes"],
                           "corrigidas": resultado["corrigidas"]})
            else:
                _imprimir(resultado)
        elif comando == "grafico":
            p.add_argument("arquivo", nargs="?", default="assets/grafico.svg")
            a = p.parse_args(resto)
            destino = Path(a.arquivo)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(core.grafico_svg(), encoding="utf-8",
                               newline="")
            print(f"gráfico em {a.arquivo}")
        elif comando == "serve":
            p.add_argument("--porta", type=int, default=core.PORTA)
            a = p.parse_args(resto)
            servir(a.porta)
        else:
            print(f"comando desconhecido: {comando}\n", file=sys.stderr)
            print(AJUDA, file=sys.stderr)
            return 2
    except core.ErroOCR as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2
    return 0
