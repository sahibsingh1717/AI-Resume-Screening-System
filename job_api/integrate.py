from .job_search import LiveJobSearch
from .resume_to_query import build_search_query


def search_jobs_for_resume(resume_skills, location="India", limit=20):
    """Return live jobs matched later by the Streamlit resume scorer."""
    query = build_search_query(resume_skills)
    client = LiveJobSearch()
    jobs = client.search(query=query, location=location, limit=limit)
    return jobs, client.provider_errors, client.providers_used, query
