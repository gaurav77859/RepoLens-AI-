from __future__ import annotations
from ..models import Claim
from ..verification.evidence_index import EvidenceIndex


def resolve_claims(raw_claims: list[dict], evidence: EvidenceIndex) -> list[Claim]:
    """Downgrade unknown evidence_ids to 'unknown'. Never trust LLM URLs."""
    out: list[Claim] = []
    for rc in raw_claims or []:
        text = str(rc.get("text", ""))[:500]
        ids = [str(i) for i in (rc.get("evidence_ids") or [])]
        valid = [i for i in ids if evidence.get(i) is not None]
        if not valid:
            out.append(Claim(text=text, evidence_ids=[], status="unknown"))
            continue
        cites = [evidence.get(i).url for i in valid if evidence.get(i)]
        out.append(Claim(text=text, evidence_ids=valid, status="static_evidence_found", citations=cites))
    return out