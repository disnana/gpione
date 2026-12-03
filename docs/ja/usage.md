# 使い方

初めての方は [クイックスタート](quickstart.md)、用途別のコード例は [サンプル集](examples.md) を先に参照してください。

依存関係をインストールしたリポジトリ直下で実行します。ピン番号は BCM 番号です。配線前に電源を切り、ボードのピン配置を確認してください。通常開放型ボタンを GPIO と GND または 3.3V の間に接続します。5V を GPIO に入力しないでください。LED には適切な電流制限抵抗が必要です。GPIO15 を UART が使用中なら別のピンを使用してください。

## 校正

```bash
python -m gpione calibrate 15
```

画面の指示に従い押下と解放を確認します。結果はローカルに保存します。配線を変更したら再校正してください。完全自動判定ではありません。

```python
from gpione import GPIO
with GPIO() as gpio:
    button = gpio.Button(15)
    led = gpio.LED(21)
    while True:
        button.wait_for_press()
        with led.activated():
            button.wait_for_release()
```

非同期版は `from gpione.asyncio import GPIO` と `async with GPIO()` を使用し、ボタンの待機を await します。LED の on/off は同期の即時操作です。

## API

- GPIO(pin_factory=None): セッション内のデバイスを逆順に解放。`with` / `async with` で使用。Button(pin, ...) と LED(pin, ...) でデバイスを作成。run(timeout=None) は close まで待機し、タイムアウトなら False。非同期版 `gpione.asyncio.GPIO` の run は await する。
- Button(pin, active="auto", debounce=0.02): auto は校正結果を使用。high / low も指定可能。
- Button.value / is_pressed: 論理的な押下状態。
- wait_for_press / wait_for_release: 状態条件を待機。すでに条件が成立していれば即時終了。成功 True、タイムアウト False、解放時 RuntimeError。
- async_wait_for_press / async_wait_for_release: Future による非同期待機。
- on(name, handler) / once / off / emit(name, **data) / dropped_events: Button と GPIO のイベント API([イベント駆動 API](events.md))。
- LED(pin, active_high=True).on / off / value: 論理出力の操作。
- LED.activated(): ブロック中に点灯し、終了時に消灯を試みる。

ピン解放後の電位は外部回路に依存します。強制終了や電源断に対する安全性は外部回路で確保してください。実機検証前の実装です。
