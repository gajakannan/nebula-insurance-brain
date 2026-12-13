"""Reproduce role-parent replacement in a fresh synthetic product root."""

import json
import shutil
import tempfile
from pathlib import Path

import yaml
from brain_domain.ontology import sha256_jcs
from brain_ontology.compiler import compile_release, normalize_module
from brain_ontology.errors import CompileFailed

repo = Path("/app/brain")
with tempfile.TemporaryDirectory(prefix="f0013-role-replacement-") as directory:
    root = Path(directory)
    for module_id in ("foundation", "insurance-core", "general-liability"):
        relative = Path("ontology/modules") / module_id
        shutil.copytree(repo / relative, root / relative)
        data = yaml.safe_load((root / relative / "module.yaml").read_text())
        for term in data["terms"]:
            for field in ("examples", "regression_cases"):
                for ref in term.get(field, []):
                    path = Path(ref.split("#", 1)[0])
                    if (repo / path).is_file():
                        (root / path).parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(repo / path, root / path)
    shutil.copytree(repo / "ontology/releases/foundation", root / "ontology/releases/foundation")
    core_path = root / "ontology/modules/insurance-core/module.yaml"
    core = yaml.safe_load(core_path.read_text())
    role = next(term for term in core["terms"] if term["id"] == "insurance.insured")
    role["parents"] = ["foundation.party"]
    core_path.write_text(yaml.safe_dump(core, sort_keys=False))
    core_digest = sha256_jcs(normalize_module(core))
    gl_path = root / "ontology/modules/general-liability/module.yaml"
    gl = yaml.safe_load(gl_path.read_text())
    gl["module"]["dependencies"] = [
        "insurance-core@1#sha256:" + core_digest if dep.startswith("insurance-core@") else dep
        for dep in gl["module"]["dependencies"]
    ]
    gl_path.write_text(yaml.safe_dump(gl, sort_keys=False))
    request = root / "ontology/releases/insurance-gl/1/release.yaml"
    request.parent.mkdir(parents=True)
    shutil.copyfile(repo / "ontology/releases/insurance-gl/1/release.yaml", request)
    try:
        release = compile_release(request, root=root)
    except CompileFailed as error:
        print(json.dumps({"accepted": False, "issues": [i.to_json() for i in error.issues]}, indent=2))
    else:
        print(json.dumps({
            "accepted": True,
            "history": "foundation-only",
            "term": role["id"],
            "parents": role["parents"],
            "definition": role["definition"],
            "release_ref": release.release_ref,
        }, indent=2))
