import io
import re
import streamlit as st
from pypdf import PdfReader
from docx import Document
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(page_title="AI Resume Screening", page_icon="📄", layout="wide")

def extract(file):
    data = file.getvalue()
    ext = file.name.lower().rsplit(".", 1)[-1]
    if ext == "pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
    if ext == "docx":
        doc = Document(io.BytesIO(data))
        return "\n".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])
    return data.decode("utf-8", errors="replace")

def similarity(a, b):
    try:
        vectors = TfidfVectorizer(ngram_range=(1, 2), stop_words="english").fit_transform([a, b])
        return float(cosine_similarity(vectors[0], vectors[1])[0, 0]) * 100
    except ValueError:
        return 0.0

roles = {
    "Data Analyst": "SQL Excel Python pandas statistics dashboards Power BI data visualization",
    "Machine Learning Engineer": "Python scikit-learn machine learning model training TensorFlow PyTorch feature engineering",
    "Software Developer": "Python Java JavaScript Git algorithms data structures APIs testing",
    "Web Developer": "HTML CSS JavaScript React Node.js REST API Git frontend backend",
    "Data Engineer": "SQL Python ETL Spark databases pipelines cloud data warehouse",
}
st.title("AI Resume Screening & Job Recommendation System")
st.caption("Compare resume text with a job description using TF-IDF and cosine similarity.")
uploaded = st.file_uploader("Upload your resume", type=["pdf", "docx", "txt"])
manual = st.text_area("Or paste resume text", height=160)
role = st.selectbox("Target job role", list(roles))
description = st.text_area("Job description", value=roles[role], key="jd_"+role, height=160)
if st.button("Analyze resume", type="primary"):
    try:
        resume = extract(uploaded) if uploaded else manual
        if not resume.strip() or not description.strip():
            st.warning("Provide readable resume text and a job description. Scanned PDFs may require OCR.")
        else:
            score = similarity(resume, description)
            st.metric("Text similarity", f"{score:.1f}%")
            st.progress(min(1.0, max(0.0, score / 100)))
            terms = sorted(set(re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{1,}", roles[role].lower())))
            found = [t for t in terms if re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", resume.lower())]
            missing = [t for t in terms if t not in found]
            left, right = st.columns(2)
            left.subheader("Matched role keywords")
            left.write(", ".join(found) or "None detected")
            right.subheader("Role keywords not detected")
            right.write(", ".join(missing) or "None")
            st.subheader("Suggested job roles")
            for name, value in sorted(((name, similarity(resume, text)) for name, text in roles.items()), key=lambda x: -x[1]):
                st.write(f"**{name}** — {value:.1f}% text similarity")
            st.info("Scores are keyword-based guidance, not hiring decisions or verified qualifications. Do not add skills you do not possess.")
    except Exception as exc:
        st.error(f"Could not read resume: {exc}")
