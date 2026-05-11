import json
import os
from datetime import datetime


def generate_postman_collection():
    """Generate Postman collection from API endpoints"""

    collection = {
        "info": {
            "name": "Credit Card Payment System API",
            "description": "Complete API collection for Credit Card Payment System",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
            "version": "1.0.0"
        },
        "item": [
            {
                "name": "Authentication",
                "item": [
                    {
                        "name": "Register User",
                        "request": {
                            "method": "POST",
                            "header": [{"key": "Content-Type", "value": "application/json"}],
                            "body": {
                                "mode": "raw",
                                "raw": json.dumps({
                                    "username": "testuser",
                                    "email": "test@example.com",
                                    "password": "Test123!",
                                    "confirm_password": "Test123!",
                                    "phone_number": "+1234567890"
                                }, indent=2)
                            },
                            "url": {
                                "raw": "{{base_url}}/api/auth/register/",
                                "host": ["{{base_url}}"],
                                "path": ["api", "auth", "register"]
                            }
                        }
                    },
                    {
                        "name": "Login User",
                        "request": {
                            "method": "POST",
                            "header": [{"key": "Content-Type", "value": "application/json"}],
                            "body": {
                                "mode": "raw",
                                "raw": json.dumps({
                                    "username": "testuser",
                                    "password": "Test123!"
                                }, indent=2)
                            },
                            "url": {
                                "raw": "{{base_url}}/api/auth/login/",
                                "host": ["{{base_url}}"],
                                "path": ["api", "auth", "login"]
                            }
                        }
                    },
                    {
                        "name": "Get Profile",
                        "request": {
                            "method": "GET",
                            "header": [
                                {"key": "Authorization", "value": "Bearer {{access_token}}"},
                                {"key": "Content-Type", "value": "application/json"}
                            ],
                            "url": {
                                "raw": "{{base_url}}/api/auth/profile/",
                                "host": ["{{base_url}}"],
                                "path": ["api", "auth", "profile"]
                            }
                        }
                    },
                    {
                        "name": "Logout",
                        "request": {
                            "method": "POST",
                            "header": [
                                {"key": "Authorization", "value": "Bearer {{access_token}}"},
                                {"key": "Content-Type", "value": "application/json"}
                            ],
                            "body": {
                                "mode": "raw",
                                "raw": json.dumps({"refresh": "{{refresh_token}}"})
                            },
                            "url": {
                                "raw": "{{base_url}}/api/auth/logout/",
                                "host": ["{{base_url}}"],
                                "path": ["api", "auth", "logout"]
                            }
                        }
                    }
                ]
            },
            {
                "name": "Card Management",
                "item": [
                    {
                        "name": "Add Card",
                        "request": {
                            "method": "POST",
                            "header": [
                                {"key": "Authorization", "value": "Bearer {{access_token}}"},
                                {"key": "Content-Type", "value": "application/json"}
                            ],
                            "body": {
                                "mode": "raw",
                                "raw": json.dumps({
                                    "card_number": "4111111111111111",
                                    "card_holder_name": "JOHN DOE",
                                    "expiry_month": "12",
                                    "expiry_year": "2028",
                                    "cvv": "123",
                                    "card_type": "CREDIT"
                                }, indent=2)
                            },
                            "url": {
                                "raw": "{{base_url}}/api/cards/add/",
                                "host": ["{{base_url}}"],
                                "path": ["api", "cards", "add"]
                            }
                        }
                    },
                    {
                        "name": "List Cards",
                        "request": {
                            "method": "GET",
                            "header": [{"key": "Authorization", "value": "Bearer {{access_token}}"}],
                            "url": {
                                "raw": "{{base_url}}/api/cards/list/",
                                "host": ["{{base_url}}"],
                                "path": ["api", "cards", "list"]
                            }
                        }
                    },
                    {
                        "name": "Delete Card",
                        "request": {
                            "method": "DELETE",
                            "header": [{"key": "Authorization", "value": "Bearer {{access_token}}"}],
                            "url": {
                                "raw": "{{base_url}}/api/cards/1/delete/",
                                "host": ["{{base_url}}"],
                                "path": ["api", "cards", "1", "delete"]
                            }
                        }
                    }
                ]
            },
            {
                "name": "Payment Processing",
                "item": [
                    {
                        "name": "Process Payment (Django)",
                        "request": {
                            "method": "POST",
                            "header": [
                                {"key": "Authorization", "value": "Bearer {{access_token}}"},
                                {"key": "Content-Type", "value": "application/json"}
                            ],
                            "body": {
                                "mode": "raw",
                                "raw": json.dumps({
                                    "card_id": 1,
                                    "amount": 100.00,
                                    "currency": "USD",
                                    "cvv": "123",
                                    "description": "Test Payment"
                                }, indent=2)
                            },
                            "url": {
                                "raw": "{{base_url}}/api/transactions/process-payment/",
                                "host": ["{{base_url}}"],
                                "path": ["api", "transactions", "process-payment"]
                            }
                        }
                    },
                    {
                        "name": "Process Payment (FastAPI)",
                        "request": {
                            "method": "POST",
                            "header": [{"key": "Content-Type", "value": "application/json"}],
                            "body": {
                                "mode": "raw",
                                "raw": json.dumps({
                                    "user_id": 1,
                                    "card_id": 1,
                                    "amount": 100.00,
                                    "currency": "USD",
                                    "cvv": "123"
                                }, indent=2)
                            },
                            "url": {
                                "raw": "{{fastapi_url}}/api/payments/process",
                                "host": ["{{fastapi_url}}"],
                                "path": ["api", "payments", "process"]
                            }
                        }
                    },
                    {
                        "name": "Check Payment Status (FastAPI)",
                        "request": {
                            "method": "GET",
                            "url": {
                                "raw": "{{fastapi_url}}/api/payments/status/1",
                                "host": ["{{fastapi_url}}"],
                                "path": ["api", "payments", "status", "1"]
                            }
                        }
                    }
                ]
            },
            {
                "name": "Transaction Management",
                "item": [
                    {
                        "name": "Get Transaction History",
                        "request": {
                            "method": "GET",
                            "header": [{"key": "Authorization", "value": "Bearer {{access_token}}"}],
                            "url": {
                                "raw": "{{base_url}}/api/transactions/history/?start_date=2024-01-01&status=SUCCESS",
                                "host": ["{{base_url}}"],
                                "path": ["api", "transactions", "history"],
                                "query": [
                                    {"key": "start_date", "value": "2024-01-01"},
                                    {"key": "status", "value": "SUCCESS"}
                                ]
                            }
                        }
                    }
                ]
            },
            {
                "name": "Admin Panel",
                "item": [
                    {
                        "name": "Admin Dashboard",
                        "request": {
                            "method": "GET",
                            "header": [{"key": "Authorization", "value": "Bearer {{access_token}}"}],
                            "url": {
                                "raw": "{{base_url}}/api/admin/dashboard/",
                                "host": ["{{base_url}}"],
                                "path": ["api", "admin", "dashboard"]
                            }
                        }
                    }
                ]
            }
        ],
        "variable": [
            {"key": "base_url", "value": "http://localhost:8000"},
            {"key": "fastapi_url", "value": "http://localhost:8001"},
            {"key": "access_token", "value": ""},
            {"key": "refresh_token", "value": ""}
        ]
    }

    # Save collection
    with open('Credit_Card_Payment_System.postman_collection.json', 'w') as f:
        json.dump(collection, f, indent=2)

    print("✅ Postman collection generated: Credit_Card_Payment_System.postman_collection.json")


def generate_environment():
    """Generate Postman environment"""

    environment = {
        "id": "credit-card-env",
        "name": "Credit Card Payment System - Local",
        "values": [
            {"key": "base_url", "value": "http://localhost:8000", "enabled": True},
            {"key": "fastapi_url", "value": "http://localhost:8001", "enabled": True},
            {"key": "access_token", "value": "", "enabled": True},
            {"key": "refresh_token", "value": "", "enabled": True}
        ]
    }

    with open('Credit_Card_Payment_System.postman_environment.json', 'w') as f:
        json.dump(environment, f, indent=2)

    print("✅ Postman environment generated: Credit_Card_Payment_System.postman_environment.json")


if __name__ == "__main__":
    generate_postman_collection()
    generate_environment()