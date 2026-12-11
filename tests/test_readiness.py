from gymops import readiness


def test_readiness():
    assert readiness() == "Gym Operations Lab: discovery stage"