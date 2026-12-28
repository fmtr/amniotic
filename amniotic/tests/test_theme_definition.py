import random
from types import SimpleNamespace

from amniotic.theme import IndexInstances, ThemeDefinition

FUZZ_SEED = 0xA6C10
FUZZ_ALPHABET = 'aBz09 -_!?/\t' + chr(252) + chr(8212)


def stub_amniotic(meta=None) -> SimpleNamespace:
    return SimpleNamespace(metas=SimpleNamespace(current=meta))


def theme(name: str) -> ThemeDefinition:
    return ThemeDefinition(amniotic=stub_amniotic(), name=name)


def test_theme_id_is_url_safe_for_edge_names() -> None:
    assert theme('My New Theme').id == 'my-new-theme'
    assert theme('Weird!! Name??').id == 'weird-name'
    assert theme('Tab\tseparated').id == 'tabseparated'


def test_theme_id_fuzz_stays_stable_and_lowercase() -> None:
    rng = random.Random(FUZZ_SEED)
    for _ in range(200):
        name = ''.join(rng.choice(FUZZ_ALPHABET) for _ in range(rng.randint(1, 30)))
        identifier = theme(name).id
        assert identifier == identifier.lower()
        assert all(c.isalnum() or c == '-' for c in identifier)
        assert '--' not in identifier


def test_plain_list_instances_become_index_instances() -> None:
    definition = ThemeDefinition(amniotic=stub_amniotic(), name='T', instances=[])
    assert isinstance(definition.instances, IndexInstances)
    assert list(definition.instances) == []
