import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.document_service import Vault, Doc
from config import ROOT

DATA = [
    (
        "M24",
        "Equipment Safety Manual",
        "Equipment inspection is required every 30 days.",
        "Approved",
        "",
        "",
    ),
    (
        "C26",
        "Equipment Safety Circular",
        "Equipment inspection is required every 15 days.",
        "Pending",
        "M24",
        "",
    ),
    ("REG", "Approval Register", "Approval for C26: Pending.", "Approved", "", ""),
    (
        "T24",
        "Training Administration Policy",
        "Training registration closes on 2027-03-01.",
        "Approved",
        "",
        "",
    ),
    (
        "T26",
        "Revised Training Circular",
        "Training registration closes on 2027-03-15.",
        "Approved",
        "",
        "",
    ),
    (
        "EXP",
        "Document Expiry Register",
        "Archive review is required every 60 days.",
        "Approved",
        "",
        "2025-01-01",
    ),
    (
        "QA",
        "Quality Assurance Guidelines",
        "Quality sampling requires 4 copies.",
        "Approved",
        "",
        "",
    ),
    (
        "REV",
        "Administrative Revision Notice",
        "Quality sampling requires 2 copies.",
        "Approved",
        "QA",
        "",
    ),
    (
        "VIS",
        "Visitor Guidelines",
        "Visitors must sign the guestbook.",
        "Approved",
        "",
        "",
    ),
    (
        "V26",
        "Visitor Notice",
        "Visitors must not sign the guestbook.",
        "Approved",
        "",
        "",
    ),
    ("REC", "Records Note", "Records retention requires 8 years.", "Unknown", "", ""),
    ("LIB", "Library Policy", "Library loans last 14 days.", "Approved", "", ""),
    (
        "ST",
        "Stationery Policy",
        "Stationery orders require 3 signatures.",
        "Approved",
        "",
        "",
    ),
    (
        "ARC",
        "Archive Policy",
        "Archive review is required every 90 days.",
        "Approved",
        "",
        "",
    ),
]


def seed(v, folder=None):
    for i, title, line, status, old, expiry in DATA:
        name = title.replace(" ", "_") + ".txt"
        body = (line + "\nFictional | Banyan Paper Academy | " + i).encode()
        if folder:
            folder.mkdir(exist_ok=True, parents=True)
            (folder / name).write_bytes(body)
        if i not in v.all():
            revised = i in ("REV", "C26", "T26", "V26")
            v.save(
                Doc(
                    id=i,
                    title=title,
                    version="2" if revised else "1",
                    issuer="Banyan Paper Academy",
                    issued="2026-01-01" if revised else "2024-01-01",
                    expiry=expiry or None,
                    supersedes=old,
                    approval=status,
                ),
                name,
                body,
            )


if __name__ == "__main__":
    v = Vault()
    seed(v, ROOT / "data" / "synthetic_documents")
    print(len(v.all()), "documents")
