import sys
import re
import tempfile
from html import escape
from pathlib import Path
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
# Load the project .env before importing API clients.
load_dotenv(ROOT / ".env", override=False)
sys.path.insert(0, str(ROOT))

from src.resume_parser import extract_text_from_pdf
from src.text_processor import clean_text, extract_skills, extract_sections
from src.matcher import calculate_similarity, skill_match, combined_score
from src.ats_scorer import calculate_ats_score
from src.database import get_jobs, save_job, database_backend
from job_api.integrate import search_jobs_for_resume
from job_api.providers.youth4work import Youth4workClient
from job_api.providers.remotive import RemotiveClient
from src.job_discovery import discover

st.set_page_config(page_title="AI Resume Screening", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
/* Light-field design: warm edges, quiet white canvas, compact ink navigation. */
.stApp {
    background: #fff;
    color: #171918;
    font-family: Arial, Helvetica, sans-serif;
    isolation: isolate;
}
.stApp::before {
    content: "";
    position: fixed;
    top: 0; left: 0; right: 0;
    height: 440px;
    z-index: -1;
    pointer-events: none;
    background:
        radial-gradient(ellipse at 0% 0%, #ffc6a5 0%, transparent 40%),
        radial-gradient(ellipse at 100% 0%, #f3b395 0%, transparent 37%),
        radial-gradient(ellipse at 48% 0%, #f1e8dd 0%, transparent 48%),
        linear-gradient(180deg,#fff6ef 0%,#fff 92%);
    background-size: 115% 100%, 115% 100%, 100% 100%, 100% 100%;
    animation: lightfield 17s ease-in-out infinite alternate;
}
@keyframes lightfield {
    from { background-position: 0 0,100% 0,50% 0,0 0; }
    to { background-position: 15% 0,85% 0,50% 0,0 0; }
}
.stApp::after {
    content: "";
    position: fixed; inset: 0; z-index: -1; pointer-events: none;
    background:
        repeating-linear-gradient(90deg, transparent 0px, transparent 78px, rgba(97,63,47,.045) 79px, transparent 80px);
    mask-image: linear-gradient(180deg,#000 0%,transparent 27%);
}
[data-testid="stAppViewContainer"], [data-testid="stMain"] { background: transparent; }
[data-testid="stHeader"] { background: transparent; }

[data-testid="stMainBlockContainer"], .block-container {
    max-width: 1120px; padding-top: 2.65rem; padding-bottom: 5rem;
}
.stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp p, .stApp label, .stApp button, .stApp input,
.stApp textarea, .stApp a, .stApp li,
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] {
    font-family: Arial, Helvetica, sans-serif !important;
}
[data-testid="stRadio"] { margin: 0 auto; width: fit-content; max-width: 100%; }
[data-testid="stRadio"] [role="radiogroup"] {
    display: flex; flex-wrap: wrap; justify-content: center; align-items: center;
    gap: 5px; padding: 7px; width: fit-content; max-width: 100%;
    background: #191a19; border: 1px solid #393a37; border-radius: 999px;
    box-shadow: 0 6px 20px #34231e25;
}
[data-testid="stRadio"] [role="radiogroup"] label {
    border-radius: 999px; padding: .6rem 1.15rem; margin: 0;
    min-height: 40px; cursor: pointer; transition: background .2s, color .2s;
}
[data-testid="stRadio"] [role="radiogroup"] label p { color: #e2e1de !important; font-size: .88rem; font-weight: 500; }
[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) { background: #fdfdfb; }
[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) p { color: #191a19 !important; }
[data-testid="stRadio"] [role="radiogroup"] label:not(:has(input:checked)):hover { background: #393b38; }
[data-testid="stRadio"] [role="radiogroup"] label:has(input:focus-visible) { outline: 2px solid #eea87e; outline-offset: 2px; }
[data-testid="stRadio"] [role="radiogroup"] label > div:first-child:has(input) { position: absolute; opacity: 0; width: 1px; height: 1px; overflow: hidden; }
.lightfield-hero {
    position: relative; text-align: center; padding: 4.4rem 1rem 3.4rem;
    animation: rise .55s ease-out both;
}
.lightfield-hero h1 {
    font-size: clamp(2rem, 4.5vw, 3.6rem) !important; line-height: 1.07;
    font-weight: 600; letter-spacing: -.055em; color: #171918;
    margin: 0 auto .95rem; padding: 0; max-width: 760px;
}
.lightfield-hero p { margin: 0 auto; max-width: 530px; font-size: 1rem; line-height: 1.65; color: #73736f; }
.feature-strip {
    display: flex; justify-content: center; align-items: center; flex-wrap: wrap;
    gap: .65rem 2rem; margin: 1.9rem 0 0; color: #676a66; font-size: .82rem;
}
.feature-strip span::before { content: ""; display: inline-block; width: 6px; height: 6px; border-radius: 50%; background: #bd8566; margin-right: .5rem; vertical-align: 2px; }
.stApp h2 { font-weight: 600; letter-spacing: -.035em; font-size: 1.65rem; color: #20221f; }
.stApp h3 { font-weight: 600; letter-spacing: -.025em; font-size: 1.25rem; }
.stApp hr { border-color: #e8e8e3; }
[data-testid="stFileUploaderDropzone"] {
    background: #fafaf8; border: 1px dashed #bcbcb4; border-radius: 14px; padding: 1.4rem;
    transition: border-color .2s, background .2s;
}
[data-testid="stFileUploaderDropzone"]:hover { background: #fff8f1; border-color: #b78362; }
[data-testid="stMetric"] {
    background: #fff; border: 1px solid #e5e5e0; border-radius: 12px;
    padding: 1rem 1.15rem; box-shadow: 0 2px 10px #25211b05;
    transition: border-color .2s, transform .2s;
}
[data-testid="stMetric"]:hover { border-color: #c6aa95; transform: translateY(-2px); }
[data-testid="stMetricValue"] { color: #20221f; font-weight: 600; }
[data-testid="stMetricLabel"] { color: #6b6e67; }
[data-testid="stExpander"] details, [data-testid="stForm"] {
    border: 1px solid #e5e5e0; border-radius: 12px; background: #fff;
}
[data-testid="stDataFrame"] { border: 1px solid #e5e5e0; border-radius: 10px; overflow: hidden; }
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea { background: #fafaf8; color: #191a19; }
.stButton button, .stDownloadButton button, .stLinkButton a,
[data-testid="stFormSubmitButton"] button {
    background: #1a1b1a; color: #fff; border: 1px solid #1a1b1a; border-radius: 8px;
    transition: background .18s, transform .18s;
}
.stButton button:hover, .stDownloadButton button:hover, .stLinkButton a:hover,
[data-testid="stFormSubmitButton"] button:hover { background: #49433d; color: #fff; border-color: #49433d; transform: translateY(-1px); }
.stApp button:focus-visible, .stApp a:focus-visible { outline: 2px solid #bc8568; outline-offset: 3px; }
@keyframes rise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
@media(max-width: 640px) {
    .lightfield-hero { padding: 2.7rem 0 2rem; }
    .lightfield-hero h1 { font-size: 2.15rem !important; }
    [data-testid="stRadio"] [role="radiogroup"] label { padding: .5rem .7rem; }
    .feature-strip { gap: .6rem 1rem; }
}
@media(prefers-reduced-motion: reduce) {
    .stApp::before, .lightfield-hero { animation: none !important; }
    [data-testid="stMetric"], .stApp button, .stLinkButton a { transition: none; transform: none !important; }
}

/* Native left sidebar: flush to viewport, independent of main page width. */
[data-testid="stSidebar"] {
    background: #20221f; color: #f6f4ef;
    border-right: 1px solid #343630;
}
[data-testid="stSidebar"][aria-expanded="true"] {
    width: 290px; min-width: 290px;
}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding-top: .5rem; padding-bottom: 1.5rem;
}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
    padding: 1rem 1.1rem;
}
[data-testid="stSidebar"] h3, [data-testid="stSidebar"] p,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color: #f6f4ef !important; overflow-wrap: anywhere;
}
[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button {
    color: #f6f4ef;
}
.sidebar-workspace-name {
    font-weight: 600; font-size: 1.2rem; letter-spacing: -.03em;
    padding-bottom: 1rem; border-bottom: 1px solid #454640;
}
.sidebar-workspace-label {
    color: #b3b5ac; font-size: .73rem; letter-spacing: .09em;
    text-transform: uppercase; margin: .8rem 0 .25rem;
}
.sidebar-file {
    padding: .85rem; background: #2d302b; border: 1px solid #3b3f37;
    border-radius: 8px; font-size: .85rem; line-height: 1.5; overflow-wrap: anywhere;
}
.sidebar-file small { display: block; color: #a9c6ac; margin-top: .25rem; }
.st-key-results_navigation [data-testid="stRadio"] { width: 100%; margin: 0; }
.st-key-results_navigation [role="radiogroup"] {
    display: flex !important; flex-direction: column; align-items: stretch !important;
    justify-content: flex-start; width: 100% !important; gap: 5px;
    border: none !important; box-shadow: none !important; border-radius: 0 !important;
    padding: 0 !important; background: transparent !important;
}
.st-key-results_navigation [role="radiogroup"] label {
    position: relative; width: 100%; padding: .75rem .8rem !important;
    border-radius: 7px !important; min-height: 44px; box-sizing: border-box;
}
.st-key-results_navigation [role="radiogroup"] label p {
    white-space: normal; font-size: .9rem !important; line-height: 1.4;
}
.st-key-results_navigation [role="radiogroup"] label:has(input:checked) {
    background: #f7e3d5 !important;
}
.st-key-results_navigation [role="radiogroup"] label:has(input:checked) p { color: #24211e !important; }
.st-key-results_navigation .stButton button {
    background: transparent; border: 1px solid #68665e; color: #fff; width: 100%;
}
.st-key-results_navigation .stButton button:hover { background: #45443f; color: #fff; }
.st-key-results_content {
    background: #fff; border: 1px solid #e8e5df; border-radius: 12px;
    padding: clamp(1rem, 2vw, 1.8rem); min-height: 440px;
    box-shadow: 0 4px 18px #30241d06;
}
.results-title { padding: .25rem 0 .9rem; border-bottom: 1px solid #e8e5df; margin-bottom: .35rem; }
.results-title h1 { font-size: clamp(1.65rem, 2.6vw, 2.25rem) !important; letter-spacing: -.04em; margin: 0; padding: 0; }
.results-title p { color: #75716a; margin: .4rem 0 0; }
.ats-gauge { width: 174px; height: 174px; max-width: 100%; border-radius: 50%; margin: 1rem auto; display: grid; place-items: center; }
.ats-gauge-inner { width: 146px; height: 146px; border-radius: 50%; background: #fff; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.ats-gauge-inner strong { font-size: 2.65rem; letter-spacing: -.06em; line-height: 1; color: #22241f; }
.ats-gauge-inner small { color: #77746c; margin-top: .45rem; }
.skill-chip { display: inline-block; background: #f5eee8; color: #684632; padding: .5rem .8rem; border-radius: 7px; margin: .2rem .25rem .2rem 0; font-size: .87rem; border: 1px solid #eadbd0; }


</style>
""", unsafe_allow_html=True)

page = st.radio("Navigation", ["Resume Screening", "Find Jobs"], horizontal=True, label_visibility="collapsed", key="main_navigation")

# Keep the landing page centered; expand the results workspace to the available viewport.
if page == "Find Jobs" or (page == "Resume Screening" and "resume_result" in st.session_state):
    st.markdown("""
<style>
[data-testid="stMainBlockContainer"], .block-container {
    max-width: none !important; width: 100%;
    padding: 2.6rem clamp(1rem, 3vw, 3rem) 3rem;
}
[data-testid="stMain"] .st-key-main_navigation [role="radiogroup"] {
    margin: 0 auto;
}
.st-key-results_content [data-testid="stDataFrame"] { width: 100%; }
</style>
""", unsafe_allow_html=True)
else:
    st.markdown("""
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stSidebarCollapseButton"] { display: none !important; }
</style>
""", unsafe_allow_html=True)



def render_ats(ats):
    st.header("ATS Resume Compatibility")
    score = max(0, min(100, int(ats["score"])))
    left, right = st.columns([1, 2], gap="medium")
    with left:
        st.markdown(f"""
<div class="ats-gauge" style="background: conic-gradient(#49866f {score}%, #eeeae5 0)">
    <div class="ats-gauge-inner"><strong>{score}</strong><small>out of 100</small></div>
</div>
""", unsafe_allow_html=True)
    with right:
        st.subheader("Your compatibility score")
        st.write("An estimate of how readable and searchable your resume is.")
        st.caption("Educational heuristic, not a score from a commercial ATS.")
        st.progress(score / 100)
    st.divider()
    st.subheader("Score breakdown")
    maximums = {"Contact Information": 20, "Resume Sections": 30,
                "Skills / Keywords": 15, "Readability / Length": 20,
                "Achievements / Formatting": 15}
    for category, value in ats["breakdown"].items():
        maximum = maximums.get(category, 100)
        st.write(f"**{category}** · {value}/{maximum}")
        st.progress(max(0.0, min(1.0, value / maximum)))


def render_suggestions(ats):
    st.header("ATS Improvement Suggestions")
    st.caption("Practical changes to consider before submitting your resume.")
    for index, suggestion in enumerate(ats["suggestions"], 1):
        with st.container(border=True):
            st.markdown(f"**{index:02d} — Recommendation**")
            st.write(suggestion)


def render_skills(result):
    st.header("Extracted Skills")
    skills = result["skills"]
    st.caption(f"{len(skills)} skills identified in your resume.")
    if skills:
        st.markdown("".join(f'<span class="skill-chip">{escape(str(skill))}</span>' for skill in skills), unsafe_allow_html=True)
    else:
        st.info("No skills were detected.")
    with st.expander("View extracted resume text"):
        st.text_area("Resume text", result["raw"], height=300, disabled=True)


def render_live_jobs(result):
    st.header("Live Job Recommendations")
    st.caption("Find relevant jobs in Indian cities or remote roles.")
    with st.form("live_search"):
        location = st.text_input("Job Location", value=st.session_state.get("live_location", "India"), help="Enter Ludhiana, Jalandhar, Mohali, Chandigarh, India or Remote.")
        submitted = st.form_submit_button("Find jobs", use_container_width=True)
    st.caption("Sources: Youth4work for Indian city listings; Remotive for remote listings (24-hour delay).")
    skills, cleaned = result["skills"], result["cleaned"]
    if not skills:
        st.warning("No skills were detected from the resume, so live job matching may be limited.")
        return
    if submitted or "live_results" not in st.session_state:
        location = location.strip() or "India"
        st.session_state["live_location"] = location
        try:
            with st.spinner("Searching jobs and calculating match scores..."):
                live_jobs, errors, providers, query = search_jobs_for_resume(resume_skills=skills, location=location, limit=20)
                rows = []
                for job in live_jobs:
                    sim = calculate_similarity(cleaned, job.description or "")
                    matched, missing, skill_score = skill_match(skills, job.skills or [])
                    rows.append({"Job": job.title or "Untitled Job", "Company": job.company or "Unknown Company",
                                 "Location": job.location or location, "Match Score": combined_score(sim, skill_score),
                                 "Text Similarity": sim, "Skill Score": skill_score,
                                 "Matched Skills": ", ".join(matched), "Missing Skills": ", ".join(missing),
                                 "Source": job.source, "Apply URL": job.url, "Salary": job.salary,
                                 "Posted": job.posted_date, "_job": job})
                st.session_state["live_results"] = (rows, errors, providers, query)
        except Exception as exc:
            st.session_state.pop("live_results", None)
            st.error(f"Job search failed: {exc}")
            return
    rows, errors, providers, query = st.session_state["live_results"]
    if providers:
        st.caption(f"Sources: {', '.join(providers)} · Search: {query}")
    if errors:
        with st.expander("Provider diagnostics"):
            for error in errors:
                st.warning(error)
    if not rows:
        st.info("No jobs returned. Try another city or Remote, or check provider diagnostics.")
        return
    df = pd.DataFrame(rows).sort_values("Match Score", ascending=False).reset_index(drop=True)
    st.write(f"**{len(df)} matching opportunities** · {st.session_state['live_location']}")
    st.dataframe(df[["Job", "Company", "Location", "Match Score", "Skill Score", "Source"]], use_container_width=True, hide_index=True)
    for index, row in df.iterrows():
        with st.expander(f'{row["Job"]} — {row["Company"]} — {row["Match Score"]}%'):
            a, b, c = st.columns(3)
            a.metric("Overall Match", f'{row["Match Score"]}%')
            b.metric("Text Similarity", f'{row["Text Similarity"]}%')
            c.metric("Skill Score", f'{row["Skill Score"]}%')
            st.write("**Location:**", row["Location"])
            st.write("**Source:**", row["Source"])
            if row["Salary"]:
                st.write("**Salary:**", row["Salary"])
            if row["Posted"]:
                st.write("**Posted:**", row["Posted"])
            st.write("**Matched Skills:**", row["Matched Skills"] or "None")
            st.write("**Missing Skills:**", row["Missing Skills"] or "None")
            if row["Apply URL"]:
                st.link_button("View / Apply", row["Apply URL"])
            if row["_job"].description:
                st.write("**Job Description:**")
                st.write(row["_job"].description)


def render_local_jobs(result):
    st.header("Local Database Jobs")
    st.caption("Compare your resume with vacancies saved in the local job database.")
    try:
        rows = []
        for job in get_jobs():
            sim = calculate_similarity(result["cleaned"], job["description"])
            matched, missing, skill_score = skill_match(result["skills"], job["skills"])
            rows.append({"Job": job["title"], "Company": job["company"], "Location": job["location"],
                         "Match Score": combined_score(sim, skill_score), "Text Similarity": sim,
                         "Skill Score": skill_score, "Matched Skills": ", ".join(matched),
                         "Missing Skills": ", ".join(missing)})
        if not rows:
            st.info("No local jobs found. Use Job Management to add vacancies.")
            return
        df = pd.DataFrame(rows).sort_values("Match Score", ascending=False)
        st.dataframe(df, use_container_width=True, hide_index=True)
    except Exception as exc:
        st.error(f"Local database unavailable: {exc}")


def reset_resume():
    for key in ("resume_result", "live_results", "live_location", "result_navigation"):
        st.session_state.pop(key, None)
    st.session_state["upload_version"] = st.session_state.get("upload_version", 0) + 1


if page == "Resume Screening":
    if "resume_result" not in st.session_state:
        st.markdown("""
    <div class="lightfield-hero">
        <h1>Find the right role.<br>Start with your resume.</h1>
        <p>AI resume screening and job recommendations. Understand your strengths, improve ATS compatibility and explore relevant openings.</p>
        <div class="feature-strip"><span>Resume analysis</span><span>ATS scoring</span><span>Live job search</span></div>
    </div>
    """, unsafe_allow_html=True)
        st.header("Upload Resume")
        uploaded = st.file_uploader("Upload a PDF resume", type=["pdf"], key=f"resume_upload_{st.session_state.get('upload_version', 0)}")
        if uploaded:
            try:
                with st.spinner("Analyzing your resume..."):
                    with tempfile.TemporaryDirectory() as folder:
                        path = Path(folder) / "resume.pdf"
                        path.write_bytes(uploaded.getvalue())
                        raw = extract_text_from_pdf(str(path))
                    if not raw.strip():
                        raise ValueError("No readable text found. Upload a text-based PDF.")
                    skills = extract_skills(raw)
                    sections = extract_sections(raw)
                    st.session_state["resume_result"] = {"name": uploaded.name, "raw": raw,
                        "cleaned": clean_text(raw), "skills": skills,
                        "ats": calculate_ats_score(raw, skills=skills, sections=sections)}
                st.rerun()
            except Exception as exc:
                st.error(f"Could not process PDF: {exc}")
    else:
        result = st.session_state["resume_result"]
        st.markdown("""
<div class="results-title"><h1>Resume workspace</h1><p>Analysis results and career opportunities</p></div>
""", unsafe_allow_html=True)
        with st.sidebar:
            with st.container(key="results_navigation"):
                st.markdown('<div class="sidebar-workspace-name">Resume workspace</div>', unsafe_allow_html=True)
                st.markdown(f'<div class="sidebar-file">{escape(str(result["name"]))}<small>Analysis complete</small></div>', unsafe_allow_html=True)
                st.markdown('<div class="sidebar-workspace-label">Analysis &amp; jobs</div>', unsafe_allow_html=True)
                selected = st.radio("Results navigation", [
                    "ATS Compatibility", "ATS Improvements", "Extracted Skills",
                    "Live Job Recommendations", "Local Database Jobs"
                ], label_visibility="collapsed", key="result_navigation")
                st.divider()
                st.button("Upload another resume", on_click=reset_resume, use_container_width=True)
        with st.container(key="results_content"):
            if selected == "ATS Compatibility":
                render_ats(result["ats"])
            elif selected == "ATS Improvements":
                render_suggestions(result["ats"])
            elif selected == "Extracted Skills":
                render_skills(result)
            elif selected == "Live Job Recommendations":
                render_live_jobs(result)
            elif selected == "Local Database Jobs":
                render_local_jobs(result)


elif page == "Find Jobs":
    st.markdown("""
<div class="results-title"><h1>Find jobs</h1><p>Choose your preferences to discover matching vacancies. No job description or manual entry required.</p></div>
""", unsafe_allow_html=True)
    roles = {
        "All roles": (),
        "Data Analyst": ("data analyst", "business intelligence analyst", "bi analyst"),
        "Data Scientist": ("data scientist", "data science"),
        "Machine Learning Engineer": ("machine learning", "ml engineer", "ai engineer"),
        "AI / ML Intern": ("ai intern", "ml intern", "ai ml intern", "machine learning intern", "artificial intelligence intern", "ai internship", "machine learning internship"),
        "Python Developer": ("python developer", "python engineer"),
        "Software Developer": ("software developer", "software engineer", "application developer"),
        "Web Developer": ("web developer", "frontend developer", "front end developer", "full stack developer", "full-stack developer"),
        "Backend Developer": ("backend developer", "back end developer", "back-end developer"),
        "Full Stack Developer": ("full stack", "full-stack"),
        "Data Engineer": ("data engineer", "etl developer"),
        "Business Analyst": ("business analyst",),
        "QA / Software Tester": ("qa engineer", "quality assurance", "software tester", "test engineer"),
        "IT Support": ("it support", "technical support", "help desk"),
        "UI / UX Designer": ("ui designer", "ux designer", "ui/ux", "product designer"),
        "Digital Marketing": ("digital marketing", "seo specialist", "marketing executive"),
        "Sales Executive": ("sales executive", "sales associate", "sales representative"),
        "Customer Support": ("customer support", "customer service"),
        "Accountant": ("accountant", "accounting"),
        "HR Executive": ("hr executive", "human resources", "recruiter"),
        "Internship": ("intern", "internship"),
    }
    query_overrides = {
        "AI / ML Intern": "machine learning intern",
        "QA / Software Tester": "software tester",
        "UI / UX Designer": "UX designer",
        "HR Executive": "HR executive",
    }
    locations = ["India", "Ludhiana", "Jalandhar", "Mohali", "Chandigarh", "Amritsar",
                 "Patiala", "Bathinda", "Pathankot", "Delhi", "New Delhi", "Noida",
                 "Gurugram", "Bangalore", "Hyderabad", "Pune", "Mumbai", "Chennai",
                 "Kolkata", "Ahmedabad", "Jaipur", "Remote", "Worldwide"]
    types = {"Any job type": "", "Full-time": "full-time", "Part-time": "part-time",
             "Internship": "internship", "Work from home": "work-from-home"}
    skill_options = ["Python", "SQL", "Pandas", "NumPy", "Machine Learning", "NLP",
                     "Data Analysis", "Data Visualization", "Scikit-learn", "Excel",
                     "Power BI", "Tableau", "Java", "JavaScript", "HTML", "CSS",
                     "React", "Node.js", "Django", "Flask", "FastAPI", "Git",
                     "MySQL", "TensorFlow", "PyTorch", "Communication", "Accounting",
                     "Digital Marketing", "Sales", "Customer Service"]
    resume = st.session_state.get("resume_result", {})
    known = {x.casefold(): x for x in skill_options}
    for skill in resume.get("skills", []):
        known.setdefault(str(skill).casefold(), str(skill))
    with st.container(border=True):
        left, middle, right = st.columns(3)
        with left:
            role = st.selectbox("Job role", list(roles), index=0, key="discovery_role")
        with middle:
            city = st.selectbox("Preferred location", locations, key="discovery_city")
        with right:
            source = st.selectbox("Job source", ["Both", "Live jobs", "Saved local jobs"], key="discovery_source")
        left, right = st.columns(2)
        with left:
            job_type = st.selectbox("Job type", list(types), key="discovery_type")
        with right:
            page_limit = st.selectbox("Indian results per search", [20, 40, 60, 100], index=1, key="discovery_limit")
        selected_skills = st.multiselect("Preferred skills", sorted(known.values(), key=str.casefold), key="discovery_skills")
        search_now = st.button("Search jobs", type="primary", use_container_width=True)
    st.caption("Search checks your preferred city, then India-wide and international remote alternatives when full matches are scarce. Saved records are labelled separately.")
    params = (role, city, source, job_type, page_limit, tuple(selected_skills))
    if search_now or ("discovery_results" not in st.session_state and role != "All roles"):
        query = "" if role == "All roles" else query_overrides.get(role, role)
        with st.spinner("Searching and ranking vacancies..."):
            st.session_state["discovery_results"] = discover(query, roles[role], selected_skills, city, types[job_type], source, page_limit // 20)
        st.session_state["discovery_params"] = params
    if "discovery_results" not in st.session_state:
        with st.sidebar:
            st.markdown('<div class="sidebar-workspace-name">Job explorer</div>', unsafe_allow_html=True)
            st.caption("Select your preferences to start.")
        st.info("Choose a role and location, then click Search jobs.")
    elif st.session_state.get("discovery_params") != params:
        with st.sidebar:
            st.markdown('<div class="sidebar-workspace-name">Job explorer</div>', unsafe_allow_html=True)
            st.caption("New filters selected.")
        st.info("Click Search jobs to apply the updated preferences.")
    else:
        rows, errors, notices = st.session_state["discovery_results"]
        groups = {
            "All matches": rows,
            "Exact matches": [j for j in rows if j["exact"]],
            "Strong partial matches": [j for j in rows if not j["exact"] and j["score"] >= 60],
            "Other related matches": [j for j in rows if not j["exact"] and j["score"] < 60],
            "India-wide alternatives": [j for j in rows if j["region"] == "India-wide"],
            "International remote": [j for j in rows if j["region"] == "International remote"],
            "Saved local jobs": [j for j in rows if j["region"] == "Saved local"],
        }
        with st.sidebar:
            with st.container(key="results_navigation"):
                st.markdown('<div class="sidebar-workspace-name">Job explorer</div>', unsafe_allow_html=True)
                st.caption(f"{len(rows)} related listings")
                selected = st.radio("Match categories", list(groups), format_func=lambda x: f"{x} ({len(groups[x])})", label_visibility="collapsed", key="discovery_group")
                st.divider()
                st.caption("Exact = all selected preferences found. Partial = some preferences found. Scores are not hiring eligibility.")
        if errors:
            with st.expander("Provider diagnostics"):
                for error in errors:
                    st.warning(error)
        for notice in notices:
            st.caption(notice)
        if source == "Saved local jobs":
            st.info("Only saved local records are searched. Select Both to include India-wide and international live jobs.")
        st.caption("Live sources: Youth4work, Remotive and Jobicy. International results are remote listings; location eligibility and visa requirements must be checked. Saved jobs may be demo records, not live openings.")
        visible = groups[selected]
        st.subheader(f"{selected} · {len(visible)}")
        if not visible:
            st.info("No listings in this category. Try another match category, fewer preferences, or a broader role.")
        for index, job in enumerate(visible):
            with st.container(border=True):
                left, right = st.columns([4, 1])
                with left:
                    st.markdown(f"**{job['title']}**")
                    st.caption(f"{job['company']} · {job['location']} · {job['source']}")
                    st.caption(job["region"] + (" · Saved/demo record" if job["region"] == "Saved local" else ""))
                with right:
                    st.metric("Preference match", f"{job['score']}%")
                st.progress(job["score"] / 100)
                if job["matched"]:
                    st.write("**Matched skills:**", ", ".join(job["matched"]))
                if job["missing"]:
                    st.write("**Not detected:**", ", ".join(job["missing"]))
                if role != "All roles" and not job["role_exact"]:
                    st.caption("Related role rather than an exact title match.")
                if not job["location_ok"]:
                    st.caption("Outside your preferred location.")
                if types[job_type] and not job["type_ok"]:
                    st.caption("Different job type or job type not confirmed.")
                if job["salary"]:
                    st.write("Salary:", job["salary"])
                if job["posted"]:
                    st.caption(f"Posted: {job['posted']}")
                if job["url"] and job["url"].startswith(("https://", "http://")):
                    st.link_button("View / Apply", job["url"])
                if job["description"]:
                    with st.expander("Job details"):
                        st.write(job["description"][:12000])
