import re
import requests
import streamlit as st
from html import unescape
from ..models import Job


@st.cache_data(ttl=21600, show_spinner=False)
def fetch_remotive_feed(base, timeout):
    response = requests.get(base, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    return payload.get("jobs", []) if isinstance(payload, dict) else []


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
        items = fetch_remotive_feed(self.base, self.timeout)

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

            job = Job(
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
            job.job_type = str(item.get("job_type") or "")
            jobs.append(job)
        terms = set(re.findall(r"[a-z0-9+#.]+", query.lower()))
        def relevance(job):
            words = set(re.findall(r"[a-z0-9+#.]+", (job.title + " " + " ".join(job.skills) + " " + job.description).lower()))
            return len(terms & words)
        return sorted(jobs, key=relevance, reverse=True)[:limit]
