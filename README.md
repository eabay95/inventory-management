# Inventory Management System

A full-stack inventory management application built with
Python, Flask, SQLite, and vanilla JavaScript.

## Features

- Product creation, retrieval, updating, and deletion
- Unique SKU validation
- Product search and category filtering
- Stock replenishment and removal
- Atomic inventory transactions
- Transaction history and audit trail
- Low-stock and out-of-stock indicators
- Inventory valuation and statistics
- Responsive dashboard
- Automated backend testing

## Tech Stack

- Python
- Flask
- SQLite
- HTML5
- CSS3
- JavaScript
- unittest
- Coverage.py
- GitHub Actions

## Architecture

```mermaid
flowchart TD
    A[Frontend Dashboard] --> B[Flask REST API]
    B --> C[Inventory Service]
    C --> D[Product and Transaction Models]
    C --> E[Database Layer]
    E --> F[(SQLite)]
```

## Installation

```bash
git clone https://github.com/eabay95/inventory-management.git
cd inventory-management

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

## Running the Application

```bash
python3 app.py
```

Open http://localhost:5000 in your browser.

The SQLite database is created automatically.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/health | Health check |
| GET | /api/products | List products |
| POST | /api/products | Create product |
| GET | /api/products/:id | Get product |
| PUT | /api/products/:id | Update product |
| DELETE | /api/products/:id | Delete product |
| POST | /api/products/:id/stock | Adjust stock |
| GET | /api/transactions | Transaction history |
| GET | /api/categories | Product categories |
| GET | /api/low-stock | Low-stock products |
| GET | /api/statistics | Inventory statistics |

## Stock Adjustment Example

```bash
curl -X POST http://localhost:5000/api/products/1/stock \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_type": "IN",
    "quantity": 15,
    "note": "Supplier delivery"
  }'
```

## Testing

```bash
python3 -m unittest discover -s tests -v
```

## Code Coverage

```bash
coverage run --source=app,database,models,services \
  -m unittest discover -s tests -v

coverage report -m
coverage html
```

## Engineering Practices

- Layered application architecture
- Parameterized SQL queries
- Database constraints and foreign keys
- Atomic stock adjustments
- Transaction rollback
- Isolated test databases
- RESTful API design
- Continuous integration

## Project Limitations

- Intended for local development
- No user authentication or authorization
- SQLite instead of a distributed database
- Floating-point pricing instead of fixed-precision currency
- Products with transaction history cannot be deleted

## Future Improvements

- User authentication and role-based access control
- Barcode scanning
- Supplier management
- Purchase order management
- Multi-warehouse support
- PostgreSQL migration
- Inventory forecasting
- Docker deployment

## Author

Elias Abay
