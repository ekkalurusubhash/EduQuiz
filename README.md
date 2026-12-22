# EduQuiz — Educational Quiz App

A monorepo for a classroom quiz application for Classes 1–10. The API is built with FastAPI, SQLAlchemy, and SQLite by default; the client is a standalone, zoneless Angular application styled with Tailwind CSS and custom responsive UI.

GitHub Pages: [https://ekkalurusubhash.github.io/EduQuiz/](https://ekkalurusubhash.github.io/EduQuiz/)

## Requirements

- Python 3.11 or newer
- Node.js 22.22.3+, 24.15.0+, or 26+ and npm (Angular 22 supported versions)

## Run locally (Windows PowerShell)

### Backend

```powershell
cd backend
Copy-Item .env.example .env
# Edit .env and set SECRET_KEY to a long, random value before deployment.
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive API documentation is at `http://127.0.0.1:8000/docs`. On startup, the app creates the SQLite database and seeds the admin account, a shared Class 5 demo student, 10 classes, CBSE subject metadata, and the Tables, Alphabets, Fruits Names, and Flowers Names learning categories. It does not seed static quiz questions; register a student through the app or use the demo sign-in.

Every quiz start generates at least 10 fresh questions through Gemini's Interactions API. Active questions and answer keys are held only in the backend's UUID-keyed in-memory session store and expire after `QUIZ_SESSION_TTL_MINUTES` (60 by default). No attempt row or question-bank entry is written until submission; submit grades the answers and saves a complete snapshot, score, percentage, pass status, and student ID. Without a valid `GEMINI_API_KEY`, quiz generation returns HTTP 503; there is no static-question fallback. Previously persisted question-bank rows are retained for data safety, but are no longer used to generate student quizzes. Pass status uses a 50% threshold. Because active quiz sessions are in memory, run one backend worker per instance unless the session store is replaced with shared storage.

### Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm start
```

Open `http://localhost:4200`. The Angular development server proxies `/api` requests to the local FastAPI server.

## Accounts

- Register a student account in the app and choose a class.
- Use **Try the demo** on the student login tab to enter as the shared Class 5 demo student without credentials. Demo visitors share quiz history; the demo account has student-only access.
- Administrator (local): `admin@brightclass.com` / `Admin123!`. Render generates the administrator password as `ADMIN_PASSWORD`; retrieve it from the Render service's environment settings.

Registration is for students; administrator accounts should be provisioned by an operator.

## AI question previews

Set `GEMINI_API_KEY` in `backend/.env` to enable AI-generated quizzes, the authenticated question-preview endpoint, and the admin question generator. The SDK calls `client.interactions.create` with `store=False`; generated quizzes remain ephemeral until student submission and are never added to the question bank. The same four fun categories are available alongside class-specific CBSE subjects.

## Deploy to Render and GitHub Pages

1. Create a Render Blueprint from this repository using [`render.yaml`](./render.yaml). The blueprint provisions the FastAPI web service and PostgreSQL database, and allows requests from the GitHub Pages origin. It uses Render's free plans: the API may sleep after inactivity, and the free database expires after 30 days (with a 14-day upgrade grace period), so export history or upgrade before expiry. If you use a custom frontend domain, update `FRONTEND_ORIGINS`; set `GEMINI_API_KEY` to enable all quiz generation.
2. In the GitHub repository, enable **Settings → Pages → Build and deployment → GitHub Actions**.
3. The workflow defaults to `https://brightclass-api.onrender.com/api`, matching the service name in `render.yaml`. If Render assigns a different service URL, add the repository variable `RENDER_API_URL` with the deployed HTTPS API base URL ending in `/api`.
4. Push to `main` or run **Deploy Angular to GitHub Pages** manually. If an earlier run failed before Pages was enabled, rerun the workflow after saving the GitHub Actions source. The site will be available at `https://ekkalurusubhash.github.io/EduQuiz/`; the workflow builds with this repository-specific base path and deploys `frontend/dist/frontend/browser`.

The production Angular environment is replaced at workflow build time with `RENDER_API_URL` (or the default Render service URL above). `withHashLocation()` keeps Angular routes working when served as static files on GitHub Pages. Local development continues to use `/api` through the Angular dev-server proxy. Render active quiz sessions are in-memory, so keep the backend to one worker per instance unless the session store is moved to shared storage.

## Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..\frontend
npm run build
```

## Configuration and deployment notes

- `backend/.env.example` documents supported settings, including database URL, CORS origins, JWT expiry, and Gemini model.
- SQLite is the local default. Set `DATABASE_URL` to a production SQLAlchemy URL and provide a strong `SECRET_KEY` for deployment.
- Configure `FRONTEND_ORIGINS` to the exact trusted origins for the deployed client.
- `frontend/proxy.conf.json` is for local development; production hosting should route `/api` to the FastAPI service.
"# EduQuiz" 
