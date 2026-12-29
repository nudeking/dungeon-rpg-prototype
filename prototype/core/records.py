"""Codex and records (図鑑・記録庫): knowledge remains after a wipe."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Records:
    enemies: set = field(default_factory=set)
    omens: set = field(default_factory=set)
    suffixes: set = field(default_factory=set)
    expeditions: int = 0
    returns: int = 0
    wipes: int = 0
    boss_kills: int = 0

    def see_enemy(self, name: str) -> None:
        self.enemies.add(name)

    def see_omen(self, name: str) -> None:
        self.omens.add(name)

    def see_suffix(self, suffix_id: str) -> None:
        if suffix_id:
            self.suffixes.add(suffix_id)

    def to_dict(self) -> dict:
        return {"enemies": sorted(self.enemies), "omens": sorted(self.omens),
                "suffixes": sorted(self.suffixes),
                "expeditions": self.expeditions, "returns": self.returns,
                "wipes": self.wipes, "boss_kills": self.boss_kills}

    @classmethod
    def from_dict(cls, data: dict) -> "Records":
        records = cls(expeditions=data.get("expeditions", 0),
                      returns=data.get("returns", 0),
                      wipes=data.get("wipes", 0),
                      boss_kills=data.get("boss_kills", 0))
        records.enemies = set(data.get("enemies", []))
        records.omens = set(data.get("omens", []))
        records.suffixes = set(data.get("suffixes", []))
        return records
