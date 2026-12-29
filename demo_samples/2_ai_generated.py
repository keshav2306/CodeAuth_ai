from typing import Dict, List, Set


def calculate_attendance_report(
    enrolled_students: List[str],
    present_students: List[str],
) -> Dict[str, object]:
    """Generate a structured attendance summary report.

    Args:
        enrolled_students: Ordered list of all enrolled student names.
        present_students: Collection of student names marked present.

    Returns:
        A dictionary containing counts, percentage, and absent student list.
    """
    # Step 1: Validate inputs
    if not enrolled_students:
        raise ValueError("enrolled_students must not be empty.")

    # Step 2: Process attendance using a set for O(1) lookup
    present_set: Set[str] = set(present_students)
    absent_students: List[str] = [
        student for student in enrolled_students if student not in present_set
    ]
    present_count = len(enrolled_students) - len(absent_students)
    attendance_rate = round((present_count / len(enrolled_students)) * 100, 2)

    # Step 3: Return summary
    return {
        "total_students": len(enrolled_students),
        "present_count": present_count,
        "absent_count": len(absent_students),
        "attendance_rate_percent": attendance_rate,
        "absent_students": absent_students,
    }
