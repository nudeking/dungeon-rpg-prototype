# ダンジョンRPG 試作（Python + pygame-ce）

編成と反応を組むダンジョンRPGの最小試作。まずは戦闘だけを触れる形にしてある。

## 構成

- `core/` — ゲームロジック。**pygameを一切importしない**純粋なPython。倍率枠・状態蓄積・反応・ターン順・敵AIはここにある。移行（ブラウザ版や別フロントエンド）ではこの部分をそのまま使う。
- `main.py` — pygame-ceの画面と入力。状態を描いて、クリックとキーを `core` の行動に変換するだけ。
- `tests/` — ロジックのテスト。
- `ART_DIRECTION.md` — イラスト方針。

## なぜ pygame-ce か

- pygame本体ではなく、活発に保守されているコミュニティ版 **pygame-ce** を使う。
- ブラウザ公開は **pygbag**（pygame-ceをWebAssembly化してitch.ioにHTMLとして置ける）を使う想定。そのためメインループは最初から `async` で書いてある。
- ロジックを `core/` に分離してあるので、将来TypeScript等へ移す場合もルールの移植だけで済む。

## Linux（nexus）での動かし方

```bash
cd ~/wizlike-prototype   # このフォルダを置いた場所
uv venv
uv pip install pygame-ce
uv run python main.py
```

uvを使わない場合:

```bash
python3 -m venv .venv
.venv/bin/pip install pygame-ce
.venv/bin/python main.py
```

## 操作

- 数字キー1〜6、またはボタンで行動を選ぶ（攻撃／スキル2つ／防御／入替／逃走）
- 行動を選んだら対象のカードをクリックする（回復は味方をクリック）
- Escで終了

試し方: 主人公の「凍結弾」か付与役の「氷結の術」で敵を凍結させ、粉砕役の「粉砕撃」（打撃）で反応「粉砕」を起こす。炎上中の敵に「毒弾」を当てると「爆発」で敵全体に広がる。

## テストとスクリーンショット

```bash
uv run python -m unittest discover -s tests
uv run python main.py --demo --screenshot demo.png   # 凍結→粉砕を起こした画面
```

## ブラウザ版（後で）

```bash
uv pip install pygbag
uv run pygbag --archive .   # build/web.zip をitch.ioにHTMLとして置く
```
