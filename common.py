"""Reproducible source cache, testable reports and versioned API outputs."""
import hashlib, json, os, pathlib, sys, tempfile, urllib.request, zipfile
from contextlib import contextmanager
import numpy as np

@contextmanager
def source(name, url):
    root = pathlib.Path(os.environ.get("PORTFOLIO_DATA_DIR", "data"))
    root.mkdir(exist_ok=True, parents=True)
    path = root / name
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=root,delete=False) as tmp:
            tempfile_path=pathlib.Path(tmp.name)
            try:
                request=urllib.request.Request(url,headers={"User-Agent":"Portfolio-reproducibility/1.0"})
                with urllib.request.urlopen(request,timeout=120) as response:
                    while chunk:=response.read(2**20): tmp.write(chunk)
                tmp.flush()
                tempfile_path.replace(path)
            finally: tempfile_path.unlink(missing_ok=True)
    with path.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    yield path, {"url": url, "sha256": digest, "bytes": path.stat().st_size}

def save(result):
    directory = pathlib.Path("outputs")
    directory.mkdir(exist_ok=True)
    (directory/"report.json").write_text(json.dumps(result, indent=2, allow_nan=False,default=lambda x:x.item() if isinstance(x,np.generic) else None)+"\n")

def top_indices(values, frac):
    if not 0 <= frac <= 1: raise ValueError("capacity fraction must be in [0, 1]")
    return np.argsort(-np.asarray(values),kind="stable")[:int(len(values)*frac)]
