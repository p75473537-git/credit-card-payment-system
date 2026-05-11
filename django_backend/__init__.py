# Check if the package has __init__.py files
Test-Path django_backend\__init__.py

# If not, create it
"" | Out-File -FilePath django_backend\__init__.py -Encoding utf8