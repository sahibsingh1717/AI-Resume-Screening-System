import sys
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
from src.database import get_jobs, save_job
from job_api.integrate import search_jobs_for_resume

st.set_page_config(page_title="AI Resume Screening", layout="wide", initial_sidebar_state="collapsed")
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
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stSidebarCollapseButton"] { display: none !important; }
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
</style>
""", unsafe_allow_html=True)

page = st.radio("Navigation", ["Resume Screening", "Job Management"], horizontal=True, label_visibility="collapsed", key="main_navigation")

if page == "Resume Screening":
    st.markdown("""
<div class="lightfield-hero">
    <h1>Find the right role.<br>Start with your resume.</h1>
    <p>AI resume screening and job recommendations. Understand your strengths, improve ATS compatibility and explore relevant openings.</p>
    <div class="feature-strip"><span>Resume analysis</span><span>ATS scoring</span><span>Live job search</span></div>
</div>
""", unsafe_allow_html=True)
    st.header("Upload Resume")
    uploaded = st.file_uploader("Upload a PDF resume", type=["pdf"])

    if uploaded:
        path = ROOT / "uploads" / uploaded.name
        path.write_bytes(uploaded.getvalue())

        try:
            raw = extract_text_from_pdf(str(path))
            cleaned = clean_text(raw)
            skills = extract_skills(raw)
            sections = extract_sections(raw)

            st.success("Resume processed successfully.")

            a, b, c = st.columns(3)
            a.metric("Characters", len(raw))
            b.metric("Skills Found", len(skills))
            c.metric("Sections", len(sections))

            st.subheader("Extracted Skills")
            st.write(", ".join(skills) if skills else "No skills detected")

            st.subheader("Detected Sections")
            st.write(", ".join(sections) if sections else "No standard sections detected")

            # ATS compatibility score (transparent heuristic, not a vendor ATS score)
            st.divider()
            st.header("ATS Resume Compatibility Score")
            ats_result = calculate_ats_score(raw, skills=skills, sections=sections)
            ats_col1, ats_col2 = st.columns([1, 2])
            ats_col1.metric("ATS Compatibility", f"{ats_result['score']}/100")
            ats_col1.progress(ats_result["score"] / 100)
            ats_col2.caption(
                "Estimated score based on contact details, resume sections, searchable skills, "
                "text readability, and achievement formatting. This is not an official score "
                "from any commercial ATS."
            )
            st.subheader("Score Breakdown")
            st.dataframe(
                pd.DataFrame([{"Category": k, "Points": v} for k, v in ats_result["breakdown"].items()]),
                use_container_width=True,
                hide_index=True
            )
            st.caption(f"Resume length: {ats_result['word_count']} words • Skills identified: {ats_result['skills_count']}")
            st.subheader("ATS Improvement Suggestions")
            for suggestion in ats_result["suggestions"]:
                st.write(f"• {suggestion}")

            with st.expander("View extracted text"):
                st.text_area("Resume", raw, height=250)

            # ---------------------------------------------------------
            # LIVE JOB RECOMMENDATIONS
            # ---------------------------------------------------------
            st.divider()
            st.header("Live Job Recommendations")
            st.caption("Jobs are fetched from the configured live job API and then matched against your resume.")

            location = st.text_input("Job Location", value="India", help="Enter an Indian city such as Ludhiana, Jalandhar, Mohali or Chandigarh, or Remote.")
            st.caption("Indian city listings: Youth4work. For remote listings, enter Remote (Remotive feed may be delayed by 24 hours).")

            if not skills:
                st.warning("No skills were detected from the resume, so live job matching may be limited.")
            else:
                with st.spinner("Searching live jobs and calculating resume match scores..."):
                    live_jobs, provider_errors, providers_used, search_query = search_jobs_for_resume(
                        resume_skills=skills,
                        location=location,
                        limit=20
                    )

                if providers_used:
                    st.caption(f"Live source(s): {', '.join(providers_used)} • Query: {search_query}")
                if provider_errors:
                    with st.expander("Provider diagnostics"):
                        for provider_error in provider_errors:
                            st.warning(provider_error)

                if live_jobs:
                    results = []

                    for job in live_jobs:
                        job_description = job.description or ""

                        # Use API-provided skills when available.
                        # If a provider does not return a skill list, use the
                        # existing resume skill matcher with an empty list.
                        job_skills = job.skills or []

                        sim = calculate_similarity(cleaned, job_description)
                        matched, missing, skill_score = skill_match(skills, job_skills)
                        final_score = combined_score(sim, skill_score)

                        results.append({
                            "Job": job.title or "Untitled Job",
                            "Company": job.company or "Unknown Company",
                            "Location": job.location or location,
                            "Match Score": final_score,
                            "Text Similarity": sim,
                            "Skill Score": skill_score,
                            "Matched Skills": ", ".join(matched),
                            "Missing Skills": ", ".join(missing),
                            "Source": job.source,
                            "Apply URL": job.url,
                            "Salary": job.salary,
                            "Posted": job.posted_date,
                            "_job": job
                        })

                    df = pd.DataFrame(results)

                    if not df.empty:
                        df = df.sort_values("Match Score", ascending=False).reset_index(drop=True)

                        st.dataframe(
                            df[["Job", "Company", "Location", "Match Score", "Skill Score", "Source"]],
                            use_container_width=True,
                            hide_index=True
                        )

                        st.subheader("Job Details")

                        for _, r in df.iterrows():
                            with st.expander(f'{r["Job"]} — {r["Company"]} — {r["Match Score"]}%'):
                                x, y, z = st.columns(3)
                                x.metric("Overall Match", f'{r["Match Score"]}%')
                                y.metric("Text Similarity", f'{r["Text Similarity"]}%')
                                z.metric("Skill Score", f'{r["Skill Score"]}%')

                                st.write("**Company:**", r["Company"])
                                st.write("**Location:**", r["Location"])
                                st.write("**Source:**", r["Source"])

                                if r["Salary"]:
                                    st.write("**Salary:**", r["Salary"])
                                if r["Posted"]:
                                    st.write("**Posted:**", r["Posted"])

                                st.write("**Matched Skills:**", r["Matched Skills"] or "None")
                                st.write("**Missing Skills:**", r["Missing Skills"] or "None")

                                if r["Apply URL"]:
                                    st.link_button("View / Apply", r["Apply URL"])

                                if r["_job"].description:
                                    st.write("**Job Description:**")
                                    st.write(r["_job"].description)

                    else:
                        st.info("The live API returned no usable jobs.")
                else:
                    st.warning(
                        "No live jobs were returned by the enabled providers. "
                        "Open Provider diagnostics above for the exact API error. "
                        "Try a different Indian city or India for nationwide jobs, or check provider diagnostics."
                    )

            st.divider()
            st.header("Local Database Jobs")

            local_results = []
            for job in get_jobs():
                sim = calculate_similarity(cleaned, job["description"])
                matched, missing, skill_score = skill_match(skills, job["skills"])

                local_results.append({
                    "Job": job["title"],
                    "Company": job["company"],
                    "Location": job["location"],
                    "Match Score": combined_score(sim, skill_score),
                    "Text Similarity": sim,
                    "Skill Score": skill_score,
                    "Matched Skills": ", ".join(matched),
                    "Missing Skills": ", ".join(missing)
                })

            if local_results:
                local_df = pd.DataFrame(local_results).sort_values(
                    "Match Score", ascending=False
                )
                st.dataframe(
                    local_df[["Job", "Company", "Location", "Match Score", "Skill Score"]],
                    use_container_width=True,
                    hide_index=True
                )

        except Exception as e:
            st.error(f"Could not process PDF: {e}")

elif page == "Job Management":
    st.header("Job Management")

    with st.form("job"):
        title = st.text_input("Job Title")
        company = st.text_input("Company")
        location = st.text_input("Location")
        description = st.text_area("Job Description")
        skills = st.text_input("Required Skills (comma separated)")

        if st.form_submit_button("Save Job"):
            try:
                save_job(
                    title,
                    company,
                    location,
                    description,
                    [x.strip().lower() for x in skills.split(",") if x.strip()]
                )
                st.success("Job saved to MySQL.")
            except Exception as e:
                st.error(f"MySQL save failed: {e}. The screening page still works with demo/local jobs.")

    jobs = get_jobs()
    if jobs:
        st.dataframe(pd.DataFrame(jobs), use_container_width=True, hide_index=True)
