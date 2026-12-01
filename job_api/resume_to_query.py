def build_search_query(skills, max_skills=8):
    """
    Converts extracted resume skills into a compact job-search query.
    Example:
      ["python", "pandas", "sql", "machine learning"]
      -> "python pandas sql machine learning"
    """
    cleaned = []
    for skill in skills:
        s = str(skill).strip()
        if s and s.lower() not in [x.lower() for x in cleaned]:
            cleaned.append(s)
    return " ".join(cleaned[:max_skills])
