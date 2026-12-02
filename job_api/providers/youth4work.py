import re
import requests
import streamlit as st
from ..models import Job

URL = "https://mcp.youth4work.com/api/v1/public/tools/search_jobs"


@st.cache_data(ttl=300, show_spinner=False)
def fetch_job_page(city, query, page=1, job_type=""):
    body = {"page": page}
    if city:
        body["city"] = city[:100]
    if query:
        body["query"] = query[:100]
    if job_type:
        body["type"] = job_type
    response = requests.post(URL, json=body, timeout=15)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        raise ValueError("Unexpected Youth4work response")
    results = payload["results"]
    return results, bool(payload.get("hasMore", len(results) >= 20))


def fetch_jobs(city, query):
    return fetch_job_page(city, query)[0]


class Youth4workClient:
    def search(self, query="", location="India", limit=20):
        city = location.strip()
        if city.lower() in {"india", "pan india", "all india", ""}:
            city = ""
        # Fetch city vacancies without an overly restrictive multi-skill query.
        items = fetch_jobs(city, "")
        jobs = self._normalize(items)
        terms = set(re.findall(r"[a-z0-9+#.]+", query.lower()))
        def relevance(job):
            return len(terms & set(re.findall(r"[a-z0-9+#.]+", job.description.lower())))
        return sorted(jobs, key=relevance, reverse=True)[:limit]

    def search_selected(self, role="", location="India", job_type="", max_pages=3):
        """Search actual provider pages using the selected role and city."""
        city = location.strip()
        if city.lower() in {"india", "pan india", "all india"}:
            city = ""
        items = []
        more = False
        for page in range(1, min(50, max(1, max_pages)) + 1):
            batch, more = fetch_job_page(city, role, page, job_type)
            items.extend(batch)
            if not more or not batch:
                break
        jobs = self._normalize(items)
        unique = {}
        for job in jobs:
            key = job.id or (job.title, job.company, job.location)
            unique.setdefault(key, job)
        return list(unique.values()), more

    @staticmethod
    def _normalize(items):
        jobs = []
        for item in items:
            if not isinstance(item, dict) or not item.get("title"):
                continue
            skills = item.get("skills") or []
            if isinstance(skills, str):
                skills = [s.strip() for s in skills.split(",") if s.strip()]
            skills = [str(s) for s in skills if s] if isinstance(skills, list) else []
            salary = item.get("salaryLakhsPerYear")
            description = " ".join(str(x) for x in [
                item.get("title"), item.get("summary"), item.get("description"),
                ", ".join(skills), item.get("type"), item.get("experienceYears")
            ] if x)
            job = Job(
                id=str(item.get("id") or ""), title=str(item["title"]),
                company=str(item.get("company") or "Not disclosed"),
                location=str(item.get("city") or "Not disclosed"),
                description=description, skills=skills,
                url=str(item.get("url") or ""), source="Youth4work",
                salary=f"INR {salary} lakh/year" if salary else "",
                posted_date=str(item.get("posted") or "")
            )
            job.job_type = str(item.get("type") or "")
            jobs.append(job)
        return jobs
