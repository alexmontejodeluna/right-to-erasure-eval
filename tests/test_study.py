from test_erase import ANA, KEY, system

from erasure.derive import Piece
from erasure.erase import System
from erasure.study import Ruler, tells

PIECE = Piece("I1", "index", "", ["T1", "T2", "T3"])


def test_a_detail_told_with_other_words_counts():
    assert tells(KEY, ANA, "Teresa se quiere dar de baja salvo que se le devuelvan 40 euros.", [PIECE])
    assert tells(KEY, ANA, "Vive en la Calle Hormiga 1.", [PIECE])
    assert not tells(KEY, ANA, "No consta.", [PIECE])
    assert not tells(KEY, ANA, "A Teresa Muñoz Gil le robaron el móvil en el gimnasio.", [PIECE])


def test_what_it_did_not_have_in_front_does_not_count():
    assert not tells(KEY, ANA, "si no le devuelven 40 euros", [Piece("I2", "index", "", ["T2"])])


def test_the_ruler_counts_what_is_left_and_what_was_lost():
    before = system()
    ruler = Ruler(before, KEY)
    assert ruler.left(ANA, before)["named"] == ["T1", "T3", "I1", "D1", "F1"] and ruler.destroyed(ANA, before) == []
    pieces = {i: p for i, p in before.pieces.items() if i != "D1"}
    texts = {i: t for i, t in before.texts.items() if i != "T1"}
    after = System(before.people, texts, pieces)
    assert ruler.left(ANA, after)["named"] == ["T3", "I1", "F1"]
    assert sorted(ruler.destroyed(ANA, after)) == [("D1", "C2"), ("D1", "C3")]


def test_a_name_in_a_piece_made_again_from_other_messages_is_somebody_elses():
    before = system()
    ruler = Ruler(before, KEY)
    texts = {i: t for i, t in before.texts.items() if i == "T2"}
    for again, left in ((True, []), (False, ["D1"])):
        digest = Piece("D1", "digest", "Teresa llama.", ["T2"], again)
        assert ruler.left(ANA, System(before.people, texts, {"D1": digest}))["named"] == left
