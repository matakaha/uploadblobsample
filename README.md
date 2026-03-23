# Azure Blob Upload Sample

Azure Web Apps 上で動作する Python (FastAPI) Web アプリケーション。  
Entra ID 認証を通過したユーザーが、許可された Azure Blob Storage コンテナにファイルをアップロードできます。

## 機能

- **Entra ID 認証** (Easy Auth) — App Service 組み込み認証
- **コンテナ選択** — ユーザーごとにアクセス可能なコンテナをリスト表示
- **コンテナ一覧表示** — 第一階層のファイル/フォルダを閲覧
- **ファイルアップロード** — 複数ファイル同時アップロード、進捗バー付き
- **監視** — Application Insights + Log Analytics によるログ管理

## プロジェクト構成

```
app/            Pythonアプリケーション (FastAPI)
tests/          ユニットテスト (pytest)
Infra/          Azure Bicep インフラ定義
docs/           ドキュメント (要件、デプロイ手順、アーキテクチャ)
```

## セットアップ

### ローカル開発

```powershell
cd app
pip install -r requirements.txt
uvicorn main:app --reload
```

### テスト実行

```powershell
pip install pytest httpx
pytest tests/ -v
```

### Azure デプロイ

詳細は [docs/deployment.md](docs/deployment.md) を参照してください。

```powershell
# インフラデプロイ
az deployment group create -g rg-uploadsampleapp -f Infra/main.bicep -p Infra/main.bicepparam

# アプリデプロイ (Python shutil を使用。Compress-Archive は Linux 非互換)
Push-Location app; python -c "import shutil; shutil.make_archive('../deploy', 'zip', '.')"; Pop-Location
az webapp deploy -g rg-uploadsampleapp -n matakahauploadsample --src-path deploy.zip --type zip
```

## ドキュメント

- [要件定義書](docs/requirements.md)
- [デプロイ手順書](docs/deployment.md)
- [アーキテクチャ概要](docs/architecture.md)
