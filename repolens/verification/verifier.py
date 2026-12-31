from __future__ import annotations
import re
from ..models import (
    RepoCandidate, Requirements, FeatureVerification, Claim, VerifyStatus,
)
from .evidence_index import EvidenceIndex
from .manifests import extract_dependencies
from .readme_evidence import find_feature_lines


def verify_repository(
    repo: RepoCandidate,
    req: Requirements,
    evidence: EvidenceIndex,
    readme_text: str | None,
    manifests: dict[str, str],
    readme_path: str | None = None,
) -> list[FeatureVerification]:
    deps = extract_dependencies(manifests)
    results: list[FeatureVerification] = []

    features = list(req.required_features) + list(req.preferred_features)
    for feature in features:
        hits = find_feature_lines(readme_text or "", feature)
        claims: list[Claim] = []
        if hits:
            for line_no, line in hits[:2]:
                path = readme_path or "README.md"
                eid = evidence.add(
                    kind="readme", path=path,
                    url=f"https://github.com/{repo.full_name}/blob/{repo.commit_sha or repo.default_branch}/{path}#L{line_no}",
                    snippet=line, line_start=line_no, line_end=line_no,
                )
                claims.append(_evidence_claim(line, eid, evidence))
        # dependency match
        feat_low = feature.lower()
        dep_matches = [d for d in deps if any(tok in d for tok in feat_low.split() if len(tok) > 2)]
        if dep_matches and not claims:
            for d in dep_matches[:1]:
                match = _find_dependency_line(manifests, d)
                if match is None:
                    continue
                path, line_no, line = match
                eid = evidence.add(
                    kind="manifest", path=path,
                    url=f"https://github.com/{repo.full_name}/blob/{repo.commit_sha or repo.default_branch}/{path}#L{line_no}",
                    snippet=line, line_start=line_no, line_end=line_no,
                )
                claims.append(_evidence_claim(line, eid, evidence))

        status: VerifyStatus = "static_evidence_found" if claims else "static_evidence_not_found"
        results.append(FeatureVerification(feature=feature, status=status, claims=claims))
    return results


def _evidence_claim(text: str, evidence_id: str, evidence: EvidenceIndex) -> Claim:
    item = evidence.get(evidence_id)
    citations = [item.url] if item is not None else []
    return Claim(
        text=text,
        evidence_ids=[evidence_id],
        status="static_evidence_found",
        citations=citations,
    )


def _find_dependency_line(
    manifests: dict[str, str],
    dependency: str,
) -> tuple[str, int, str] | None:
    pattern = re.compile(
        rf"(?<![\w.-]){re.escape(dependency)}(?![\w.-])",
        re.IGNORECASE,
    )
    for path, text in manifests.items():
        for line_no, line in enumerate(text.splitlines(), start=1):
            if pattern.search(line):
                return path, line_no, line.strip()[:200]
    return None