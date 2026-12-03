# サンプル集

どれも `GPIO()` のセッション内で使います。ハードウェアが無くても試せるものには「ハード不要」と書いています。

## ボタンを待つ(タイムアウト付き)

```python
from gpione import GPIO

with GPIO() as gpio:
    button = gpio.Button(15)
    if button.wait_for_press(timeout=5):
        print("押されました")
    else:
        print("5秒以内に押されませんでした")
```

すでに押されていれば即座に `True` で戻ります(状態待機)。

## 押した回数を数える

```python
from gpione import GPIO

with GPIO() as gpio:
    button = gpio.Button(15)
    count = 0

    @button.on("press")
    def counted(event):
        global count
        count += 1
        print("回数:", count, "時刻(ns):", event.timestamp_ns)

    gpio.run(timeout=30)           # 30秒だけ動かす
```

## 一度だけ実行する

```python
from gpione import GPIO

with GPIO() as gpio:
    button = gpio.Button(15)
    button.once("press", lambda event: print("最初の1回だけ"))
    gpio.run(timeout=30)
```

## ハンドラーを外す

```python
from gpione import GPIO

with GPIO() as gpio:
    button = gpio.Button(15)

    def noisy(event):
        print("押された")

    button.on("press", noisy)
    button.off("press", noisy)     # 解除
```

## 独自イベント(ハード不要)

<!-- run -->
```python
import threading
from gpione import GPIO

done = threading.Event()

with GPIO() as gpio:
    @gpio.on("custom")
    def handler(event):
        print(event.name, event.data["value"])
        done.set()

    gpio.emit("custom", value=100)
    done.wait(2)
```

イベントは `name` / `source` / `timestamp_ns` / `sequence` / `data` を持ちます。`data` は読み取り専用の辞書です。ハンドラーが1つも登録されていないイベントは、オブジェクトも作られません。

## 非同期で使う

<!-- run -->
```python
import asyncio
from gpione.asyncio import GPIO

async def main():
    async with GPIO() as gpio:
        @gpio.on("custom")
        async def handler(event):          # async def のハンドラーも登録できる
            print("受信:", event.data["value"])

        gpio.emit("custom", value=1)
        await gpio.run(timeout=0.2)        # 0.2秒待つ(close されれば即終了)

asyncio.run(main())
```

ボタンの待機は `await button.wait_for_press(timeout=...)` です。非同期ハンドラーは、登録した時点の asyncio イベントループ上で動きます。非同期ハンドラーの同時実行は既定で64件までです。

```python
import asyncio
from gpione.asyncio import GPIO

async def main():
    async with GPIO() as gpio:
        button = gpio.Button(15)
        led = gpio.LED(21)
        while True:
            await button.wait_for_press()
            led.on()
            await button.wait_for_release()
            led.off()

asyncio.run(main())
```

## 取りこぼしを確認する

```python
from gpione import GPIO

with GPIO() as gpio:
    button = gpio.Button(15)
    button.on("press", lambda event: None)
    gpio.run(timeout=60)
    print("捨てられたイベント:", button.dropped_events)
```

ハンドラーが遅くてキューがあふれると、古いイベントから捨てられ、件数が `dropped_events` に入ります。0 でなければハンドラーを軽くしてください。

## 配線を指定して校正を省略する

```python
from gpione import GPIO

with GPIO() as gpio:
    button = gpio.Button(15, active="low")    # GND に接続 = 押すと Low
    led = gpio.LED(21, active_high=True)
```

## ピンファクトリを指定する(テスト用・ハード不要)

<!-- run -->
```python
from gpiozero.pins.mock import MockFactory
from gpione import GPIO

factory = MockFactory()
with GPIO(pin_factory=factory) as gpio:
    button = gpio.Button(15, active="low")
    led = gpio.LED(21)

    factory.pin(15).drive_low()            # ボタンが押された状態を再現
    print(button.wait_for_press(timeout=1))   # True
    led.on()
    print(led.value)                          # 1
```

自分のコードのテストでは、`MockFactory` を渡すとハードウェア無しで動作を確認できます。`pin_factory` を渡すと校正ファイルは使われないので、`active` の指定が必須です。

## コマンドライン

```bash
python -m gpione calibrate 15     # ピン15の押下極性を校正
gpione calibrate 15               # インストール済みなら同じ
```
