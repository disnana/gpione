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

## 過負荷時の挙動

- イベントキューは256件が上限です。あふれた場合は**最も古いイベントを捨て**、最新の状態でハンドラーが収束するようにします(`EventBus(overflow="drop_new")` で新しいイベントを捨てる方式にも変更できます)。
- 捨てた件数は `dropped_events` で確認でき、初回のみ警告ログを出します。
- 非同期ハンドラーの同時実行タスクは既定で64件までです。超過分は実行されず、`dropped_events` に加算されます。
- 同期ハンドラーは1本のスレッドで順に実行されるため、重い処理は別スレッドや非同期ハンドラーへ逃がしてください。
- `close()` を呼ばずに破棄された `Button` / `LED` / `GPIO` も、ガベージコレクション時に後始末されますが、`with` 文の利用を推奨します。

## 依存関係

GPIOOne は gpiozero をバンドルせず、PyPI の `gpiozero>=2.0` に依存します。既存の gpiozero 環境にそのままインストールできます。
