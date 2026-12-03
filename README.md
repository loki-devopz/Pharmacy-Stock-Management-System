# 💊 Pharmacy Stock Management System

A web app to manage a pharmacy's medicine stock, suppliers and billing, built with **Python, MySQL and Streamlit**.

## Features
- **Medicines:** add, view, search, update and delete (CRUD)
- **Suppliers:** manage suppliers, see medicines and stock value per supplier
- **Billing:** cart-based billing; stock is reduced automatically
- **Safe billing:** one database transaction per bill, with stock and expiry checks
- **Alerts:** low stock, out of stock, expiring soon and expired medicines, with a reorder list (CSV)
- **Reports:** daily and monthly sales, top medicines, sales by category, CSV export
- **Dashboard:** today's sales, alerts and recent bills at a glance

## Tech Stack
| Layer | Tools |
|---|---|
| Language | Python 3 |
| Database | MySQL (`mysql-connector-python`) |
| UI | Streamlit |
| Data / charts | pandas |

## Database Design
5 tables: `suppliers`, `medicines`, `customers`, `sales`, `sale_items`

```
suppliers ──< medicines ──< sale_items >── sales >── customers
```

Full schema with sample data: [`sql/schema.sql`](sql/schema.sql)

## Screenshots
| Dashboard | Billing |
|---|---|
| ![Dashboard](screenshots/dashboard.png) | ![Billing](screenshots/billing.png) |

| Alerts | Reports |
|---|---|
| ![Alerts](screenshots/alerts.png) | ![Reports](screenshots/reports.png) |

## Project Structure
```
pharmacy-app/
├── app.py                 # dashboard (home page)
├── config.example.py      # copy to config.py
├── pages/                 # Streamlit pages
│   ├── 1_Medicines.py
│   ├── 2_Suppliers.py
│   ├── 3_Billing.py
│   ├── 4_Alerts.py
│   └── 5_Reports.py
├── database/              # all SQL queries
│   ├── connection.py
│   ├── medicines.py
│   ├── suppliers.py
│   ├── sales.py
│   └── reports.py
├── sql/schema.sql
└── requirements.txt
```

## How to Run
1. Clone the repo
   ```bash
   git clone https://github.com/<your-username>/pharmacy-app.git
   cd pharmacy-app
   ```
2. Create a virtual environment and install packages
   ```bash
   python -m venv venv
   venv\Scripts\activate        # Windows
   pip install -r requirements.txt
   ```
3. Create the database: run `sql/schema.sql` in MySQL Workbench or the MySQL command line
4. Copy `config.example.py` to `config.py` and enter your MySQL password
5. Start the app
   ```bash
   streamlit run app.py
   ```
   It opens at `http://localhost:8501`.

## Key Concepts Used
- SQL **JOIN**, **GROUP BY**, aggregate functions (`SUM`, `COUNT`, `AVG`)
- **Transactions** (`commit` / `rollback`) and row locking (`SELECT ... FOR UPDATE`)
- Parameterised queries (`%s`) to prevent SQL injection
- Foreign key constraints and error handling
- Separation of UI and database code

## Future Improvements
- User login with roles (admin / cashier)
- Batch-wise expiry tracking (one medicine, many batches)
- Purchase orders to suppliers
- PDF bills
- Deploy with a cloud database

## Author
**<Your Name>** | [LinkedIn](<your-linkedin-url>) | [GitHub](https://github.com/<your-username>)