.PHONY: test demo grafico serve assets check clean

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara658 demo

grafico:
	./bin/ara658 grafico assets/grafico.svg

serve:
	./bin/ara658 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara658 demo > /dev/null
	./bin/ara658 analisar exemplo/pagina1.tsv exemplo/pagina2.hocr exemplo/pagina3.txt > /dev/null
	./bin/ara658 grafico /tmp/grafico-658.svg
	diff assets/grafico.svg /tmp/grafico-658.svg

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
