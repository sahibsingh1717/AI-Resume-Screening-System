import re
import requests
from html import unescape
from ..models import Job


class RemotiveClient:
    """Public Remotive remote-jobs API adapter used as a fallback provider.

    Remotive's public API is documented at https://remotive.com/remote-jobs/api.
    The public feed is remote-only and may be delayed, so it is intentionally
    presented as a fallback rather than as a replacement for Joblet.
    """

    def __init__(self):
        self.base = "https://remotive.com/api/remote-jobs"
        self.timeout = int(__import__("os").getenv("REMOTIVE_TIMEOUT", "15"))

    @staticmethod
    def _strip_html(value):
        text = re.sub(r"<[^>]+>", " ", value or "")
        return re.sub(r"\s+", " ", unescape(text)).strip()

    @staticmethod
    def _location_matches(job_location, requested_location):
        if not requested_location:
            return True
        requested = requested_location.strip().lower()
        if requested in {"remote", "worldwide", "anywhere"}:
            return True
        location = (job_location or "").lower()
        # Remote listings often use country/region names rather than a city.
        return requested in location or location in requested or "worldwide" in location

    def search(self, query="", location="India", limit=20):
        params = {"search": query, "limit": min(max(limit * 3, 20), 100)}
        response = requests.get(self.base, params=params, timeout=self.timeout)
        response.raise_for_status()
        payload = response.json()
        items = payload.get("jobs", []) if isinstance(payload, dict) else []

        jobs = []
        for item in items:
            if not isinstance(item, dict):
                continue
            candidate_location = item.get("candidate_required_location") or "Remote"
            if not self._location_matches(candidate_location, location):
                continue

            description = self._strip_html(item.get("description", ""))
            tags = item.get("tags") or []
            if isinstance(tags, str):
                tags = [x.strip() for x in tags.split(",") if x.strip()]

            jobs.append(
                Job(
                    id=str(item.get("id") or ""),
                    title=item.get("title") or "",
                    company=item.get("company_name") or "",
                    location=candidate_location,
                    description=description,
                    skills=tags,
                    url=item.get("url") or "",
                    source="Remotive",
                    salary=str(item.get("salary") or ""),
                    posted_date=str(item.get("publication_date") or ""),
                )
            )
            if len(jobs) >= limit:
                break
        return jobs
