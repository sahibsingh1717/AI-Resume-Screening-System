"""Preference-based job discovery, not a hiring eligibility assessment."""
import re
from html import unescape
import requests
import streamlit as st

from job_api.providers.youth4work import Youth4workClient
from job_api.providers.remotive import RemotiveClient
from src.database import get_jobs


def norm(value):
    return re.sub(r"\s+", " ", re.sub(r"[/_-]+", " ", str(value or "").casefold())).strip()


def contains(text, term):
    term = norm(term)
    return bool(term and re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", norm(text)))


def job_row(job, region):
    return dict(title=job.title, company=job.company, location=job.location,
                description=job.description, skills=job.skills or [], url=job.url,
                source=job.source, salary=job.salary, posted=job.posted_date,
                job_type=getattr(job, "job_type", ""), region=region)


@st.cache_data(ttl=3600, show_spinner=False)
def jobicy_feed():
    response = requests.get("https://jobicy.com/api/jobs",
                            params={"count": 100}, timeout=10)
    response.raise_for_status()
    jobs = response.json().get("jobs", [])
    return [dict(title=j.get("jobTitle", ""), company=j.get("companyName", ""),
                 location=j.get("jobGeo", "Not specified"),
                 description=unescape(re.sub(r"<[^>]+>", " ", j.get("jobDescription") or "")),
                 skills=[], url=j.get("url", ""), source="Jobicy",
                 salary=" ".join(str(x) for x in [j.get("salaryCurrency"), j.get("salaryMin"), j.get("salaryMax"), j.get("salaryPeriod")] if x is not None) if j.get("salaryMin") else "",
                 posted=j.get("pubDate", ""), job_type=j.get("jobType") or [],
                 region="International remote") for j in jobs if j.get("jobTitle")]


@st.cache_data(ttl=3600, show_spinner=False)
def remoteok_feed():
    response = requests.get("https://remoteok.com/api", headers={"User-Agent": "ResumeScreeningJobExplorer/1.0"}, timeout=10)
    response.raise_for_status()
    return [dict(title=j.get("position", ""), company=j.get("company", ""),
                 location=j.get("location") or "Eligibility not specified",
                 description=unescape(re.sub(r"<[^>]+>", " ", j.get("description") or "")),
                 skills=j.get("tags") or [], url=j.get("url", ""), source="Remote OK",
                 salary="", posted=j.get("date", ""), job_type="", region="International remote")
            for j in response.json() if isinstance(j, dict) and j.get("position")]


def rank(row, aliases, skills, city, job_type):
    title = row["title"]
    body = " ".join([title, row.get("description") or "", " ".join(map(str, row.get("skills") or []))])
    role_exact = not aliases or any(contains(title, x) for x in aliases)
    # Related role: meaningful title/description keywords, not arbitrary substring matches.
    role_words = {w for a in aliases for w in norm(a).split() if w not in {"and", "or", "junior", "senior", "developer", "engineer", "intern", "internship", "executive", "analyst"}}
    related = role_exact or any(contains(body, w) for w in role_words)
    matched = [x for x in skills if contains(body, x)]
    missing = [x for x in skills if x not in matched]
    location = row.get("location", "")
    region = row.get("region", "")
    if city == "India":
        location_ok = region in {"Preferred location", "India-wide"} or (region == "Saved local" and norm(location) not in {"remote", "worldwide", "anywhere", "", "not disclosed"})
    elif city in {"Remote", "Worldwide"}:
        location_ok = region == "International remote" or any(contains(location, x) for x in ("remote", "worldwide", "anywhere"))
    else:
        location_ok = contains(location, city)
    raw_type = row.get("job_type") or ""
    kind = " ".join(map(str, raw_type)) if isinstance(raw_type, list) else str(raw_type)
    type_ok = not job_type or contains(kind, job_type)
    # No unrelated jobs unless user explicitly selected all roles and no skills.
    if not related and not matched:
        return None
    checks = ([role_exact] if aliases else []) + [x in matched for x in skills] + [location_ok] + ([type_ok] if job_type else [])
    score = round(100 * sum(checks) / len(checks))
    exact = all(checks)
    return {**row, "score": score, "exact": exact, "matched": matched, "missing": missing,
            "role_exact": role_exact, "location_ok": location_ok, "type_ok": type_ok,
            "type_known": bool(kind)}


def discover(query, aliases, skills, city, job_type, source, pages):
    rows, errors, notices = [], [], []
    def india(place, region, term, kind, n):
        try:
            jobs, more = Youth4workClient().search_selected(role=term, location=place, job_type=kind, max_pages=n)
            rows.extend(job_row(j, region) for j in jobs)
            if more:
                notices.append("Additional Youth4work pages may be available.")
        except Exception as exc:
            errors.append(f"Youth4work ({place}): {exc}")

    def best():
        return sum(1 for row in rows if (r := rank(row, aliases, skills, city, job_type)) and r["exact"])

    if source in {"Live jobs", "Both"}:
        if city not in {"Remote", "Worldwide"}:
            india(city, "India-wide" if city == "India" else "Preferred location", query, job_type, pages)
            if city != "India":
                india("India", "India-wide", query, job_type, pages)
            if best() < 3:
                # Relax role/type query, retain preference penalties in ranking.
                broad = next((s for s in skills if s), "")
                if not broad and aliases:
                    broad = next((w for w in norm(aliases[0]).split() if len(w) > 2 and w not in {"intern", "engineer", "developer"}), "")
                if broad != query or job_type:
                    india("India", "India-wide", broad, "", 1)
                # Try alternative role phrases, then a general feed if needed.
                for alternative in list(dict.fromkeys(aliases))[:3]:
                    if alternative.casefold() != query.casefold():
                        india("India", "India-wide", alternative, "", 1)
                if not any(rank(row, aliases, skills, city, job_type) for row in rows):
                    india("India", "India-wide", "", "", 1)
        if city in {"Remote", "Worldwide"} or best() < 3:
            try:
                rows.extend(job_row(j, "International remote") for j in RemotiveClient().search(query=query, location="Remote", limit=1000))
            except Exception as exc:
                errors.append(f"Remotive: {exc}")
            try:
                rows.extend(jobicy_feed())
            except Exception as exc:
                errors.append(f"Jobicy: {exc}")
            try:
                rows.extend(remoteok_feed())
            except Exception as exc:
                errors.append(f"Remote OK: {exc}")
    if source in {"Saved local jobs", "Both"}:
        try:
            rows.extend(dict(title=j["title"], company=j["company"], location=j["location"],
                             description=j["description"], skills=j["skills"], source="Local database",
                             url="", salary="", posted="", job_type="", region="Saved local") for j in get_jobs())
        except Exception as exc:
            errors.append(f"Local database: {exc}")
    unique = {}
    for row in rows:
        key = (norm(row["title"]), norm(row["company"]), norm(row["location"]), row["source"] == "Local database")
        ranked = rank(row, aliases, skills, city, job_type)
        if ranked and (key not in unique or ranked["score"] > unique[key]["score"]):
            unique[key] = ranked
    priority = {"Preferred location": 0, "India-wide": 1, "International remote": 2, "Saved local": 3}
    result = sorted(unique.values(), key=lambda j: (-j["score"], priority.get(j["region"], 4), j["title"].casefold()))
    return result, errors, list(dict.fromkeys(notices))
