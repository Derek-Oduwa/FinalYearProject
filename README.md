# AI-Based Resume Analyser

An AI-powered web application that helps job seekers analyse, improve, and tailor their CVs to specific job descriptions.

## 🚀 Features

- **CV Analysis** - Upload your CV and compare it against a job description
- **Keyword Matching** - Identifies matched and missing keywords
- **Semantic Similarity** - Uses NLP to measure how well your CV aligns with the role
- **AI Feedback** - Gemini AI provides explainable, actionable improvement suggestions
- **Cover Letter Generator** - Generate personalized cover letters using AI
- **CV Editor** - Edit your CV directly in the platform
- **CV Export** - Download your edited CV in DOCX, PDF, or TXT format
- **Dashboard** - Track your uploaded CVs and past analysis results
- **User Authentication** - Register, login, and manage your profile

## 🛠️ Tech Stack

- **Backend**: Django (Python)
- **Database**: SQLite (development) / MongoDB (production)
- **AI & NLP**: spaCy (en_core_web_lg), Google Gemini API
- **Frontend**: HTML, CSS, Bootstrap 5
- **File Processing**: pdfplumber, python-docx, PyPDF2
- **Deployment**: Heroku (Procfile included)

## ⚙️ Installation & Setup

### Prerequisites
- Python 3.10+
- pip
- Git

### Steps

1. **Clone the repository**
```bash
git clone https://github.com/Derek-Oduwa/FinalYearProject.git
cd FinalYearProject/Code/FYP
```

2. **Create and activate virtual environment**
```bash
python3 -m venv venv
source venv/bin/activate  # Mac/Linux
venv\Scripts\activate     # Windows
```

3. **Install dependencies**
```bash
pip install Django spacy google-genai python-dotenv Pillow pdfplumber python-docx pytz chardet PyPDF2 sqlparse
```

4. **Download spaCy language model**
```bash
python -m spacy download en_core_web_lg
```

5. **Set up environment variables**

Create a `.env` file in the `Code/FYP` directory:
```env
SECRET_KEY=your-django-secret-key
API_KEY=your-gemini-api-key
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-email-app-password
```

6. **Run database migrations**
```bash
python manage.py migrate
```

7. **Create superuser (admin account)**
```bash
python manage.py createsuperuser
```

8. **Start the development server**
```bash
python manage.py runserver
```

9. **Open in browser**
http://127.0.0.1:8000/resumeapp/

## 🔑 Getting a Gemini API Key

1. Go to [Google AI Studio](https://aistudio.google.com/apikey)
2. Sign in with your Google account
3. Click **Create API Key**
4. Copy the key and add it to your `.env` file as `API_KEY`

## 📁 Project Structure
FinalYearProject/
├── Code/
│   └── FYP/
│       ├── FYP/                    # Django project settings
│       │   ├── settings.py
│       │   ├── urls.py
│       │   └── wsgi.py
│       ├── resumeapp/              # Main application
│       │   ├── models.py           # Database models
│       │   ├── views.py            # View functions
│       │   ├── urls.py             # URL patterns
│       │   ├── forms.py            # Django forms
│       │   ├── analysis_utils.py   # NLP analysis utilities
│       │   ├── utils.py            # File processing utilities
│       │   └── templates/          # HTML templates
│       ├── static/                 # CSS, JS, images
│       ├── templates/              # Base templates
│       ├── manage.py
│       └── requirements.txt
└── README.md

## 🧠 How It Works

1. **Upload CV** - User uploads their CV (PDF or DOCX)
2. **Enter Job Description** - User pastes the job description
3. **Analysis** - System performs:
   - Keyword extraction and matching
   - Semantic similarity scoring using spaCy
   - AI feedback generation using Gemini API
4. **Results** - User sees match percentage, missing skills, and improvement suggestions
5. **Cover Letter** - User can generate a personalized cover letter based on their CV and job description
6. **Edit & Export** - User edits their CV and downloads the improved version

## 🔒 Environment Variables

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Django secret key |
| `API_KEY` | Google Gemini API key |
| `EMAIL_HOST_USER` | Gmail address for password reset emails |
| `EMAIL_HOST_PASSWORD` | Gmail app password |

## 📝 Notes

- The free tier Gemini API has rate limits (15 requests/minute, 1500/day)
- spaCy `en_core_web_lg` model (~560MB) is required for semantic similarity
- SQLite is used for local development; MongoDB can be configured for production

## 👨‍💻 Author

**Derek Oduwa**
- GitHub: [@Derek-Oduwa](https://github.com/Derek-Oduwa)
- LinkedIn: [Derek Oduwa](https://www.linkedin.com/in/derek-oduwa-159700263)

## 🎓 Academic Context

This project was developed as a Final Year Project for the BSc in Computer Science at Technological University Dublin (TU Dublin).

## 📄 License

This project is for academic purposes only.
