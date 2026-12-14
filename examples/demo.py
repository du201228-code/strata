"""Build a synthetic Git history in a disposable folder."""
import json
import random
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
rng = random.Random(19)
with TemporaryDirectory() as tmp:
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp, check=True)

    git("init", "-q")
    for i in range(96):
        name = rng.choice(["Kai", "Jin", "Ari"])
        module = rng.choice(["feed", "auth", "search", "billing", "chat", "sync"])
        paths = [f"src/{module}.py", f"tests/test_{module}.py"]
        if rng.random() < .4:
            paths.append("docs/changelog.md")
        if rng.random() < .2:
            paths.append("src/shared.py")
        if i % 9 == 0:
            paths[-1] = "docs/notes.md"
        for path in paths:
            file = Path(tmp, path)
            file.parent.mkdir(exist_ok=True)
            with file.open("a") as f:
                f.write(f"# Synthetic revision {i}\n")
        git("add", ".")
        git("-c", "user.name=" + name, "-c", "user.email=test@example.invalid",
            "-c", "commit.gpgSign=false", "commit", "-qm", f"Fixture {i}")
    raw = subprocess.check_output([sys.executable, "-m", "strata", tmp, "--holdout",
                                   "20", "--changed", "src/chat.py"], cwd=root)
    sys.path.insert(0, str(root))
    from strata.__main__ import render
    (root / "examples/demo.html").write_text(render(dict(json.loads(raw), demo=True)), encoding="utf8")
