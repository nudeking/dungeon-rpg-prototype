# ローカルでテストプレイ

## Ubuntu（nexus）の場合
展開したフォルダでターミナルを開いて次を実行:

```bash
uv venv && uv pip install pygame-ce
uv run python main.py
```

uvがない場合は `python3 -m venv .venv && .venv/bin/pip install pygame-ce && .venv/bin/python main.py`

## Windowsの場合
Pythonを入れたうえで、展開したフォルダでPowerShellを開いて次を実行:

```powershell
py -m venv .venv
.venv\Scripts\pip install pygame-ce
.venv\Scripts\python main.py
```

## 遊び方
- 街画面から「潜行開始」。傭兵の入れ替えと装備変更もできます
- ルートで場所を選ぶ。戦闘・イベント・休息・宝
- 戦闘は数字キー1〜6かボタンで行動を選び、対象カードをクリック
- 凍結させてから粉砕役の「粉砕撃」で粉砕。炎上中の敵に毒で爆発
- 階層の区切りで「帰還する／もう1階層潜る」を選ぶ
- 結果画面をクリックすると街へ戻って全回復
- Escで終了

## 見てほしい点
- 反応が起きたときの気持ちよさ
- 1戦の長さと操作の手間
- 帰還判断で迷うかどうか
- 傭兵を入れ替えると戦い方が変わるか
