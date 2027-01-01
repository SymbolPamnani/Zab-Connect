# ZabConnect

A university-only learning and collaboration web app for SZABIST. Students, teachers and administrators share one platform for courses, assignments, recorded lectures, live classes, consultations and discussions.

The whole project uses free and open-source tools. There are no paid APIs or subscriptions.

## What it does

**Students**
- See every teacher and their subjects, then request access to a subject or book a consultation (no enrolment needed for a consultation).
- Watch published lectures, join live classes, submit work, and ask or answer questions, for the courses they are enrolled in.
- Unsubmit and change a file before the deadline. After the deadline the file is locked.
- See a calendar of deadlines, consultations and events. Get in-app notifications.
- Edit their own profile and password, and cancel their own consultations.

**Teachers**
- Create and manage their own courses, approve access requests, and see the students enrolled in each course (one course at a time).
- Upload and publish recorded lectures, create and grade assignments, and run live classes with recording.
- Set consultation hours, and approve, reject or cancel consultation requests.
- Reply to, pin, edit and delete discussion posts in their own courses.

**Administrators**
- Approve accounts, choose whether each person is a student or a teacher, and deactivate accounts.
- Read an activity log of who did what and when.
- Watch any live class as a hidden observer, and moderate any content.

## Privacy rules built into the server

- Only `@lrk.szabist.edu.pk` emails can register, and each new account needs email verification and admin approval.
- Everyone can see the teacher list, but consultation slots show only **free** or **busy**, never who booked.
- Students cannot see who else is enrolled in a course. In discussions, classmates appear as "Student".
- Teachers see only the students of their own courses.
- Files, lectures and recordings are only available to the people in that course, the teacher and the admin.
- Students must agree to recording and monitoring before joining a live class.
- These rules are enforced by the Django backend, not just hidden in the interface.

## Technology

| Part | Tool |
|---|---|
| Backend | Python, Django, Django REST Framework, JWT (SimpleJWT) |
| Database | SQLite by default, PostgreSQL when configured |
| Frontend | React, Vite, Tailwind CSS |
| Live video and recording | Self-hosted LiveKit with Egress, run with Docker |
| Tests | Django test framework, GitHub Actions |

## Project structure

```
zabconnect/
├── config/                 Django settings and URL routes
├── core/                   The whole backend application
│   ├── models.py           Database tables
│   ├── views.py            Sign-up, teachers list, consultations, discussions
│   ├── access.py           Teacher directory and course access requests
│   ├── teaching.py         Teacher courses and enrolled students
│   ├── assignments.py      Assignments, submissions, grading
│   ├── lectures.py         Recorded lectures and lecture discussion
│   ├── live.py             Live classes, recording, recording access
│   ├── calendar.py         Calendar events and notifications
│   ├── edits.py            Edit and delete questions and replies
│   ├── more.py             Consultation hours, cancelling, profile, admin tools
│   ├── tests.py            Automated tests
│   └── management/commands/seed_demo.py   Demo data
├── frontend/               The website (React)
│   ├── public/logo.jpg     SZABIST logo
│   └── src/                One file per area (panels, lectures, assignments, ...)
├── docker-compose.yml      Video server (LiveKit, Redis, Egress)
├── livekit.yaml            Video server settings
├── recordings/             Where live class recordings are saved
├── requirements.txt        Python packages
└── manage.py
```

## Run it on Windows

You need Python 3.11 or newer, Node.js (LTS), and optionally Docker Desktop for live classes.

**1. Backend.** In the project folder:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

The admin account created by `createsuperuser` is the administrator of the website. Leave this terminal running.

**2. Website.** In a second terminal:

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The backend API is at http://127.0.0.1:8000, and Django's own admin panel is at http://127.0.0.1:8000/admin/.

**3. Live classes (optional).** With Docker Desktop running, in the project folder:

```
docker compose up -d
```

Recordings are saved in the `recordings` folder. The first run downloads large images.

## Demo data

`seed_demo` adds fictional sample data. All demo accounts use the password `Demo@12345`.

| Role | Email | Teaches or class |
|---|---|---|
| Teacher | `muqtadir@lrk.szabist.edu.pk` | Artificial Intelligence, consultation hours Monday |
| Teacher | `aakash@lrk.szabist.edu.pk` | Computer Networks, Tuesday |
| Teacher | `demo.sana@lrk.szabist.edu.pk` | Software Engineering, Wednesday |
| Teacher | `demo.mubeen@lrk.szabist.edu.pk` | COAL Lab, Thursday |
| Student | `2312184@lrk.szabist.edu.pk` | BSCS7 B |
| Student | `2312152@lrk.szabist.edu.pk` | BSCS7 B |
| Admin | `symbolrani@lrk.szabist.edu.pk` | All Departments |

Consultation hours are set according to the teachers need.

```
python manage.py seed_demo --remove
```

## Tests

```
python manage.py test core
```

The tests use their own temporary database and never touch your real data. GitHub Actions runs them on every push, together with a frontend build.

## Configuration

Set these as environment variables. The defaults are for local development only.

| Variable | Purpose | Default |
|---|---|---|
| `UNIVERSITY_DOMAIN` | Allowed email domain | `lrk.szabist.edu.pk` |
| `SECRET_KEY` | Django secret key | development key, change for deployment |
| `DEBUG` | Set `0` in deployment | `1` |
| `ALLOWED_HOSTS` | Comma-separated host names | `localhost,127.0.0.1` |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` | Use PostgreSQL instead of SQLite | not set |
| `LIVEKIT_URL`, `LIVEKIT_HTTP_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | Video server connection | local development values |

Verification emails are printed in the backend terminal during development.

## Main API routes

All routes are under `/api/` and need a JWT token except register, verify and login.

| Area | Routes |
|---|---|
| Accounts | `register/`, `verify/<token>/`, `login/`, `refresh/`, `me/`, `profile/` |
| Teachers and access | `teachers/`, `courses/<id>/request-access/`, `access-requests/` |
| Courses | `courses/`, `my-courses/`, `courses/<id>/discussion/` |
| Consultations | `teachers/<id>/slots/`, `consultations/`, `availability/` |
| Assignments | `assignments/`, `assignments/<id>/submit/`, `submissions/<id>/...` |
| Lectures | `lectures/`, `lectures/<id>/comments/`, `stream/<token>/` |
| Live classes | `meetings/`, `meetings/<id>/join/`, `meetings/<id>/record/`, `recordings/<id>/file/` |
| Other | `calendar/`, `notifications/`, `admin/users/`, `admin/activity/` |

## Status and roadmap

Working and tested by the automated tests: accounts, teacher directory, access requests, consultations and hours, courses, assignments, recorded lectures, discussions, calendar, notifications, profile and admin tools.

Live classes and recording are built but need Docker, and have only been tested at the server level so far.

Not built yet: automatic lecture transcription, transcript translation, scheduled deadline reminders, and the optional message chat outside live classes.

## Author

Built by Symbol Rani, SZABIST, as a personal project for learning purpose.
