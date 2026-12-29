"""Auto battle: reaction-leaning simple policy, no trump/guardian use."""
from __future__ import annotations

from .simulate import choose_action


def auto_act(battle) -> bool:
    actor = battle.current
    if actor is None or battle.finished:
        return False
    if actor.side == "enemy":
        battle.enemy_act(actor)
    else:
        skill, target = choose_action(battle, actor, "reaction", "A_粉砕")
        battle.act(actor, skill, target)
    return True
