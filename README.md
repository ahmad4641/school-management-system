# EduCore SMS - Smart School Management System

EduCore SMS is a complete local MVP based on the proposal document. It includes a school admin interface, a local REST API, SQLite database tables, sample data, and module screens for daily school operations.

## How To Run

1. Open this folder:
   `C:\Users\hp\Desktop\school`
2. Double-click:
   `OPEN_SCHOOL_DOMAIN.bat`
3. First time, Windows may ask permission for domain setup. Press `Yes`.
4. A separate black server window will open. Keep it open.
5. The app will open automatically in the browser.

Default URL:
`http://eduschool.test:8080/index.html`

If port 8080 is busy, the launcher automatically tries 8787 and 8899, then opens the correct browser URL itself.

## Delivery Check

Before delivery, double-click:
`CHECK_PROJECT.bat`

It checks frontend load, backend health, admin login, admin register API, dashboard data, students API, reports API, and resets test data.

## Demo Login

The app logs in automatically for the admin demo, and the top bar has an `Admin Register` button for creating admin/user accounts.

- Email: `admin@educore.test`
- Password: `admin123`

## What Is Included

- Direct admin login for the local demo
- Admin Register button in the top bar
- Stronger password hashing with PBKDF2
- Expiring API tokens
- Protected write routes by role
- API validation for required fields and allowed statuses
- Search and pagination on collection APIs
- CSV export from frontend tables
- Modal create forms for records
- Dashboard with live counts and attendance chart
- School branding/settings
- Classes and sections setup
- Student management
- Attendance management
- Fee management
- Academics and exams
- Timetable
- Communication/notices
- Staff and HR
- Library books
- Reports
- User roles
- SQLite database
- REST API under `/api/v1`
- Dummy data reset button
  - Audit logs for create/update/delete actions

## Main Files

- `index.html` - app entry page
- `styles.css` - complete responsive admin UI styling
- `app.js` - frontend interface connected to the API
- `server.py` - local web server, API server, and SQLite database setup
- `OPEN_SCHOOL_DOMAIN.bat` - one-click school domain launcher
- `OPEN_LOCALHOST.bat` - same launcher kept for compatibility
- `SETUP_DOMAIN.bat` - one-time Windows domain setup
- `CHECK_PROJECT.bat` - one-click project test before delivery
- `start_educore.py` - smart launcher with fallback ports
- `check_project.py` - automated smoke test
- `data/educore.db` - created automatically after first run
- `docs/API.md` - API endpoint summary
- `docs/SCHEMA.md` - database table summary

## API Base URL

```text
http://eduschool.test:8080/api/v1
```

If the launcher falls back to another port, use the port opened in the browser, for example `http://eduschool.test:8787/api/v1`.

Example:

```text
GET http://eduschool.test:8080/api/v1/dashboard
GET http://eduschool.test:8080/api/v1/students
POST http://eduschool.test:8080/api/v1/auth/login
```

## Production Upgrade Notes

This local MVP uses Python standard library and SQLite so it can run without installing packages. For production, migrate the proposal stack:

- Frontend: React + TypeScript + Tailwind CSS
- Backend: Node.js + Express.js
- Database: PostgreSQL
- Auth: JWT + bcrypt
- Storage: Cloudinary or S3
- Hosting: Nginx, Docker, SSL, cloud server
