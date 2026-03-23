# 要件定義書 — Azure Blob Upload Sample

## 概要

Azure Web Apps上で動作するPython (FastAPI) Webアプリケーション。  
Entra ID認証を通過したユーザーが、許可されたAzure Blob Storageコンテナにファイルをアップロードできる。

## 機能要件

### 1. 認証

| 項目 | 詳細 |
|------|------|
| 認証方式 | Azure App Service Easy Auth (Entra ID) |
| 認証フロー | App Serviceの組み込み認証。未認証時はログインページへリダイレクト |
| ユーザー情報 | Easy Authヘッダー (`X-MS-CLIENT-PRINCIPAL-NAME` 等) から取得 |

### 2. コンテナ選択

| 項目 | 詳細 |
|------|------|
| データソース | ローカルJSONファイル (`app/data/blob_access.json`) |
| フィルタリング | 認証ユーザーのIDに一致するエントリのみ表示 |
| UI | ヘッダーバー左のリストボックス (`<select>`) |
| データ形式 | `user_id`, `subscription_id`, `resource_group`, `storage_account`, `container_name` |

### 3. コンテナ内容一覧表示

| 項目 | 詳細 |
|------|------|
| 表示範囲 | 選択コンテナの第一階層のみ（ファイルとフォルダ） |
| 表示項目 | アイコン（ファイル/フォルダ）、名前、サイズ |
| 操作 | **閲覧のみ**（ダウンロード、深堀り、並べ替え不可） |
| リロード | 右上のリロードボタンで一覧のみ再取得＆再表示 |

### 4. ファイルアップロード

| 項目 | 詳細 |
|------|------|
| 複数ファイル | 対応（複数同時選択可） |
| 選択方法 | ファイル選択ダイアログ、ドラッグ＆ドロップ |
| 進捗表示 | プログレスバーで進捗率を表示 |
| 結果表示 | ファイルごとの成功/失敗を一覧表示 |
| 自動更新 | アップロード完了後、コンテナ一覧を自動リロード |

### 5. Blob Storage接続

| 項目 | 詳細 |
|------|------|
| 認証方式 | Web App自身のSystem Assigned Managed Identity |
| 必要ロール | Storage Blob Data Contributor（各Storage Accountに対して） |

### 6. 画面レイアウト

```
┌──────────────────────────────────────────────────┐
│ [Blob Storage ▼]               ユーザー名        │  ← ヘッダーバー
├──────────────────────────────────────────────────┤
│                                                  │
│  ■ ファイルアップロード                             │  ← 上部セクション
│  ┌──────────────────────────────────────────┐    │
│  │ ドラッグ＆ドロップ / ファイル選択            │    │
│  └──────────────────────────────────────────┘    │
│  [アップロード]  ████████░░  80%                  │
│                                                  │
├──────────────────────────────────────────────────┤
│  ■ コンテナ内容（第一階層）         [↻ リロード]   │  ← 下部セクション
│  ┌───┬──────────────────────┬──────────┐        │
│  │   │ 名前                 │ サイズ    │        │
│  ├───┼──────────────────────┼──────────┤        │
│  │📁│ folder1              │ -         │        │
│  │📄│ file1.txt            │ 1.2 KB    │        │
│  └───┴──────────────────────┴──────────┘        │
└──────────────────────────────────────────────────┘
```

## 非機能要件

| 項目 | 詳細 |
|------|------|
| ランタイム | Python 3.12 |
| フレームワーク | FastAPI + Uvicorn (Gunicorn経由) |
| ホスティング | Azure Web Apps (App Service, Premium V3 P1v3) |
| OS | Linux |
| リージョン | 東日本 (japaneast) |
| 監視 | Application Insights + Log Analytics Workspace |
| ログ対象 | 認証イベント、一覧表示、アップロード |
| インフラ定義 | Azure Bicep |
| セキュリティ | HTTPS強制、TLS 1.2以上、FTPS無効 |

## リソース構成

| リソース | 名前 | 備考 |
|---------|------|------|
| リソースグループ | `rg-uploadsampleapp` | **事前作成** |
| Web App | `matakahauploadsample` | Bicepでデプロイ |
| App Service Plan | `plan-matakahauploadsample` | Premium V3 P1v3 |
| Log Analytics | `log-matakahauploadsample` | Bicepでデプロイ |
| Application Insights | `appi-matakahauploadsample` | Bicepでデプロイ |
| Storage Account (1) | `matakahablobupload001` | **事前作成** |
| Storage Account (2) | `matakahablobupload002` | **事前作成** |
| コンテナ | `containerA`, `containerB` (各SA) | **事前作成** |

## スコープ外

- CI/CD パイプライン
- Blob Storageのリソース作成
- ファイルダウンロード機能
- フォルダ深堀り / 並べ替え機能
- blob_access.json の外部ソース化
