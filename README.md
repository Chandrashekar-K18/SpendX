# SpendX

SpendX is a personal expense tracker built with Django, Django REST Framework, and MySQL.

## Features

- Register and log in to a personal account.
- Add, edit, filter, and delete expenses.
- Organize expenses with categories.
- View all-time and current-month totals plus recent expenses.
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
- `/api/expenses/` — expense API
- `/api/categories/` — category API
- `/admin/` — Django admin

The API requires a logged-in session. Expense lists accept optional `category` and `month` (`YYYY-MM`) query parameters.
