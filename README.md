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

The API is available at `http://127.0.0.1:8000`; interactive API documentation is at `http://127.0.0.1:8000/docs`. On startup, the app creates the SQLite database and seeds 10 classes, five subjects per class, sample questions, and demo accounts.

Quiz starts create UUID-keyed, in-memory sessions that expire after `QUIZ_SESSION_TTL_MINUTES` (60 by default). No attempt row is written until submission; submitting grades the answers and stores a complete, immutable question snapshot. Without a Gemini key, the seeded question bank supplies the 10-question quiz; configure `GEMINI_API_KEY` to generate fresh class- and subject-specific questions. Pass status currently uses a 50% threshold. Because active quiz sessions are in memory, run one backend worker per instance unless the session store is replaced with shared storage.

### Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm start
```

Open `http://localhost:4200`. The Angular development server proxies `/api` requests to the local FastAPI server.

## Demo accounts

- Student: `student@brightclass.com` / `Student123!` (Class 5)
- Administrator (local): `admin@brightclass.com` / `Admin123!`. Render generates the administrator password as `ADMIN_PASSWORD`; retrieve it from the Render service's environment settings.

Registration is for students; administrator accounts should be provisioned by an operator.

## AI question previews

Set `GEMINI_API_KEY` in `backend/.env` to enable AI-generated quizzes, the authenticated question-preview endpoint, and the admin question generator. Quiz-generated questions remain ephemeral and are never added to the global question bank. Admin preview questions are only added to the bank after an administrator chooses to save them.

## Deploy to Render and GitHub Pages

1. Create a Render Blueprint from this repository using [`render.yaml`](./render.yaml). The blueprint provisions the FastAPI web service and PostgreSQL database, and allows requests from the GitHub Pages origin. It uses Render's free plans: the API may sleep after inactivity, and the free database expires after 30 days (with a 14-day upgrade grace period), so export history or upgrade before expiry. If you use a custom frontend domain, update `FRONTEND_ORIGINS`; set `GEMINI_API_KEY` if AI generation is wanted.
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
