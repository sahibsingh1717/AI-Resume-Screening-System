import os
from pathlib import Path
from dotenv import load_dotenv
from job_api.providers.indianapi import IndianAPIClient

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

location = input("Location (e.g. Chandigarh): ").strip() or "Chandigarh"
query = input("Job title/query (e.g. data analyst): ").strip() or "data analyst"

client = IndianAPIClient()
if not client.enabled():
    raise SystemExit("INDIANAPI_API_KEY is missing. Put your key in .env first.")

jobs = client.search(query=query, location=location, limit=10)
print(f"Found {len(jobs)} jobs from IndianAPI")
for job in jobs:
    print(f"- {job.title} | {job.company} | {job.location} | {job.posted_date}")
    print(f"  {job.url}")
