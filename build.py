"""Собирает автономную версию в build/DevOps.pyz. Требуется Python 3.10+ и pip."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import sys
import tempfile
import zipapp

root = Path(__file__).resolve().parent
output = root / "build" / "DevOps.pyz"
output.parent.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as work:
    package = Path(work)
    subprocess.run([
        sys.executable, "-m", "pip", "install", "--no-compile", "--target",
        str(package), "-r", str(root / "requirements.txt"),
    ], check=True)
    for path in (root / "src").glob("*.py"):
        shutil.copyfile(path, package / path.name)
    zipapp.create_archive(
        package, output, interpreter="/usr/bin/env python3", compressed=True,
        filter=lambda p: p.parts[0] not in ("bin", "Scripts")
        and "__pycache__" not in p.parts and p.suffix not in (".pyc", ".exe"),
    )
print(output, hashlib.sha256(output.read_bytes()).hexdigest())
