from scripts.compare_corpus_coverage import covered, group_scores, question_scores


def test_fact_needs_matching_year_and_pattern():
    chunks = [{"year": 1970, "text": "Final match: Brazil 4–1 Italy."},
              {"year": 2026, "text": "Mexico hosted the 1970 and 1986 tournaments."}]
    assert covered([1970, "4–1"], chunks)
    assert covered([1970, "Mexico"], chunks)  # chunk from another article that names the year
    assert not covered([1998, "4–1"], chunks)
    assert question_scores([[1970, "4–1"], [1998, "3–0"]], chunks) == (0.5, 0.0)


def test_group_scores_need_one_chunk_per_fact():
    groups = [["a_1", "a_2"], ["b_7"]]
    assert group_scores(groups, ["a_2", "x"]) == (0.5, 0.0)
    assert group_scores(groups, ["a_1", "b_7"]) == (1.0, 1.0)
