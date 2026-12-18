import re, hashlib
from models import Passage


def parse(name, body, doc):
    if (
        not re.fullmatch(r"[^/\\:\x00-\x1f]{1,150}\.(pdf|txt|md)", name, re.I)
        or ".." in name
    ):
        raise ValueError("Use a simple PDF, TXT or MD filename")
    if not 0 < len(body) <= 8388608:
        raise ValueError("Select a nonempty file up to 8 MiB")
    title = ""
    if name.lower().endswith(".pdf"):
        import pymupdf

        try:
            if not body.startswith(b"%PDF-"):
                raise ValueError()
            with pymupdf.open(stream=body, filetype="pdf") as pdf:
                if pdf.needs_pass or len(pdf) > 100:
                    raise ValueError()
                title = pdf.metadata.get("title", "")
                pages = []
                for page in pdf:
                    pages.append(page.get_text())
                    if sum(map(len, pages)) > 200000:
                        raise ValueError()
        except Exception as e:
            raise ValueError(
                "Invalid, encrypted or oversized PDF. Use up to 100 text pages."
            ) from e
    else:
        pages = [body.decode("utf-8-sig")]
    if sum(map(len, pages)) > 200000 or any("\0" in p for p in pages):
        raise ValueError("Use plain text under 200,000 characters")
    digest = hashlib.sha256(body).hexdigest()
    rows = []
    for n, p in enumerate(pages, 1):
        for line in re.split(r"(?<=[.!?])\s+|[\r\n]+", p):
            for start in range(0, len(line), 650):
                text = line[start : start + 650].strip()
                if text:
                    rows.append(
                        Passage(
                            key=f"{digest}:{n}:{len(rows)}", doc=doc, page=n, text=text
                        ).model_dump()
                    )
    if not rows or len(rows) > 1500:
        raise ValueError(
            "No readable text or too many passages. Split file or use OCR first."
        )
    return digest, title, rows
