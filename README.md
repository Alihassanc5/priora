# Priora

AI-powered task prioritization from Gmail and Slack. Priora ingests messages, scores them with configurable rules and global OpenRouter AI (with smart noise filtering), and surfaces actionable tasks via a PWA dashboard with web push notifications.

## Features

- **Multi-user** — each user connects their own Gmail and Slack
- **Priority rules** — boost signals from specific senders, mentions, DMs, channels, keywords
- **AI triage** — filters casual noise ("how are you", thanks, FYI) even when mention rules match
- **Global OpenRouter** — one API key and model for the whole app (env config)
- **PWA + web push** — installable app with VAPID push notifications
- **Reminders** — web push notifications via Celery Beat

## Stack

| Layer | Tech |
|-------|------|
| Backend | Django 5, DRF, Celery, Redis, PostgreSQL |
| Frontend | React, Vite, Tailwind, vite-plugin-pwa |
| AI | OpenRouter (global) |
| Push | pywebpush + VAPID |

## Quick start (Docker)

1. Copy environment file:

```bash
cp .env.example .env
```

2. Generate secrets and add to `.env`:

```bash
# Fernet key for OAuth token encryption
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# VAPID keys for web push
npx web-push generate-vapid-keys
```

3. Fill in OAuth and OpenRouter credentials in `.env` (see setup sections below).

4. Start all services:

```bash
make upd        # detached
# or
make up         # foreground
```

5. Open the app:

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- Django admin: http://localhost:8000/admin

### Makefile commands

```bash
make help              # list all commands
make upd               # start stack (detached)
make down              # stop containers
make logs              # tail logs
make shell             # Django shell
make bash              # bash in web container
make migrate           # run migrations
make createsuperuser   # create admin user
make secrets           # print key generation hints
```

## Local development (without Docker)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export SECRET_KEY=dev-secret
export DEBUG=True
export DATABASE_URL=sqlite:///db.sqlite3
export REDIS_URL=redis://localhost:6379/0
export FERNET_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

python manage.py migrate
python manage.py runserver
```

In separate terminals:

```bash
celery -A config worker -l info
celery -A config beat -l info
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Set `VITE_API_URL=http://localhost:8000` if needed.

## Environment variables

See [`.env.example`](.env.example) for the full list. Key variables:

| Variable | Description |
|----------|-------------|
| `OPENROUTER_API_KEY` | Global OpenRouter API key |
| `OPENROUTER_MODEL` | Model slug, e.g. `openai/gpt-4o-mini` |
| `PRIORITY_THRESHOLD` | Min score (0–100) to appear in inbox (default: 35) |
| `FERNET_KEY` | Encrypts OAuth tokens at rest |
| `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY` | Web push keys |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | Gmail OAuth |
| `SLACK_CLIENT_ID` / `SLACK_CLIENT_SECRET` / `SLACK_SIGNING_SECRET` | Slack OAuth + Events |

## External setup

### Google Cloud (Gmail)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project and enable **Gmail API**
3. Create **OAuth 2.0 Client ID** (Web application)
4. Authorized redirect URI: `http://localhost:8000/api/integrations/google/callback/`
5. Copy Client ID and Secret to `.env`

### Slack App

Priora reads Slack via **user OAuth + polling** (like Gmail). No bot token is required.

1. Create an app at [api.slack.com/apps](https://api.slack.com/apps) — choose **From scratch**
2. **OAuth & Permissions** — add **User Token Scopes** only:
   - `channels:read`, `groups:read`, `im:read`, `mpim:read`
   - `channels:history`, `groups:history`, `im:history`, `mpim:history`, `users:read`
3. **Redirect URL**: `http://localhost:8000/api/integrations/slack/callback/`
4. Copy Client ID, Client Secret, and Signing Secret to `.env`
5. **Install / Reinstall** the app to your workspace after changing scopes

**After updating scopes:** disconnect Slack in Priora → Connect Slack again → approve the new user permissions.

Event Subscriptions (ngrok webhook) are **optional** — polling handles message ingestion. You can disable Event Subscriptions if you only use polling.

To switch Slack workspaces: disconnect in Priora → Connect Slack again → pick the new workspace.

### OpenRouter

1. Sign up at [openrouter.ai](https://openrouter.ai/)
2. Create an API key
3. Set `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` in `.env`

### VAPID (Web Push)

```bash
npx web-push generate-vapid-keys
```

Add the public and private keys to `.env`. Set `VAPID_CONTACT_EMAIL=mailto:you@example.com`.

## Background tasks (Celery)

| Task | Schedule | Purpose |
|------|----------|---------|
| `sync_all_gmail_accounts` | Every 10 min | Gmail sync for all connected users |
| `sync_all_slack_accounts` | Every 10 min | Slack sync for all connected users |
| `activate_snoozed_tasks` | Every 5 min | Un-snooze expired tasks |
| `send_reminders` | Every 1 hour | Web push reminders |
| `send_daily_digests` | Every 1 hour | Daily digest via web push |

On-demand: **Sync Gmail** / **Sync Slack** buttons, rule changes (re-score).

## API overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register/` | Register |
| POST | `/api/auth/login/` | Login (email + password → JWT) |
| GET | `/api/tasks/` | Priority inbox |
| POST | `/api/tasks/sync/gmail/` | Trigger Gmail sync |
| POST | `/api/tasks/sync/slack/` | Trigger Slack sync |
| GET/POST | `/api/rules/` | Priority rules CRUD |
| GET | `/api/integrations/google/connect/` | Get Gmail OAuth URL |
| GET | `/api/integrations/slack/connect/` | Get Slack OAuth URL |
| POST | `/api/notifications/push/subscribe/` | Register push subscription |

## How prioritization works

1. **Rules** — user-defined signals (mention +40, boss email +30, etc.), capped at 60
2. **AI triage** — OpenRouter decides if message is actionable; filters greetings and social noise
3. **Final score** — `rule_score + ai_score` (max 100); must be ≥ `PRIORITY_THRESHOLD` (35) for inbox
4. **Push** — immediate notification when score ≥ 70

**Task statuses:** `pending` (inbox), `filtered` (hidden — noise or below threshold), `done`, `snoozed`, `dismissed`

## Project structure

```
priora/
├── README.md
├── Makefile
├── docker-compose.yml
├── .env.example
├── backend/           # Django API + Celery
└── frontend/          # React PWA
```

## License

MIT
