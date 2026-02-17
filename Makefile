.PHONY: api cli

api:
	uvicorn app.main:app --reload

cli:
	python3 cli/main.py start
	