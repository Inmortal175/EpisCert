"""PDF metadata for issued and rendered certificates (RF-25, RNF-03 determinism).

`PdfMetadata` carries the configurable fields (author) and the fixed ones.
The FIXED_* constants stay as the defaults that determinism tests verify.
"""
from dataclasses import dataclass

FIXED_TITLE = "Certificate"
FIXED_SUBJECT = "Certificate"
FIXED_CREATOR = "Certificate System"
FIXED_PRODUCER = "Certificate System"
# FIXED_DATE: value ReportLab uses when rl_config.invariant = 1
# (1 January 2000, 00:00:00 UTC, PDF format).
# If a future ReportLab version changes it, update this constant.
FIXED_DATE = "D:20000101000000+00'00'"
FIXED_CREATION_DATE = FIXED_DATE
DEFAULT_AUTHOR = "Certificate System"


@dataclass(frozen=True)
class PdfMetadata:
    author: str = DEFAULT_AUTHOR
    producer: str = FIXED_PRODUCER
    title: str = FIXED_TITLE
    subject: str = FIXED_SUBJECT
    creator: str = FIXED_CREATOR
    creation_date: str = FIXED_CREATION_DATE

    def as_info_dict(self) -> dict[str, str]:
        return {
            "/Title": self.title,
            "/Author": self.author,
            "/Subject": self.subject,
            "/Creator": self.creator,
            "/Producer": self.producer,
            "/CreationDate": self.creation_date,
        }


DEFAULT_PDF_METADATA = PdfMetadata()
