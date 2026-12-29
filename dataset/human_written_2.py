# parsing raw csv lines from lab notes
raw = [
    "alice,12,north",
    "bob,9,south",
    "carol,15,north",
    "",
    "dave,7,east",
]

totals = {}
for line in raw:
    line = line.strip()
    if line == "":
        continue
    parts = line.split(",")
    name = parts[0]
    val = int(parts[1])
    reg = parts[2]
    # FIXME handle bad ints later
    if reg in totals:
        totals[reg] = totals[reg] + val
    else:
        totals[reg] = val

print("region totals ->", totals)
