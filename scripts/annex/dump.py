"""Write each PDF's text, page by page, to <out_dir>/<name>.txt with page markers."""
import sys
from pathlib import Path
from pypdf import PdfReader
out = Path(sys.argv[1])
for path in sys.argv[2:]:
    r = PdfReader(path)
    txt = "".join(f"\n===== PAGE {i} =====\n{p.extract_text() or ''}" for i, p in enumerate(r.pages, 1))
    (out / (Path(path).stem + ".txt")).write_text(txt)
    print(Path(path).name, len(r.pages), len(txt))
