# quick demo script for attendance check - temp version
# TODO: switch to reading from csv later
s = ["Asha", "Rohan", "Kabir", "Meera"]
p = ["Asha", "Kabir"]

miss = []
for x in s:
    if x not in p:
        miss.append(x)

print("total students:", len(s))
print("absent today ->", miss)
# FIXME add date printing
