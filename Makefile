.PHONY: install run test lint eval docker

install:
	python3 -m pip install -r requirements.txt

run:
	uvicorn app.main:app --reload --port 8000

test:
	pytest --cov=app --cov-report=term-missing

lint:
	ruff check .

eval:
	python3 scripts/run_eval.py

docker:
	docker compose up --build
