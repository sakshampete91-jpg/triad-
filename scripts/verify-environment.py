import importlib.util
import shutil
import sys


def main() -> int:
    print(f"Python: {sys.version.split()[0]}")
    for cmd in ("git", "uv", "node", "npm", "docker", "gcloud", "gitleaks"):
        found = shutil.which(cmd)
        print(f"CLI {cmd}: {found or 'NOT FOUND'}")

    for pkg in ("fastapi", "google.genai", "pydantic", "pydantic_settings"):
        spec = importlib.util.find_spec(pkg)
        print(f"Module {pkg}: {'installed' if spec else 'missing'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
