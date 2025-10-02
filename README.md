# Driving Reservation (Django + Selenium)

## 【重要】LINE Notify サービス停止への対応必要

LINE Notify は公式よりサービス終了（提供停止）がアナウンスされています。既存のアクセストークンは今後無効化される可能性が高いため、以下いずれかへの移行検討が必要です:

- LINE Messaging API (Bot アカウント + Webhook / Push メッセージ)
- Slack / Discord Webhook
- Email 通知 (SMTP)
- 他の通知サービス (Notion API / Microsoft Teams など)

本プロジェクトの `drive_reserve.py` は `LINE_NOTIFY_TOKEN_SUCCESS` / `LINE_NOTIFY_TOKEN_ERROR` を前提としていますが、サービス停止後は通知が届かなくなります。

移行方針例:

1. `notifiers/` ディレクトリを作り `base.py` (INotifier 抽象) と `line_notify.py`, `slack.py`, `discord.py` などを実装
2. 現行 `send_line_notify_*` 呼び出しをファクトリ経由に変更
3. 新しい環境変数: `NOTIFY_BACKENDS=LINE,DISCORD` のようにカンマ列挙
4. メッセージフォーマットを統一 (成功/失敗/例外) し再利用性向上

## 主な機能

- Django: 予約関連データ(例: reserve_date テーブル)を管理 (モデル/管理画面は必要に応じて拡張)
- Selenium: 教習所サイトへログインし空き枠を探索
- 空き枠確保成功時: LINE Notify 通知
- 例外発生時: エラー用 LINE Notify 通知

### 推奨する環境変数一覧 (.env)

```
# Django
DJANGO_SECRET_KEY=your-production-secret-key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,driving-reservation.herokuapp.com
DATABASE_URL=postgres://USER:PASSWORD@HOST:5432/DBNAME
DATABASE_SSL_REQUIRE=True

# Selenium / ログイン情報
DRIVE_LOGIN_ID=xxxxx
DRIVE_LOGIN_PASSWORD=xxxxx

# LINE Notify
LINE_NOTIFY_TOKEN_SUCCESS=xxxxx
LINE_NOTIFY_TOKEN_ERROR=xxxxx

# 自動予約スクリプト挙動
RESERVE_POLL_INTERVAL=60          # 秒: ループ間隔
SELENIUM_HEADLESS=True            # False にするとデバッグ表示

# 任意: タイムゾーン (Django 設定と合わせる)
TZ=UTC
```

`drive_reserve.py` を環境変数参照方式へリファクタする際は `os.getenv()` + 必要ならデフォルト値を使用してください。

### .env テンプレート

`.env.example` を用意済み。実運用前に `.env` を作成し値を設定してください。

```
.env
```

## 動作要件

- Python 3.12 (runtime.txt 指定: python-3.12.3)
- Google Chrome / Chromium (Heroku などで Headless 実行) + 対応する ChromeDriver
- PostgreSQL

## セットアップ手順 (ローカル)

1. リポジトリ取得
2. 仮想環境作成
   - Windows: `python -m venv venv && venv\\Scripts\\activate`
3. 依存インストール
   - `pip install -r requirements.txt`
4. `.env` 作成 (`.env.example` 参考) / SECRET_KEY, DATABASE_URL など設定
5. DB マイグレーション
   - `python manage.py migrate`
6. 開発サーバ起動
   - `python manage.py runserver`
7. 自動予約スクリプト (別ターミナルで)
   - `python drive_reserve.py`

## Selenium / ChromeDriver

- バージョン整合が必要 (Chrome と ChromeDriver)。
- Heroku での運用を想定する場合は buildpack (chromedriver / google-chrome) を追加してください。
- オプションは現在 headless / no-sandbox / disable-dev-shm-usage を使用。

## Heroku デプロイ概要

1. 環境変数を Heroku Config Vars へ設定
   - `DJANGO_SECRET_KEY`, `DATABASE_URL`, `DJANGO_ALLOWED_HOSTS`, `LINE_NOTIFY_TOKEN_*`, `DRIVE_LOGIN_*` など
2. Buildpacks (Selenium 必要時):
   - `heroku buildpacks:add heroku/python`
   - `heroku buildpacks:add https://github.com/heroku/heroku-buildpack-google-chrome`
   - `heroku buildpacks:add https://github.com/heroku/heroku-buildpack-chromedriver`
3. Procfile で `web` と `app` 両方が起動
   - アプリ dyno 数制約がある場合は worker dyno に `app` を移し `web` + `worker` 構成に変更推奨。
4. 静的ファイル: WhiteNoise 利用済み。`collectstatic` を行う場合は `STATIC_ROOT` 設定済み。

## セキュリティ / 運用上の注意

- ハードコードされたトークンやパスワードは直ちに削除し、コミット履歴からも purge を検討 (git filter-repo 等)。
- SECRET_KEY を本番で再生成 (例: `python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"`).
- DEBUG=False 本番必須。
- CSRF / HTTPS 運用 (Heroku + カスタムドメイン + SSL/TLS)。
- Selenium ログイン対象サイトの利用規約を遵守。過剰ポーリングは避ける (INTERVAL を調整)。

## トラブルシュート

- RuntimeError: SECRET_KEY が設定されていません → `.env` の `DJANGO_SECRET_KEY` を設定
- psycopg2 接続失敗 → `DATABASE_URL` / ネットワーク / SSL 設定確認
- Selenium が起動しない → Chrome / ChromeDriver バージョン不整合, buildpack 順序確認

## 今後の拡張例

- 管理画面で予約希望日時の CRUD
- Celery + Beat で定期監視 (Heroku Redis 利用)
- LINE 以外の通知 (Slack / Discord)
- ログ保存 (structlog や Sentry 導入)
