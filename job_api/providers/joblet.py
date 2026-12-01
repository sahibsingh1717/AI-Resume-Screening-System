import os
import requests
from urllib.parse import urljoin
from ..models import Job

class JobletClient:
    """
    Adapter for Joblet.ai's public job-search API.

    The public Joblet connector documentation identifies:
      - https://joblet.ai/api as the API base
      - live job search by title/keywords, company, location and employment type
      - job details including description, requirements, salary and apply link
      - no API key required for the public search API

    Endpoint paths can change, so JOBLET_SEARCH_PATH and
    JOBLET_DETAILS_PATH can be overridden in .env if needed.
    """

    def __init__(self):
        self.base = os.getenv("JOBLET_API_BASE", "https://joblet.ai/api").rstrip("/") + "/"
        self.timeout = int(os.getenv("JOBLET_TIMEOUT", "10"))
        self.search_path = os.getenv("JOBLET_SEARCH_PATH", "jobs/search")
        self.details_path = os.getenv("JOBLET_DETAILS_PATH", "jobs")

    def search(self, query="", location="India", company="", employment_type="", limit=20):
        params = {
            "q": query,
            "location": location,
            "company": company,
            "employment_type": employment_type,
            "limit": limit,
        }
        params = {k: v for k, v in params.items() if v not in ("", None)}
        url = urljoin(self.base, self.search_path)

        r = requests.get(url, params=params, timeout=self.timeout)
        r.raise_for_status()
        payload = r.json()
        return self._normalize_list(payload)

    def details(self, job_id):
        url = urljoin(self.base, f"{self.details_path}/{job_id}")
        r = requests.get(url, timeout=self.timeout)
        r.raise_for_status()
        return self._normalize_one(r.json())

    def _normalize_list(self, payload):
        if isinstance(payload, list):
            items = payload
        elif isinstance(payload, dict):
            items = payload.get("jobs") or payload.get("results") or payload.get("data") or []
        else:
            items = []

        return [self._normalize_one(x) for x in items if isinstance(x, dict)]

    def _normalize_one(self, x):
        skills = x.get("skills") or x.get("required_skills") or x.get("requirements") or []
        if isinstance(skills, str):
            skills = [s.strip() for s in skills.split(",") if s.strip()]

        location = x.get("location") or x.get("job_location") or ""
        if isinstance(location, dict):
            location = ", ".join(str(v) for v in location.values() if v)

        return Job(
            id=str(x.get("id") or x.get("job_id") or x.get("jobId") or ""),
            title=x.get("title") or x.get("job_title") or "",
            company=x.get("company") or x.get("company_name") or "",
            location=location,
            description=x.get("description") or x.get("job_description") or "",
            skills=skills,
            url=x.get("apply_url") or x.get("url") or x.get("apply_link") or "",
            source="Joblet.ai",
            salary=str(x.get("salary") or x.get("salary_range") or ""),
            posted_date=str(x.get("posted_date") or x.get("date_posted") or "")
        )
