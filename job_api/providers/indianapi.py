import os
import requests
from ..models import Job


class IndianAPIClient:
    """IndianAPI Jobs API adapter.

    Official API docs: https://indianapi.in/documentation/jobs-api
    Base URL: https://jobs.indianapi.in
    Authentication: x-api-key header
    Endpoint: GET /jobs

    The provider returns aggregated job listings and supports filters such as
    location/title according to the provider documentation.
    """

    def __init__(self):
        self.base = os.getenv("INDIANAPI_BASE", "https://jobs.indianapi.in").rstrip("/")
        self.api_key = os.getenv("INDIANAPI_API_KEY", "").strip()
        self.timeout = int(os.getenv("INDIANAPI_TIMEOUT", "20"))

    def enabled(self):
        return bool(self.api_key)

    def search(self, query="", location="India", limit=20, company="", experience="", job_type=""):
        if not self.enabled():
            return []

        params = {
            "limit": str(max(1, min(int(limit), 100))),
            "location": location or "",
            "title": query or "",
            "company": company or "",
            "experience": experience or "",
            "job_type": job_type or "",
        }
        params = {k: v for k, v in params.items() if v}

        headers = {
            "x-api-key": self.api_key,
            "accept": "application/json",
        }

        response = requests.get(
            f"{self.base}/jobs",
            params=params,
            headers=headers,
            timeout=self.timeout,
        )
        
        if response.status_code == 401:
            raise RuntimeError("IndianAPI returned 401 Unauthorized. Check INDIANAPI_API_KEY in .env.")
        if response.status_code == 422:
            raise RuntimeError(f"IndianAPI returned 422 validation error: {response.text[:500]}")
        if response.status_code == 429:
            raise RuntimeError("IndianAPI returned 429 rate limit exceeded. Check your API plan/usage.")
        response.raise_for_status()
        payload = response.json()

        if isinstance(payload, dict):
            items = payload.get("jobs") or payload.get("results") or payload.get("data") or []
        elif isinstance(payload, list):
            items = payload
        else:
            items = []

        return [self._normalize(item) for item in items if isinstance(item, dict)]

    @staticmethod
    def _normalize(item):
        skills = item.get("skills") or item.get("required_skills") or item.get("education_and_skills") or []
        if isinstance(skills, str):
            skills = [skills]

        description_parts = [
            item.get("job_description"),
            item.get("role_and_responsibility"),
            item.get("education_and_skills"),
            item.get("about_company"),
        ]
        description = "\n\n".join(str(x) for x in description_parts if x)

        return Job(
            id=str(item.get("id") or item.get("job_id") or ""),
            title=item.get("title") or item.get("job_title") or "",
            company=item.get("company") or item.get("company_name") or "",
            location=item.get("location") or "",
            description=description,
            skills=skills,
            url=item.get("apply_link") or item.get("url") or "",
            source="IndianAPI",
            salary=str(item.get("salary") or item.get("salary_range") or ""),
            posted_date=str(item.get("posted_date") or item.get("date_posted") or ""),
        )
