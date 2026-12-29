from typing import List


def filter_valid_emails(addresses: List[str]) -> List[str]:
    """Filter a list of strings and return syntactically valid email addresses."""
    valid: List[str] = []
    for address in addresses:
        cleaned = address.strip().lower()
        if "@" in cleaned and "." in cleaned.split("@")[-1]:
            valid.append(cleaned)
    return valid


# My quick test block - TODO add proper unit tests later
raw = ["Asha@Example.com", "bad-email", " rohan@chitkara.edu.in "]
out = filter_valid_emails(raw)
print("DEBUG filtered:", out)
for e in out:
    print(" ->", e)
