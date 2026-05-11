.PHONY: help build up down logs migrate static shell test backup clean

help:
	@echo "Available commands:"
	@echo "  make build    - Build all Docker images"
	@echo "  make up       - Start all services"
	@echo "  make down     - Stop all services"
	@echo "  make logs     - View logs"
	@echo "  make migrate  - Run database migrations"
	@echo "  make static   - Collect static files"
	@echo "  make shell    - Open Django shell"
	@echo "  make test     - Run tests"
	@echo "  make backup   - Backup database"
	@echo "  make clean    - Clean Docker artifacts"

build:
	docker-compose -f docker-compose.prod.yml build

up:
	docker-compose -f docker-compose.prod.yml up -d

down:
	docker-compose -f docker-compose.prod.yml down

logs:
	docker-compose -f docker-compose.prod.yml logs -f

migrate:
	docker-compose -f docker-compose.prod.yml exec django_backend python manage.py migrate

static:
	docker-compose -f docker-compose.prod.yml exec django_backend python manage.py collectstatic --noinput

shell:
	docker-compose -f docker-compose.prod.yml exec django_backend python manage.py shell

test:
	docker-compose -f docker-compose.prod.yml exec django_backend python manage.py test

backup:
	./scripts/backup.sh

clean:
	docker system prune -af