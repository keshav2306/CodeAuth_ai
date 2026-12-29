import re
from typing import Dict


# TODO: move regex to config file
EMAIL_RE = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w+$")


def validate_contact_payload(payload: Dict[str, str]) -> Dict[str, str]:
    """Validate and normalize a contact submission payload.

    Args:
        payload: Dictionary containing 'name' and 'email' keys.

    Returns:
        Normalized payload dictionary.
    """
    name = payload.get("name", "").strip()
    email = payload.get("email", "").strip().lower()

    if not name:
        raise ValueError("Contact name cannot be empty.")
    if not EMAIL_RE.match(email):
        raise ValueError(f"Invalid email address: {email}")

    return {"name": name, "email": email}


# quick hack to try it out
users = [{"name": "Riya", "email": "RIYA@Example.com"}, {"name": "Sam", "email": "oops"}]
for u in users:
    try:
        print("ok ->", validate_contact_payload(u))
    except Exception as e:
        print("skipping:", u, "reason:", e)
