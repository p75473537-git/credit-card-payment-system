[pytest]
DJANGO_SETTINGS_MODULE = card_system.settings
python_files = test_*.py
testpaths = tests
addopts =
    --verbosity=2
    --cov=apps
    --cov-report=html
    --cov-report=term
    --cov-report=xml
    --cov-fail-under=50
    --nomigrations
    --reuse-db