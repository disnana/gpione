# Linux 仮想 GPIO 統合テスト

MockFactory は高速な単体テスト用です。gpio-sim は Linux の GPIO キャラクターデバイスを生成し、lgpio 経由の実際のカーネル I/O とエッジ通知を検証します。Raspberry Pi の基板情報だけはテスト用サブクラスで代替します。

Linux で gpio-sim モジュールと configfs が使える環境が必要です。root 権限は仮想デバイスの構成と操作に必要です。専用の CI VM で実行してください。

    python -m pip install -e . lgpio
    sudo bash scripts/gpione-gpio-sim.sh "$(command -v python)"

モジュールを利用できない場合は CI を失敗させ、成功扱いにしません。実機の電気的挙動、割り込み遅延、PWM 精度までは保証しません。

参考: https://docs.kernel.org/admin-guide/gpio/gpio-sim.html
