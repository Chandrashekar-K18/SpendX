# SpendX

SpendX is a personal expense tracker built with Django, Django REST Framework, and MySQL.

## Features

- Register and log in to a personal account.
- Add, edit, filter, and delete expenses.
- Search expenses by title or note, filter by category/month/date range, and sort by date or amount.
- Organize expenses with categories.
- View selectable monthly totals, category totals, a six-month trend, and a monthly budget status.
- Export expenses as CSV, reset passwords, and manage account recovery email or deletion.
- Record INR, USD, or EUR without exchange-rate conversion; spending and budgets are reported separately by currency.
- Use the authenticated REST API for expenses and categories.
- Show or hide passwords on the login and registration pages.

## Tech stack

- Python and Django
- Django REST Framework
- MySQL with `mysqlclient`
- Django templates, HTML, CSS, and vanilla JavaScript

## Local setup (Windows PowerShell)

1. Install Python and MySQL, then create a MySQL database named `expense_tracker`.
2. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install project dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and set your local MySQL password and a private Django secret key in `.env`. Do not commit `.env`.
5. Create the database tables and start the app:

   ```powershell
   python manage.py migrate
   python manage.py runserver
   ```

6. Open `http://127.0.0.1:8000/` and create an account from the Register page.

## Main routes

- `/` — dashboard
- `/expenses/` — expense management
- `/categories/` — category management
- `/accounts/register/` — account registration
- `/accounts/login/` — login
- `/accounts/password-reset/` — request a password reset
- `/account/` — update recovery email or delete your account (sign in first)
- `/expenses/export.csv` — export the signed-in user's expenses
- `/api/expenses/` — expense API
- `/api/categories/` — category API
- `/api/budgets/` — monthly budget API
- `/admin/` — Django admin

The API requires a logged-in session. Expense lists accept optional `category`, `currency` (`INR`, `USD`, or `EUR`), `month` (`YYYY-MM`), `search`, `start_date`, `end_date`, and `ordering` (`date`, `-date`, `amount`, or `-amount`) query parameters.
Expense and budget API records include an ISO currency code. Existing clients that omit `currency` continue to work and use the signed-in user's default currency (INR until changed in Account settings). Changing the default affects new records only. No exchange-rate conversion is performed.

## Database migration and recovery

After updating the app, apply schema changes with:

```powershell
python manage.py migrate
```

Before real users depend on the app, take regular, encrypted, access-controlled MySQL backups and verify restores in a separate database. For a local backup (replace `expense_tracker` if `DB_NAME` differs):

```powershell
mysqldump --single-transaction --routines --triggers -u root -p expense_tracker > spendx-backup.sql
```

Restore into a prepared database with:

```powershell
mysql -u root -p expense_tracker < spendx-backup.sql
```

Store backups outside the web app and source repository, restrict access, and test the restore procedure periodically. Production password reset requires a configured mail provider; local development uses Django's console email backend, which prints reset links in the server console. Set `EMAIL_BACKEND` and `DEFAULT_FROM_EMAIL` in the environment for deployment.
