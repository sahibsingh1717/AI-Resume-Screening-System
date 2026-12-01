from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def calculate_similarity(resume_text, job_text):
    if not resume_text.strip() or not job_text.strip():
        return 0.0
    v = TfidfVectorizer(stop_words="english")
    m = v.fit_transform([resume_text, job_text])
    return round(float(cosine_similarity(m[0:1], m[1:2])[0][0] * 100), 2)

def skill_match(resume_skills, job_skills):
    r, j = set(map(str.lower, resume_skills)), set(map(str.lower, job_skills))
    matched = sorted(r & j)
    missing = sorted(j - r)
    score = round(len(matched) / len(j) * 100, 2) if j else 0
    return matched, missing, score

def combined_score(text_score, skill_score):
    return round(text_score * 0.5 + skill_score * 0.5, 2)
