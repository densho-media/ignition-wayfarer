"""RING-TWINS: a bay of ring B built by the builder of ring A's bay, at ring B's place and with ring B's parameters.

Bay frames are the same in both rings (modules.py, `ring_bay`); only the turning is opposite, which a builder takes from its own parameter `ring`.
Standard library only.
"""
import dataclasses

import production_detail as pd


@dataclasses.dataclass(frozen=True)
class Twin:
    """`assembly` of ring B after `model` of ring A: the pack that holds the model's parameters, and the room's table in them if it has one."""
    assembly: str
    model: str
    model_pack: str
    room_table: str = ''


def merged(base, over):
    return {**base, **{key: merged(base[key], value) if isinstance(value, dict) and isinstance(base.get(key), dict) else value for key, value in over.items()}}


def with_own_parameters(s, twin, own):
    """The spec as the model's builder reads it, with ring B's values in the place of ring A's."""
    pack = s['detail_packs'][twin.model_pack]
    values = {twin.room_table: own} if twin.room_table else own
    return dict(s, detail_packs={**s['detail_packs'], twin.model_pack: dict(pack, params=merged(pack['params'], values))})


def params(s, twin, own):
    q = pd.params(with_own_parameters(s, twin, own), twin.model_pack)
    return q | q[twin.room_table] if twin.room_table else q


def renamed(name, twin, words):
    out = name.replace(twin.model.replace('.', '_'), twin.assembly.replace('.', '_'), 1)
    title = next((word for word in words if out.endswith(f'_{word}')), None)
    return out[:-len(title)]+words[title].replace(' ', '_') if title else out


def retagged(twin, elements, words):
    out = []
    for e in elements:
        row = dict(e, assembly=twin.assembly, name=renamed(e['name'], twin, words), function=e['function'].replace('ring A', 'ring B'))
        if 'text' in row:
            row['text'] = words.get(row['text'], row['text'])
        out.append(row)
    return out


def elements(s, twin, own, words):
    return retagged(twin, pd.BUILDERS[twin.model](with_own_parameters(s, twin, own)), words)
