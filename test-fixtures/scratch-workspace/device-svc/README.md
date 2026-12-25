# device-svc

XDDP 動作評価用の母体リポジトリ（合成コード）。デバイスのセンサー読み取り・電源監視・ファームウェア更新・手動操作から
アラートを上げ、`device.alert.raised` イベント（`AlertEvent`）を EventBus で notify-svc へ送る。

- 言語: Python 3（標準ライブラリのみ）
- テスト: unittest — `python3 -m unittest discover -s tests -t .`

| モジュール | ファイル | 責務 |
|---|---|---|
| alert-event | src/alert_event.py | イベントのペイロード（スキーマ 2.0.0） |
| alert-dispatcher | src/alert_dispatcher.py | ラベルを引いて AlertEvent を作り発行する |
| event-bus | src/event_bus.py | JSON にして送る（メモリ・ファイル） |
| device-registry | src/device_registry.py | デバイスの属性・ラベル・閾値 |
| sensor-reader | src/sensor_reader.py | 読み取りと閾値判定 |
| calibration | src/calibration.py | 校正オフセット |
| power-monitor | src/power_monitor.py | 電池残量のアラート |
| firmware-updater | src/firmware_updater.py | 更新失敗のアラート |
| manual-alert | src/manual_alert.py | 運用者による手動アラート |
| severity | src/severity.py | 重大度の共有定数 |
