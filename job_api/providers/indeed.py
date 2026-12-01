import os
import requests
from ..models import Job

class IndeedClient:
    """
    Indeed adapter.

    IMPORTANT:
    Indeed's current official developer documentation is for partner/ATS
    integrations, not a general public job-search API. Therefore this class
    intentionally requires an approved/authorized provider endpoint instead
    of scraping Indeed.

    Set INDEED_PROVIDER_URL and INDEED_API_KEY only when you have a provider
    whose terms permit retrieving Indeed listings.
    """

    def __init__(self):
        self.base = os.getenv("INDEED_PROVIDER_URL", "").rstrip("/")
        self.api_key = os.getenv("INDEED_API_KEY", "")
        self.timeout = int(os.getenv("INDEED_TIMEOUT", "10"))

    def enabled(self):
        return bool(self.base and self.api_key)

    def search(self, query="", location="India", limit=20):
        if not self.enabled():
            return []

        headers = {"Authorization": f"Bearer {self.api_key}"}
        params = {"q": query, "location": location, "limit": limit}

        r = requests.get(self.base, params=params, headers=headers, timeout=self.timeout)
        r.raise_for_status()
        payload = r.json()

        if isinstance(payload, dict):
            items = payload.get("jobs") or payload.get("results") or payload.get("data") or []
        else:
            items = payload if isinstance(payload, list) else []

        return [self._normalize(x) for x in items if isinstance(x, dict)]

    def _normalize(self, x):
        skills = x.get("skills") or x.get("required_skills") or []
        if isinstance(skills, str):
            skills = [s.strip() for s in skills.split(",") if s.strip()]

        return Job(
            id=str(x.get("id") or x.get("job_id") or ""),
            title=x.get("title") or x.get("job_title") or "",
            company=x.get("company") or x.get("company_name") or "",
            location=x.get("location") or "",
            description=x.get("description") or "",
            skills=skills,
            url=x.get("url") or x.get("apply_url") or "",
            source="Indeed",
            salary=str(x.get("salary") or ""),
            posted_date=str(x.get("posted_date") or "")
        )
