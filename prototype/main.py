"""Pygame-ce front end for the prototype battle.

The game rules live in core/ (no pygame imports there). This file only
draws state and turns clicks/keys into core actions, so the logic can be
ported later (web via pygbag, or another front end) without changes.

Run:  python main.py
Keys: 1-6 choose action, then click a target. Esc quits.
"""
from __future__ import annotations

import asyncio
import traceback
import os
import sys

import pygame

sys.path.insert(0, ".")
from core.auto import auto_act  # noqa: E402
from core.battle import Battle, Combatant, Skill  # noqa: E402
from core.ui_text import wrap_text, fit_lines
from core.content import mercenary, sample_enemies, sample_party  # noqa: E402
from core.economy import dismantle, exchange, reroll_suffix, take_exchange, upgrade_base  # noqa: E402
from core.enemies import make_boss, make_enemy_group  # noqa: E402
from core.events import EVENT_TYPES, apply_choice, choices_for  # noqa: E402
from core.expedition import Expedition, Loot  # noqa: E402
from core.equipment import equip
from core.formation import apply_formation, save_formation  # noqa: E402
from core.game import Game  # noqa: E402
from core.guardians import GUARDIANS, RELICS, apply_guardian, apply_relics  # noqa: E402
from core.jobs import JOBS  # noqa: E402
from core.omen import omen_for_seed  # noqa: E402
from core.progression import apply_trait, trait_choices  # noqa: E402
from core.save import export_save, import_save  # noqa: E402
from core.tavern import PATTERNS  # noqa: E402

W, H = 1024, 640
INK = (18, 16, 14)
PARCHMENT = (232, 220, 196)
MUTED = (150, 138, 116)
ACCENT = (196, 120, 52)   # rust ochre
TEAL = (62, 110, 108)
BLOOD = (158, 52, 44)
CARD = (38, 34, 30)
CARD_EDGE = (96, 84, 64)

FONT_CANDIDATES = [
    "assets/font.otf",  # subset font bundled for web builds
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
]


def load_font(size: int) -> pygame.font.Font:
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return pygame.font.Font(path, size)
    name = pygame.font.match_font("notosanscjkjp,ipagothic,takaogothic")
    return pygame.font.Font(name, size) if name else pygame.font.Font(None, size)


class App:
    def __init__(self, demo: bool = False, battle_only: bool = False) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("ダンジョンRPG 試作 - 戦闘")
        self.font = load_font(20)
        self.font_small = load_font(16)
        self.font_big = load_font(28)
        self.game = Game()
        self.expedition = Expedition(seed=20261228)
        self.state = "battle" if battle_only else "town"
        self.message = "街で準備をして潜行しましょう"
        self.expedition_count = 0
        self.pending_place = None
        self.merc_slot: int | None = None
        self.battle = Battle(sample_party(), sample_enemies())
        self.selected: Skill | None = None
        self.enemy_timer = 0.0
        self.speed_index = 0  # 0通常 1高速 2最速
        self.auto_battle = False
        self.sound_on = True
        self.menu_title = ""
        self.menu_items: list = []
        self.pending_pattern = None
        self._init_sound()
        if demo:
            applier, crusher = self.battle.party[2], self.battle.party[1]
            target = self.battle.enemies[0]
            self.battle.act(applier, applier.skills[0], target)   # freeze
            self.battle.act(crusher, crusher.skills[0], target)   # shatter

    # ---------- sound (synthesized, no assets) ----------
    def _tone(self, freq: float, seconds: float, volume: float = 0.25):
        import array
        import math
        rate = 22050
        frames = int(rate * seconds)
        buf = array.array("h", (
            int(32767 * volume * math.sin(2 * math.pi * freq * i / rate)
                * (1 - i / frames))
            for i in range(frames)))
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _init_sound(self) -> None:
        self._se = {}
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1)
            self._se = {"click": self._tone(660, 0.08),
                        "reaction": self._tone(990, 0.18),
                        "heal": self._tone(520, 0.15)}
            # Simple dark arpeggio loop as BGM.
            import array
            import math
            rate = 22050
            notes = [110.0, 130.8, 164.8, 130.8]
            buf = array.array("h")
            for note in notes:
                for i in range(rate // 2):
                    buf.append(int(32767 * 0.08 * math.sin(
                        2 * math.pi * note * i / rate)))
            self._bgm = pygame.mixer.Sound(buffer=buf.tobytes())
            self._bgm.play(loops=-1)
        except Exception:
            self._se = {}

    def play_se(self, name: str) -> None:
        if self.sound_on and name in self._se:
            try:
                self._se[name].play()
            except Exception:
                pass

    # ---------- layout ----------
    def card_rects(self, group: list[Combatant], y: int) -> list[pygame.Rect]:
        n = len(group)
        card_w, gap = 210, 18
        total = n * card_w + (n - 1) * gap
        x = (W - total) // 2
        return [pygame.Rect(x + i * (card_w + gap), y, card_w, 150) for i in range(n)]

    def buttons(self) -> list[tuple[str, pygame.Rect]]:
        labels = self.action_labels()
        rects = []
        for i, label in enumerate(labels):
            col, row = i % 3, i // 3
            rects.append((label, pygame.Rect(560 + col * 150, 528 + row * 52, 140, 44)))
        return rects

    def action_labels(self) -> list[str]:
        actor = self.battle.current
        if actor is None or actor.side != "party" or self.battle.finished:
            return []
        labels = ["攻撃"]
        for skill in actor.skills:
            cd = actor.cooldowns.get(skill.id, 0)
            labels.append(skill.name + (f"({cd})" if cd else ""))
        labels += ["防御", "入替"]
        if self.battle.guardian_uses > 0:
            labels.append("守護")
        labels.append("逃走")
        return labels

    # ---------- input ----------
    def choose_action(self, index: int) -> None:
        if self.state != "battle":
            return
        actor = self.battle.current
        if actor is None or actor.side != "party" or self.battle.finished:
            return
        if index == 0:
            self.selected = actor.basic_skill()
        elif 1 <= index <= len(actor.skills):
            skill = actor.skills[index - 1]
            if actor.cooldowns.get(skill.id, 0) == 0:
                self.selected = skill
        elif index == len(actor.skills) + 1:
            self.battle.defend(actor)
            self.selected = None
        elif index == len(actor.skills) + 2:
            self.battle.swap_row(actor)
            self.selected = None
        elif index == len(actor.skills) + 3 and self.battle.guardian_uses > 0:
            self.battle.use_guardian(actor)
            self.selected = None
        elif index == len(actor.skills) + 3 + (1 if self.battle.guardian_uses > 0 else 0):
            self.battle.flee()
            self.selected = None

    def town_buttons(self):
        labels = ["潜行開始", "ジョブ変更", "傭兵を入れ替える", "酒場",
                  "装備を変更する", "工房", "所持品一覧", "ステータス",
                  "盤", "守護存在", "編成セット", "記録庫",
                  "ヘルプ", "設定"]
        return [(label, pygame.Rect(162 + (i % 2) * 400, 246 + (i // 2) * 56,
                                    300, 48))
                for i, label in enumerate(labels)]

    def menu_rects(self):
        if len(self.menu_items) > 10:
            return [pygame.Rect(212 + (i % 2) * 320, 206 + (i // 2) * 56,
                                300, 48) for i in range(len(self.menu_items))]
        return [pygame.Rect(212 + (i % 2) * 320, 220 + (i // 2) * 64, 300, 54)
                for i in range(len(self.menu_items))]

    def open_menu(self, title, items):
        self.menu_title = title
        self.menu_items = items
        self.state = "menu"
        self.message = title

    def click(self, pos: tuple[int, int]) -> None:
        if self.state == "result":
            self.game.return_to_town()
            if self.game.pending_traits:
                self.open_trait_menu()
            else:
                self.state = "town"
                self.message = "街に戻った。全回復した"
            return
        if self.state == "town":
            info = (f"Lv{self.game.level} {self.game.job}  {self.game.omen['name']}："
                    f"{self.game.omen['description']}")
            self.draw_wrapped(info, self.font_small, TEAL, (24, 196), W - 48, max_lines=1)
            info2 = (f"深さの帯{self.game.depth_band} 危険度{self.game.danger_rank} "
                     f"守護{next(g['name'] for g in GUARDIANS if g['id'] == self.game.guardian_id)} "
                     f"レリック{len(self.game.relic_ids)}個")
            self.draw_wrapped(info2, self.font_small, MUTED, (24, 220), W - 48, max_lines=1)
            for label, rect in self.town_buttons():
                if not rect.collidepoint(pos):
                    continue
                if label == "潜行開始":
                    self.expedition_count += 1
                    self.expedition = Expedition(
                        seed=20261228 + self.expedition_count)
                    self.state = "route"
                    self.message = "進む場所を選んでください"
                elif label == "傭兵を入れ替える":
                    self.state = "merc_slot"
                    self.message = "入れ替える傭兵を選んでください"
                elif label == "装備を変更する":
                    if self.game.inventory:
                        self.open_menu("装備する相手を選ぶ", [
                            (member.name, ("equip_member", i))
                            for i, member in enumerate(self.game.party)]
                            + [("戻る", ("back", None))])
                    else:
                        self.message = "所持品に装備がない"
                elif label == "ジョブ変更":
                    self.open_menu("ジョブ変更（無料）", [
                        (f"{job}：{JOBS[job]['description']}", ("job", job))
                        for job in JOBS] + [("戻る", ("back", None))])
                elif label == "酒場":
                    self.open_menu("酒場の候補（契約は無料）", [
                        (f"傭兵・{c['pattern']}", ("tavern", c["pattern"]))
                        for c in self.game.tavern] + [("戻る", ("back", None))])
                elif label == "工房":
                    self.open_menu("工房（分解・交換・再抽選・強化）", [
                        ("分解する（所持品の先頭）", ("dismantle", None)),
                        ("交換する（装備3つ→候補3つ）", ("exchange", None)),
                        ("接尾辞を再抽選（通貨80）", ("reroll", None)),
                        ("基礎性能を強化（素材）", ("upgrade", None)),
                        ("守護存在を選ぶ", ("guardian_menu", None)),
                        ("レリックを選ぶ", ("relic_menu", None)),
                        ("戻る", ("back", None))])
                elif label == "編成セット":
                    items = []
                    for i in range(5):
                        items.append((f"セット{i + 1}に保存", ("formation_save", i)))
                        items.append((f"セット{i + 1}を適用", ("formation_apply", i)))
                    self.open_menu("編成セット", items + [("戻る", ("back", None))])
                elif label == "記録庫":
                    r = self.game.records
                    self.open_menu("記録庫（図鑑）", [
                        (f"敵図鑑 {len(r.enemies)}種", ("info", "、".join(sorted(r.enemies)) or "まだ記録がない")),
                        (f"兆しの記録 {len(r.omens)}種", ("info", "、".join(sorted(r.omens)))),
                        (f"潜行{r.expeditions}回 帰還{r.returns}回 全滅{r.wipes}回", ("info", "記録は全滅しても残る")),
                        ("セーブする（潜行中も可）", ("save", None)),
                        ("ロードする", ("load", None)),
                        ("戻る", ("back", None))])
                elif label == "所持品一覧":
                    items = []
                    for member in self.game.party:
                        for eq in member.equipped.values():
                            items.append((f"[装備中:{member.name}] {eq.prefix}{eq.base_name}・{eq.suffix}",
                                          ("info", f"{eq.slot} 基礎性能{eq.base_power} {eq.rarity}")))
                    for eq in self.game.inventory:
                        items.append((f"{eq.prefix}{eq.base_name}・{eq.suffix}（{eq.rarity}）",
                                      ("info", f"{eq.slot} 基礎性能{eq.base_power}")))
                    if not items:
                        items = [("所持品はまだない", ("info", "潜行して戦利品を持ち帰ろう"))]
                    self.open_menu(f"所持品一覧（{len(self.game.inventory)}個）",
                                   items[:13] + [("戻る", ("back", None))])
                elif label == "ステータス":
                    hero = self.game.party[0]
                    items = [
                        (f"主人公 Lv{self.game.level} {self.game.job}",
                         ("info", f"HP{hero.hp}/{hero.max_hp} 攻撃{hero.attack:.0f} 速さ{hero.speed}")),
                        (f"経験値 {self.game.town.experience}",
                         ("info", f"特性 {len(self.game.traits)}個 守護とレリック{len(self.game.relic_ids)}個")),
                        (f"倍率枠 基礎{self.game.board.frames().base:.0f} 属性{self.game.board.frames().element:.0f} 反応{self.game.board.frames().reaction:.0f}",
                         ("info", "盤6枠の合計倍率")),
                    ]
                    for member in self.game.party[1:]:
                        items.append((f"{member.name} HP{member.hp}/{member.max_hp}",
                                      ("info", f"攻撃{member.attack:.0f} 速さ{member.speed} {member.row}")))
                    self.open_menu("ステータス", items + [("戻る", ("back", None))])
                elif label == "盤":
                    self.open_board_menu()
                elif label == "守護存在":
                    self.open_guardian_menu()
                elif label == "ヘルプ":
                    self.open_menu("ヘルプ", [
                        ("遊び方", ("info", "街で編成し、潜行して戦利品を持ち帰る")),
                        ("反応", ("info", "状態異常の敵に合う攻撃で反応が起きる")),
                        ("帰還判断", ("info", "区切りで帰還すれば全て確定、全滅で失う")),
                        ("傭兵", ("info", "当たり外れなし。役割と相性で選ぶ")),
                        ("チュートリアル", ("info", "最初の潜行は兆しを見て編成を合わせよう")),
                        ("戻る", ("back", None))])
                elif label == "設定":
                    speeds = ["通常", "高速", "最速"]
                    self.open_menu("設定", [
                        (f"戦闘速度：{speeds[self.speed_index]}", ("speed", None)),
                        (f"オート戦闘：{'ON' if self.auto_battle else 'OFF'}", ("auto", None)),
                        (f"音：{'ON' if self.sound_on else 'OFF'}", ("sound", None)),
                        (f"深さの帯：{self.game.depth_band}", ("depth", None)),
                        (f"危険度ランク：{self.game.danger_rank}", ("danger", None)),
                        ("戻る", ("back", None))])
                self.play_se("click")
                return
            return
        if self.state == "menu":
            for (label, action), rect in zip(self.menu_items, self.menu_rects()):
                if rect.collidepoint(pos):
                    self.handle_menu(action)
                    return
            return
        if self.state == "merc_slot":
            for slot, rect in self.merc_slot_rects():
                if rect.collidepoint(pos):
                    self.merc_slot = slot
                    if self.pending_pattern:
                        old_name = self.game.party[slot].name
                        self.game.party[slot] = mercenary(self.pending_pattern)
                        self.message = f"{old_name}を{self.pending_pattern}に入れ替えた"
                        self.pending_pattern = None
                        self.state = "town"
                        return
                    self.state = "merc_pattern"
                    self.message = f"{self.game.party[slot].name}と入れ替える傭兵を選んでください"
                    return
            return
        if self.state == "merc_pattern":
            for pattern, rect in self.merc_pattern_rects():
                if rect.collidepoint(pos):
                    old_name = self.game.party[self.merc_slot].name
                    self.game.party[self.merc_slot] = mercenary(pattern)
                    self.message = f"{old_name}を{pattern}に入れ替えた"
                    self.state = "town"
                    return
            return
        if self.state == "route":
            for i, rect in enumerate(self.route_rects()):
                if rect.collidepoint(pos):
                    self.choose_place(i)
                    return
            return
        if self.state == "event":
            choices = choices_for(self.current_event, self.game.party,
                                  self.expedition.unconfirmed)
            for choice, rect in zip(choices, self.event_rects(len(choices))):
                if rect.collidepoint(pos):
                    before = self.expedition.unconfirmed
                    after, message = apply_choice(
                        self.current_event, choice, self.game.party, before)
                    delta = Loot(currency=after.currency - before.currency,
                                 materials=after.materials - before.materials,
                                 experience=after.experience - before.experience,
                                 items=after.items - before.items)
                    self.message = message
                    self.complete_place(delta)
                    return
            return
        if self.state == "boundary":
            for label, rect in self.boundary_buttons():
                if rect.collidepoint(pos):
                    if label == "帰還する":
                        self.finish_expedition("returned")
                    else:
                        self.state = "route"
                        self.message = "次の階層へ進みます"
                    return
            return
        for i, (_, rect) in enumerate(self.buttons()):
            if rect.collidepoint(pos):
                self.choose_action(i)
                return
        actor = self.battle.current
        if actor is None or actor.side != "party" or self.selected is None:
            return
        group = self.battle.party if self.selected.scope == "ally" else self.battle.enemies
        y = 248 if group is self.battle.party else 64
        for combatant, rect in zip(group, self.card_rects(group, y)):
            if rect.collidepoint(pos) and combatant.alive:
                self.battle.act(actor, self.selected, combatant)
                self.selected = None
                return


    def open_board_menu(self) -> None:
        frames = self.game.board.frames()
        items = [(f"合計倍率 基礎{frames.base:.0f} 属性{frames.element:.0f} "
                  f"反応{frames.reaction:.0f}",
                  ("info", "盤は6枠・各予算60の配分。変更は街でのみ"))]
        for i, item in enumerate(self.game.board.slots):
            items.append((
                f"枠{i + 1} {item.name} 基{item.base:.0f}/属{item.element:.0f}"
                f"/反{item.reaction:.0f}",
                ("board_slot", i)))
        items.append(("戻る", ("back", None)))
        self.open_menu("盤（入れ替える枠を選ぶ）", items)

    def open_guardian_menu(self) -> None:
        items = []
        for g in GUARDIANS:
            unlocked = g["id"] in self.game.unlocked_guardians
            mark = "選択中" if g["id"] == self.game.guardian_id else ""
            label = (f"{g['name']}：{g['description']}{mark}" if unlocked
                     else f"{g['name']}（未解放）")
            items.append((label, ("guardian", g["id"]) if unlocked
                          else ("info", "探索や強敵で解放される")))
        items.append(("戻る", ("back", None)))
        self.open_menu("守護存在（1潜行2回）", items)

    def handle_menu(self, action) -> None:
        kind, value = action
        game = self.game
        self.play_se("click")
        try:
            if kind == "back":
                self.state = "town"
            elif kind == "info":
                self.message = value
            elif kind == "equip_member":
                self.equip_target = value
                self.open_menu("装備を選ぶ", [
                    (f"{eq.prefix}{eq.base_name}・{eq.suffix}（{eq.slot} 基礎{eq.base_power}）",
                     ("equip_item", i))
                    for i, eq in enumerate(game.inventory[:13])]
                    + [("戻る", ("back", None))])
            elif kind == "equip_item":
                item = game.inventory[value]
                member = game.party[self.equip_target]
                equip(member, item, game.inventory)
                self.message = f"{member.name}に{item.base_name}を装備した"
                self.state = "town"
            elif kind == "job":
                game.change_job(value)
                self.message = f"ジョブを{value}に変更した"
                self.state = "town"
            elif kind == "tavern":
                self.pending_pattern = value
                self.state = "merc_slot"
                self.message = f"{value}と入れ替える傭兵を選んでください"
            elif kind == "dismantle":
                if game.inventory:
                    got = dismantle(game, game.inventory[0])
                    self.message = f"分解して素材{got}を得た"
                else:
                    self.message = "所持品に装備がない"
                self.state = "town"
            elif kind == "exchange":
                if len(game.inventory) >= 3:
                    candidates = exchange(game, game.inventory[:3],
                                          seed=self.expedition_count + 7)
                    self.open_menu("交換候補から1つ選ぶ", [
                        (f"{c.rarity} {c.base_name} {c.prefix}", ("take_exchange", i))
                        for i, c in enumerate(candidates)])
                else:
                    self.message = "交換には装備が3つ必要"
                    self.state = "town"
            elif kind == "take_exchange":
                item = take_exchange(game, value)
                self.message = f"{item.base_name}を入手した"
                self.state = "town"
            elif kind == "reroll":
                if game.inventory:
                    reroll_suffix(game, game.inventory[0], seed=self.expedition_count + 99)
                    self.message = f"接尾辞を再抽選した：{game.inventory[0].suffix}"
                else:
                    self.message = "所持品に装備がない"
                self.state = "town"
            elif kind == "upgrade":
                if game.inventory:
                    upgrade_base(game, game.inventory[0], depth=game.depth_band + 2)
                    self.message = "基礎性能を強化した"
                else:
                    self.message = "所持品に装備がない"
                self.state = "town"
            elif kind == "guardian_menu":
                self.open_guardian_menu()
            elif kind == "board_slot":
                self.board_slot = value
                items = [(
                    f"{item.name} 基{item.base:.0f}/属{item.element:.0f}"
                    f"/反{item.reaction:.0f} {item.suffix}",
                    ("board_swap", i))
                    for i, item in enumerate(game.board_inventory[:12])]
                if not items:
                    items = [("予備の盤アイテムがない",
                              ("info", "探索や強敵、交換で入手できる"))]
                self.open_menu(f"枠{value + 1}と入れ替える",
                               items + [("戻る", ("back", None))])
            elif kind == "board_swap":
                game.swap_board_item(self.board_slot, value)
                frames = game.board.frames()
                self.message = (f"盤を変更した。合計 基礎{frames.base:.0f} "
                                f"属性{frames.element:.0f} 反応{frames.reaction:.0f}")
                self.open_board_menu()
            elif kind == "guardian":
                game.guardian_id = value
                self.message = "守護存在を変更した"
                self.state = "town"
            elif kind == "relic_menu":
                self.open_menu("レリック", [
                    (f"{r['name']}：{r['description']}", ("relic", r["id"]))
                    for r in RELICS] + [("戻る", ("back", None))])
            elif kind == "relic":
                if value in game.relic_ids:
                    game.relic_ids.remove(value)
                else:
                    game.relic_ids.append(value)
                self.message = f"レリック{len(game.relic_ids)}個を装備中"
                self.state = "town"
            elif kind == "formation_save":
                save_formation(game, value)
                self.message = f"編成セット{value + 1}に保存した"
                self.state = "town"
            elif kind == "formation_apply":
                apply_formation(game, value)
                self.message = f"編成セット{value + 1}を適用した"
                self.state = "town"
            elif kind == "speed":
                self.speed_index = (self.speed_index + 1) % 3
                self.state = "town"
                self.message = "戦闘速度を変更した"
            elif kind == "auto":
                self.auto_battle = not self.auto_battle
                self.state = "town"
                self.message = f"オート戦闘{'ON' if self.auto_battle else 'OFF'}"
            elif kind == "sound":
                self.sound_on = not self.sound_on
                self.state = "town"
            elif kind == "depth":
                game.depth_band = game.depth_band % 5 + 1
                game.omen = omen_for_seed(self.expedition_count + game.depth_band)
                self.state = "town"
                self.message = f"深さの帯{game.depth_band}、{game.omen['name']}"
            elif kind == "danger":
                game.danger_rank = (game.danger_rank + 1) % 11
                self.state = "town"
                self.message = f"危険度ランク{game.danger_rank}"
            elif kind == "save":
                with open("save.json", "w", encoding="utf-8") as fh:
                    fh.write(export_save(game, self.expedition
                                         if self.state != "town" else None))
                self.message = "セーブした（save.json）"
                self.state = "town"
            elif kind == "load":
                with open("save.json", encoding="utf-8") as fh:
                    self.game, expedition = import_save(fh.read())
                if expedition is not None:
                    self.expedition = expedition
                    self.state = "route"
                else:
                    self.state = "town"
                self.message = "ロードした"
            elif kind == "trait":
                apply_trait(game, value)
                self.message = "特性を習得した"
                if game.pending_traits:
                    self.open_trait_menu()
                else:
                    self.state = "town"
        except Exception as exc:
            self.message = f"できない：{exc}"
            self.state = "town"

    def open_trait_menu(self) -> None:
        choices = trait_choices(self.game, seed=self.expedition_count)
        self.open_menu(f"レベル{self.game.level}！特性を1つ選ぶ", [
            (f"{c['name']}：{c['description']}", ("trait", c["id"]))
            for c in choices])

    # ---------- expedition ----------
    def route_node_pos(self, step: int, index: int, count: int) -> tuple[int, int]:
        x = 110 + step * 160
        ys = {1: [380], 2: [300, 460], 3: [240, 380, 520]}
        return x, ys.get(count, [380])[index]

    def route_rects(self) -> list[pygame.Rect]:
        exp = self.expedition
        step = exp.floors[exp.floor_index][exp.step_index]
        rects = []
        for place in exp.current_choices:
            x, y = self.route_node_pos(exp.step_index, step.index(place), len(step))
            rects.append(pygame.Rect(x - 62, y - 52, 124, 104))
        return rects

    def merc_slot_rects(self) -> list[tuple[int, pygame.Rect]]:
        return [(slot, pygame.Rect(262, 240 + i * 80, 500, 64))
                for i, slot in enumerate((1, 2, 3))]

    def merc_pattern_rects(self) -> list[tuple[str, pygame.Rect]]:
        patterns = ["粉砕役", "爆発役", "連鎖役", "変換役", "付与役",
                    "増幅役", "守護役", "回復役", "鼓舞役", "切り札役"]
        return [(pattern, pygame.Rect(212 + (i % 2) * 320, 220 + (i // 2) * 72, 300, 60))
                for i, pattern in enumerate(patterns)]

    def event_rects(self, count: int) -> list[pygame.Rect]:
        return [pygame.Rect(262, 300 + i * 70, 500, 56) for i in range(count)]

    def boundary_buttons(self) -> list[tuple[str, pygame.Rect]]:
        return [("帰還する", pygame.Rect(262, 420, 220, 56)),
                ("もう1階層潜る", pygame.Rect(542, 420, 220, 56))]

    def choose_place(self, index: int) -> None:
        place = self.expedition.current_choices[index]
        self.pending_place = (index, place)
        if place.kind in {"battle", "elite", "unknown"}:
            self.game._reset_for_battle()
            seed = (self.expedition_count * 100 + self.expedition.floor_index * 10
                    + self.expedition.step_index)
            if place.kind == "elite" and self.expedition.floor_index == 2:
                enemies = make_boss(self.game.depth_band, self.game.danger_rank)
                scale = 0.35
            else:
                enemies = make_enemy_group(seed, self.game.depth_band,
                                           self.game.danger_rank,
                                           count=4 if place.kind == "battle" else 3)
                scale = 0.35 * (1.4 if place.kind == "elite" else 1.0)
            for enemy in enemies:
                enemy.max_hp = round(enemy.max_hp * scale)
                enemy.hp = enemy.max_hp
                enemy.attack = round(enemy.attack * scale)
                self.game.records.see_enemy(enemy.name)
            self.battle = Battle(self.game.party, enemies,
                                 frames=self.game.board.frames())
            apply_guardian(self.battle, self.game.guardian_id,
                           uses=self.game.guardian_uses_left)
            apply_relics(self.battle, self.game.relic_ids)
            self.state = "battle"
        elif place.kind == "event":
            self.current_event = EVENT_TYPES[
                (self.expedition_count * 7 + self.expedition.floor_index * 6
                 + self.expedition.step_index) % len(EVENT_TYPES)]
            self.state = "event"
        elif place.kind == "rest":
            for member in self.game.party:
                if member.alive:
                    member.hp = min(member.max_hp, member.hp + round(member.max_hp * 0.3))
            self.message = "休息してHPが回復した"
            self.complete_place(Loot())
        else:
            loot = self.game._loot_for(place.kind, self.expedition.floor_index)
            self.message = f"{place.label}で戦利品を得た（未確定）"
            self.complete_place(loot)

    def complete_place(self, loot: Loot) -> None:
        index, _place = self.pending_place
        if _place.kind in {"elite", "treasure"}:
            from core.board import generate_board_item
            self.game.pending_board_items.append(generate_board_item(
                index * 31 + self.expedition.floor_index * 7
                + self.expedition_count))
        if loot.items:
            from core.equipment import generate_equipment
            self.game.pending_items.append(
                generate_equipment(index + self.expedition.floor_index * 10,
                                   "weapon", self.expedition.floor_index + 1))
        self.expedition.choose(index, loot)
        self.pending_place = None
        self.merc_slot: int | None = None
        if self.expedition.floor_index >= 3:
            self.finish_expedition("returned")
        elif self.expedition.step_index == 0:
            self.state = "boundary"
        else:
            self.state = "route"

    def finish_expedition(self, outcome: str) -> None:
        if outcome == "returned":
            self.expedition.return_home()
            self.game.inventory.extend(self.game.pending_items)
            self.game.board_inventory.extend(self.game.pending_board_items)
            self.unlocked_guardian = self.game.unlock_next_guardian()
        elif outcome == "wiped":
            self.expedition.wipe()
        self.game.pending_items = []
        self.game.pending_board_items = []
        self.pending_place = None
        self.merc_slot: int | None = None
        confirmed_exp = self.expedition.confirmed.experience
        self.game.town.add(self.expedition.confirmed)
        gained = self.game.confirm_experience(confirmed_exp)
        self.game.records.expeditions += 1
        if outcome == "returned":
            self.game.records.returns += 1
        else:
            self.game.records.wipes += 1
        for member in self.game.party[1:]:
            if member.pattern_id:
                self.game.record_mercenary(member.pattern_id, expeditions=1)
        if gained:
            self.message = f"レベル{self.game.level}になった！"
        self.state = "result"
        self.message = {"returned": "帰還した。戦利品が確定した",
                        "wiped": "全滅した。未確定の戦利品を失った"}[outcome]
        if getattr(self, "unlocked_guardian", None):
            from core.guardians import guardian_by_id
            name = guardian_by_id(self.unlocked_guardian)["name"]
            self.message += f"。守護存在「{name}」が解放された"
            self.unlocked_guardian = None

    def on_battle_finished(self) -> None:
        self.game.guardian_uses_left = self.battle.guardian_uses
        for member in self.game.party[1:]:
            if member.pattern_id:
                self.game.record_mercenary(
                    member.pattern_id,
                    reactions=self.battle.stats.get("reactions", 0),
                    covers=self.battle.stats.get("covers", 0))
        if any(e.id == "boss_wish" and not e.alive for e in self.battle.enemies):
            self.game.records.boss_kills += 1
            for member in self.game.party[1:]:
                if member.pattern_id:
                    self.game.record_mercenary(member.pattern_id, boss_kills=1)
        if self.battle.finished == "victory":
            for member in self.game.party:
                if not member.alive:
                    member.hp = round(member.max_hp * 0.25)
            loot = self.game._loot_for(self.pending_place[1].kind,
                                       self.expedition.floor_index)
            self.message = "勝利した（戦利品は未確定）"
            self.complete_place(loot)
        elif self.battle.finished == "defeat":
            self.finish_expedition("wiped")
        else:  # fled: no loot, place consumed
            self.message = "離脱した"
            self.complete_place(Loot())

    # ---------- drawing ----------
    def draw_sprite(self, rect: pygame.Rect, c: Combatant) -> bool:
        if not hasattr(self, "_sprites"):
            self._sprites = {}
        if c.kind not in self._sprites:
            path = f"assets/sprites/{c.kind}.png"
            self._sprites[c.kind] = (
                pygame.image.load(path).convert() if os.path.exists(path) else None
            )
        image = self._sprites[c.kind]
        if image is None:
            return False
        area = pygame.Rect(rect.x + 4, rect.y + 24, rect.width - 8, rect.height - 74)
        # Crop the centre band so the figure is not squashed.
        iw, ih = image.get_size()
        crop_h = int(iw * area.height / area.width)
        crop = pygame.Rect(0, max(0, (ih - crop_h) // 2), iw, min(ih, crop_h))
        scaled = pygame.transform.smoothscale(image.subsurface(crop), area.size)
        if not c.alive:
            scaled.fill((70, 66, 60), special_flags=pygame.BLEND_MULT)
        self.screen.blit(scaled, area.topleft)
        return True

    def draw_silhouette(self, rect: pygame.Rect, c: Combatant) -> None:
        if self.draw_sprite(rect, c):
            return
        cx, base = rect.centerx, rect.bottom - 58
        colors = {
            "gunner": (120, 96, 64), "hammer": (96, 88, 80),
            "mage": TEAL, "priest": (196, 188, 164),
            "skeleton": (214, 206, 188), "spider": (70, 52, 72),
            "cultist": (110, 44, 52),
        }
        color = colors.get(c.kind, MUTED)
        if not c.alive:
            color = (70, 66, 60)
        if c.kind == "spider":
            body = pygame.Rect(cx - 42, base - 46, 84, 44)
            pygame.draw.ellipse(self.screen, color, body)
            pygame.draw.ellipse(self.screen, INK, body, 4)
            for i in range(4):
                for side in (-1, 1):
                    start = (cx + side * 30, base - 30 + i * 8)
                    end = (cx + side * 72, base - 52 + i * 18)
                    pygame.draw.line(self.screen, INK, start, end, 5)
            return
        # Humanoid: robe/torso, head, weapon. Bold ink outline + hatching
        # evokes the reference art direction (see ART_DIRECTION.md).
        torso = [(cx - 30, base), (cx - 18, base - 62), (cx + 18, base - 62), (cx + 30, base)]
        pygame.draw.polygon(self.screen, color, torso)
        pygame.draw.polygon(self.screen, INK, torso, 4)
        for i in range(4):  # hatching
            y = base - 14 - i * 12
            pygame.draw.line(self.screen, INK, (cx - 22 + i * 3, y), (cx - 6 + i * 3, y - 8), 2)
        pygame.draw.circle(self.screen, color, (cx, base - 78), 17)
        pygame.draw.circle(self.screen, INK, (cx, base - 78), 17, 4)
        if c.kind in ("gunner",):
            pygame.draw.line(self.screen, INK, (cx + 14, base - 52), (cx + 58, base - 66), 7)
        elif c.kind == "hammer":
            pygame.draw.line(self.screen, INK, (cx + 16, base - 30), (cx + 46, base - 78), 6)
            pygame.draw.rect(self.screen, INK, (cx + 34, base - 96, 30, 20))
        elif c.kind in ("mage", "priest", "cultist"):
            pygame.draw.line(self.screen, INK, (cx + 20, base - 6), (cx + 34, base - 96), 5)
            pygame.draw.circle(self.screen, ACCENT, (cx + 34, base - 100), 7)
            pygame.draw.circle(self.screen, INK, (cx + 34, base - 100), 7, 3)
        else:  # skeleton sword
            pygame.draw.line(self.screen, INK, (cx + 16, base - 44), (cx + 56, base - 84), 5)

    def draw_wrapped_center(self, text, font, color, rect, max_lines=2):
        lines = fit_lines(text, lambda t: font.size(t)[0], rect.width - 16, max_lines)
        line_h = font.get_linesize()
        y = rect.centery - line_h * len(lines) // 2
        for line in lines:
            rendered = font.render(line, True, color)
            self.screen.blit(rendered, rendered.get_rect(center=(rect.centerx, y + line_h // 2)))
            y += line_h

    def draw_wrapped(self, text, font, color, pos, max_width, max_lines=2):
        lines = fit_lines(text, lambda t: font.size(t)[0], max_width, max_lines)
        y = pos[1]
        for line in lines:
            self.screen.blit(font.render(line, True, color), (pos[0], y))
            y += font.get_linesize()
        return y

    def draw_background(self, name: str) -> bool:
        if not hasattr(self, "_backgrounds"):
            self._backgrounds = {}
        if name not in self._backgrounds:
            try:
                image = pygame.image.load(f"assets/bg_{name}.jpg").convert()
                image = pygame.transform.scale(image, (W, H))
                dark = pygame.Surface((W, H))
                dark.fill((0, 0, 0))
                dark.set_alpha(110)
                image.blit(dark, (0, 0))
                self._backgrounds[name] = image
            except Exception:
                self._backgrounds[name] = None
        image = self._backgrounds[name]
        if image is None:
            return False
        self.screen.blit(image, (0, 0))
        return True

    def draw_card(self, rect: pygame.Rect, c: Combatant, targetable: bool = False) -> None:
        current = self.battle.current is c and not self.battle.finished
        pygame.draw.rect(self.screen, CARD, rect, border_radius=8)
        pygame.draw.rect(
            self.screen,
            TEAL if targetable else (ACCENT if current else CARD_EDGE), rect,
            5 if targetable or current else 2, border_radius=8,
        )
        if targetable:
            tag = self.font_small.render("タッチで対象", True, TEAL)
            self.screen.blit(tag, (rect.x + 10, rect.y - 22))
        self.draw_silhouette(rect, c)
        name = self.font_small.render(
            f"{c.name}  {'前衛' if c.row == 'front' else '後衛'}", True, PARCHMENT
        )
        self.screen.blit(name, (rect.x + 10, rect.y + 8))
        # HP bar
        bar = pygame.Rect(rect.x + 10, rect.bottom - 44, rect.width - 20, 14)
        pygame.draw.rect(self.screen, (60, 52, 44), bar, border_radius=4)
        ratio = c.hp / c.max_hp if c.max_hp else 0
        fill = pygame.Rect(bar.x, bar.y, int(bar.width * ratio), bar.height)
        pygame.draw.rect(
            self.screen, TEAL if c.side == "party" else BLOOD, fill, border_radius=4
        )
        hp = self.font_small.render(f"HP {c.hp}/{c.max_hp}", True, PARCHMENT)
        self.screen.blit(hp, (rect.x + 10, rect.bottom - 26))
        status_bits = [f"{s.value}({t})" for s, t in c.active_status.items()]
        status_bits += [
            f"{s.value}蓄積{int(v)}" for s, v in c.buildup.items() if v > 0
        ]
        if status_bits:
            text = self.font_small.render(" ".join(status_bits), True, ACCENT)
            self.screen.blit(text, (rect.x + 92, rect.bottom - 26))

    def draw(self) -> None:
        if self.state in {"town", "route", "boundary", "result", "event", "merc_slot", "merc_pattern", "menu"}:
            self.draw_expedition()
            return
        self.screen.fill((24, 21, 18))
        # Stone wall backdrop
        for row in range(6):
            y = 40 + row * 44
            pygame.draw.line(self.screen, (34, 30, 26), (0, y), (W, y), 2)
            offset = 60 if row % 2 else 0
            for x in range(offset, W, 120):
                pygame.draw.line(self.screen, (34, 30, 26), (x, y), (x, y + 44), 2)
        frames = self.battle.frames
        header = (
            f"試作戦闘  ターン{self.battle.turn}   "
            f"基礎威力+{frames.base:.0f}%  属性+{frames.element:.0f}%  "
            f"反応+{frames.reaction:.0f}%"
        )
        self.screen.blit(self.font.render(header, True, PARCHMENT), (24, 14))
        order_text = "行動順: " + " → ".join(
            c.name for c in self.battle.order if c.alive
        )
        self.screen.blit(self.font_small.render(order_text, True, MUTED), (24, 222))

        actor_now = self.battle.current
        target_side = None
        if self.selected is not None and actor_now is not None and actor_now.side == "party":
            target_side = "party" if self.selected.scope == "ally" else "enemy"
        for c, rect in zip(self.battle.enemies, self.card_rects(self.battle.enemies, 64)):
            self.draw_card(rect, c, targetable=(target_side == "enemy" and c.alive))
        for c, rect in zip(self.battle.party, self.card_rects(self.battle.party, 248)):
            self.draw_card(rect, c, targetable=(target_side == "party" and c.alive))

        # Bottom command dock. Feedback sits next to the next decision:
        # latest event strip on top of the dock, history below-left,
        # guidance and buttons below-right. New events flash briefly.
        now = pygame.time.get_ticks()
        if len(self.battle.log) != getattr(self, "_log_seen", 0):
            self._log_seen = len(self.battle.log)
            self._flash_until = now + 900
            if self.battle.log and self.battle.log[-1].kind == "reaction":
                self.play_se("reaction")
        flash = now < getattr(self, "_flash_until", 0)
        banner = pygame.Rect(24, 412, W - 48, 48)
        pygame.draw.rect(self.screen, (84, 58, 30) if flash else (44, 36, 26),
                         banner, border_radius=8)
        pygame.draw.rect(self.screen, ACCENT, banner, 3 if flash else 2, border_radius=8)
        if self.battle.log:
            latest = self.battle.log[-1]
            color = ACCENT if latest.kind == "reaction" else PARCHMENT
            text = self.font_big.render(latest.text, True, color)
            self.screen.blit(text, text.get_rect(center=banner.center))
        log_rect = pygame.Rect(24, 472, 512, 156)
        pygame.draw.rect(self.screen, (30, 27, 23), log_rect, border_radius=8)
        pygame.draw.rect(self.screen, CARD_EDGE, log_rect, 2, border_radius=8)
        lines = self.battle.log[-7:]
        for i, event in enumerate(lines):
            color = ACCENT if event.kind == "reaction" else MUTED
            self.draw_wrapped(event.text, self.font_small, color,
                              (log_rect.x + 12, log_rect.y + 10 + i * 20),
                              log_rect.width - 24, max_lines=1)

        actor = self.battle.current
        if self.battle.finished:
            msg = {"victory": "勝利！", "defeat": "全滅…", "fled": "離脱した"}[
                self.battle.finished
            ]
            text = self.font_big.render(msg + "  Escで終了", True, ACCENT)
            self.screen.blit(text, (560, 500))
        elif actor is not None and actor.side == "party":
            if self.selected:
                normal, critical = self.battle.predict(actor, self.selected)
                who = "味方" if self.selected.scope == "ally" else "敵"
                guide_lines = [
                    f"[2] {who}をタッチ：{self.selected.name}",
                    f"予測{normal}／会心{critical}",
                ]
                if self.selected.description:
                    guide_lines[1] += f"　{self.selected.description}"
            else:
                guide_lines = [f"[1] {actor.name}の行動を", "下のボタンで選んでください"]
            for i, line in enumerate(guide_lines[:3]):
                self.draw_wrapped(line, self.font_small,
                                  ACCENT if self.selected else PARCHMENT,
                                  (560, 472 + i * 20), 440, max_lines=1)
            for i, (label, rect) in enumerate(self.buttons()):
                selected = self.selected is not None and label.startswith(self.selected.name)
                pygame.draw.rect(
                    self.screen, ACCENT if selected else CARD, rect, border_radius=6
                )
                pygame.draw.rect(self.screen, CARD_EDGE, rect, 2, border_radius=6)
                self.draw_wrapped_center(f"{i + 1}.{label}", self.font_small,
                                         PARCHMENT, rect, max_lines=2)
        pygame.display.flip()

    def draw_expedition(self) -> None:
        self.screen.fill((24, 21, 18))
        self.draw_background("town" if self.state in {"town", "menu", "merc_slot", "merc_pattern"} else "dungeon")
        exp = self.expedition
        title = f"潜行中  {exp.floor_index + 1}階層目  {exp.step_index + 1}/6場所目"
        if self.state == "result":
            title = "潜行結果"
        if self.state == "town":
            title = "街"
        self.screen.blit(self.font_big.render(title, True, PARCHMENT), (24, 24))
        hp = "  ".join(f"{p.name} HP{p.hp}/{p.max_hp}" for p in self.game.party)
        self.draw_wrapped(hp, self.font_small, MUTED, (24, 70), W - 48, max_lines=1)
        if self.state == "town":
            town = self.game.town
            loot_text = (f"街の資産: 通貨{town.currency} 素材{town.materials} "
                         f"経験値{town.experience} 所持品{len(self.game.inventory)}")
        else:
            loot = exp.unconfirmed
            loot_text = (f"未確定の戦利品: 通貨{loot.currency} 素材{loot.materials} "
                         f"経験値{loot.experience} アイテム{loot.items}")
        self.draw_wrapped(loot_text, self.font, ACCENT, (24, 104), W - 48, max_lines=1)
        self.draw_wrapped(self.message, self.font, PARCHMENT, (24, 150), W - 48, max_lines=1)
        if self.state == "town":
            info = (f"Lv{self.game.level} {self.game.job}  {self.game.omen['name']}："
                    f"{self.game.omen['description']}")
            self.draw_wrapped(info, self.font_small, TEAL, (24, 196), W - 48, max_lines=1)
            info2 = (f"深さの帯{self.game.depth_band} 危険度{self.game.danger_rank} "
                     f"守護{next(g['name'] for g in GUARDIANS if g['id'] == self.game.guardian_id)} "
                     f"レリック{len(self.game.relic_ids)}個")
            self.draw_wrapped(info2, self.font_small, MUTED, (24, 220), W - 48, max_lines=1)
            for label, rect in self.town_buttons():
                pygame.draw.rect(self.screen, CARD, rect, border_radius=8)
                pygame.draw.rect(self.screen, ACCENT, rect, 2, border_radius=8)
                self.draw_wrapped_center(label, self.font, PARCHMENT, rect)
        elif self.state == "menu":
            self.screen.blit(self.font_big.render(self.menu_title, True, ACCENT), (212, 180))
            for (label, _action), rect in zip(self.menu_items, self.menu_rects()):
                pygame.draw.rect(self.screen, CARD, rect, border_radius=8)
                pygame.draw.rect(self.screen, CARD_EDGE, rect, 2, border_radius=8)
                self.draw_wrapped_center(label, self.font_small, PARCHMENT, rect)
        elif self.state == "merc_slot":
            for slot, rect in self.merc_slot_rects():
                pygame.draw.rect(self.screen, CARD, rect, border_radius=8)
                pygame.draw.rect(self.screen, ACCENT, rect, 2, border_radius=8)
                member = self.game.party[slot]
                label = f"{slot + 1}人目：{member.name}（HP{member.max_hp}）"
                self.draw_wrapped_center(label, self.font, PARCHMENT, rect)
        elif self.state == "merc_pattern":
            for pattern, rect in self.merc_pattern_rects():
                pygame.draw.rect(self.screen, CARD, rect, border_radius=8)
                pygame.draw.rect(self.screen, ACCENT, rect, 2, border_radius=8)
                self.draw_wrapped_center(pattern, self.font, PARCHMENT, rect)
        elif self.state == "route":
            # Dark route map: whole floor graph, selectable nodes lit.
            floor = exp.floors[exp.floor_index]
            icons = {"battle": "剣", "elite": "骸", "event": "文",
                     "rest": "炎", "treasure": "宝", "unknown": "？"}
            for step_i, step in enumerate(floor[:-1]):
                for idx, place in enumerate(step):
                    x1, y1 = self.route_node_pos(step_i, idx, len(step))
                    for nxt in place.next_indices:
                        x2, y2 = self.route_node_pos(step_i + 1, nxt, len(floor[step_i + 1]))
                        lit = step_i == exp.step_index - 1 and place in exp.history[-1:]
                        pygame.draw.line(self.screen, ACCENT if lit else (70, 60, 48),
                                         (x1, y1), (x2, y2), 4 if lit else 2)
            choices = exp.current_choices
            for step_i, step in enumerate(floor):
                for idx, place in enumerate(step):
                    x, y = self.route_node_pos(step_i, idx, len(step))
                    selectable = place in choices
                    done = place.cleared
                    fill = (58, 40, 26) if selectable else ((30, 28, 25) if done else CARD)
                    edge = ACCENT if selectable else CARD_EDGE
                    pygame.draw.circle(self.screen, fill, (x, y), 42)
                    pygame.draw.circle(self.screen, edge, (x, y), 42, 4 if selectable else 2)
                    icon = self.font_big.render(icons.get(place.kind, "？"), True,
                                                ACCENT if selectable else MUTED)
                    self.screen.blit(icon, icon.get_rect(center=(x, y - 8)))
                    label = self.font_small.render(place.label, True,
                                                   PARCHMENT if selectable else MUTED)
                    self.screen.blit(label, label.get_rect(center=(x, y + 58)))
                    if selectable:
                        danger = self.font_small.render(f"危険度:{place.danger}", True, BLOOD)
                        self.screen.blit(danger, danger.get_rect(center=(x, y + 78)))
                        tag = self.font_small.render("次に進める", True, ACCENT)
                        self.screen.blit(tag, tag.get_rect(center=(x, y - 58)))
                    elif done:
                        check = self.font_small.render("通過済", True, MUTED)
                        self.screen.blit(check, check.get_rect(center=(x, y + 78)))
            guide = self.font.render("光っている場所をタッチして進んでください", True, PARCHMENT)
            self.screen.blit(guide, guide.get_rect(center=(W // 2, 616)))
        elif self.state == "event":
            event = self.current_event
            self.screen.blit(self.font_big.render(event.title, True, ACCENT), (262, 200))
            self.draw_wrapped(event.text, self.font, PARCHMENT, (262, 250), 500, max_lines=2)
            choices = choices_for(event, self.game.party, self.expedition.unconfirmed)
            for choice, rect in zip(choices, self.event_rects(len(choices))):
                pygame.draw.rect(self.screen, CARD, rect, border_radius=8)
                pygame.draw.rect(self.screen, CARD_EDGE, rect, 2, border_radius=8)
                self.draw_wrapped(choice.label, self.font_small, PARCHMENT,
                                  (rect.x + 16, rect.y + 8), rect.width - 32, max_lines=2)
        elif self.state == "boundary":
            info = exp.boundary_info(self.game.party_hp_ratio)
            text = f"階層の区切り。パーティHP {info['party_hp_ratio']:.0%}"
            self.screen.blit(self.font.render(text, True, PARCHMENT), (262, 300))
            for label, rect in self.boundary_buttons():
                pygame.draw.rect(self.screen, CARD, rect, border_radius=8)
                pygame.draw.rect(self.screen, ACCENT, rect, 2, border_radius=8)
                self.draw_wrapped_center(label, self.font, PARCHMENT, rect)
        else:
            town = self.game.town
            text = (f"街の資産: 通貨{town.currency} 素材{town.materials} "
                    f"経験値{town.experience} アイテム{len(self.game.inventory)}")
            self.screen.blit(self.font.render(text, True, PARCHMENT), (24, 240))
            self.screen.blit(self.font_small.render("クリックで街へ戻る", True, MUTED), (24, 290))
        pygame.display.flip()

    # ---------- loop ----------
    async def run(self, screenshot: str | None = None) -> None:
        clock = pygame.time.Clock()
        running = True
        while running:
            dt = clock.tick(60) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif pygame.K_1 <= event.key <= pygame.K_6:
                        self.choose_action(event.key - pygame.K_1)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.click(event.pos)
            actor = self.battle.current
            delay = [0.7, 0.35, 0.12][self.speed_index]
            if (
                actor is not None
                and self.state == "battle"
                and not self.battle.finished
                and screenshot is None
                and (actor.side == "enemy" or self.auto_battle)
            ):
                self.enemy_timer += dt
                if self.enemy_timer >= delay:
                    self.enemy_timer = 0.0
                    if actor.side == "enemy":
                        self.battle.enemy_act(actor)
                    else:
                        auto_act(self.battle)
            if (self.state == "battle" and self.battle.finished
                    and self.pending_place is not None):
                self.enemy_timer += dt
                if self.enemy_timer >= 1.2:
                    self.enemy_timer = 0.0
                    self.on_battle_finished()
            self.draw()
            if screenshot:
                pygame.image.save(self.screen, screenshot)
                running = False
            await asyncio.sleep(0)  # required for pygbag/web builds
        pygame.quit()


async def main() -> None:
    # pygbag requires an async entry point started with asyncio.run(main()).
    if sys.platform == "emscripten":
        try:
            app = App()
            await app.run()
        except Exception:
            pygame.init()
            screen = pygame.display.set_mode((W, H))
            font = pygame.font.Font(None, 18)
            while True:
                screen.fill((40, 10, 10))
                for i, line in enumerate(traceback.format_exc().splitlines()[-28:]):
                    screen.blit(font.render(line[:110], True, (255, 220, 200)), (10, 10 + i * 20))
                pygame.display.flip()
                await asyncio.sleep(0)
        return
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshot", help="render one frame to this PNG and exit")
    parser.add_argument("--demo", action="store_true",
                        help="script a freeze -> shatter reaction before rendering")
    args = parser.parse_args()
    if args.screenshot:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    app = App(demo=args.demo, battle_only=args.demo)
    await app.run(screenshot=args.screenshot)


asyncio.run(main())
