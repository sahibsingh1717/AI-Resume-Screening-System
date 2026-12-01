# AI Resume Screening & Job Recommendation System

This is the **VS Code-ready** project folder. The application files (`app.py`,
`requirements.txt`, `src/`, `job_api/`, and `database/`) are all in this folder,
so there is no extra nested application directory.

## Requirements
- Windows 10/11
- Python 3.10 or newer
- Internet connection for the first dependency installation
- VS Code with the Python extension (recommended)

## Open in VS Code
1. Extract this ZIP file.
2. In VS Code, choose **File → Open Folder**.
3. Select the extracted `AI_Resume_Screening_System` folder (the folder containing `app.py`).
4. Open **Terminal → New Terminal**.

## Run from the VS Code terminal (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation, use Command Prompt in VS Code and run:

```cmd
.venv\Scripts\activate.bat
```

Or simply double-click `RUN_PROJECT.bat`; it creates `.venv`, installs requirements,
and starts Streamlit automatically.

## Live job API setup (optional)
1. Copy `.env.example` to `.env`.
2. Add your own IndianAPI key to `.env`.
3. Never share or commit `.env`. The `.gitignore` excludes it.

Without an API key, features that require live job search may not return live results.
See `LIVE_API_SETUP.txt` and `INDIANAPI_TROUBLESHOOTING.txt` for details.

## Project layout

```text
AI_Resume_Screening_System/
├── app.py
├── requirements.txt
├── RUN_PROJECT.bat
├── .env.example
├── src/
├── job_api/
├── database/
├── models/
├── notebooks/
├── resumes/
├── uploads/
└── .vscode/
```

## Notes
- The first run can take several minutes while Python packages install.
- Keep the terminal open while the Streamlit app is running.
- Stop the app with `Ctrl+C` in the terminal.
- Do not upload private resumes or API credentials to GitHub.

## ATS Resume Compatibility Score
The Resume Screening page calculates a heuristic ATS compatibility score out of 100 using contact details, standard resume sections, detected skills/keywords, extracted text length/readability, and achievement formatting. The app displays the category breakdown and suggestions.

This is a transparent educational estimate created for this project; it is **not** an official score from a commercial ATS and does not guarantee how an employer's system will rank a resume. The score is calculated in `src/ats_scorer.py`.

Run the scorer tests with:
```bash
python -m unittest discover -s tests
```
