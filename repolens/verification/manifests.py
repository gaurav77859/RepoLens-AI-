from __future__ import annotations
import ast
import re

def extract_dependencies(manifests: dict[str, str]) -> list[str]:
    deps: set[str] = set()
    if "pyproject.toml" in manifests:
        deps.update(_from_pyproject(manifests["pyproject.toml"]))
    if "requirements.txt" in manifests:
        for line in manifests["requirements.txt"].splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                deps.add(re.split(r"[<>=!~\[]", line)[0].strip().lower())
    if "setup.py" in manifests:
        deps.update(_from_setup_py(manifests["setup.py"]))
    if "package.json" in manifests:
        deps.update(_from_package_json(manifests["package.json"]))
    return sorted(d for d in deps if d)


def _from_pyproject(text: str) -> set[str]:
    out: set[str] = set()
    in_deps = False
    for line in text.splitlines():
        low = line.strip().lower()
        if low.startswith("dependencies"):
            in_deps = True
            continue
        if in_deps:
            if line.strip().startswith("]"):
                in_deps = False
                continue
            m = re.search(r'"([A-Za-z0-9_\-]+)', line)
            if m:
                out.add(m.group(1).lower())
    return out


def _from_setup_py(text: str) -> set[str]:
    out: set[str] = set()
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return out
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            m = re.match(r"^([A-Za-z0-9_\-]+)", node.value)
            if m and len(m.group(1)) < 40:
                out.add(m.group(1).lower())
    return out


def _from_package_json(text: str) -> set[str]:
    import json
    out: set[str] = set()
    try:
        data = json.loads(text)
    except Exception:
        return out
    for key in ("dependencies", "devDependencies"):
        out.update(k.lower() for k in (data.get(key) or {}).keys())
    return out

    ####### CODE IS DECLAAIR IN THAT REPO YAS OR NOT