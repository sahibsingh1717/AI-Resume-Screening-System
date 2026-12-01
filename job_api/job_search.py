import os

from .providers.indianapi import IndianAPIClient
from .providers.joblet import JobletClient
from .providers.remotive import RemotiveClient
from .providers.indeed import IndeedClient


class LiveJobSearch:
    """Search configured live-job providers and normalize their results."""

    def __init__(self):
        self.provider_errors = []
        self.providers_used = []
        self.indianapi = IndianAPIClient()
        self.joblet = JobletClient()
        self.remotive = RemotiveClient()
        self.indeed = IndeedClient()

    def search(self, query="", location="India", limit=20):
        jobs = []

        # IndianAPI is the preferred provider for location-specific Indian jobs.
        if os.getenv("INDIANAPI_ENABLED", "false").lower() == "true":
            if not self.indianapi.enabled():
                self.provider_errors.append(
                    "IndianAPI: API key is missing. Add INDIANAPI_API_KEY to .env."
                )
            else:
                try:
                    found = self.indianapi.search(query=query, location=location, limit=limit)
                    jobs.extend(found)
                    if found:
                        self.providers_used.append("IndianAPI")
                except Exception as exc:
                    self.provider_errors.append(f"IndianAPI: {exc}")

        # Keep Joblet as a secondary live provider.
        if os.getenv("JOBLET_ENABLED", "false").lower() == "true":
            try:
                found = self.joblet.search(query=query, location=location, limit=limit)
                jobs.extend(found)
                if found:
                    self.providers_used.append("Joblet.ai")
            except Exception as exc:
                self.provider_errors.append(f"Joblet.ai: {exc}")

        if os.getenv("INDEED_ENABLED", "false").lower() == "true":
            try:
                found = self.indeed.search(query=query, location=location, limit=limit)
                jobs.extend(found)
                if found:
                    self.providers_used.append("Indeed")
            except Exception as exc:
                self.provider_errors.append(f"Indeed: {exc}")

        # Remote-only fallback when the location-specific providers return nothing.
        if os.getenv("REMOTIVE_ENABLED", "true").lower() == "true" and not jobs:
            try:
                found = self.remotive.search(query=query, location=location, limit=limit)
                jobs.extend(found)
                if found:
                    self.providers_used.append("Remotive")
            except Exception as exc:
                self.provider_errors.append(f"Remotive: {exc}")

        unique = {}
        for job in jobs:
            key = (
                (job.title or "").strip().lower(),
                (job.company or "").strip().lower(),
                (job.location or "").strip().lower(),
            )
            if key not in unique:
                unique[key] = job

        return list(unique.values())[:limit]
