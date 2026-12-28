from test_erase import ANA, TWIN, system

from erasure.erase import namesakes
from erasure.judge import Judge, Words

NOTE = "A Teresa Muñoz le robaron el móvil."


def test_only_the_same_words_make_a_namesake():
    s = system()
    assert namesakes(s, ANA, "Teresa Muñoz y Rafael Castro llaman.") == [TWIN]
    assert namesakes(s, ANA, "Teresa Muñoz llama desde el 100 000 001.") == []


def test_the_words_say_whose_problem_it_is():
    judge = Words(system())
    assert judge.probability(ANA, [TWIN], NOTE) < 0.5 < judge.probability(TWIN, [ANA], NOTE)


def test_the_model_gets_what_each_one_told_and_the_threshold_decides():
    class Fake:
        def ask(self, system, user, tokens, choices):
            assert "Tere Muñoz: se quiere dar de baja" in user and "«Teresa Muñoz»" in user and choices == ("1", "2")
            return {"seconds": 1.0, "choices": {"1": 0.2, "2": 0.6}}

    judge = Judge(Fake(), system(), 0.3)
    assert judge.probability(ANA, [TWIN], NOTE) == 0.25 and not judge(ANA, [TWIN], NOTE) and judge(TWIN, [ANA], NOTE)
