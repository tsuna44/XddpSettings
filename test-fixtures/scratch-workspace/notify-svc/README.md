# notify-svc

XDDP 動作評価用の母体リポジトリ（合成コード）。device-svc が EventBus で送る `device.alert.raised` イベントを受け取り、
検証して、購読者（通知先）へ振り分けて送信キューに積む。結果は監査ログに残し、レポートにまとめる。

- 言語: Python 3（標準ライブラリのみ）
- テスト: unittest — `python3 -m unittest discover -s tests -t .`

| モジュール | ファイル | 責務 |
|---|---|---|
| alert-event | src/alert_event.py | 受信したペイロードの解析・検証（v1 の labels 欠落は [] で受ける） |
| event-consumer | src/event_consumer.py | 受信、ack/nack、不正なイベントの監査記録 |
| notifier | src/notifier.py | 通知先の解決（重大度・ラベルの OR 判定）、文面作成、キュー投入 |
| subscription-manager | src/subscription_manager.py | 通知先（NotificationTarget）の管理 |
| template-engine | src/template_engine.py | 通知文面 |
| delivery-queue | src/delivery_queue.py | 送信キュー |
| audit-logger | src/audit_logger.py | 処理結果の記録 |
| report-generator | src/report_generator.py | 監査ログの集計 |
| severity | src/severity.py | 重大度の定数（device-svc の写し） |
