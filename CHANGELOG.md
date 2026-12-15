# Changelog

## 1.0.0 — 2026-12-15

- Primeira versão do ARA 658 · OCR em Lote: parsers de TSV e hOCR do
  Tesseract e de texto puro, estatísticas de confiança com histograma,
  fila de revisão de trechos incertos, busca no lote, exportação de texto
  limpo com correções JSON e interface web (scanner de mesa) em
  127.0.0.1:6580.
- Honestidade central: o agente NÃO faz OCR — organiza as saídas de quem
  faz (ex.: Tesseract). Demo e testes 100% offline, só biblioteca padrão.
