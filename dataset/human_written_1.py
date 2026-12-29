# quick script for checking student marks - temp hack
# TODO: clean this up before submission
m = [78, 45, 92, 60, 33, 88]
p = []
f = []

for x in m:
    if x >= 50:
        p.append(x)
    else:
        f.append(x)

print("passed:", p)
print("failed:", f)
avg = sum(m) / len(m)
print("avg is", avg)
