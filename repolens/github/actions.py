from __future__ import annotations
from datetime import datetime, timezone, timedelta
from ..models import CIStatus
from .client import GitHubClient


def latest_ci_status(client: GitHubClient, full_name: str, default_branch: str,
                     head_sha: str | None = None) -> CIStatus:
    try:
        wfs = client.get_json(f"/repos/{full_name}/actions/workflows", params={"per_page": 1})
    except Exception:
        return CIStatus()
    workflows = wfs.get("workflows") or []
    if not workflows:
        return CIStatus()
    wf = workflows[0]
    wf_id = wf["id"]
    try:
        runs = client.get_json(
            f"/repos/{full_name}/actions/workflows/{wf_id}/runs",
            params={"branch": default_branch, "per_page": 1},
        )
    except Exception:
        return CIStatus(status="unavailable", workflow=wf.get("name"), url=wf.get("html_url"))
    items = runs.get("workflow_runs") or []
    if not items:
        return CIStatus(status="unavailable", workflow=wf.get("name"), url=wf.get("html_url"))
    run = items[0]
    conclusion = (run.get("conclusion") or "").lower()
    updated = run.get("updated_at")
    checked = datetime.now(timezone.utc)
    stale = False
    if updated:
        try:
            t = datetime.fromisoformat(updated.replace("Z", "+00:00")).astimezone(timezone.utc)
            stale = (checked - t) > timedelta(days=30)
        except ValueError:
            pass
    status = "passed" if conclusion == "success" else "failed" if conclusion in ("failure", "cancelled", "timed_out") else "unavailable"
    if stale:
        status = "stale"
    return CIStatus(
        status=status,  # type: ignore
        workflow=wf.get("name"),
        url=run.get("html_url"),
        head_sha=run.get("head_sha"),
        checked_at=checked,
    )

#############  CI STATUS OF REPOS CODE AND FLOW 