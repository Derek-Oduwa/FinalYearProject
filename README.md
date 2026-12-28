# AI-Based Resume Analyser

A full-stack web app that helps job seekers analyse and improve their CVs against a specific job description. It combines NLP (spaCy) with generative AI (Google Gemini) to give explainable feedback instead of black-box rewrites.

**Live demo:** https://resume-analyser-jibj.onrender.com
(Hosted on Render's free tier. The first load after a quiet period can take about a minute while the service wakes up.)

Final Year Project, BSc Computer Science, Technological University Dublin.

## Features

- **CV analysis**: upload a CV (PDF or DOCX) and a job specification, then get a keyword match percentage, matched and missing skills, and semantic similarity.
- **AI feedback**: Gemini suggests specific improvements, so you stay in control of the edits.
- **Cover letter generator**: generates a tailored cover letter from your CV and a job description.
- **CV editor and export**: edit your CV in the browser and download it as DOCX, PDF or TXT.
- **Dashboard**: view uploaded CVs and saved analysis results.
- **Accounts**: registration, login, password reset and profile management.

## Tech stack

| Area | Tools |
|---|---|
| Backend | Django 5.2, Python |
| Database | SQLite (local), PostgreSQL (production) |
| NLP / AI | spaCy, Google Gemini API (`google-genai`) |
| Documents | pdfplumber, PyPDF2, python-docx, xhtml2pdf, reportlab |
| Frontend | HTML, CSS, Bootstrap |
| Deployment | Docker, gunicorn, WhiteNoise, Render |

## Run locally

```bash
git clone https://github.com/Derek-Oduwa/FinalYearProject.git
cd FinalYearProject/Code/FYP

python3 -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
python -m pip install -r requirements.txt
python -m spacy download en_core_web_lg   # optional: larger model (default locally)

cp .env.example .env                # or create .env as shown below
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/

Create a `.env` file in `Code/FYP` (it is git-ignored, never commit it):

```env
SECRET_KEY=your-django-secret-key
API_KEY=your-gemini-api-key
EMAIL_HOST_USER=you@gmail.com
EMAIL_HOST_PASSWORD=your-gmail-app-password
```

If you skip `en_core_web_lg`, set `SPACY_MODEL=en_core_web_md` (installed by `requirements.txt`).

## Tests

```bash
python manage.py test
```

The Gemini calls are mocked, so the tests run offline and don't use API quota.

## Deployment (Render)

The app runs as a Docker web service with a Render PostgreSQL database.

- Root directory: `Code/FYP` (uses the `Dockerfile` there)
- Environment variables:

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Django secret key |
| `DEBUG` | `False` in production |
| `DATABASE_URL` | Render PostgreSQL connection string |
| `API_KEY` | Google Gemini API key |
| `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | Gmail and app password for password-reset emails |
| `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL` | Optional model overrides |
| `SPACY_MODEL` | Set to `en_core_web_md` in the Docker image |

The container runs migrations on start, then serves the app with gunicorn.

## Known limitations

- Uploaded files are stored on the container's disk, which is wiped on each redeploy. Cloud storage (for example S3) or a persistent disk is needed for permanent storage.
- The free Gemini tier has rate limits, so the app retries and falls back to a second model when Google is busy.

## Author

Derek Oduwa: [GitHub](https://github.com/Derek-Oduwa) · [LinkedIn](https://www.linkedin.com/in/derek-oduwa-159700263)
