import re

def safe_output(text: str) -> str:
    # Demo masking for common email / phone patterns. Production should use
    # a dedicated PII detector and data classification policy.
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "[EMAIL REDACTED]", text)
    text = re.sub(r"\b(?:\+?\d[\d -]{8,}\d)\b", "[PHONE REDACTED]", text)
    return text
