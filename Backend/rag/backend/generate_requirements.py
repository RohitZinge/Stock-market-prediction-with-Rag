"""
Scan Python files in this folder to infer pip packages and write requirements.txt.
Run: python generate_requirements.py
"""
import ast
import os
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "requirements.txt"

# Mapping from imported top-level module to pip package
MAPPING = {
    "fastapi": "fastapi",
    "uvicorn": "uvicorn",
    "pydantic": "pydantic",
    "PyPDF2": "PyPDF2",
    "pdf": "PyPDF2",
    "langchain": "langchain",
    "langchain_community": "langchain-community",
    "langchain_google_genai": "langchain-google-genai",
    "langchain.text_splitter": "langchain-text-splitters",
    "langchain_text_splitters": "langchain-text-splitters",
    "sentence_transformers": "sentence-transformers",
    "sentence-transformers": "sentence-transformers",
    "faiss": "faiss-cpu",
    "faiss_cpu": "faiss-cpu",
    "google_generativeai": "google-generativeai",
    "google": "google-generativeai",
}

def top_level(name: str) -> str:
    return name.split(".")[0]

def find_imports(path: Path):
    modules = set()
    exclude_dirs = {"venv", "env", ".venv", "__pycache__", ".git", "node_modules", "build", "dist"}
    for p in path.rglob("*.py"):
        # skip the generator file itself
        if p.name == Path(__file__).name:
            continue
        # skip files inside common excluded dirs
        if any(part in exclude_dirs for part in p.parts):
            continue
        try:
            src = p.read_text(encoding="utf-8")
            tree = ast.parse(src)
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    modules.add(top_level(n.name))
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    modules.add(top_level(node.module))
    return modules

def map_to_pip(modules):
    pkgs = set()
    # Exclude common stdlib and local module names
    stdlib_exclude = {
        "os",
        "sys",
        "json",
        "pathlib",
        "typing",
        "dataclasses",
        "re",
        "math",
        "itertools",
        "logging",
        "io",
        "shutil",
        "subprocess",
        "threading",
        "time",
        "datetime",
        "inspect",
        "importlib",
        "pkgutil",
        "types",
        "builtins",
    }

    # local python modules in this folder (filename without .py)
    local_modules = {p.stem for p in ROOT.glob("*.py")}

    for m in modules:
        if m in stdlib_exclude or m in local_modules:
            continue
        if m in MAPPING:
            pkgs.add(MAPPING[m])
        else:
            # fallback: assume import name equals pip name
            pkgs.add(m)
    return pkgs

def main():
    mods = find_imports(ROOT)
    pkgs = map_to_pip(mods)

    # Ensure core packages used by the project are present
    core = ["fastapi", "uvicorn", "PyPDF2"]
    for c in core:
        pkgs.add(c)

    # Additional packages likely required by langchain components
    extras = {"langchain-text-splitters", "sentence-transformers", "faiss-cpu", "google-generativeai"}
    for e in extras:
        pkgs.add(e)

    # Write requirements.txt (unique, sorted)
    lines = sorted(pkgs)
    OUT.write_text("\n".join(lines) + "\n")
    print(f"Wrote {OUT} with {len(lines)} entries:")
    for l in lines:
        print(" -", l)

if __name__ == "__main__":
    main()
