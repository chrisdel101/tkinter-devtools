# run one file with: make test P=utils_test.py
P ?= *_test.py

.PHONY: test
test:
	python -m unittest discover -s tests -p "$(P)"
start: 
	python -m main
build:
	rm -rf build && rm -rf dist && rm -rf src/tkinter_devtools.egg-info && python -m build
deploy-test: 
	make build && \
	python -m twine \
  	upload \
  	-r testpypi \
  	dist/*
deploy:
	make build && \
	python -m twine \
  	upload \
  	-r pypi \
  	dist/*
