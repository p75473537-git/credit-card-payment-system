import json
import os
from datetime import datetime


def generate_html_documentation():
    """Generate static HTML API documentation"""

    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Credit Card Payment System - API Documentation</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            background: #f5f5f5;
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }

        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px 0;
            margin-bottom: 30px;
            border-radius: 10px;
        }

        .header h1 {
            font-size: 2.5rem;
            margin-bottom: 10px;
        }

        .header p {
            font-size: 1.1rem;
            opacity: 0.9;
        }

        .card {
            background: white;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            margin-bottom: 20px;
            overflow: hidden;
        }

        .card-header {
            background: #f8f9fa;
            padding: 15px 20px;
            border-bottom: 2px solid #e9ecef;
            cursor: pointer;
            font-weight: 600;
            font-size: 1.2rem;
        }

        .card-header:hover {
            background: #e9ecef;
        }

        .card-body {
            padding: 20px;
            display: none;
        }

        .card-body.active {
            display: block;
        }

        .endpoint {
            margin-bottom: 30px;
            border-left: 4px solid #667eea;
            padding-left: 20px;
        }

        .method {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 4px;
            font-weight: bold;
            font-size: 0.85rem;
            margin-right: 10px;
        }

        .method.get { background: #28a745; color: white; }
        .method.post { background: #007bff; color: white; }
        .method.put { background: #fd7e14; color: white; }
        .method.delete { background: #dc3545; color: white; }

        .url {
            font-family: 'Courier New', monospace;
            font-size: 1rem;
            color: #495057;
        }

        .description {
            margin: 10px 0;
            color: #6c757d;
        }

        pre {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            overflow-x: auto;
            font-size: 0.9rem;
            margin: 10px 0;
        }

        code {
            background: #f8f9fa;
            padding: 2px 6px;
            border-radius: 3px;
            font-family: 'Courier New', monospace;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin: 15px 0;
        }

        th, td {
            padding: 10px;
            text-align: left;
            border-bottom: 1px solid #dee2e6;
        }

        th {
            background: #f8f9fa;
            font-weight: 600;
        }

        .badge {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 0.75rem;
            font-weight: 600;
            margin-left: 10px;
        }

        .badge.required { background: #dc3545; color: white; }
        .badge.optional { background: #6c757d; color: white; }

        @media (max-width: 768px) {
            .container { padding: 10px; }
            .header h1 { font-size: 1.8rem; }
        }
    </style>
</head>
<body>
    <div class="header">
        <div class="container">
            <h1>💳 Credit Card Payment System</h1>
            <p>RESTful API Documentation - Complete Payment Processing Solution</p>
            <p>Version 1.0.0 | Last Updated: """ + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + """</p>
        </div>
    </div>

    <div class="container">
        <div class="card">
            <div class="card-header" onclick="toggleCard(this)">📋 Overview</div>
            <div class="card-body">
                <h3>Base URLs</h3>
                <pre><code>Development: http://localhost:8000/api
Production: https://api.yourdomain.com/api
FastAPI: http://localhost:8001/api</code></pre>

                <h3>Authentication</h3>
                <p>All API endpoints except registration and login require JWT token authentication. Include the token in the Authorization header:</p>
                <pre><code>Authorization: Bearer &lt;your_access_token&gt;</code></pre>

                <h3>Rate Limits</h3>
                <ul>
                    <li>Login attempts: 5 per 5 minutes</li>
                    <li>API requests: 100 per minute</li>
                </ul>

                <h3>Security Features</h3>
                <ul>
                    <li>✅ Passwords encrypted with bcrypt (12 rounds)</li>
                    <li>✅ No CVV storage - used only for validation</li>
                    <li>✅ Card numbers masked (e.g., **** **** **** 1234)</li>
                    <li>✅ SQL injection protection</li>
                    <li>✅ XSS protection headers</li>
                    <li>✅ Rate limiting enabled</li>
                </ul>
            </div>
        </div>

        <div class="card">
            <div class="card-header" onclick="toggleCard(this)">🔐 Authentication Endpoints</div>
            <div class="card-body">
                <div class="endpoint">
                    <span class="method post">POST</span>
                    <span class="url">/api/auth/register/</span>
                    <p class="description">Register a new user account</p>
                    <h4>Request Body:</h4>
                    <pre><code>{
    "username": "john_doe",
    "email": "john@example.com",
    "password": "StrongP@ss123",
    "confirm_password": "StrongP@ss123",
    "phone_number": "+1234567890"
}</code></pre>
                    <h4>Response:</h4>
                    <pre><code>{
    "success": true,
    "message": "User registered successfully",
    "data": {
        "user": {
            "id": 1,
            "username": "john_doe",
            "email": "john@example.com"
        },
        "tokens": {
            "refresh": "eyJhbGc...",
            "access": "eyJhbGc..."
        }
    }
}</code></pre>
                </div>

                <div class="endpoint">
                    <span class="method post">POST</span>
                    <span class="url">/api/auth/login/</span>
                    <p class="description">Login and get JWT tokens</p>
                    <h4>Request Body:</h4>
                    <pre><code>{
    "username": "john_doe",
    "password": "StrongP@ss123"
}</code></pre>
                    <h4>Response:</h4>
                    <pre><code>{
    "success": true,
    "message": "Login successful",
    "data": {
        "user": {
            "id": 1,
            "username": "john_doe",
            "email": "john@example.com"
        },
        "tokens": {
            "refresh": "eyJhbGc...",
            "access": "eyJhbGc..."
        }
    }
}</code></pre>
                </div>
            </div>
        </div>

        <div class="card">
            <div class="card-header" onclick="toggleCard(this)">💳 Card Management Endpoints</div>
            <div class="card-body">
                <div class="endpoint">
                    <span class="method post">POST</span>
                    <span class="url">/api/cards/add/</span>
                    <p class="description">Add a new credit/debit card</p>
                    <h4>Request Body:</h4>
                    <pre><code>{
    "card_number": "4111111111111111",
    "card_holder_name": "JOHN DOE",
    "expiry_month": "12",
    "expiry_year": "2028",
    "cvv": "123",
    "card_type": "CREDIT"
}</code></pre>
                    <div class="badge required">Required</div>
                    <div class="badge optional">CVV not stored</div>
                </div>

                <div class="endpoint">
                    <span class="method get">GET</span>
                    <span class="url">/api/cards/list/</span>
                    <p class="description">Get all active cards for the user</p>
                    <h4>Response:</h4>
                    <pre><code>{
    "success": true,
    "count": 2,
    "data": [
        {
            "id": 1,
            "card_holder_name": "JOHN DOE",
            "masked_card_number": "**** **** **** 1111",
            "last_four_digits": "1111",
            "card_type": "CREDIT",
            "expiry_month": "12",
            "expiry_year": "2028"
        }
    ]
}</code></pre>
                </div>
            </div>
        </div>

        <div class="card">
            <div class="card-header" onclick="toggleCard(this)">💰 Payment Processing Endpoints</div>
            <div class="card-body">
                <div class="endpoint">
                    <span class="method post">POST</span>
                    <span class="url">/api/transactions/process-payment/</span>
                    <p class="description">Process a payment (Django endpoint)</p>
                    <h4>Request Body:</h4>
                    <pre><code>{
    "card_id": 1,
    "amount": 100.00,
    "currency": "USD",
    "cvv": "123",
    "description": "Payment for order #12345"
}</code></pre>
                    <h4>Response:</h4>
                    <pre><code>{
    "success": true,
    "message": "Payment is being processed",
    "data": {
        "transaction_id": "550e8400-e29b-41d4-a716-446655440000",
        "transaction_reference": "ABC123XYZ",
        "status": "PROCESSING"
    }
}</code></pre>
                </div>

                <div class="endpoint">
                    <span class="method post">POST</span>
                    <span class="url">http://localhost:8001/api/payments/process</span>
                    <p class="description">Process payment via FastAPI (async)</p>
                    <h4>Response Status Codes:</h4>
                    <ul>
                        <li>202: Payment accepted for processing</li>
                        <li>400: Validation error</li>
                        <li>500: Server error</li>
                    </ul>
                </div>

                <div class="endpoint">
                    <span class="method get">GET</span>
                    <span class="url">http://localhost:8001/api/payments/status/{transaction_id}</span>
                    <p class="description">Check payment status</p>
                    <h4>Response:</h4>
                    <pre><code>{
    "transaction_id": 1,
    "transaction_reference": "ABC123XYZ",
    "amount": 100.00,
    "currency": "USD",
    "status": "SUCCESS",
    "message": "Payment completed successfully",
    "timestamp": "2024-01-15T10:30:00Z"
}</code></pre>
                </div>
            </div>
        </div>

        <div class="card">
            <div class="card-header" onclick="toggleCard(this)">📊 Transaction Management Endpoints</div>
            <div class="card-body">
                <div class="endpoint">
                    <span class="method get">GET</span>
                    <span class="url">/api/transactions/history/</span>
                    <p class="description">Get user transaction history with filters</p>
                    <h4>Query Parameters:</h4>
                    <table>
                        <tr><th>Parameter</th><th>Type</th><th>Description</th></tr>
                        <tr><td>start_date</td><td>date</td><td>Filter by start date (YYYY-MM-DD)</td></tr>
                        <tr><td>end_date</td><td>date</td><td>Filter by end date (YYYY-MM-DD)</td></tr>
                        <tr><td>status</td><td>string</td><td>PENDING, SUCCESS, FAILED</td></tr>
                        <tr><td>page</td><td>integer</td><td>Page number</td></tr>
                        <tr><td>page_size</td><td>integer</td><td>Items per page (default: 20)</td></tr>
                    </table>
                </div>
            </div>
        </div>

        <div class="card">
            <div class="card-header" onclick="toggleCard(this)">👑 Admin Panel Endpoints</div>
            <div class="card-body">
                <div class="endpoint">
                    <span class="method get">GET</span>
                    <span class="url">/api/admin/dashboard/</span>
                    <p class="description">Get admin dashboard statistics</p>
                    <p><strong>Note:</strong> Admin authentication required</p>
                </div>
            </div>
        </div>

        <div class="card">
            <div class="card-header" onclick="toggleCard(this)">🔧 Error Codes</div>
            <div class="card-body">
                <table>
                    <tr><th>Code</th><th>Description</th></tr>
                    <tr><td>200</td><td>✅ Success - Request completed successfully</td></tr>
                    <tr><td>201</td><td>✅ Created - Resource created successfully</td></tr>
                    <tr><td>400</td><td>❌ Bad Request - Invalid input data</td></tr>
                    <tr><td>401</td><td>❌ Unauthorized - Authentication required</td></tr>
                    <tr><td>403</td><td>❌ Forbidden - Insufficient permissions</td></tr>
                    <tr><td>404</td><td>❌ Not Found - Resource not found</td></tr>
                    <tr><td>429</td><td>⚠️ Too Many Requests - Rate limit exceeded</td></tr>
                    <tr><td>500</td><td>💥 Internal Server Error - Server error</td></tr>
                </table>
            </div>
        </div>

        <div class="card">
            <div class="card-header" onclick="toggleCard(this)">🧪 Testing Examples</div>
            <div class="card-body">
                <h3>cURL Examples</h3>
                <h4>Register User:</h4>
                <pre><code>curl -X POST http://localhost:8000/api/auth/register/ \\
  -H "Content-Type: application/json" \\
  -d '{"username":"test","email":"test@test.com","password":"Test123!","confirm_password":"Test123!"}'</code></pre>

                <h4>Login:</h4>
                <pre><code>curl -X POST http://localhost:8000/api/auth/login/ \\
  -H "Content-Type: application/json" \\
  -d '{"username":"test","password":"Test123!"}'</code></pre>

                <h4>Add Card (with token):</h4>
                <pre><code>curl -X POST http://localhost:8000/api/cards/add/ \\
  -H "Authorization: Bearer YOUR_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{"card_number":"4111111111111111","card_holder_name":"TEST USER","expiry_month":"12","expiry_year":"2028","cvv":"123","card_type":"CREDIT"}'</code></pre>

                <h4>Process Payment:</h4>
                <pre><code>curl -X POST http://localhost:8000/api/transactions/process-payment/ \\
  -H "Authorization: Bearer YOUR_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{"card_id":1,"amount":100.00,"cvv":"123","description":"Test"}'</code></pre>
            </div>
        </div>
    </div>

    <script>
        function toggleCard(element) {
            const cardBody = element.nextElementSibling;
            cardBody.classList.toggle('active');
        }

        // Open first card by default
        document.querySelectorAll('.card-body')[0].classList.add('active');
    </script>
</body>
</html>
    """

    with open('API_Documentation.html', 'w') as f:
        f.write(html_content)

    print("✅ HTML API documentation generated: API_Documentation.html")


if __name__ == "__main__":
    generate_html_documentation()