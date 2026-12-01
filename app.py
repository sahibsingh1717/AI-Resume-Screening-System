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

st.set_page_config(page_title="AI Resume Screening", layout="wide")
st.markdown("""
<style>
/* Editorial palette: ivory, deep teal, terracotta and ochre. */
.stApp {
    background: #f8f5ee;
    color: #253d3a;
    font-family: "Times New Roman", Times, serif;
}
.stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp p, .stApp label, .stApp button, .stApp input,
.stApp textarea, .stApp li, .stApp a,
[data-testid="stMetricValue"], [data-testid="stMetricLabel"],
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"],
[data-testid="stFileUploaderDropzoneInstructions"] {
    font-family: "Times New Roman", Times, serif !important;
}
[data-testid="stHeader"] { background: rgba(248,245,238,.94); }
[data-testid="stMainBlockContainer"], .block-container {
    max-width: 1250px;
    padding-top: 3.6rem;
    padding-bottom: 4rem;
}
[data-testid="stSidebar"] {
    background: #eee8db;
    border-right: 1px solid #d8cfbc;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #253d3a;
}
.sidebar-name {
    font: bold 1.45rem "Times New Roman", Times, serif;
    color: #174b48;
    border-bottom: 2px solid #b66b51;
    padding: .25rem 0 1rem;
    margin-bottom: 1rem;
}
.resume-hero {
    background: #194c49;
    background-image: linear-gradient(115deg,#194c49 0%,#235f59 100%);
    border-radius: 5px 5px 24px 5px;
    border-left: 7px solid #d3a85b;
    padding: clamp(1.3rem, 3vw, 2.5rem);
    margin-bottom: 1.2rem;
    box-shadow: 0 8px 24px rgba(37,61,58,.10);
    animation: appear .35s ease-out;
}
.resume-hero h1 {
    font-size: clamp(2rem, 3.6vw, 3.2rem) !important;
    color: #fff8e8 !important;
    line-height: 1.12;
    margin: .5rem 0 .75rem;
    padding: 0;
    letter-spacing: -.025em;
}
.resume-hero p { color: #e9e8d6 !important; font-size: 1.12rem; margin: 0; }
.resume-hero .eyebrow {
    color: #f4cc83;
    text-transform: uppercase;
    font: bold .78rem "Times New Roman", Times, serif;
    letter-spacing: .17em;
}
.stApp h2 {
    color: #194c49;
    font-size: 1.9rem;
    border-left: 4px solid #b66b51;
    padding-left: .65rem;
}
.stApp h3 { color: #254d49; font-size: 1.45rem; }
[data-testid="stMetric"] {
    background: #fffdf8;
    border: 1px solid #e0d9c9;
    border-top: 4px solid #176b65;
    border-radius: 9px;
    padding: 1rem 1.15rem;
    box-shadow: 0 3px 9px rgba(37,61,58,.05);
    transition: transform .18s ease, box-shadow .18s ease;
}
[data-testid="stHorizontalBlock"] > div:nth-child(2) [data-testid="stMetric"] { border-top-color: #b66b51; }
[data-testid="stHorizontalBlock"] > div:nth-child(3) [data-testid="stMetric"] { border-top-color: #c59a45; }
[data-testid="stMetricValue"] { color: #174b48; }
[data-testid="stFileUploaderDropzone"] {
    background: #fffdf8;
    border: 1px dashed #8ca59a;
    border-radius: 12px;
    padding: 1.2rem;
    transition: border-color .18s ease, background .18s ease;
}
[data-testid="stFileUploaderDropzone"]:hover { border-color: #176b65; background: #f0f6ef; }
[data-testid="stExpander"] details, [data-testid="stForm"] {
    background: #fffdf8;
    border: 1px solid #ddd5c5;
    border-radius: 9px;
}
[data-testid="stDataFrame"] { border: 1px solid #ddd5c5; border-radius: 8px; overflow: hidden; }
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea {
    background: #fffdf8;
    color: #253d3a;
}
.stButton button, .stDownloadButton button, .stLinkButton a,
[data-testid="stFormSubmitButton"] button {
    background: #176b65;
    color: #fffdf8;
    border: 1px solid #176b65;
    border-radius: 7px;
    transition: transform .18s ease, background .18s ease, box-shadow .18s ease;
}
.stButton button:hover, .stDownloadButton button:hover, .stLinkButton a:hover,
[data-testid="stFormSubmitButton"] button:hover {
    background: #124e49;
    color: white;
    border-color: #124e49;
    box-shadow: 0 4px 12px rgba(23,107,101,.18);
    transform: translateY(-1px);
}
.stApp button:focus-visible, .stApp a:focus-visible {
    outline: 2px solid #a76442;
    outline-offset: 3px;
}
[data-testid="stMetric"]:hover { transform: translateY(-2px); box-shadow: 0 6px 14px rgba(37,61,58,.10); }
.stApp hr { border-color: #ddd5c5; }
@keyframes appear { from { opacity: .6; transform: translateY(5px); } to { opacity: 1; transform: translateY(0); } }
@media (prefers-reduced-motion: reduce) {
    .resume-hero { animation: none; }
    [data-testid="stMetric"], .stApp button, .stLinkButton a { transition: none; }
    [data-testid="stMetric"]:hover, .stApp button:hover, .stLinkButton a:hover { transform: none; }
}
</style>
<div class="resume-hero">
    <div class="eyebrow">Career screening workspace</div>
    <h1>AI Resume Screening &amp; Job Recommendation System</h1>
    <p>Assess your resume, identify skill gaps and discover relevant job opportunities.</p>
</div>
""", unsafe_allow_html=True)
st.sidebar.markdown('<div class="sidebar-name">Resume Workspace</div>', unsafe_allow_html=True)

page = st.sidebar.radio("Navigation", ["Resume Screening", "Job Management"])

if page == "Resume Screening":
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
