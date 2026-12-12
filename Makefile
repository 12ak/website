PYTHON := ./venv/bin/python

.PHONY: help install run test migrate makemigrations shell distill clean clean-media lint format typecheck

help:
	@echo "Available commands:"
	@echo "  make install       - Install dependencies"
	@echo "  make run           - Run development server"
	@echo "  make test          - Run tests"
	@echo "  make migrate       - Run database migrations"
	@echo "  make makemigrations - Create new migrations"
	@echo "  make shell         - Open Django shell"
	@echo "  make distill       - Generate production static site (with cache-busted assets)"
	@echo "  make clean         - Remove generated files"
	@echo "  make clean-media   - Preview orphaned files in media/ (pass DELETE=1 to remove)"
	@echo "  make lint          - Run linter"
	@echo "  make format        - Format code with ruff"
	@echo "  make typecheck     - Run mypy type checker"

install:
	$(PYTHON) -m pip install -r requirements/dev.txt

run:
	$(PYTHON) manage.py runserver

test:
	$(PYTHON) manage.py test

migrate:
	$(PYTHON) manage.py migrate

makemigrations:
	$(PYTHON) manage.py makemigrations

shell:
	$(PYTHON) manage.py shell

distill:
	rm -rf dist/
	DJANGO_ENV=production $(PYTHON) manage.py collectstatic --noinput --clear
	DJANGO_ENV=production $(PYTHON) manage.py distill-local dist --force
	echo "lukeblackman.com" > dist/CNAME

clean:
	rm -rf dist/
	rm -rf staticfiles/
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

clean-media:
	$(PYTHON) manage.py clean_orphaned_media $(if $(DELETE),--delete,)

lint:
	./venv/bin/ruff check .

format:
	./venv/bin/ruff format .

typecheck:
	./venv/bin/mypy .
