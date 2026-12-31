# EduSphere school management system

EduSphere runs a school's daily work in one place: admissions, attendance, exams, fees, payroll, transport and
more. One installation can hold several schools, each with its own branches, and each of the 12 roles sees only the
records it needs.

[Features](#features) · [Roles](#roles) · [Run it](#run-it-on-your-computer) · [Settings](#settings) ·
[Deploy](#deploy-to-render) · [Maintenance](#maintenance) · [Tests](#tests)

## Features

There are 56 modules in 8 areas:

| Area | Covers |
| --- | --- |
| Administration | Dashboard, school profile, users and roles, academic years and terms, branches |
| Student management | Admissions, student profiles, attendance, promotion and transfer, ID cards and certificates |
| Academic management | Classes, subjects, timetables, homework, online learning, exams, report cards |
| Staff management | Staff profiles, attendance, leave, payroll |
| Finance management | Fees, online payments, income and expenses, accounting |
| School operations | Library, transport and GPS tracking, hostel, inventory, visitors |
| Communication and portals | Parent, student and teacher portals, notifications, events and announcements |
| Authentication and security | Sign-in, registration, permissions, password recovery, sessions, activity logs, account lockout, encrypted backups |

### For parents

- Ask for a child's leave
- Book a meeting with a teacher
- Sign consent forms
- Send complaints and suggestions, and follow the reply
- Keep allergies, medicines and emergency contacts up to date
- Message teachers
- Get an alert when a child is marked absent

### For teachers

- Message one person or a whole class
- Approve student leave, which then fills in attendance
- Offer meeting times to parents
- Plan lessons and follow syllabus progress
- Run timed quizzes that mark themselves
- Build and print exam papers from a question bank
- Answer students' questions
- Record behavior notes and award badges
- See students with low attendance or marks
- Cover lessons for an absent teacher. Administrators choose a free teacher under **Timetables > Cover**
- Write report card remarks
- Reuse homework for another class

### For students

- Take timed quizzes
- Ask a teacher a question
- See homework, exams and personal tasks in one planner, with reminders
- Follow progress across exams
- Earn badges
- Reserve library books
- Join clubs and sign up for events
- Show a digital ID with a QR code that staff can check
- Request certificates and track them

### Good to know

- Reminders show only inside the app. There are no phone notifications.
- Students see the right quiz answers only after the quiz closes.
- Administrators can't read private messages unless they are given permission.

### Languages and demo

The interface is available in English, Hindi and Gujarati. To look around without an account, open `/demo`: a
fictional school that runs only in the browser and never reads or changes the database.

## Roles

Super administrator, school administrator, principal, vice principal, accountant, teacher, receptionist, librarian,
transport manager, hostel warden, parent and student.

Parents, students and teachers can also register themselves with the school code. A parent first chooses their child's
grade and enters the student ID (the admission number). Both must match an active student before they can continue.
The school then checks each request under **Registration and activation**, where the child is already filled in.

Super administrators, school administrators and principals add people under **Users and roles**. They choose a role first,
and the form then asks for what that role needs: a student's section, a parent's child, or a staff member's employee
number and position. The account and the record are made together. A principal can't add principals or administrators.

Each role has default permissions in `backend/app/core/modules.py`. Everyone signs in with a username or email and a password.
An email address shared by several active accounts can't be used to sign in, so those people use their usernames.
Administrators also enter an emailed code once [email is set up](#optional-services).

## How it is built

The API uses FastAPI, SQLAlchemy and PostgreSQL. The interface uses React, TypeScript, Vite and Tailwind CSS. In
production, one web service serves both.

| Folder | What is in it |
| --- | --- |
| `backend/app/features` | One folder per feature, such as `library`, `fees` or `quizzes` |
| `backend/app/core` | What every feature uses: settings, database, security, the 56 modules with their default permissions (`modules.py`), and which records each role can reach (`scope.py`) |
| `backend/app/records` | List, create, edit, delete, approve, import and export for every table |
| `backend/app/models.py`, `routes.py` | Every table and every group of requests, collected from the features |
| `frontend/src/features` | The screens, one folder per feature. `dashboard` has one file per role, and `panels.tsx` says which screens each module adds |
| `frontend/src/app`, `components/ui`, `lib` | Shared building blocks: page frame, forms, tables, charts and helpers. Forms and tables are generated from `/api/meta` |
| `frontend/src/demo` | The browser-only school shown at `/demo` |
| `frontend/src/i18n` | Hindi and Gujarati translations |
| `backend/migrations` | Database migrations (Alembic) |
| `backend/tests` | API tests |

A backend feature folder has up to three kinds of file. `models.py` holds its tables, `resources.py` the lists it shows
and the rules checked before saving, and the rest (usually `routes.py`) its own requests.

To add a field, edit the feature's `models.py` and create a migration. The form, table, import and export pick it up.

To add a feature, make its folder, then list its tables in `backend/app/models.py`, its lists in
`backend/app/records/registry.py` and its requests in `backend/app/routes.py`.

## Run it on your computer

You need Python 3.14 or later, Node 22.12 or later, and a PostgreSQL database.

First copy the example settings, then fill in `DATABASE_URL` and `JWT_SECRET` in `.env`. Skip this if you already have a
`.env`, because copying replaces it:

```powershell
Copy-Item .env.example .env
```

Then, from the project folder, install, build and start it:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r backend\requirements-dev.txt
cd frontend; npm install; npm run build; cd ..\backend
..\.venv\Scripts\alembic upgrade head
..\.venv\Scripts\python -m app.cli init --school "Your School" --code MYSCHOOL
..\.venv\Scripts\python -m uvicorn app.main:app --port 8010
```

`alembic upgrade head` changes whichever database `DATABASE_URL` points to. If that is the live one, make a backup first.

After pulling an update, run the `pip install`, `npm install`, `npm run build` and `alembic upgrade head` steps again.

Open http://localhost:8010. The API reference is at
`/api/docs`. While changing the interface, also run `npm run dev` in `frontend` and open http://localhost:5173.

`init` prints a password for `superadmin` and `schooladmin` once, so save them.

## Settings

Settings are read from `.env` in the project folder, or from environment variables. Never commit `.env`.

| Setting | Required | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `JWT_SECRET` | Yes | Signs sessions. Create one with `python -c "import secrets; print(secrets.token_hex(32))"` |
| `School_API_Key` | For GPS | Key that bus trackers send |
| `FRONTEND_URL` | No | Address of the development interface. Default: `http://localhost:5173` |
| `PUBLIC_URL` | No | Public address, when using a custom domain |
| `BACKUP_KEY` | No | Encrypts backups. Default: `JWT_SECRET` |
| `SESSION_HOURS` | No | How long a sign-in lasts. Default: 12 |
| `ADMIN_LOGIN_CODES` | No | Emails administrators a sign-in code once email is set up. Default: `true` |

Email, SMS, WhatsApp and online payments have their own settings under [Optional services](#optional-services).

## Deploy to Render

1. Push this folder to a GitHub repository. `.env` is ignored, so your secrets stay out of it.
2. In Render, choose **New > Blueprint** and select the repository. Render reads `render.yaml`.
3. Enter the values it asks for, copied from `.env`:
   - `DATABASE_URL`: the **internal** URL (`INTERNAL_DATABASE_URL`)
   - `JWT_SECRET`
   - `SCHOOL_API_KEY`: the value of `School_API_Key`
4. Migrations run each time the service starts. Before deploying an update to a live school,
   [make a backup](#maintenance).

If you use a custom domain, set `PUBLIC_URL` to it (for example `https://school.example.com`) so password links use it.

## Optional services

| Feature | Settings |
| --- | --- |
| Email: reset links, sign-in codes, checks, alerts | `RESEND_API_KEY`, `EMAIL_FROM` |
| SMS and WhatsApp | `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_SMS_FROM`, `TWILIO_WHATSAPP_FROM` |
| Online fee payments | `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` |

When a child is marked absent today, parents always get a message inside EduSphere. Once email is set up, those with a
confirmed email address also get an email.

**Forgot password?** emails a link to accounts that have the address. Other addresses get a warning that they aren't registered,
and 10 of those in an hour from one place pause it. People without an email, or everyone until email is set up, are told to contact their higher authority: an administrator sets a new password or creates a password link under **Users and roles**. A super administrator who is locked out uses
`python -m app.cli recover USERNAME`.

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
