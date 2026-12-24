"""Inspect built artifacts without extracting them."""

import tarfile
import zipfile
from pathlib import Path


def check(name, data):
    assert not name.startswith("/") and ".." not in Path(name).parts
    assert not any(
        x in name
        for x in (
            ".sandbox",
            "STORE.md",
            "sandbox.sh",
            "admin.private",
            "__pycache__",
            "demo/",
        )
    )
    assert b"/Users/" not in data and b"/private/tmp/" not in data


(wheel,) = Path("dist").glob("*.whl")
(source,) = Path("dist").glob("*.tar.gz")
with zipfile.ZipFile(wheel) as archive:
    for name in archive.namelist():
        check(name, archive.read(name))
with tarfile.open(source) as archive:
    for item in archive:
        if item.isfile():
            check(item.name, archive.extractfile(item).read())
print(wheel, source, "OK")
