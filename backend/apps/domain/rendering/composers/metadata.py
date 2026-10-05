"""Fixed PDF metadata constants (RNF-03 determinism).

Both composers must use these constants instead of literals so the
determinism tests can verify them.
"""
FIXED_TITLE = "Certificate"
FIXED_AUTHOR = "UNSCH"
FIXED_SUBJECT = "Certificate"
FIXED_CREATOR = "Certificate System"
FIXED_PRODUCER = "Certificate System"
# FIXED_DATE: value ReportLab uses when rl_config.invariant = 1
# (1 January 2000, 00:00:00 UTC, PDF format).
# If a future ReportLab version changes it, update this constant.
FIXED_DATE = "D:20000101000000+00'00'"

FIXED_METADATA = {
    "/Title": FIXED_TITLE,
    "/Author": FIXED_AUTHOR,
    "/Subject": FIXED_SUBJECT,
    "/Creator": FIXED_CREATOR,
    "/Producer": FIXED_PRODUCER,
}
