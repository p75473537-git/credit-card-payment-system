#!/usr/bin/env python
import os
import sys
import pymysql
from dotenv import load_dotenv

load_dotenv()


def create_database():
    """Create database if not exists"""
    connection = pymysql.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        user=os.getenv('DB_USER', 'root'),
        password=os.getenv('DB_PASSWORD', 'password'),
        charset='utf8mb4'
    )

    try:
        with connection.cursor() as cursor:
            db_name = os.getenv('DB_NAME', 'credit_card_db')
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print(f"Database '{db_name}' created/verified successfully")
    finally:
        connection.close()


def run_migrations():
    """Run Django migrations"""
    os.system('python manage.py makemigrations')
    os.system('python manage.py migrate')
    print("Migrations completed successfully")


def create_superuser():
    """Create admin superuser"""
    os.system('python manage.py createsuperuser')
    print("Superuser creation completed")


def backup_database():
    """Backup database"""
    import subprocess
    from datetime import datetime

    db_name = os.getenv('DB_NAME', 'credit_card_db')
    db_user = os.getenv('DB_USER', 'root')
    db_password = os.getenv('DB_PASSWORD', 'password')
    backup_file = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql"

    cmd = f"mysqldump -u {db_user} -p{db_password} {db_name} > {backup_file}"
    subprocess.run(cmd, shell=True)
    print(f"Database backed up to {backup_file}")


if __name__ == '__main__':
    if len(sys.argv) > 1:
        command = sys.argv[1]
        if command == 'create':
            create_database()
        elif command == 'migrate':
            run_migrations()
        elif command == 'superuser':
            create_superuser()
        elif command == 'backup':
            backup_database()
        else:
            print("Unknown command")
    else:
        print("Usage: python manage_db.py [create|migrate|superuser|backup]")