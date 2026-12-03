# イベント駆動 API

GPIOOne の Button と GPIO セッションには on / once / off / emit が備わります。
登録はデコレーターまたは関数渡しで行えます。

```python
from gpione import GPIO
with GPIO() as gpio:
    button = gpio.Button(15, active="high")
    led = gpio.LED(21)

    @button.on("press")
    def pressed(event):
        led.on()

    @button.on("release")
    def released(event):
        led.off()

    gpio.run()
```

press / release は論理状態の変化、change は両方の変化を表します。イベントは初期状態に対しては発火しません。wait_for_press は状態待機であり、すでに押されていれば即時に戻る点が異なります。

## 独自イベント
```python
@gpio.once("ready")
def ready(event):
    print(event.data["message"])

gpio.emit("ready", message="Started")
```

on(name, handler) は関数を登録し、once は最初にキューへ入ったイベントで登録を解除します。off(name, handler) は将来のイベントへの登録を解除します。すでにキューに入ったイベントは対象外です。emit は受付成功なら True、閉鎖済みまたはキュー満杯なら False。

イベントの属性: name、source、timestamp_ns (単調時計)、sequence (配信対象の通番)、data (読み取り専用マッピング)。

## 非同期
```python
import asyncio
from gpione.asyncio import GPIO

async def main():
    async with GPIO() as gpio:
        button = gpio.Button(15, active="high")

        @button.on("press")
        async def pressed(event):
            await asyncio.sleep(0.1)
            print(event.data)

        await gpio.run()

asyncio.run(main())
```

async def は登録時の実行中イベントループに配送します。同期関数は遅延生成のワーカースレッドで処理します。登録時にループが存在しないコルーチンはワーカー側の独立したループで実行します。非同期ハンドラーは並行し、完了順は保証しません。

## 負荷と制約
イベントソースごとに256件の上限付きキューを持ち、満杯では新規イベントを拒否します。dropped_events で件数を確認できます。ハンドラー未登録ならイベントオブジェクトを生成せず、ワーカーも起動しません。終了時に未処理キューを破棄します。すでに実行中のハンドラーは終了を保証しません。非同期タスク数の上限、キャンセル連携、共有ワーカーは今後の課題です。安全停止はハードウェア側で確保してください。
