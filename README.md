# GPIOOne (GPIONe)

**From Zero to One.**

GPIOOne は [gpiozero](https://gpiozero.readthedocs.io/) を土台にした、シンプルで安全な Python 向け GPIO ライブラリです。意味のある API、イベント駆動、同期・非同期の両対応、確実なリソース解放を目指しています。使わない機能には実行コストを払わない設計です。

> **状態: アルファ版(0.1.0a1)。** 実機での検証は未完了で、安全認証済みの制御器ではありません。

📖 **ドキュメント: <https://disnana.github.io/gpione/>** / [English](README.en.md)

## 特長

- **意味で書ける:** `button.wait_for_press()`、`with led.activated():`
- **イベント駆動:** `@button.on("press")`、`once` / `off` / `emit`、独自イベント
- **同期も非同期も:** `async with GPIO()` と `async` ハンドラーに対応
- **低負荷:** 待機はポーリングなし。ハンドラーが無ければイベントもスレッドも作らない
- **安全なリソース管理:** `with` を抜けると LED を消灯してピンを解放。イベントキューは256件上限で、過負荷は `dropped_events` で確認
- **入力極性の校正:** ボタンの配線(押すと High か Low か)を実際に押して確認し、保存

## インストール

Python 3.10 以上。PyPI には未公開です。

```bash
pip install git+https://github.com/disnana/gpione.git@feat/gpione-core
```

gpiozero(`>=2.0`)に依存します。Raspberry Pi では環境に合うピンバックエンド(lgpio など)も必要です。

## 使ってみる

ボタンの配線を一度だけ校正します(GPIO15、BCM 番号)。

```bash
gpione calibrate 15
```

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

    gpio.run()    # close されるまで待機。Ctrl+C で終了
```

ボタンを待つだけなら次のように書けます。

```python
with GPIO() as gpio:
    button = gpio.Button(15)
    led = gpio.LED(21)
    while True:
        button.wait_for_press()
        with led.activated():
            button.wait_for_release()
```

非同期版は `from gpione.asyncio import GPIO` と `async with GPIO()` を使い、待機を `await` します。

## ドキュメント

- [クイックスタート](docs/ja/quickstart.md)
- [サンプル集](docs/ja/examples.md)
- [使い方と API](docs/ja/usage.md)
- [イベント駆動 API](docs/ja/events.md)
- [設計思想と性能方針](docs/ja/design.md)
- [トラブルシューティング](docs/ja/troubleshooting.md)

## 注意

- ピン番号は BCM 番号です。GPIO には 3.3V ロジックか GND だけを接続してください(5V は入力不可)。
- 終了時に LED の消灯とピン解放を試みますが、強制終了や電源断のあとの出力は保証しません。安全が必要な用途では外部回路で確保してください。
- 今後の予定: エッジ待機 API、自動デバウンス、PWM・モーター等(要望に応じて)、実機テスト、PyPI 公開。

## ライセンスと由来

BSD-3-Clause。gpiozero(Ben Nuttall、Dave Jones ほか)のライセンスを継承します。このリポジトリには gpiozero のソースも含まれますが、配布パッケージ `gpione` には含まれません。上流の README は [UPSTREAM_gpiozero.rst](UPSTREAM_gpiozero.rst) にあります。
