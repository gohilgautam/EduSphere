# EduSphere school management system

FastAPI and PostgreSQL behind a React and TypeScript interface. It covers 44 of the 45 modules and all 12 roles in
the proposal. Everyone signs in with a username and password; two-factor sign-in was removed. One Render
web service serves both the API and the interface.

| Folder | What is in it |
| --- | --- |
| `backend/app/models.py` | Tables. All of them live in the `campusly` Postgres schema. |
| `backend/app/access.py` | The 44 modules, default permissions, and which records each role can reach |
| `backend/app/resources.py` | Which tables each module shows, and the rules checked before saving |
| `backend/app/crud.py` | List, create, edit, delete, approve, import and export for every table |
| `backend/app/ops.py` | Workflows such as marks, payroll, billing and attendance |
| `backend/app/auth.py` | Sign-in, registration, recovery and sessions |
| `frontend/src` | The EduSphere interface: React, Tailwind CSS, shadcn/ui, Three.js and Recharts. Forms and tables are generated from `/api/meta`; `pages/Dashboards.tsx` has one dashboard per role. `/demo` opens a fictional school that runs only in the browser (`src/demo`); it never reads or changes the database. |

To add a field, edit `models.py` and create a migration. The form, table, import and export pick it up.

## Run it on your computer

You need Python 3.14 or later and Node 22 or later. Settings come from `.env`; `.env.example` lists them all.

```powershell
python -m venv .venv
.venv\Scripts\pip install -r backend\requirements-dev.txt
cd frontend; npm install; npm run build; cd ..\backend
..\.venv\Scripts\alembic upgrade head
..\.venv\Scripts\python -m app.cli init --school "Your School" --code MYSCHOOL
..\.venv\Scripts\python -m uvicorn app.main:app --port 8010
```

Open http://localhost:8010. The API reference is at
`/api/docs`. While changing the interface, also run `npm run dev` in `frontend` and open http://localhost:5173.

`init` prints a password for `superadmin` and `schooladmin` once.

## Deploy to Render

1. Push this folder to a GitHub repository. `.env` is ignored, so your secrets stay out of it.
2. In Render, choose **New > Blueprint** and select the repository. Render reads `render.yaml`.
3. Enter the values it asks for, copied from `.env`:
   - `DATABASE_URL`: the **internal** URL (`INTERNAL_DATABASE_URL`)
   - `JWT_SECRET`
   - `SCHOOL_API_KEY`: the value of `School_API_Key`
4. Migrations run each time the service starts.

If you use a custom domain, set `PUBLIC_URL` to it (for example `https://school.example.com`) so password links use it.

## Optional services

| Feature | Settings |
| --- | --- |
| Email: reset links, checks, alerts | `RESEND_API_KEY`, `EMAIL_FROM` |
| SMS and WhatsApp | `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_SMS_FROM`, `TWILIO_WHATSAPP_FROM` |
| Online fee payments | `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` |

Until email is set up, an administrator creates
password links under **Users and roles**.

Once email is set up, super and school administrators who have an email address also enter a 6-digit code from
their inbox when they sign in. If email stops working and they can't get in, set `ADMIN_LOGIN_CODES=false` and
restart the service.

Bus trackers report positions like this, with `School_API_Key` as the key:

```
POST /api/gps/positions
X-API-Key: <School_API_Key>
{"school_code": "MYSCHOOL", "registration_no": "KA01AB1234", "latitude": 12.97, "longitude": 77.59, "speed_kmh": 30}
```

## Maintenance

Run these from `backend`, with the virtual environment's Python:

```
python -m app.cli backup                 # save an encrypted backup
python -m app.cli backup-test FILE       # check that it restores, without changing live data
python -m app.cli restore FILE --yes     # replace ALL data with the backup
python -m app.cli recover USERNAME       # lost password: unlocks the account and prints a password link
python -m app.cli demo                   # add a separate demo school with sample data and one account per role
```

Backups are encrypted with `BACKUP_KEY`, or `JWT_SECRET` when that is empty. Keep the key somewhere safe: without it a
backup can't be opened. Render generates its own `BACKUP_KEY`, so copy it into `.env` to open those backups locally.
To run backups on a schedule, run the first command from Windows Task Scheduler or a Render cron job that stores the
file elsewhere.

All demo accounts share one password. Don't add the demo school to a live site.

## Tests

The tests create and delete their own database on a local Postgres server. They refuse to run against Render.

```powershell
cd backend
$env:TEST_DATABASE_URL = "postgresql://postgres:password@localhost/postgres"
..\.venv\Scripts\python -m pytest
```
