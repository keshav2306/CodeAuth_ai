def calculate_complexity(structure, preprocessing):

    total_loops = (
        structure["for_loops"]
        + structure["while_loops"]
    )

    total_conditions = structure["conditions"]

    total_functions = structure["functions"]

    complexity = {

        "total_lines": preprocessing["total_lines"],

        "total_functions": total_functions,

        "total_loops": total_loops,

        "total_conditions": total_conditions,

        "blank_lines": preprocessing["blank_lines"]
    }

    return complexity