import random

from creative_investigator.concepts import CONCEPTS, MAX_DRAW, draw


def test_list_is_large_and_unique():
    assert len(CONCEPTS) >= 300
    assert len(set(CONCEPTS)) == len(CONCEPTS)


def test_draw_returns_n_distinct_concepts_from_the_list():
    picked = draw(random.Random(), 5)
    assert len(picked) == 5 == len(set(picked))
    assert set(picked) <= set(CONCEPTS)


def test_draw_clamps_n():
    assert len(draw(random.Random(), 0)) == 1
    assert len(draw(random.Random(), 999)) == MAX_DRAW


def test_same_seed_same_sequence():
    a, b = random.Random(7), random.Random(7)
    assert [draw(a, 3), draw(a, 4)] == [draw(b, 3), draw(b, 4)]
