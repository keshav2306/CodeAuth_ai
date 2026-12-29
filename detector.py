import re

patterns = {

    "functions": r'\bdef\s+\w+',
    "classes": r'\bclass\s+\w+',
    "for_loops": r'\bfor\b',
    "while_loops": r'\bwhile\b',
    "conditions": r'\bif\b',
    "imports": r'^\s*(import|from)\s+',
    "comments": r'^\s*#'
}


def detect_patterns(code):

    results = {}

    for name, pattern in patterns.items():

        matches = re.findall(
            pattern,
            code,
            re.MULTILINE
        )

        results[name] = len(matches)

    return results


if __name__ == "__main__":

    sample_code = """
import math

class Student:

    def display(self):
        if True:
            print("Hello")

    # Student loop

    for i in range(5):
        print(i)
"""

    print(detect_patterns(sample_code))