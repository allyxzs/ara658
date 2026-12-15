"""ARA 658 · OCR em Lote — organiza saídas de OCR já geradas.

HONESTIDADE CENTRAL: este agente NÃO faz OCR. Ele não lê imagem nem
reconhece caracteres. Ele consome as SAÍDAS de quem faz OCR (por exemplo
o Tesseract: texto puro, hOCR e TSV com confiança por palavra) e organiza
esse material em lote: estatísticas de confiança, fila de revisão dos
trechos incertos, busca no lote e exportação de texto limpo com correções.
Tudo local, só biblioteca padrão, sem rede.
"""
import csv
import io
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

VERSAO = "1.0.0"
PORTA = 6580
DATA_REFERENCIA = "2026-12-15"
RESSALVA = ("Este agente NÃO faz OCR: ele não lê imagens. Ele organiza as "
            "saídas (texto, hOCR, TSV) de um OCR que você já rodou, "
            "por exemplo o Tesseract.")
FAIXAS = ["<50", "50-70", "70-85", "85-95", ">=95"]
FORMATOS = ("tsv", "hocr", "texto")


class ErroOCR(ValueError):
    """Erro de entrada, com mensagem em pt-BR."""


@dataclass
class Palavra:
    texto: str
    confianca: float | None = None
    bbox: tuple | None = None


@dataclass
class Linha:
    numero: int
    palavras: list = field(default_factory=list)

    @property
    def texto(self):
        return " ".join(p.texto for p in self.palavras)


@dataclass
class Pagina:
    numero: int
    linhas: list = field(default_factory=list)


@dataclass
class Documento:
    nome: str
    formato: str
    paginas: list = field(default_factory=list)

    def iter_palavras(self):
        for pag in self.paginas:
            for lin in pag.linhas:
                for pal in lin.palavras:
                    yield pag, lin, pal


def _num(valor, campo):
    try:
        return float(valor)
    except (TypeError, ValueError):
        raise ErroOCR(f"valor inválido em {campo}: {valor!r}")


def _conf(valor):
    if valor is None or str(valor).strip() == "":
        return None
    c = _num(valor, "confiança")
    if c < 0:
        return None
    return max(0.0, min(100.0, c))


# ---------------------------------------------------------------- parsers

def parse_tsv(conteudo, nome="documento.tsv"):
    """TSV do Tesseract: palavras são linhas level=5 com texto."""
    if not conteudo.strip():
        raise ErroOCR("conteúdo TSV vazio")
    leitor = csv.DictReader(io.StringIO(conteudo), delimiter="\t")
    campos = leitor.fieldnames or []
    obrigatorias = {"level", "page_num", "block_num", "par_num",
                    "line_num", "word_num", "left", "top", "width",
                    "height", "conf", "text"}
    faltando = obrigatorias - set(campos)
    if faltando:
        raise ErroOCR("TSV sem as colunas do Tesseract: "
                      + ", ".join(sorted(faltando)))
    doc = Documento(nome, "tsv")
    paginas, linhas = {}, {}
    for reg in leitor:
        if str(reg.get("level", "")).strip() != "5":
            continue
        texto = (reg.get("text") or "").strip()
        if not texto:
            continue
        try:
            pg = int(float(reg["page_num"]))
            chave = (pg, reg["block_num"], reg["par_num"], reg["line_num"])
        except (TypeError, ValueError):
            raise ErroOCR("TSV com numeração de página/linha inválida")
        if pg not in paginas:
            paginas[pg] = Pagina(pg)
            doc.paginas.append(paginas[pg])
        if chave not in linhas:
            lin = Linha(len(paginas[pg].linhas) + 1)
            linhas[chave] = lin
            paginas[pg].linhas.append(lin)
        try:
            x, y = int(float(reg["left"])), int(float(reg["top"]))
            w, h = int(float(reg["width"])), int(float(reg["height"]))
            bbox = (x, y, x + w, y + h)
        except (TypeError, ValueError):
            bbox = None
        linhas[chave].palavras.append(
            Palavra(texto, _conf(reg.get("conf")), bbox))
    if not doc.paginas:
        raise ErroOCR("TSV sem nenhuma palavra (level=5 com texto)")
    doc.paginas.sort(key=lambda p: p.numero)
    return doc


class _ParserHOCR(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.paginas = []          # lista de listas de linhas (listas de Palavra)
        self._linha = None
        self._palavra = None       # [conf, bbox, partes]
        self._profundidade_palavra = 0

    def _pagina_atual(self):
        if not self.paginas:
            self.paginas.append([])
        return self.paginas[-1]

    def handle_starttag(self, tag, attrs):
        at = dict(attrs)
        classes = (at.get("class") or "").split()
        if "ocr_page" in classes:
            self.paginas.append([])
            self._linha = None
        elif "ocr_line" in classes or "ocrx_line" in classes:
            self._linha = []
            self._pagina_atual().append(self._linha)
        elif "ocrx_word" in classes:
            titulo = at.get("title") or ""
            m = re.search(r"bbox\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)",
                          titulo)
            bbox = tuple(int(g) for g in m.groups()) if m else None
            m = re.search(r"x_wconf\s+(-?[\d.]+)", titulo)
            conf = _conf(m.group(1)) if m else None
            self._palavra = [conf, bbox, []]
            self._profundidade_palavra = 1
        elif self._palavra is not None:
            self._profundidade_palavra += 1

    def handle_endtag(self, tag):
        if self._palavra is not None:
            self._profundidade_palavra -= 1
            if self._profundidade_palavra == 0:
                conf, bbox, partes = self._palavra
                texto = "".join(partes).strip()
                self._palavra = None
                if texto:
                    if self._linha is None:
                        self._linha = []
                        self._pagina_atual().append(self._linha)
                    self._linha.append(Palavra(texto, conf, bbox))

    def handle_data(self, data):
        if self._palavra is not None:
            self._palavra[2].append(data)


def parse_hocr(conteudo, nome="documento.hocr"):
    if not conteudo.strip():
        raise ErroOCR("conteúdo hOCR vazio")
    parser = _ParserHOCR()
    parser.feed(conteudo)
    parser.close()
    doc = Documento(nome, "hocr")
    for i, linhas in enumerate(parser.paginas, 1):
        pag = Pagina(i, [Linha(j, pals) for j, pals in enumerate(linhas, 1)
                         if pals])
        if pag.linhas:
            doc.paginas.append(pag)
    if not doc.paginas:
        raise ErroOCR("hOCR sem nenhuma palavra (spans ocrx_word)")
    return doc


def parse_texto(conteudo, nome="documento.txt"):
    """Texto puro: palavras sem confiança (None), linhas preservadas."""
    if not conteudo.strip():
        raise ErroOCR("conteúdo de texto vazio")
    doc = Documento(nome, "texto", [Pagina(1)])
    for i, bruta in enumerate(conteudo.replace("\r\n", "\n").split("\n"), 1):
        palavras = [Palavra(t, None, None) for t in bruta.split()]
        doc.paginas[0].linhas.append(Linha(i, palavras))
    while doc.paginas[0].linhas and not doc.paginas[0].linhas[-1].palavras:
        doc.paginas[0].linhas.pop()
    return doc


def detectar_formato(nome, conteudo):
    n = (nome or "").lower()
    if n.endswith(".tsv"):
        return "tsv"
    if n.endswith((".hocr", ".html", ".htm")):
        return "hocr"
    if n.endswith(".txt"):
        return "texto"
    inicio = conteudo.lstrip()[:2000]
    if "ocrx_word" in inicio or inicio.startswith("<"):
        return "hocr"
    primeira = conteudo.splitlines()[0] if conteudo.splitlines() else ""
    if "\t" in primeira and "level" in primeira and "conf" in primeira:
        return "tsv"
    return "texto"


def parse_documento(conteudo, nome="documento", formato=None):
    if not isinstance(conteudo, str):
        raise ErroOCR("conteúdo precisa ser texto")
    fmt = (formato or detectar_formato(nome, conteudo)).lower()
    if fmt in ("txt", "text"):
        fmt = "texto"
    if fmt not in FORMATOS:
        raise ErroOCR(f"formato desconhecido: {formato!r} "
                      "(use tsv, hocr ou texto)")
    return {"tsv": parse_tsv, "hocr": parse_hocr,
            "texto": parse_texto}[fmt](conteudo, nome)


# ------------------------------------------------------------ estatísticas

def _faixa(conf):
    if conf < 50:
        return "<50"
    if conf < 70:
        return "50-70"
    if conf < 85:
        return "70-85"
    if conf < 95:
        return "85-95"
    return ">=95"


def _validar_limiar(limiar):
    try:
        limiar = float(limiar)
    except (TypeError, ValueError):
        raise ErroOCR("limiar precisa ser um número de 0 a 100")
    if not 0 <= limiar <= 100:
        raise ErroOCR("limiar precisa estar entre 0 e 100")
    return limiar


def _resumo(palavras, limiar):
    com = [p.confianca for p in palavras if p.confianca is not None]
    hist = {f: 0 for f in FAIXAS}
    for c in com:
        hist[_faixa(c)] += 1
    abaixo = sum(1 for c in com if c < limiar)
    return {
        "palavras": len(palavras),
        "com_confianca": len(com),
        "sem_confianca": len(palavras) - len(com),
        "confianca_media": round(sum(com) / len(com), 2) if com else None,
        "histograma": hist,
        "limiar": limiar,
        "abaixo_do_limiar": abaixo,
        "pct_abaixo_do_limiar": (round(100.0 * abaixo / len(com), 2)
                                 if com else None),
    }


def estatisticas_documento(doc, limiar=80):
    limiar = _validar_limiar(limiar)
    palavras = [p for _, _, p in doc.iter_palavras()]
    stats = {"documento": doc.nome, "formato": doc.formato,
             "paginas": len(doc.paginas),
             "linhas": sum(len(p.linhas) for p in doc.paginas)}
    stats.update(_resumo(palavras, limiar))
    return stats


def fila_revisao(docs, limiar=80):
    """Palavras abaixo do limiar, da menor confiança, com contexto."""
    limiar = _validar_limiar(limiar)
    fila = []
    for doc in docs:
        for pag, lin, pal in doc.iter_palavras():
            if pal.confianca is not None and pal.confianca < limiar:
                fila.append({
                    "documento": doc.nome, "pagina": pag.numero,
                    "linha": lin.numero, "palavra": pal.texto,
                    "confianca": pal.confianca,
                    "bbox": list(pal.bbox) if pal.bbox else None,
                    "contexto": lin.texto})
    fila.sort(key=lambda i: (i["confianca"], i["documento"],
                             i["pagina"], i["linha"], i["palavra"]))
    return fila


def buscar(docs, termo):
    if not termo or not str(termo).strip():
        raise ErroOCR("informe um termo de busca")
    termo = str(termo).strip()
    alvo = termo.lower()
    ocorrencias = []
    for doc in docs:
        for pag, lin, pal in doc.iter_palavras():
            if alvo in pal.texto.lower():
                ocorrencias.append({
                    "documento": doc.nome, "pagina": pag.numero,
                    "linha": lin.numero, "palavra": pal.texto,
                    "confianca": pal.confianca, "contexto": lin.texto})
    return {"termo": termo, "total": len(ocorrencias),
            "ocorrencias": ocorrencias}


def analisar_lote(docs, limiar=80, termo=None):
    if not docs:
        raise ErroOCR("nenhum documento para analisar")
    limiar = _validar_limiar(limiar)
    todas = [p for doc in docs for _, _, p in doc.iter_palavras()]
    resultado = {
        "documentos": [estatisticas_documento(d, limiar) for d in docs],
        "lote": dict({"documentos": len(docs)}, **_resumo(todas, limiar)),
        "fila_revisao": fila_revisao(docs, limiar),
    }
    if termo:
        resultado["busca"] = buscar(docs, termo)
    return resultado


# --------------------------------------------------------------- exportação

_PONTUACAO = ".,;:!?()[]{}\"'«»“”‘’"


def _corrigir_palavra(texto, correcoes):
    ini = 0
    while ini < len(texto) and texto[ini] in _PONTUACAO:
        ini += 1
    fim = len(texto)
    while fim > ini and texto[fim - 1] in _PONTUACAO:
        fim -= 1
    nucleo = texto[ini:fim]
    if not nucleo:
        return texto, None
    certo = correcoes.get(nucleo)
    if certo is None:
        certo = correcoes.get(nucleo.lower())
    if certo is None:
        return texto, None
    if nucleo[:1].isupper() and certo[:1].islower():
        certo = certo[:1].upper() + certo[1:]
    return texto[:ini] + certo + texto[fim:], (nucleo, certo)


def validar_correcoes(correcoes):
    if correcoes is None:
        return {}
    if not isinstance(correcoes, dict) or not all(
            isinstance(k, str) and isinstance(v, str)
            for k, v in correcoes.items()):
        raise ErroOCR('correções precisam ser um JSON {"errado": "certo"}')
    return correcoes


def exportar_texto(docs, correcoes=None):
    """Texto limpo do lote + relatório do que foi corrigido."""
    correcoes = validar_correcoes(correcoes)
    partes, corrigidas = [], []
    for doc in docs:
        if len(docs) > 1:
            partes.append(f"===== {doc.nome} =====")
        for pag in doc.paginas:
            for lin in pag.linhas:
                saida = []
                for pal in lin.palavras:
                    novo, troca = _corrigir_palavra(pal.texto, correcoes)
                    saida.append(novo)
                    if troca:
                        corrigidas.append({
                            "documento": doc.nome, "pagina": pag.numero,
                            "linha": lin.numero, "de": troca[0],
                            "para": troca[1]})
                partes.append(" ".join(saida))
    return {"texto": "\n".join(partes).strip() + "\n",
            "total_correcoes": len(corrigidas),
            "corrigidas": corrigidas}


# ------------------------------------------------------------ demo / gráfico

DEMO_TSV = (
    "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
    "1\t1\t0\t0\t0\t0\t0\t0\t1200\t1600\t-1\t\n"
    "2\t1\t1\t0\t0\t0\t80\t100\t900\t300\t-1\t\n"
    "5\t1\t1\t1\t1\t1\t80\t100\t60\t28\t96.5\tAta\n"
    "5\t1\t1\t1\t1\t2\t150\t100\t30\t28\t98.0\tda\n"
    "5\t1\t1\t1\t1\t3\t190\t100\t120\t28\t91.2\treunião\n"
    "5\t1\t1\t1\t1\t4\t320\t100\t90\t28\t44.0\tordinaria\n"
    "5\t1\t1\t1\t2\t1\t80\t150\t110\t28\t88.4\tArquivo\n"
    "5\t1\t1\t1\t2\t2\t200\t150\t80\t28\t62.7\tmorto\n"
    "5\t1\t1\t1\t2\t3\t290\t150\t70\t28\t97.1\tcaixa\n"
    "5\t1\t1\t1\t2\t4\t370\t150\t40\t28\t99.0\t12\n"
    "5\t1\t1\t1\t3\t1\t80\t200\t130\t28\t93.6\tResponsável\n"
    "5\t1\t1\t1\t3\t2\t220\t200\t90\t28\t57.3\tMarta\n"
    "5\t1\t1\t1\t3\t3\t320\t200\t110\t28\t95.8\tNogueira\n"
)

DEMO_HOCR = """<?xml version="1.0" encoding="UTF-8"?>
<html><body>
<div class="ocr_page" title="bbox 0 0 1200 1600; ppageno 0">
 <span class="ocr_line" title="bbox 80 100 700 130">
  <span class="ocrx_word" title="bbox 80 100 220 128; x_wconf 94">Inventário</span>
  <span class="ocrx_word" title="bbox 230 100 300 128; x_wconf 97">do</span>
  <span class="ocrx_word" title="bbox 310 100 430 128; x_wconf 89">arquivo</span>
  <span class="ocrx_word" title="bbox 440 100 560 128; x_wconf 38">centrai</span>
 </span>
 <span class="ocr_line" title="bbox 80 150 700 180">
  <span class="ocrx_word" title="bbox 80 150 200 178; x_wconf 92">Pastas</span>
  <span class="ocrx_word" title="bbox 210 150 260 178; x_wconf 71">de</span>
  <span class="ocrx_word" title="bbox 270 150 390 178; x_wconf 96">contratos</span>
  <span class="ocrx_word" title="bbox 400 150 470 178; x_wconf 66">antigos</span>
 </span>
</div>
</body></html>
"""

DEMO_TEXTO = ("Recibo de entrega do arquivo setorial\n"
              "Recebido por Paulo em duas vias\n")

DEMO_CORRECOES = {"ordinaria": "ordinária", "centrai": "central"}


def documentos_demo():
    return [parse_tsv(DEMO_TSV, "pagina1.tsv"),
            parse_hocr(DEMO_HOCR, "pagina2.hocr"),
            parse_texto(DEMO_TEXTO, "pagina3.txt")]


def demo():
    docs = documentos_demo()
    resultado = analisar_lote(docs, limiar=80, termo="arquivo")
    exportado = exportar_texto(docs, DEMO_CORRECOES)
    return {
        "agente": "ara658",
        "nome": "ARA 658 · OCR em Lote",
        "data_referencia": DATA_REFERENCIA,
        "ressalva": RESSALVA,
        "documentos": resultado["documentos"],
        "lote": resultado["lote"],
        "fila_revisao": resultado["fila_revisao"],
        "busca": resultado["busca"],
        "exportacao": {"total_correcoes": exportado["total_correcoes"],
                       "corrigidas": exportado["corrigidas"],
                       "texto": exportado["texto"]},
    }


def grafico_svg():
    """Scanner + histograma de confiança da demo (determinístico)."""
    hist = demo()["lote"]["histograma"]
    cores = ["#b33a2b", "#d97b29", "#c9a227", "#5d8a4a", "#2e6f5e"]
    maior = max(hist.values()) or 1
    barras = []
    for i, faixa in enumerate(FAIXAS):
        valor = hist[faixa]
        altura = round(150 * valor / maior, 1)
        x = 470 + i * 86
        y = round(330 - altura, 1)
        barras.append(
            f'<rect x="{x}" y="{y}" width="58" height="{altura}" '
            f'fill="{cores[i]}"/>'
            f'<text x="{x + 29}" y="{y - 8}" text-anchor="middle" '
            f'font-size="17" fill="#2b2b26">{valor}</text>'
            f'<text x="{x + 29}" y="356" text-anchor="middle" '
            f'font-size="15" fill="#2b2b26">{faixa}</text>')
    linhas_pagina = []
    for i in range(7):
        y = 168 + i * 24
        linhas_pagina.append(
            f'<rect x="118" y="{y}" width="{210 - (i % 3) * 34}" '
            f'height="9" rx="4" fill="#9aa39b"/>')
    destaque = ('<rect x="252" y="214" width="66" height="15" '
                'fill="none" stroke="#b33a2b" stroke-width="3"/>'
                '<rect x="118" y="262" width="52" height="15" '
                'fill="none" stroke="#d97b29" stroke-width="3"/>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="430" viewBox="0 0 960 430">
<rect width="960" height="430" fill="#ece7db"/>
<text x="48" y="52" font-family="Georgia,serif" font-size="30" fill="#2b2b26">ARA 658 · OCR em Lote</text>
<text x="48" y="80" font-family="Georgia,serif" font-size="16" fill="#5c574c">confiança das palavras da demo (saída de OCR já gerada)</text>
<polygon points="86,138 330,86 372,118 128,172" fill="#3c4043"/>
<rect x="70" y="132" width="300" height="216" rx="14" fill="#565d60"/>
<rect x="92" y="150" width="248" height="182" fill="#fdfcf6"/>
{''.join(linhas_pagina)}
{destaque}
<rect x="92" y="228" width="248" height="10" fill="#7fd4c1" opacity="0.85"/>
<rect x="70" y="348" width="300" height="26" rx="8" fill="#2f3336"/>
<circle cx="338" cy="361" r="6" fill="#7fd4c1"/>
<text x="48" y="408" font-family="Georgia,serif" font-size="14" fill="#5c574c">não faz OCR: organiza texto/hOCR/TSV de quem fez (ex.: Tesseract)</text>
{''.join(barras)}
<line x1="452" y1="330" x2="918" y2="330" stroke="#2b2b26" stroke-width="2"/>
<text x="470" y="392" font-family="Georgia,serif" font-size="15" fill="#2b2b26">faixas de confiança (%)</text>
</svg>
"""
