# Employee Management System

A web application for managing a company's employees and their day-to-day HR work. It has role-based dashboards for **Admin**, **Manager** and **Employee**, employee and department management, leave management, a team calendar, reports, and an audit log.

Built with Django, PostgreSQL, HTML, CSS and JavaScript.

## Modules

| Module | What it does |
|---|---|
| Accounts and access | Session-based login, forgot password by email, custom user model, role-based access control, role-specific dashboards |
| Employees and departments | Add, edit and deactivate employees; assign department and manager; manage departments and team rules |
| Leave management | Leave types, holidays, blackout periods, leave requests, balances, approvals |
| Team calendar | Month view of who is on leave, powered by a REST API and JavaScript |
| Reports | Leave reports by department, month and employee, with CSV download |
| Audit log | Record of important actions: who did what and when |

## Features by role

**Admin**
- Add, edit, activate and deactivate employees; assign department and manager
- Create departments and set the minimum number of people who must be present
- Set leave types with yearly limits, company holidays and blackout periods
- Approve managers' leave and view all requests with filters
- View reports, download CSV, and check the audit log

**Manager**
- View team members
- Approve or reject team leave requests with a comment
- Get a warning when an approval would leave the team below its minimum
- Use the team calendar and apply for own leave

**Employee**
- View dashboard with leave balance and request status
- Apply for leave, track and cancel requests
- Use the team calendar

**Everyone**
- Login, logout, and forgot password by email

## Leave management details

- Weekends and company holidays are not counted as leave days
- Requests are blocked during blackout periods, when they overlap the employee's own leave, or when they exceed the balance
- Managers' own leave is approved by the admin

## Screenshots

### Login
![Login](screenshots/01-login.png)

### Admin dashboard
![Admin dashboard](screenshots/02-admin-dashboard.png)

### Employees with department filter
![Employees](screenshots/03-employees.png)

### Departments and team rule
![Departments](screenshots/04-departments.png)

### Leave validation (blackout period)
![Apply leave validation](screenshots/06-apply-leave-validation.png)

### Team availability warning for managers
![Conflict warning](screenshots/05-conflict-warning.png)

### Team calendar
![Team calendar](screenshots/07-team-calendar.png)

### Reports
![Reports](screenshots/08-reports.png)

### Audit log
![Audit log](screenshots/09-audit-log.png)

## Tech stack

- Backend: Python, Django, Django REST Framework
- Database: PostgreSQL
- Frontend: HTML, CSS, JavaScript
- Authentication: Django sessions, custom user model with roles
- Configuration: environment variables with python-decouple

## Project structure

```
Employee_Management_System/   project settings and main URLs
accounts/    custom user model, login, password reset, role checks, dashboards
employees/   departments, employee profiles, manager assignment
leave/       leave types, holidays, blackout periods, requests, reports, calendar API
audit/       audit log
templates/   HTML pages
static/      CSS and JavaScript
```

## REST API

`GET /api/calendar/?year=2027&month=1` returns the team calendar for the logged-in user's department as JSON. It is available to logged-in employees and managers.

## Setup

1. Clone the project and open the folder
   ```bash
   git clone <your-repository-url>
   cd Employee_Management_System
   ```
2. Create and activate a virtual environment
   ```bash
   python -m venv venv
   venv\Scripts\activate          # Windows
   source venv/bin/activate       # Mac or Linux
   ```
3. Install the requirements
   ```bash
   pip install -r requirements.txt
   ```
4. Create a PostgreSQL database, either on your computer or free on [Neon](https://neon.com), and note its connection details
5. Copy `.env.example` to `.env` and fill in your values (see the table below)
6. Create the tables and the first user
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```
7. Run the server
   ```bash
   python manage.py runserver
   ```
8. Open `http://127.0.0.1:8000/admin/`, log in, open your user, set **Role** to **Admin** and save. Then log in at `http://127.0.0.1:8000/`.

Add departments, leave types and employees from the admin dashboard to start using the system.

## Environment variables

| Variable | Meaning |
|---|---|
| `SECRET_KEY` | Django secret key (keep it private) |
| `DEBUG` | `True` for development, `False` in production |
| `ALLOWED_HOSTS` | Addresses the site can be opened from, separated by commas |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL connection details |
| `DB_SSLMODE` | `prefer` locally, `require` for Neon |
| `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | Gmail address and app password used for password reset emails |

## Future improvements

- Payroll: salary structure, monthly payslip as PDF, and deduction for unpaid leave
- Attendance: daily check-in and check-out
- Performance and goals: review cycles and goal tracking
- Onboarding checklist for new employees
- Skills matrix to find employees by skill
- Email notifications when leave is approved or rejected
- Automated tests
- JWT authentication for the API
- Old and new values in the audit log
- Bulk assignment of managers and pagination for long employee lists

## Author

Sharath