.PHONY: test demo

test:
	python -m unittest discover -s tests -v

demo:
	python -m src.assembler examples/vector_1.json out/v1.bin
	python -m src.interpreter out/v1.bin out/v1.csv -r 100:106
