from typing import Dict, List


def compute_grade_summary(scores: List[float], passing_threshold: float = 50.0) -> Dict[str, object]:
    """Compute summary statistics for a collection of student scores.

    Args:
        scores: A list of numeric score values in the range 0 to 100.
        passing_threshold: Minimum score required to pass.

    Returns:
        A dictionary containing pass/fail counts, average, minimum, and maximum.
    """
    # Step 1: Validate input sequence
    if not scores:
        raise ValueError("The scores list must contain at least one value.")

    # Step 2: Classify scores into passing and failing groups
    passing_scores: List[float] = []
    failing_scores: List[float] = []

    try:
        for score in scores:
            if score >= passing_threshold:
                passing_scores.append(score)
            else:
                failing_scores.append(score)
    except TypeError as error:
        raise ValueError("All score entries must be numeric.") from error

    # Step 3: Return aggregated summary dictionary
    return {
        "total_count": len(scores),
        "passing_count": len(passing_scores),
        "failing_count": len(failing_scores),
        "average_score": round(sum(scores) / len(scores), 2),
        "min_score": min(scores),
        "max_score": max(scores),
    }
