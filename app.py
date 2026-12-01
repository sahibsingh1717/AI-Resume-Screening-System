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
/* A light, maritime workspace with a restrained animated contour pattern. */
.stApp {
    background-color: #f3f7fb;
    background-image: url('data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20width%3D%221100%22%20height%3D%22520%22%20viewBox%3D%220%200%201100%20520%22%3E%3Cpath%20fill%3D%22%23c9dff2%22%20fill-opacity%3D%22.40%22%20d%3D%22M0%20160C190%20270%20350%2024%20580%20110S920%20300%201100%2060V0H0Z%22%2F%3E%3Cpath%20fill%3D%22%23d4e6fa%22%20fill-opacity%3D%22.6%22%20d%3D%22M0%2080C180%20190%20370%200%20610%2080S930%20220%201100%200H0Z%22%2F%3E%3Cg%20fill%3D%22none%22%20stroke%3D%22%238aaec9%22%20stroke-opacity%3D%22.28%22%20stroke-width%3D%221.2%22%3E%3Cpath%20d%3D%22M-50%20105%20C190%20255%20335%20-20%20610%20105%20S940%20310%201150%2050%22%2F%3E%3Cpath%20d%3D%22M-50%20118%20C190%20268%20335%20-7%20610%20118%20S940%20323%201150%2063%22%2F%3E%3Cpath%20d%3D%22M-50%20131%20C190%20281%20335%206%20610%20131%20S940%20336%201150%2076%22%2F%3E%3Cpath%20d%3D%22M-50%20144%20C190%20294%20335%2019%20610%20144%20S940%20349%201150%2089%22%2F%3E%3Cpath%20d%3D%22M-50%20157%20C190%20307%20335%2032%20610%20157%20S940%20362%201150%20102%22%2F%3E%3Cpath%20d%3D%22M-50%20170%20C190%20320%20335%2045%20610%20170%20S940%20375%201150%20115%22%2F%3E%3Cpath%20d%3D%22M-50%20183%20C190%20333%20335%2058%20610%20183%20S940%20388%201150%20128%22%2F%3E%3Cpath%20d%3D%22M-50%20196%20C190%20346%20335%2071%20610%20196%20S940%20401%201150%20141%22%2F%3E%3Cpath%20d%3D%22M-50%20209%20C190%20359%20335%2084%20610%20209%20S940%20414%201150%20154%22%2F%3E%3Cpath%20d%3D%22M-50%20222%20C190%20372%20335%2097%20610%20222%20S940%20427%201150%20167%22%2F%3E%3Cpath%20d%3D%22M-50%20235%20C190%20385%20335%20110%20610%20235%20S940%20440%201150%20180%22%2F%3E%3Cpath%20d%3D%22M-50%20248%20C190%20398%20335%20123%20610%20248%20S940%20453%201150%20193%22%2F%3E%3Cpath%20d%3D%22M-50%20261%20C190%20411%20335%20136%20610%20261%20S940%20466%201150%20206%22%2F%3E%3C%2Fg%3E%3C%2Fsvg%3E');
    background-repeat: no-repeat;
    background-size: max(1050px, 85vw) auto;
    background-position: calc(100% + 100px) -85px;
    background-attachment: fixed;
    color: #182f47;
    animation: tide 16s ease-in-out infinite alternate;
    font-family: "Times New Roman", Times, serif;
}
@keyframes tide {
    from { background-position: calc(100% + 100px) -85px; }
    to { background-position: calc(100% + 20px) -15px; }
}
.stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp p, .stApp label, .stApp button, .stApp input, .stApp textarea,
.stApp li, .stApp a, [data-testid="stMetricValue"], [data-testid="stMetricLabel"],
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"] {
    font-family: "Times New Roman", Times, serif !important;
}
[data-testid="stHeader"] { background: rgba(243,247,251,.85); }
[data-testid="stMainBlockContainer"], .block-container {
    max-width: 1220px; padding-top: 2.7rem; padding-bottom: 4rem;
}
[data-testid="stSidebar"] {
    background: #fafcfe;
    border-right: 1px solid #d5e0eb;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #314b63; }
.workspace-brand {
    color: #203d59; padding: 0 0 1.15rem;
    border-bottom: 1px solid #d8e3ec; margin-bottom: .8rem;
}
.workspace-brand strong { font-size: 1.65rem; letter-spacing: -.035em; }
.workspace-brand small { display: block; color: #63768a; font-size: .92rem; margin-top: .25rem; }
[data-testid="stSidebar"] [role="radiogroup"] label {
    padding: .48rem .4rem; border-radius: 5px;
    transition: background .18s ease;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: #e7eff7; }
.workspace-heading {
    display: flex; align-items: flex-end; justify-content: space-between;
    gap: 1.5rem; padding: .6rem 0 1.25rem;
    border-bottom: 1px solid #b9ccde; margin-bottom: .6rem;
    animation: reveal .45s ease-out both;
}
.workspace-heading h1 {
    color: #153653; font-size: clamp(2rem, 3vw, 2.85rem) !important;
    font-weight: 700; line-height: 1.1; letter-spacing: -.035em;
    padding: 0; margin: 0 0 .55rem;
}
.workspace-heading p { margin: 0; color: #48637c; font-size: 1.1rem; }
.workspace-index {
    color: #45627d; border-left: 1px solid #b8cbdc;
    padding-left: 1.1rem; flex-shrink: 0; font-size: .94rem;
    line-height: 1.75; min-width: 126px;
}
.workspace-index span { color: #23738a; font-weight: bold; margin-right: .55rem; }
.stApp h2 { color: #183c5b; font-size: 1.75rem; font-weight: 700; padding-top: .65rem; }
.stApp h3 { color: #29465e; font-size: 1.38rem; }
.stApp hr { border-color: #d1dce7; }
[data-testid="stMetric"] {
    background: #fff; border: 1px solid #dce5ee; border-radius: 8px;
    padding: 1rem 1.1rem; box-shadow: 0 2px 5px #17334d09;
    position: relative; overflow: hidden; min-height: 98px;
    transition: transform .2s ease, box-shadow .2s ease;
}
[data-testid="stMetric"]::after {
    content: ""; position: absolute; top: 0; right: 0; width: 5px; height: 100%;
    background: #277a93;
}
[data-testid="stHorizontalBlock"] > div:nth-child(2) [data-testid="stMetric"]::after { background: #5473b9; }
[data-testid="stHorizontalBlock"] > div:nth-child(3) [data-testid="stMetric"]::after { background: #bd8a45; }
[data-testid="stMetricValue"] { color: #173e60; font-weight: 700; }
[data-testid="stMetric"]:hover { transform: translateY(-3px); box-shadow: 0 8px 18px #17334d16; }
[data-testid="stFileUploaderDropzone"] {
    background: rgba(255,255,255,.95); border: 1px dashed #8daec8;
    border-radius: 8px; padding: 1.5rem;
    transition: background .2s ease, border-color .2s ease;
}
[data-testid="stFileUploaderDropzone"]:hover {
    background: #eaf3fa; border-color: #277a93;
}
[data-testid="stExpander"] details, [data-testid="stForm"] {
    background: rgba(255,255,255,.96); border: 1px solid #d6e1eb; border-radius: 8px;
}
[data-testid="stDataFrame"] { border: 1px solid #d6e1eb; border-radius: 8px; overflow: hidden; }
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea { background: #fff; color: #182f47; }
.stButton button, .stDownloadButton button, .stLinkButton a,
[data-testid="stFormSubmitButton"] button {
    background: #235e82; color: white; border: 1px solid #235e82;
    border-radius: 6px; font-weight: 600;
    transition: background .18s ease, transform .18s ease, box-shadow .18s ease;
}
.stButton button:hover, .stDownloadButton button:hover, .stLinkButton a:hover,
[data-testid="stFormSubmitButton"] button:hover {
    background: #17476a; color: white; border-color: #17476a;
    transform: translateY(-1px); box-shadow: 0 4px 10px #17334d20;
}
.stApp button:focus-visible, .stApp a:focus-visible { outline: 2px solid #277a93; outline-offset: 3px; }
@keyframes reveal { from { opacity: 0; transform: translateY(7px); } to { opacity: 1; transform: translateY(0); } }
@media(max-width: 850px) {
    .workspace-heading { align-items: flex-start; flex-direction: column; gap: .7rem; }
    .workspace-index { display: none; }
    .stApp { background-size: 1000px auto; }
}
@media(prefers-reduced-motion: reduce) {
    .stApp, .workspace-heading { animation: none !important; }
    [data-testid="stMetric"], .stApp button, .stLinkButton a { transition: none; transform: none !important; }
}
</style>
""", unsafe_allow_html=True)
st.sidebar.markdown('<div class="workspace-brand"><strong>Resume workspace</strong><small>Screening and recruitment</small></div>', unsafe_allow_html=True)

page = st.sidebar.radio("Navigation", ["Resume Screening", "Job Management"])

if page == "Resume Screening":
    st.markdown("""
<div class="workspace-heading">
  <div>
    <h1>AI Resume Screening<br>&amp; Job Recommendation System</h1>
    <p>Review your resume and explore opportunities that match your skills.</p>
  </div>
  <div class="workspace-index"><span>01</span> Upload resume<br><span>02</span> Review matches<br><span>03</span> Explore jobs</div>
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
