# アーキテクチャ概要 — Azure Blob Upload Sample

## システム構成図

```mermaid
graph TB
    subgraph User
        Browser[ブラウザ]
    end

    subgraph "Azure AD (Entra ID)"
        EntraID[Microsoft Entra ID]
    end

    subgraph "rg-uploadsampleapp"
        subgraph "App Service"
            ASP[App Service Plan<br/>Premium V3 P1v3]
            WebApp[Web App<br/>matakahauploadsample<br/>Python 3.12 / FastAPI]
            EasyAuth[Easy Auth<br/>Entra ID認証]
            MI[System Assigned<br/>Managed Identity]
        end

        subgraph "Monitoring"
            LAW[Log Analytics Workspace<br/>log-matakahauploadsample]
            AppInsights[Application Insights<br/>appi-matakahauploadsample]
        end
    end

    subgraph "Storage Accounts"
        SA1[matakahablobupload001]
        SA1C1[containerA]
        SA1C2[containerB]
        SA2[matakahablobupload002]
        SA2C1[containerA]
        SA2C2[containerB]
    end

    Browser -->|HTTPS| EasyAuth
    EasyAuth -->|認証リダイレクト| EntraID
    EntraID -->|トークン返却| EasyAuth
    EasyAuth -->|認証済みリクエスト| WebApp
    WebApp -->|ログ送信| AppInsights
    AppInsights -->|データ転送| LAW
    WebApp -->|診断ログ| LAW
    MI -->|Storage Blob Data Contributor| SA1
    MI -->|Storage Blob Data Contributor| SA2
    SA1 --- SA1C1
    SA1 --- SA1C2
    SA2 --- SA2C1
    SA2 --- SA2C2
    ASP -.->|ホスティング| WebApp
```

## コンポーネント説明

### アプリケーション層

| コンポーネント | 技術 | 役割 |
|-------------|------|------|
| Web App | FastAPI (Python 3.12) | メインアプリケーション。UIの配信、API提供 |
| Gunicorn + Uvicorn | ASGI Server | FastAPIの実行環境。4ワーカープロセス |
| Jinja2 Templates | テンプレートエンジン | HTMLページのサーバーサイドレンダリング |
| Static Files | CSS / JavaScript | フロントエンドUI。アップロード進捗管理 |

### 認証

| コンポーネント | 役割 |
|-------------|------|
| Easy Auth | App Serviceの組み込み認証。コード変更不要でEntra ID認証を提供 |
| Entra ID | IDプロバイダー。OAuth 2.0 / OpenID Connect |
| Easy Authヘッダー | `X-MS-CLIENT-PRINCIPAL-NAME` 等でユーザー情報をアプリに伝達 |

### データアクセス

| コンポーネント | 役割 |
|-------------|------|
| blob_access.json | ユーザーとBlob Storageコンテナのマッピング定義 |
| Managed Identity | WebAppからBlob Storageへのパスワードレス認証 |
| azure-storage-blob SDK | Blob操作（一覧取得、アップロード） |

### 監視

| コンポーネント | 役割 |
|-------------|------|
| Application Insights | リクエストトレース、パフォーマンス監視、カスタムログ |
| Log Analytics Workspace | ログの集約・保持・クエリ |
| Diagnostic Settings | App Serviceのプラットフォームログを転送 |

## データフロー

### 1. 認証フロー

```
ブラウザ → App Service Easy Auth → Entra ID ログインページ
        ← Entra ID トークン返却 ← 
        → Easy Auth がトークン検証 → アプリにヘッダー付きで転送
```

### 2. コンテナ選択フロー

```
ブラウザ → GET /api/user (ユーザー名取得)
        → GET /api/containers (利用可能コンテナリスト取得)
        ← blob_access.json をフィルタして返却
```

### 3. 一覧表示フロー

```
ブラウザ → GET /api/containers/{sa}/{cn}/list
        → アクセス権チェック (blob_access.json)
        → Blob Storage API (walk_blobs, delimiter='/')
        ← 第一階層のファイル/フォルダリスト返却
```

### 4. アップロードフロー

```
ブラウザ → POST /api/upload/{sa}/{cn} (multipart/form-data)
        → アクセス権チェック
        → 各ファイルをBlob Storageにアップロード
        ← 結果（成功/失敗）を返却
        → 一覧を自動リロード
```

## セキュリティ

- **認証**: Entra ID (Easy Auth) — 未認証リクエストはログインページにリダイレクト
- **認可**: blob_access.json によるユーザー単位のアクセス制御
- **通信**: HTTPS強制、TLS 1.2以上
- **Blob接続**: Managed Identity（パスワードレス）— キーやSAS不要
- **FTPS**: 無効化
