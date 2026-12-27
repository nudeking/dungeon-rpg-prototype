"""Pygame-ce front end for the prototype battle.

The game rules live in core/ (no pygame imports there). This file only
draws state and turns clicks/keys into core actions, so the logic can be
ported later (web via pygbag, or another front end) without changes.

Run:  python main.py
Keys: 1-6 choose action, then click a target. Esc quits.
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

import pygame

sys.path.insert(0, str(Path(__file__).resolve().parent))
from core.battle import Battle, Combatant, Skill  # noqa: E402
from core.content import sample_enemies, sample_party  # noqa: E402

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
    def __init__(self, demo: bool = False) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("ダンジョンRPG 試作 - 戦闘")
        self.font = load_font(20)
        self.font_small = load_font(16)
        self.font_big = load_font(28)
        self.battle = Battle(sample_party(), sample_enemies())
        self.selected: Skill | None = None
        self.enemy_timer = 0.0
        if demo:
            applier, crusher = self.battle.party[2], self.battle.party[1]
            target = self.battle.enemies[0]
            self.battle.act(applier, applier.skills[0], target)   # freeze
            self.battle.act(crusher, crusher.skills[0], target)   # shatter

    # ---------- layout ----------
    def card_rects(self, group: list[Combatant], y: int) -> list[pygame.Rect]:
        n = len(group)
        card_w, gap = 210, 18
        total = n * card_w + (n - 1) * gap
        x = (W - total) // 2
        return [pygame.Rect(x + i * (card_w + gap), y, card_w, 178) for i in range(n)]

    def buttons(self) -> list[tuple[str, pygame.Rect]]:
        labels = self.action_labels()
        rects = []
        for i, label in enumerate(labels):
            col, row = i % 3, i // 3
            rects.append((label, pygame.Rect(560 + col * 150, 486 + row * 52, 140, 44)))
        return rects

    def action_labels(self) -> list[str]:
        actor = self.battle.current
        if actor is None or actor.side != "party" or self.battle.finished:
            return []
        labels = ["攻撃"]
        for skill in actor.skills:
            cd = actor.cooldowns.get(skill.id, 0)
            labels.append(skill.name + (f"({cd})" if cd else ""))
        labels += ["防御", "入替", "逃走"]
        return labels

    # ---------- input ----------
    def choose_action(self, index: int) -> None:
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
        elif index == len(actor.skills) + 3:
            self.battle.flee()
            self.selected = None

    def click(self, pos: tuple[int, int]) -> None:
        for i, (_, rect) in enumerate(self.buttons()):
            if rect.collidepoint(pos):
                self.choose_action(i)
                return
        actor = self.battle.current
        if actor is None or actor.side != "party" or self.selected is None:
            return
        group = self.battle.party if self.selected.scope == "ally" else self.battle.enemies
        y = 292 if group is self.battle.party else 64
        for combatant, rect in zip(group, self.card_rects(group, y)):
            if rect.collidepoint(pos) and combatant.alive:
                self.battle.act(actor, self.selected, combatant)
                self.selected = None
                return

    # ---------- drawing ----------
    def draw_silhouette(self, rect: pygame.Rect, c: Combatant) -> None:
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

    def draw_card(self, rect: pygame.Rect, c: Combatant) -> None:
        current = self.battle.current is c and not self.battle.finished
        pygame.draw.rect(self.screen, CARD, rect, border_radius=8)
        pygame.draw.rect(
            self.screen, ACCENT if current else CARD_EDGE, rect,
            4 if current else 2, border_radius=8,
        )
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
        self.screen.blit(self.font_small.render(order_text, True, MUTED), (24, 252))

        for c, rect in zip(self.battle.enemies, self.card_rects(self.battle.enemies, 64)):
            self.draw_card(rect, c)
        for c, rect in zip(self.battle.party, self.card_rects(self.battle.party, 292)):
            self.draw_card(rect, c)

        # Log panel
        log_rect = pygame.Rect(24, 486, 512, 132)
        pygame.draw.rect(self.screen, (30, 27, 23), log_rect, border_radius=8)
        pygame.draw.rect(self.screen, CARD_EDGE, log_rect, 2, border_radius=8)
        lines = self.battle.log[-6:]
        for i, event in enumerate(lines):
            color = ACCENT if event.kind == "reaction" else PARCHMENT
            text = self.font_small.render(event.text, True, color)
            self.screen.blit(text, (log_rect.x + 12, log_rect.y + 10 + i * 20))

        actor = self.battle.current
        if self.battle.finished:
            msg = {"victory": "勝利！", "defeat": "全滅…", "fled": "離脱した"}[
                self.battle.finished
            ]
            text = self.font_big.render(msg + "  Escで終了", True, ACCENT)
            self.screen.blit(text, (560, 500))
        elif actor is not None and actor.side == "party":
            hint = f"{actor.name}の番"
            if self.selected:
                normal, critical = self.battle.predict(actor, self.selected)
                hint += f"：{self.selected.name}（予測{normal}／会心{critical}）対象をクリック"
                if self.selected.description:
                    hint = self.selected.description
            self.screen.blit(
                self.font_small.render(hint, True, PARCHMENT), (560, 470)
            )
            for i, (label, rect) in enumerate(self.buttons()):
                selected = self.selected is not None and label.startswith(self.selected.name)
                pygame.draw.rect(
                    self.screen, ACCENT if selected else CARD, rect, border_radius=6
                )
                pygame.draw.rect(self.screen, CARD_EDGE, rect, 2, border_radius=6)
                text = self.font_small.render(f"{i + 1}.{label}", True, PARCHMENT)
                self.screen.blit(
                    text, text.get_rect(center=rect.center)
                )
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
            if (
                actor is not None
                and actor.side == "enemy"
                and not self.battle.finished
                and screenshot is None
            ):
                self.enemy_timer += dt
                if self.enemy_timer >= 0.7:
                    self.enemy_timer = 0.0
                    self.battle.enemy_act(actor)
            self.draw()
            if screenshot:
                pygame.image.save(self.screen, screenshot)
                running = False
            await asyncio.sleep(0)  # required for pygbag/web builds
        pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshot", help="render one frame to this PNG and exit")
    parser.add_argument("--demo", action="store_true",
                        help="script a freeze -> shatter reaction before rendering")
    args = parser.parse_args()
    if args.screenshot:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    app = App(demo=args.demo)
    asyncio.run(app.run(screenshot=args.screenshot))


if __name__ == "__main__":
    main()
