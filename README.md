# NEURIX Social

> **Connect. Share. Discover.**
> Creator & Owner: **MALIK HAFEEZ**

A complete, working social networking platform built with **Django**, **Django REST
Framework**, **PostgreSQL**, **Django Channels** and **Redis** — with a premium
glassmorphism UI in deep black and royal purple, and a buildable Android app.

This is a real, runnable application. Every button performs its action, every form
validates and saves, and every feature is wired to the database. It ships with an
automated end-to-end test suite (**104 checks**) that exercises the whole platform.

---

## Table of contents

1. [What's included](#1-whats-included)
2. [Quick start (5 minutes)](#2-quick-start-5-minutes)
3. [Windows setup](#3-windows-setup)
4. [VS Code setup](#4-vs-code-setup)
5. [Creating the owner account](#5-creating-the-owner-account)
6. [Running the test suite](#6-running-the-test-suite)
7. [Project structure](#7-project-structure)
8. [Database architecture](#8-database-architecture)
9. [Feature map](#9-feature-map)
10. [REST API](#10-rest-api)
11. [Real-time (WebSockets)](#11-real-time-websockets)
12. [Security](#12-security)
13. [Deployment (Render)](#13-deployment-render)
14. [Android app](#14-android-app)
15. [Troubleshooting](#15-troubleshooting)

---

## 1. What's included

| Area | Delivered |
|---|---|
| **Auth** | Register, login (username *or* email), logout, email verification, password reset, secure hashing, account deletion |
| **Profiles** | Avatar, cover, display name, bio, location, website, public/private accounts, edit profile |
| **Feed** | Text / photo / video / multi-photo / shared posts, 6 reaction types, comments + replies, edit, delete, save, report, hashtags, privacy per post, recent/popular sorting, infinite scroll |
| **Social graph** | Friend requests (send/accept/reject/cancel), remove friends, follow/unfollow, followers/following lists, suggestions, block/unblock, global search |
| **Messaging** | 1:1 + group conversations, real-time over WebSockets, typing indicators, read receipts, online status, edit/delete, replies, attachments, search, unread counts |
| **Stories** | Image/video, 24-hour expiry, viewer, reactions, viewer list, privacy |
| **Notifications** | Real-time push, 12 types, unread badges, per-type preferences |
| **Groups** | Public/private, join/leave, posts, members, roles, rules, moderation |
| **Pages** | Create, cover, posts, follow, admins, insights |
| **Reels** | Vertical short-video feed with reactions |
| **Admin** | Stats dashboard, user management, post moderation, reports queue, group/page management, protected owner role |
| **API** | Full DRF REST API with throttling and pagination |
| **Android** | Buildable WebView app, structured for a native migration |

---

## 2. Quick start (5 minutes)

### Prerequisites

- **Python 3.11+** — <https://www.python.org/downloads/>
- **Git** (optional)
- **Redis** — *optional* for local dev (in-memory channels are used if absent)
- **PostgreSQL** — *optional* for local dev (SQLite is used if absent)

### Steps

```bash
# 1. Enter the project
cd neurix_social

# 2. Create and activate a virtual environment
python -m venv .venv

# macOS / Linux
source .venv/bin/activate
# Windows (PowerShell)
# .venv\Scripts\Activate.ps1
# Windows (CMD)
# .venv\Scripts\activate.bat

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your environment file
cp .env.example .env          # macOS / Linux
# copy .env.example .env      # Windows

# 5. Apply database migrations
python manage.py migrate

# 6. Create the platform owner (MALIK HAFEEZ)
python manage.py create_owner --username malikhafeez --email owner@neurix.social --password "ChangeMe!2026"

# 7. Run the server
python manage.py runserver
```

Open **<http://127.0.0.1:8000/>** — you'll land on the NEURIX landing page.

Sign in with the owner account you just created, then visit
**<http://127.0.0.1:8000/dashboard/>** for the admin dashboard.

> **Note on real-time:** with no `REDIS_URL` set, Django Channels uses an
> in-memory layer. That works perfectly for a single `runserver` process. For
> multiple workers or production, set `REDIS_URL` (see §13).

### Optional: use PostgreSQL locally

```bash
createdb neurix
# then in .env:
DATABASE_URL=postgres://postgres:postgres@localhost:5432/neurix
python manage.py migrate
```

### Optional: use Redis locally

```bash
redis-server            # or: docker run -p 6379:6379 redis
# then in .env:
REDIS_URL=redis://localhost:6379/0
```

---

## 3. Windows setup

### Install Python

1. Download Python 3.11+ from <https://www.python.org/downloads/windows/>.
2. **Tick "Add python.exe to PATH"** on the first installer screen.
3. Verify in a new terminal:

```powershell
python --version
pip --version
```

### Create the project environment (PowerShell)

```powershell
cd neurix_social
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script, run once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

### Install and run

```powershell
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py create_owner --username malikhafeez --email owner@neurix.social --password "ChangeMe!2026"
python manage.py runserver
```

### Windows + PostgreSQL (optional)

1. Install PostgreSQL from <https://www.postgresql.org/download/windows/>.
2. Create a database with **pgAdmin** or:

```powershell
& "C:\Program Files\PostgreSQL\16\bin\createdb.exe" -U postgres neurix
```

3. In `.env`:

```
DATABASE_URL=postgres://postgres:YOURPASSWORD@localhost:5432/neurix
```

### Windows + Redis (optional)

Redis has no official Windows build. Use **Memurai** (<https://www.memurai.com/>)
or Docker Desktop:

```powershell
docker run -d -p 6379:6379 --name neurix-redis redis
```

Then set `REDIS_URL=redis://localhost:6379/0` in `.env`.

---

## 4. VS Code setup

1. Install **VS Code** — <https://code.visualstudio.com/>
2. Install these extensions:
   - **Python** (Microsoft)
   - **Pylance**
   - **Django** (Baton)
   - **SQLite Viewer** (optional, to inspect `db.sqlite3`)
3. Open the `neurix_social` folder: **File → Open Folder**.
4. Select the interpreter: `Ctrl+Shift+P` → **Python: Select Interpreter** →
   choose `.venv`.
5. Open a terminal in VS Code (`` Ctrl+` ``) and run the quick-start commands.

### Recommended `.vscode/launch.json`

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "NEURIX: runserver",
      "type": "debugpy",
      "request": "launch",
      "program": "${workspaceFolder}/manage.py",
      "args": ["runserver"],
      "django": true,
      "justMyCode": true
    }
  ]
}
```

Press **F5** to start the server with breakpoints enabled.

### Recommended `.vscode/settings.json`

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/.venv/bin/python",
  "files.exclude": { "**/__pycache__": true, "**/*.pyc": true },
  "emmet.includeLanguages": { "django-html": "html" },
  "files.associations": { "**/templates/**/*.html": "django-html" }
}
```

---

## 5. Creating the owner account

The **owner role is protected**: it can only be created by the management command
or by a superuser in the Django admin. It can **never** be granted through a
public form, a profile edit, or the REST API.

```bash
python manage.py create_owner \
  --username malikhafeez \
  --email owner@neurix.social \
  --password "ChangeMe!2026" \
  --display-name "Malik Hafeez"
```

The command is idempotent — run it again to promote an existing account.

**Model-level guard:** `User.save()` forces `is_superuser = True` and
`is_staff = True` whenever `is_owner` is set, so an owner can never exist without
full privileges. The dashboard refuses to suspend or demote the owner, and only
the owner can grant or revoke staff.

---

## 6. Running the test suite

The project ships with a real end-to-end suite that drives the app through
Django's test client against a throwaway database.

```bash
python smoke_test.py
```

Expected output ends with:

```
PASSED: 104   FAILED: 0
ALL CHECKS PASSED
```

It covers: registration, duplicate-email rejection, login by email, bad-password
rejection, post creation, hashtag extraction, reactions (including toggle-off),
comments, replies, save/unsave, sharing, reporting, notification generation,
private-post enforcement, friend requests, follows, blocks, direct messaging,
read receipts, message edit/delete, non-participant access denial, stories with
24-hour expiry, story views and reactions, groups (join, post, non-member denial),
pages (follow, admin-only posting), search, admin dashboard access control, owner
protection, staff-grant rules, the REST API, anonymous access, profile editing,
privacy toggling, CSRF enforcement, and rendering of all 27 pages.

Also run Django's own checks:

```bash
python manage.py check --deploy
```

---

## 7. Project structure

```
neurix_social/
├── manage.py
├── requirements.txt
├── .env.example
├── render.yaml              # Render blueprint (web + Postgres + Redis)
├── build.sh                 # Render build script
├── Procfile
├── smoke_test.py            # 104-check end-to-end suite
├── neurix/                  # Project config
│   ├── settings.py          # Env-driven, secure defaults
│   ├── urls.py
│   ├── asgi.py              # HTTP + WebSocket routing
│   └── wsgi.py
├── accounts/                # Users, profiles, auth, follows, blocks
│   ├── models.py            # User, Profile, Follow, Block, EmailVerificationToken
│   ├── forms.py             # RegisterForm, LoginForm, ProfileForm
│   ├── views.py             # Auth flows, profile, settings, deletion
│   ├── middleware.py        # LastSeen (online status)
│   ├── signals.py           # Auto-create profile
│   └── management/commands/create_owner.py
├── feed/                    # Posts, media, comments, reactions, hashtags
│   ├── models.py            # Post, PostMedia, Comment, Reaction, SavedPost, Report, Hashtag
│   ├── views.py             # Feed, explore, create, react, comment, share, report
│   └── forms.py
├── social/                  # Friends, follows, blocks, search
│   ├── models.py            # FriendRequest, Friendship (undirected, normalized)
│   └── views.py
├── messaging/               # Real-time chat
│   ├── models.py            # Conversation, Message
│   ├── consumers.py         # ChatConsumer (typing, presence, read receipts)
│   ├── routing.py
│   └── context_processors.py
├── stories/                 # 24-hour stories
│   ├── models.py            # Story, StoryView, StoryReaction
│   └── views.py
├── notifications/           # Real-time notifications
│   ├── models.py            # Notification, NotificationPreference
│   ├── utils.py             # notify() — creates + pushes over WebSocket
│   ├── consumers.py
│   └── routing.py
├── communities/             # Groups and Pages
│   ├── models.py            # Group, GroupMembership, GroupPost, Page, PageFollower, PageAdmin, PagePost
│   └── views.py
├── dashboard/               # Admin dashboard (staff/owner only)
│   └── views.py
├── api/                     # Django REST Framework
│   ├── serializers.py
│   ├── views.py             # ViewSets + health + me
│   └── urls.py
├── templates/               # 40+ templates, all extending base.html
│   ├── base.html            # Nav, mobile nav, alerts, theme toggle
│   ├── partials/_post_card.html
│   ├── accounts/ feed/ social/ messaging/ stories/
│   ├── notifications/ communities/ dashboard/
├── static/
│   ├── css/neurix.css       # Full design system (~560 lines)
│   ├── js/neurix.js         # Reactions, chat, infinite scroll, theme, toasts
│   └── img/                 # favicon, default avatar, default cover
├── media/                   # User uploads (gitignored)
└── android/                 # Buildable Android WebView app
```

---

## 8. Database architecture

All models use proper foreign keys, indexes, unique constraints and migrations.

| Model | Key relationships |
|---|---|
| `User` | Custom `AbstractUser`; `email` unique; `is_owner` protected |
| `Profile` | OneToOne → User; avatar, cover, bio, `is_private` |
| `Follow` | follower → User, following → User; unique pair |
| `Block` | blocker → User, blocked → User; unique pair |
| `EmailVerificationToken` | FK → User; UUID token, 3-day validity |
| `Post` | FK → User; self-FK `shared_from`; M2M `hashtags`; soft delete |
| `PostMedia` | FK → Post; image/video, ordered |
| `Comment` | FK → Post, FK → User, self-FK `parent` (replies) |
| `Reaction` | FK → Post, FK → User; unique (post, user); 6 kinds |
| `SavedPost` | FK → Post, FK → User; unique pair |
| `Report` | FK → reporter, optional post/comment/reported_user; status workflow |
| `Hashtag` | M2M with Post; auto-extracted from content |
| `FriendRequest` | sender/receiver FKs; unique pair; status workflow |
| `Friendship` | `user_low`/`user_high` normalized undirected pair; unique |
| `Conversation` | M2M participants; direct/group; `updated_at` indexed |
| `Message` | FK → Conversation, FK → User; M2M `read_by`; self-FK `reply_to` |
| `Story` | FK → User; `expires_at` indexed; privacy |
| `StoryView` | FK → Story, FK → User; unique pair |
| `StoryReaction` | FK → Story, FK → User; unique pair |
| `Notification` | FK → recipient, actor, post, comment, story, conversation |
| `NotificationPreference` | OneToOne → User |
| `Group` | FK → owner; unique slug; privacy |
| `GroupMembership` | FK → Group, FK → User; unique pair; role |
| `GroupPost` | FK → Group, FK → User |
| `Page` | FK → owner; unique slug |
| `PageFollower` | FK → Page, FK → User; unique pair |
| `PageAdmin` | FK → Page, FK → User; unique pair |
| `PagePost` | FK → Page, FK → User |

**Indexes** are declared on the hot paths: `Post(author, -created_at)`,
`Post(privacy, -created_at)`, `Comment(post, created_at)`,
`Message(conversation, -created_at)`, `Notification(recipient, is_read, -created_at)`,
`Story(expires_at)`, `FriendRequest(receiver, status)`.

---

## 9. Feature map

| Feature | URL | Notes |
|---|---|---|
| Landing | `/` | Public marketing page |
| Register | `/register/` | Validates unique username + email |
| Login | `/login/` | Accepts username **or** email |
| Password reset | `/password-reset/` | Full 4-step flow |
| Feed | `/feed/` | Infinite scroll, recent/popular |
| Explore | `/feed/explore/` | Ranked public posts |
| Reels | `/feed/reels/` | Vertical video feed |
| Saved | `/feed/saved/` | Your saved posts |
| Post detail | `/feed/p/<id>/` | Comments, edit, report |
| Hashtag | `/feed/tag/<name>/` | Tag feed |
| Profile | `/u/<username>/` | Privacy-aware |
| Edit profile | `/profile/edit/` | Avatar, cover, bio, privacy |
| Settings | `/settings/` | Privacy, theme, deletion |
| Friends | `/social/friends/` | Requests in/out, friends |
| Suggestions | `/social/suggestions/` | People you may know |
| Search | `/social/search/` | People, posts, tags, groups, pages |
| Messages | `/messages/` | Inbox |
| Conversation | `/messages/<id>/` | Real-time chat |
| Stories | `/stories/create/` | 24-hour expiry |
| Notifications | `/notifications/` | Real-time |
| Groups | `/communities/groups/` | List, create, detail |
| Pages | `/communities/pages/` | List, create, detail, insights |
| Admin | `/dashboard/` | Staff/owner only |
| API | `/api/` | DRF browsable API |

---

## 10. REST API

Base: `/api/` — session-authenticated, throttled (120/hr anonymous, 2000/hr user),
paginated (20/page).

| Endpoint | Method | Description |
|---|---|---|
| `/api/health/` | GET | Health check (used by Render) |
| `/api/me/` | GET | Current user |
| `/api/posts/` | GET, POST | List visible posts / create |
| `/api/posts/<id>/` | GET, PATCH, DELETE | Retrieve / edit / soft-delete |
| `/api/posts/<id>/react/` | POST | React (`{"kind": "love"}`) |
| `/api/posts/<id>/comments/` | GET, POST | List / add comments |
| `/api/users/` | GET | List users |
| `/api/users/<username>/` | GET | User detail |
| `/api/users/search/?q=` | GET | Search users |
| `/api/stories/` | GET | Active stories |
| `/api/conversations/` | GET | Your conversations |
| `/api/conversations/<id>/messages/` | GET, POST | Messages |
| `/api/groups/` | GET | Groups |
| `/api/pages/` | GET | Pages |

Example:

```bash
curl -c cookies.txt -X POST http://127.0.0.1:8000/login/ \
  -d "username=malikhafeez&password=ChangeMe!2026" \
  -H "X-CSRFToken: $(grep csrftoken cookies.txt | awk '{print $7}')"

curl -b cookies.txt http://127.0.0.1:8000/api/posts/
```

---

## 11. Real-time (WebSockets)

| Endpoint | Purpose |
|---|---|
| `ws://<host>/ws/chat/<conversation_id>/` | Chat: messages, typing, presence, read receipts |
| `ws://<host>/ws/notifications/` | Live notification push |

Both are wrapped in `AllowedHostsOriginValidator` + `AuthMiddlewareStack`, and
both **reject unauthenticated connections** and non-participants.

Chat protocol (client → server):

```json
{"action": "typing", "is_typing": true}
{"action": "read"}
```

Server → client:

```json
{"type": "message", "data": {...}}
{"type": "typing", "user_id": 2, "name": "Ayesha", "is_typing": true}
{"type": "presence", "user_id": 2, "name": "Ayesha", "online": true}
{"type": "read", "user_id": 2, "name": "Ayesha"}
```

Messages are sent over HTTP (`POST /messages/<id>/send/`) and broadcast to the
WebSocket group, so delivery is reliable even if a socket drops.

---

## 12. Security

- **CSRF** — enabled on every form and AJAX call (`X-CSRFToken` header).
- **Password hashing** — Django's PBKDF2 with 4 validators (min 8 chars).
- **Authorization** — every view checks ownership or membership; private posts,
  private accounts, private groups and conversations are enforced server-side.
- **Input validation** — all forms validate; uploads are type- and size-checked
  (25 MB posts/messages, 8 MB avatars/covers).
- **Rate limiting** — DRF throttles; Django's auth has built-in brute-force
  protections.
- **Secure uploads** — randomized UUID filenames, extension whitelist, no
  executable types.
- **Owner protection** — model-level guard + dashboard checks; never grantable
  publicly.
- **Secrets** — read from environment variables only; `.env` is gitignored.
- **HTTPS** — `SECURE_SSL_REDIRECT`, secure cookies, HSTS, and
  `SECURE_PROXY_SSL_HEADER` are all env-toggled for production.
- **Headers** — `X_FRAME_OPTIONS = SAMEORIGIN`, `SECURE_CONTENT_TYPE_NOSNIFF`.

---

## 13. Deployment (Render)

### Option A — Blueprint (one click)

1. Push this project to GitHub.
2. In Render: **New → Blueprint**, select the repo.
3. Render reads `render.yaml` and provisions:
   - a **web service** (Daphne ASGI, so WebSockets work),
   - a **PostgreSQL** database,
   - a **Redis** instance.
4. After the first deploy, open the web service **Shell** and run:

```bash
python manage.py create_owner --username malikhafeez --email owner@neurix.social --password "YourStrongPassword"
```

5. Set `DJANGO_ALLOWED_HOSTS` to your domain and `CSRF_TRUSTED_ORIGINS` to
   `https://your-app.onrender.com`.

### Option B — Manual

1. **New → Web Service**, connect the repo.
2. **Build command:** `./build.sh`
3. **Start command:** `daphne -b 0.0.0.0 -p $PORT neurix.asgi:application`
4. **Health check path:** `/api/health/`
5. Add a **PostgreSQL** database and a **Redis** instance; copy their URLs into
   `DATABASE_URL` and `REDIS_URL`.
6. Add environment variables from `.env.example`, with:

```
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<generate a long random string>
DJANGO_ALLOWED_HOSTS=your-app.onrender.com
CSRF_TRUSTED_ORIGINS=https://your-app.onrender.com
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=31536000
```

> **Why Daphne and not Gunicorn?** WebSockets (chat + notifications) need an ASGI
> server. Daphne serves both HTTP and WebSocket traffic on one port.

### Other hosts

- **Railway / Fly.io / Heroku** — same `Procfile`; add Postgres + Redis add-ons.
- **VPS (Ubuntu + Nginx)** — run Daphne behind Nginx with a WebSocket upgrade
  block:

```nginx
location / {
    proxy_pass http://127.0.0.1:8001;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

---

## 14. Android app

See **[`android/README.md`](android/README.md)** for the full guide. Short version:

1. Open the `android/` folder in Android Studio.
2. Set `BASE_URL` in `MainActivity.java` to your deployed URL.
3. **Build → Build APK(s)**.

The app is a WebView shell with pull-to-refresh, a progress bar, back-button
navigation, external-link handling, and a dark NEURIX theme. It is structured so
the REST API (`/api/`) and WebSockets (`/ws/chat/`) can power a fully native
client later without backend changes.

---

## 15. Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'daphne'` | `pip install -r requirements.txt` inside the activated venv |
| `no such table: accounts_user` | Run `python manage.py migrate` |
| Static files 404 in production | `python manage.py collectstatic --no-input` (build.sh does this) |
| WebSockets don't connect in production | Use Daphne (not Gunicorn/WSGI) and allow the `Upgrade` header in your proxy |
| Chat works locally but not with multiple workers | Set `REDIS_URL` — the in-memory layer is single-process only |
| `CSRF verification failed` on API calls | Send the `X-CSRFToken` header with the `csrftoken` cookie value |
| Emails not arriving | In dev they print to the console; set SMTP vars for real delivery |
| `DisallowedHost` | Add your domain to `DJANGO_ALLOWED_HOSTS` |
| Owner can't be created | Use `python manage.py create_owner ...` — the role is not grantable via the UI |

---

## License & attribution

**NEURIX Social** — original branding, original design, original implementation.
Creator & Owner: **MALIK HAFEEZ**.

*Connect. Share. Discover.*
