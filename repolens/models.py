from __future__ import annotations
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

Intent = Literal["REPO_SEARCH", "REPO_COMPARE", "REPO_VERIFY", "PROJECT_DISCOVERY", "OFF_TOPIC", "AMBIGUOUS"]
VerifyStatus = Literal["static_evidence_found", "static_evidence_not_found", "unknown"]


class Requirements(BaseModel):
    goal: str = ""
    required_features: list[str] = Field(default_factory=list)
    preferred_features: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    exclusions: list[str] = Field(default_factory=list)
    license_pref: str | None = None

#### STORE GIT REPO INFO
class RepoCandidate(BaseModel):
    id: int
    full_name: str
    html_url: str
    description: str | None = None
    stars: int = 0
    forks: int = 0
    language: str | None = None
    license_spdx: str | None = None
    archived: bool = False
    fork: bool = False
    pushed_at: datetime | None = None
    default_branch: str = "main"
    topics: list[str] = Field(default_factory=list)
    commit_sha: str | None = None  # head SHA at analysis time

##### VERIFY REPO USING REDIS
class Evidence(BaseModel):
    evidence_id: str
    kind: Literal["readme", "manifest", "source", "ci"]
    path: str
    url: str
    snippet: str = ""
    line_start: int | None = None
    line_end: int | None = None


class Claim(BaseModel):
    text: str
    evidence_ids: list[str] = Field(default_factory=list)
    status: VerifyStatus = "unknown"
    citations: list[str] = Field(default_factory=list)

### INDI FEATURE
class FeatureVerification(BaseModel):
    feature: str
    status: VerifyStatus
    claims: list[Claim] = Field(default_factory=list)


class CIStatus(BaseModel):
    status: Literal["passed", "failed", "unavailable", "stale"] = "unavailable"
    workflow: str | None = None
    url: str | None = None
    head_sha: str | None = None
    checked_at: datetime | None = None


class RankedResult(BaseModel):
    candidate: RepoCandidate
    final_score: float = 0.0
    verification: list[FeatureVerification] = Field(default_factory=list)
    ci: CIStatus = Field(default_factory=CIStatus)
    explanation: str = ""
    missing: list[str] = Field(default_factory=list)
    unknown: list[str] = Field(default_factory=list)