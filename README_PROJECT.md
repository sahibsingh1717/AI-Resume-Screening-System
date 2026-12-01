# Running the rebuilt application

Windows CMD, Python 3.11:

```cmd
python -m venv venv
venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open http://localhost:8501. Upload PDF, DOCX or TXT, or paste text. The app uses local TF-IDF similarity and predefined role profiles, not an external AI API. Scanned PDF OCR is not included. Scores are advisory only.
