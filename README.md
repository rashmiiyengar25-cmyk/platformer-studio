# Platformer Studio

A small Flask app for a classroom activity: students read a brief about
**Hero's Climb** (the Scratch/.sb3 platformer built earlier in this
project — its sprites, mechanics, and exact physics values), then work
in two tracks against it:

1. **Test Ledger** — write structured test cases (module, title, type,
   priority, preconditions, steps, test data, expected result, status).
2. **Requirements Doc** — write a one-time project overview plus a
   ledger of individual requirement statements (type, MoSCoW priority,
   acceptance criteria), exportable as a formatted requirements document.

Each student gets their own workspace (no login/password — just a
name), and an instructor passcode unlocks a class-wide overview.

Features:
- Mechanics brief pulled from the actual game (movement, gravity/jump
  physics, platform collision, coin scoring, enemy patrol, goal flag)
  with hints tuned to the real numbers (gravity -1/frame, jump velocity
  14, enemy bounds ±190, etc.).
- Guided test case form, same UX pattern as a QA test ledger.
- Guided requirement form (Functional / Non-Functional / Constraint,
  MoSCoW priority, acceptance criteria).
- Optional **"Get feedback"** buttons that call the Claude API to
  critique a test case or a requirement statement.
- Field Guide tab: test design techniques + requirement-writing tips,
  each with one fully worked example.
- Export: test ledger to Markdown, requirements to a formatted
  Markdown requirements document (per student), or CSV (instructor,
  all students, both tracks).
- Instructor view at `/admin`, gated by a passcode.

## Run it locally

```bash
python3 -m venv venv
source venv/bin/activate          # venv\Scripts\activate on Windows
pip install -r requirements.txt
python run.py
```

Visit `http://localhost:5000`.

## Configuration (environment variables)

| Variable            | Purpose                                                              | Default              |
|---------------------|------------------------------------------------------------------------|-----------------------|
| `SECRET_KEY`        | Signs student session cookies. **Set a real random value in prod.**   | `dev-secret-change-me`|
| `ADMIN_PASSCODE`     | Passcode for the `/admin` instructor view.                            | `teacher123`          |
| `ANTHROPIC_API_KEY`  | Enables the "Get feedback" buttons. Without it, feedback requests show a friendly "not configured" message instead of failing. | *(unset)*             |
| `DATABASE_URL`       | Any SQLAlchemy URL. Defaults to a local SQLite file at `instance/platformer_studio.db`. Use a real database (e.g. Postgres) for anything beyond a single-server deployment. | SQLite |
| `PORT`               | Port `run.py` listens on.                                              | `5000`                |

Generate a strong `SECRET_KEY`:
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

## Hosting it so students can reach it over the internet

Any standard Flask hosting approach works. Three simple options:

### Option A — Render / Railway / Fly.io (easiest)
1. Push this folder to a GitHub repo.
2. Create a new "Web Service" from that repo on Render (or similar).
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn run:app`
5. Add the environment variables above in the dashboard.
6. Deploy — you'll get a public URL to share with students.

### Option B — Your own VPS (e.g. a small Ubuntu server)
```bash
sudo apt install python3-venv nginx
git clone <your repo> platformer_studio && cd platformer_studio
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
export SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
export ADMIN_PASSCODE=your-class-passcode
export ANTHROPIC_API_KEY=sk-ant-...     # optional
gunicorn -w 2 -b 127.0.0.1:8000 run:app
```
Then put Nginx (or Caddy) in front of it as a reverse proxy with HTTPS.

### Option C — PythonAnywhere (no server management)
Upload the folder, create a virtualenv, install `requirements.txt`, and
point a Flask WSGI app at `run:app`. Set the environment variables in
the PythonAnywhere web app config.

## Notes

- Each browser gets its own student workspace via a signed session
  cookie — there's no password, so treat the app URL itself as the
  access control (share it only with your class, e.g. via your LMS).
- For a real classroom deployment behind HTTPS, also set
  `SESSION_COOKIE_SECURE = True` in `config.py`.
- To point this lab at a different application, edit `MODULES` (and
  `GAME_NAME`/`GAME_TAGLINE`) in `app/data.py` — everything else
  (forms, hints, AI feedback prompts, exports) reads from that list.
