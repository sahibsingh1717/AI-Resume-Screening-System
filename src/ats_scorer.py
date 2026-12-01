"""Heuristic ATS compatibility score for extracted resume text.

This is a transparent project-level estimate, not a score from any commercial ATS.
"""
import re

SECTION_PATTERNS = {
    "Education": r"\b(education|academic background|qualification)\b",
    "Experience": r"\b(experience|work history|employment|internship)\b",
    "Skills": r"\b(technical skills|skills|core competencies|technologies)\b",
    "Projects": r"\b(projects|personal projects|academic projects)\b",
    "Certifications": r"\b(certifications?|licenses|courses)\b",
}


def calculate_ats_score(resume_text, skills=None, sections=None):
    """Return score, category breakdown, and actionable suggestions."""
    text = (resume_text or "").strip()
    lower = text.lower()
    words = re.findall(r"\b[\w+#.-]+\b", text)
    word_count = len(words)
    skills = skills or []
    sections = sections or {}

    breakdown = {}
    suggestions = []

    # Contact details: 10 points for an email and 10 for a phone number.
    contact = 0
    if re.search(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", text, re.I):
        contact += 10
    else:
        suggestions.append("Add a professional email address near the top of the resume.")
    if re.search(r"(?:\+?\d[\d\s().-]{7,}\d)", text):
        contact += 10
    else:
        suggestions.append("Add a phone number with country/area code if appropriate.")
    breakdown["Contact Information"] = contact

    # Core resume sections: 6 points each, 30 total.
    section_score = 0
    for label, pattern in SECTION_PATTERNS.items():
        found = bool(re.search(pattern, lower)) or label.lower() in sections
        if found:
            section_score += 6
        else:
            suggestions.append(f"Consider adding a clearly labeled {label} section if relevant.")
    breakdown["Resume Sections"] = section_score

    # Extracted skills are a rough indicator of searchable skill content.
    skill_score = min(15, len(set(skills)) * 3)
    breakdown["Skills / Keywords"] = skill_score
    if len(set(skills)) < 5:
        suggestions.append("Include relevant technical and role-specific keywords naturally in your skills and project descriptions.")

    # Readability / text extraction quality and resume length.
    readability = 0
    if 250 <= word_count <= 1200:
        readability += 12
    elif 150 <= word_count < 250 or 1200 < word_count <= 1600:
        readability += 8
    elif 80 <= word_count < 150 or 1600 < word_count <= 2000:
        readability += 4
    else:
        suggestions.append("Aim for concise, readable resume content; check that PDF text extraction captured all sections.")
    if len(text) >= 500 and text.count("\n") >= 3:
        readability += 8
    elif len(text) >= 300:
        readability += 4
    else:
        suggestions.append("Use clear section headings and separate lines; avoid image-only or highly complex layouts.")
    breakdown["Readability / Length"] = min(20, readability)

    # Evidence of accomplishments: measurable outcomes and action-oriented bullets.
    quantified = len(re.findall(r"\b\d+(?:\.\d+)?\s*(?:%|x|k|m|\+)?\b", text))
    bullet_lines = sum(1 for line in text.splitlines() if re.match(r"\s*[-*•▪]\s+", line))
    achievement_score = min(10, quantified * 2) + min(5, bullet_lines)
    breakdown["Achievements / Formatting"] = min(15, achievement_score)
    if quantified < 2:
        suggestions.append("Add measurable outcomes where truthful (for example, project results, time saved, or dataset size).")
    if bullet_lines < 3:
        suggestions.append("Use concise bullet points for projects, experience, and achievements.")

    score = max(0, min(100, sum(breakdown.values())))
    if not suggestions:
        suggestions.append("Keep the resume tailored to each job description and review it before submitting.")

    return {
        "score": score,
        "breakdown": breakdown,
        "suggestions": suggestions,
        "word_count": word_count,
        "skills_count": len(set(skills)),
    }
