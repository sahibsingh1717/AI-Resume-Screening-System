from dataclasses import dataclass, field
from typing import List

@dataclass
class Job:
    id: str
    title: str
    company: str
    location: str
    description: str
    skills: List[str] = field(default_factory=list)
    url: str = ""
    source: str = ""
    salary: str = ""
    posted_date: str = ""

    def as_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "description": self.description,
            "skills": self.skills,
            "url": self.url,
            "source": self.source,
            "salary": self.salary,
            "posted_date": self.posted_date,
        }
