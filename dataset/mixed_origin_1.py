from typing import List


def normalize_prices(raw_values: List[str]) -> List[float]:
    """Convert raw price strings into rounded floating-point values."""
    cleaned: List[float] = []
    for value in raw_values:
        try:
            cleaned.append(round(float(value.strip().replace("$", "")), 2))
        except ValueError:
            continue
    return cleaned


# Quick manual test by me - TODO hook this to real csv file later
d = ["$10.5", "20", "bad", "$3.456"]
out = normalize_prices(d)
print("DEBUG prices =", out)
t = 0
for p in out:
    t = t + p
print("sum:", t)
