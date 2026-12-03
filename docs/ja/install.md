# インストール

Python 3.10 以上。開発中の 0.1.0a1 です。

```bash
git clone -b feat/gpione-core https://github.com/disnana/gpione.git
cd gpione
python -m venv .venv
source .venv/bin/activate
python -m pip install .
gpione calibrate 15
```

Raspberry Pi では環境に合う gpiozero ピンバックエンドを別途インストールし、GPIO アクセス権限を設定してください。Linux カーネル統合 CI は lgpio を使用します。

本版は upstream の gpiozero モジュールも同梱するため、別途インストール済みの gpiozero と同一環境に混在させないでください。専用仮想環境を使用してください。PyPI 未公開です。

wheel のビルドは python -m pip install build の後、python -m build で行えます。
