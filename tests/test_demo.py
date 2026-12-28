from erasure.demo import kept, pieces


def test_the_sentences_that_remain_are_found_line_by_line():
    before = "Día 1. Correo recibido. Escribe Ana.\nDía 1. Correo recibido. Escribe Luis. Está enfadado."
    assert "".join(pieces(before)) == before
    assert kept(before, before) == [1] * 7
    assert kept(before, "Día 1. Correo recibido. Escribe Luis. Está enfadado.") == [0, 0, 0, 1, 1, 1, 1]
    assert kept(before, "Día 1. Correo recibido. Escribe Ana.\nDía 1. Correo recibido. Escribe Luis.") == [1, 1, 1, 1, 1, 1, 0]


def test_a_text_written_again_is_not_compared():
    assert kept("Ana llama. Luis llama.", "Llama Luis.") is None


def test_a_deleted_blank_line_does_not_confuse_it():
    assert kept("Ana llama.\n\nLuis llama.", "Luis llama.") == [0, 1]
