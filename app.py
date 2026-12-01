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

st.set_page_config(page_title="AI Resume Screening", page_icon="📄", layout="wide")
st.title("📄 AI Resume Screening & Job Recommendation System")
st.caption("Python • NLP • Machine Learning • Live Job API • MySQL • Streamlit")

page = st.sidebar.radio("Navigation", ["Resume Screening", "Job Management", "Project Info"])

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
            st.header("📊 ATS Resume Compatibility Score")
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
            st.header("🌐 Live Job Recommendations")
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
                                    st.link_button("🔗 View / Apply", r["Apply URL"])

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
            st.header("💾 Local Database Jobs")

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
    st.header("💼 Job Management")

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

else:
    st.header("📘 Project Information")

    st.markdown("""
### Objective
Automatically screen resumes, extract skills, compare resumes with job descriptions,
identify skill gaps, and recommend suitable jobs.

### Modules
1. Resume PDF Processing
2. Text Cleaning
3. Skill Extraction
4. NLP Text Similarity
5. Skill Matching
6. Live Job API Integration
7. Job Recommendation
8. MySQL Database
9. Streamlit Dashboard
10. ATS Resume Compatibility Scoring

### Live API Integration
The application uses IndianAPI Jobs API as the preferred live provider for location-specific
Indian job searches. Joblet.ai is retained as a secondary provider, with Remotive as a
remote-jobs fallback. An Indeed adapter is included only for authorized provider access.

### ML/NLP
TF-IDF and cosine similarity are used for text matching. Skill matching is combined
with text similarity to calculate an overall software-generated match score.
""")
