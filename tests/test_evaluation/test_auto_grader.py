from src.evaluation.auto_grader import grade, match_parts


def test_names_aliases_and_accents():
    parts = [["Luka Modrić", "Modrić", "Luka Modric", "Modric"]]
    assert grade("Luka Modric won it [2018_FIFA_World_Cup_chunk_054].", parts)["label"] == "correct"
    assert grade("MODRIĆ.", parts)["label"] == "correct"
    assert grade("Harry Kane won it.", parts)["label"] == "incorrect"


def test_exclude_masks_confusable_team():
    parts, exclude = [["Germany"]], ["West Germany", "East Germany"]
    assert grade("West Germany won.", parts, exclude)["label"] == "incorrect"
    assert grade("Germany beat Argentina; West Germany had won in 1990.", parts, exclude)["label"] == "correct"


def test_scores_either_order_and_dash_forms():
    parts = [["3–0", "0–3", "3-0", "0-3"]]
    assert grade("France beat Brazil 3-0.", parts)["label"] == "correct"
    assert grade("Brazil 0 – 3 France", parts)["label"] == "correct"
    assert grade("It ended 13–0.", parts)["label"] == "incorrect"
    assert grade("It ended 3–01.", parts)["label"] == "incorrect"


def test_numbers_need_boundaries():
    assert match_parts("There were 171 goals.", [["171"]]) == [True]
    assert match_parts("There were 1,171 goals.", [["171"]]) == [False]
    assert match_parts("Average 2.171 per game.", [["171"]]) == [False]


def test_partial_abstained_error():
    parts = [["South Korea"], ["Japan"]]
    assert grade("It was hosted by Japan.", parts)["label"] == "partial"
    assert grade("Cannot be determined from the given evidence.", parts)["label"] == "abstained"
    assert grade("", parts, status="error")["label"] == "error"
