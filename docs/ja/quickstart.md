# クイックスタート

LED とボタンを使って、GPIOOne の基本を5分で試します。ピン番号は BCM 番号です。

## 1. 配線

| 部品 | 接続 |
|---|---|
| ボタン | GPIO15 と GND の間(通常開放型) |
| LED | GPIO21 → 電流制限抵抗(330Ω 前後) → LED → GND |

配線前に電源を切ってください。GPIO に 5V を入力しないでください。GPIO15 を UART が使っている場合は別のピンを使います。

## 2. インストール

```bash
git clone -b feat/gpione-core https://github.com/disnana/gpione.git
cd gpione
python -m venv .venv
source .venv/bin/activate
python -m pip install .
```

## 3. 校正(初回のみ)

ボタンの「押した状態」が High か Low かを、実際に押して確認します。結果は `~/.config/gpione/` に保存されます。

```bash
python -m gpione calibrate 15
```

画面の指示に従い、ボタンを押し、離し、もう一度押し、離します。配線を変えたら再実行してください。配線が分かっている場合は校正を省略し、`active="low"`(GND 接続)または `active="high"`(3.3V 接続)を指定できます。

## 4. LED を点灯する

```python
import time
from gpione import GPIO

with GPIO() as gpio:
    led = gpio.LED(21)
    led.on()
    time.sleep(2)
    led.off()
```

`with` を抜けると、LED は自動で消灯し、ピンが解放されます。

## 5. ボタンを押している間だけ点灯する

```python
from gpione import GPIO

with GPIO() as gpio:
    button = gpio.Button(15)       # 校正済みなら active は自動
    led = gpio.LED(21)
    while True:
        button.wait_for_press()
        with led.activated():      # ブロック中だけ点灯
            button.wait_for_release()
```

`wait_for_press()` は割り込みで待つので、ポーリングで CPU を消費しません。Ctrl+C で終了します。

## 6. イベントで書く

```python
from gpione import GPIO

with GPIO() as gpio:
    button = gpio.Button(15)
    led = gpio.LED(21)

    @button.on("press")
    def pressed(event):
        led.on()

    @button.on("release")
    def released(event):
        led.off()

    gpio.run()                     # 終了(close)まで待機。Ctrl+C で抜ける
```

## 次に読む

- [サンプル集](examples.md): タイムアウト、非同期、独自イベントなど
- [イベント駆動 API](events.md)
- [使い方と API](usage.md)
- [トラブルシューティング](troubleshooting.md)
