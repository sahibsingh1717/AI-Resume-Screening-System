import re

SKILLS = [
"python","java","c++","c","sql","html","css","javascript","bootstrap","react",
"flask","django","rest api","git","github","pandas","numpy","matplotlib","seaborn",
"power bi","excel","tableau","scikit-learn","machine learning","deep learning",
"tensorflow","keras","pytorch","opencv","nlp","natural language processing",
"statistics","data analysis","data visualization","artificial intelligence",
"mysql","mongodb","aws","azure","docker"
]

def clean_text(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9+#.\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def extract_skills(text):
    cleaned = clean_text(text)
    found = []
    for skill in SKILLS:
        if re.search(r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])", cleaned):
            found.append(skill)
    return sorted(set(found))

def extract_sections(text):
    cleaned = clean_text(text)
    names = ["education","experience","projects","skills","certifications"]
    return {x: True for x in names if x in cleaned}
