.PHONY: help install run test migrate makemigrations shell distill clean lint format

help:
	@echo "Available commands:"
	@echo "  make install       - Install dependencies"
	@echo "  make run           - Run development server"
	@echo "  make test          - Run tests"
	@echo "  make migrate       - Run database migrations"
	@echo "  make makemigrations - Create new migrations"
	@echo "  make shell         - Open Django shell"
	@echo "  make distill       - Generate static site"
	@echo "  make clean         - Remove generated files"
	@echo "  make lint          - Run linter"
	@echo "  make format        - Format code with ruff"

install:
	pip install -r requirements.txt

run:
	python manage.py runserver

test:
	python manage.py test

migrate:
	python manage.py migrate

makemigrations:
	python manage.py makemigrations

shell:
	python manage.py shell

distill:
	python manage.py distill-local dist --force

clean:
	rm -rf dist/
	rm -rf staticfiles/
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

lint:
	ruff check .

format:
	ruff format .
