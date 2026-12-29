from services.gemini_client import test_gemini_connection

from services.authorship_detector import analyze_authorship

from analyzer import analyze_code


print("\n========== GEMINI CONNECTION TEST ==========\n")

try:

    response = test_gemini_connection()

    print("Gemini API Connected Successfully!")

    print(response)


except Exception as e:

    print("Gemini API Connection Failed!")

    print(e)

    raise SystemExit(1)


print("\n========== AUTHORSHIP ANALYSIS TEST ==========\n")


sample_code = """
def calculate_sum(a, b):

    result = a + b

    return result


def display_result():

    total = calculate_sum(10, 20)

    print(total)


display_result()
"""


try:

    result = analyze_code(sample_code)

    print("\nCOMPLETE ANALYSIS RESULT:\n")

    import json

    print(
        json.dumps(
            result,
            indent=4
        )
    )

    print("\nTEST COMPLETED SUCCESSFULLY!")


except Exception as e:

    print("Analysis Test Failed!")

    print(e)