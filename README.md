# ARA 658 · OCR em Lote

![demo](assets/demo.gif)

![logo](assets/logo.svg)

**Documentos escaneados virando texto em massa** — família ARA 6xx
(Automação & Integrações). Local, privado, Python 3.12 só com a biblioteca
padrão, zero dependências.

> **Honestidade central: este agente NÃO faz OCR.** Ele não lê imagens nem
> reconhece caracteres. Ele organiza em massa as **saídas** de um OCR que
> você já rodou — por exemplo o [Tesseract](https://github.com/tesseract-ocr/tesseract) —
> nos formatos **texto puro**, **hOCR** e **TSV** (com confiança por
> palavra). Quem enxerga a página é o Tesseract; quem arruma a bagunça do
> lote é o ARA 658.

## O que ele faz

- **Parsers reais**: TSV do Tesseract (palavras são `level=5`, com
  `conf` e caixa `left/top/width/height`), hOCR (spans `ocrx_word` com
  `bbox` e `x_wconf`, via `html.parser` da stdlib) e texto puro (palavras
  sem confiança, linhas preservadas). Modelo único:
  documento → páginas → linhas → palavras (texto, confiança 0–100 ou
  `null`, bbox quando houver).
- **Lote de verdade**: vários documentos de uma vez, estatísticas por
  documento e do lote (palavras, confiança média, histograma por faixas
  `<50`, `50–70`, `70–85`, `85–95`, `≥95`, % abaixo do limiar).
- **Fila de revisão**: palavras abaixo do limiar, ordenadas da menor
  confiança, com documento/página/linha e o contexto da linha — revise só
  os trechos incertos, não o arquivo inteiro.
- **Busca no lote**: ocorrências de um termo com contexto e confiança da
  palavra encontrada.
- **Exportação limpa**: texto final aplicando um JSON de correções
  `{"errado": "certo"}`, com relatório do que foi corrigido (preserva
  pontuação e caixa inicial).
- **Interface-objeto**: um scanner de mesa com a tampa aberta em ângulo, a
  página no vidro com as palavras incertas destacadas e a faixa de luz
  varrendo; painel lateral com histograma e fila de revisão.

## Gerando as saídas com o Tesseract

```bash
tesseract pagina.png pagina -l por tsv    # pagina.tsv (confiança por palavra)
tesseract pagina.png pagina -l por hocr   # pagina.hocr
tesseract pagina.png pagina -l por        # pagina.txt
```

Depois é só entregar os arquivos ao ARA 658.

## Exemplo conferido (saída real da demo)

`./bin/ara658 demo` roda offline sobre três páginas fictícias fixas
(uma TSV, uma hOCR, uma texto — as mesmas de `exemplo/`). Trecho real:

```json
{
  "agente": "ara658",
  "nome": "ARA 658 · OCR em Lote",
  "data_referencia": "2026-12-15",
  "lote": {
    "documentos": 3,
    "palavras": 31,
    "com_confianca": 19,
    "sem_confianca": 12,
    "confianca_media": 82.45,
    "histograma": {"<50": 2, "50-70": 3, "70-85": 1, "85-95": 6, ">=95": 7},
    "limiar": 80.0,
    "abaixo_do_limiar": 6,
    "pct_abaixo_do_limiar": 31.58
  },
  "fila_revisao": [
    {"documento": "pagina2.hocr", "pagina": 1, "linha": 1,
     "palavra": "centrai", "confianca": 38.0, "bbox": [440, 100, 560, 128],
     "contexto": "Inventário do arquivo centrai"},
    {"documento": "pagina1.tsv", "pagina": 1, "linha": 1,
     "palavra": "ordinaria", "confianca": 44.0, "bbox": [320, 100, 410, 128],
     "contexto": "Ata da reunião ordinaria"}
  ],
  "busca": {"termo": "arquivo", "total": 3},
  "exportacao": {"total_correcoes": 2}
}
```

A saída completa traz as estatísticas dos 3 documentos, a fila inteira
(6 trechos), as 3 ocorrências de “arquivo” com contexto e o texto limpo
com `ordinaria → ordinária` e `centrai → central` aplicados.

![print da interface](assets/print.png)

![gráfico](assets/grafico.svg)

## Como rodar

```bash
./bin/ara658 demo
./bin/ara658 analisar exemplo/pagina1.tsv exemplo/pagina2.hocr exemplo/pagina3.txt
./bin/ara658 revisar --limiar 80 exemplo/pagina1.tsv exemplo/pagina2.hocr
./bin/ara658 buscar arquivo exemplo/pagina1.tsv exemplo/pagina2.hocr exemplo/pagina3.txt
./bin/ara658 exportar --correcoes exemplo/correcoes.json \
    --saida /tmp/limpo.txt exemplo/pagina1.tsv exemplo/pagina2.hocr exemplo/pagina3.txt
./bin/ara658 grafico            # regenera assets/grafico.svg
./bin/ara658 serve              # http://127.0.0.1:6580
./bin/ara658 --version
make check                      # testes + demo + análise + diff do gráfico
```

## API JSON (local)

| Rota | O que devolve |
|---|---|
| `GET /api/health` | `{"ok": true, "agente": "ara658", "porta": 6580, "versao": "1.0.0"}` |
| `GET /api/demo` | a demo determinística completa |
| `POST /api/analisar` | corpo `{formato: "tsv"\|"hocr"\|"texto", conteudo, limiar, busca}` → estatísticas, fila de revisão e ocorrências da busca |

Corpo limitado a 2 MB; erros `400` em pt-BR. A web nunca acessa rede
externa nem grava arquivo.

## Testes

```bash
python3 -m unittest discover -s tests -v
```

Cobrem os parsers TSV/hOCR/texto, estatísticas e histograma conferidos à
mão, fila ordenada, busca com contexto, correções na exportação, lote
multi-documento, validações/erros, demo/gráfico determinísticos e o
servidor (health/demo/POST/página/404) em porta efêmera.

## Privacidade

Tudo roda na sua máquina: servidor só em `127.0.0.1:6580`, sem CDN, sem
telemetria, sem rede externa. Seus documentos escaneados e os textos deles
não saem daqui.

## Licença

MIT — Copyright (c) 2026 allyxzs. Veja [LICENSE](LICENSE).
