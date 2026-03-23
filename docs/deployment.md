# デプロイ手順書 — Azure Blob Upload Sample

## 前提条件

- Azure CLI (`az`) がインストール済み
- Azure サブスクリプションへのログイン済み (`az login`)
- 以下のリソースが事前作成済み:
  - リソースグループ: `rg-uploadsampleapp`
  - Storage Account: `matakahablobupload001`, `matakahablobupload002`
  - 各Storage Accountに `containera`, `containerb` コンテナが存在（小文字のみ）

---

## Step 1: Entra ID App Registration の作成

### 1.1 アプリの登録

1. [Azure Portal](https://portal.azure.com) にアクセス
2. **Microsoft Entra ID** → **アプリの登録** → **新規登録**
3. 以下を設定:
   - **名前**: `matakahauploadsample`
   - **サポートされているアカウントの種類**: この組織ディレクトリのみ
   - **リダイレクトURI**:
     - プラットフォーム: **Web**
     - URI: `https://matakahauploadsample.azurewebsites.net/.auth/login/aad/callback`
4. **登録** をクリック

### 1.2 確認する値

登録後、以下の値をメモしてください:

| 項目 | 場所 |
|------|------|
| **アプリケーション (クライアント) ID** | 概要ページ |
| **ディレクトリ (テナント) ID** | 概要ページ |

### 1.3 クライアントシークレットの作成（必須）

Easy Auth v2 の認可コードフローではクライアントシークレットが**必須**です。

1. **証明書とシークレット** → **新しいクライアント シークレット**
2. 説明: `EasyAuth`、有効期限: 最大2年
3. **追加** → **値** をコピー（一度しか表示されません）

作成後、Web App にアプリ設定として保存します:

```powershell
az webapp config appsettings set `
  --name matakahauploadsample `
  --resource-group rg-uploadsampleapp `
  --settings MICROSOFT_PROVIDER_AUTHENTICATION_SECRET="<コピーしたシークレット値>"
```

### 1.4 ID トークン発行の有効化（必須）

Easy Auth のコールバックで ID トークンが必要です。

**Azure Portal の場合:**
1. **認証** → **暗黙的な許可およびハイブリッド フロー**
2. **ID トークン** にチェックを入れる
3. **保存**

**Azure CLI の場合:**
```powershell
az ad app update `
  --id <クライアントID> `
  --web-redirect-uris "https://matakahauploadsample.azurewebsites.net/.auth/login/aad/callback" `
  --enable-id-token-issuance true
```

### 1.5 APIの公開（任意）

1. **APIの公開** → **アプリケーション ID URI の設定**
2. デフォルトの `api://<client-id>` を使用

---

## Step 2: Bicep でインフラをデプロイ

### 2.1 パラメータファイルの編集

`Infra/main.bicepparam` を編集し、Step 1 でメモした値を設定:

```bicep
using 'main.bicep'

param location = 'japaneast'
param webAppName = 'matakahauploadsample'
param entraClientId = '<Step 1.2 のクライアントID>'
param entraTenantId = '<Step 1.2 のテナントID>'
```

### 2.2 デプロイ実行

> **重要**: Step 2.2 のデプロイ前に、Step 1.3 のクライアントシークレット設定（`MICROSOFT_PROVIDER_AUTHENTICATION_SECRET` アプリ設定）が完了していることを確認してください。Bicep テンプレートの Easy Auth 設定は `clientSecretSettingName` でこのアプリ設定を参照します。

```powershell
az deployment group create `
  --resource-group rg-uploadsampleapp `
  --template-file Infra/main.bicep `
  --parameters Infra/main.bicepparam
```

### 2.3 デプロイ結果の確認

デプロイ完了後、出力から以下を確認:

- `webAppPrincipalId`: Managed IdentityのオブジェクトID（Step 3で使用）
- `webAppUrl`: WebアプリのURL

```powershell
az deployment group show `
  --resource-group rg-uploadsampleapp `
  --name main `
  --query properties.outputs
```

---

## Step 3: Blob Storage へのロール割り当て

WebAppの Managed Identity に対して各 Storage Account に `Storage Blob Data Contributor` ロールを付与します。

### 3.1 Managed Identity のオブジェクトID取得

```powershell
$PRINCIPAL_ID = az webapp identity show `
  --resource-group rg-uploadsampleapp `
  --name matakahauploadsample `
  --query principalId -o tsv
Write-Host $PRINCIPAL_ID
```

### 3.2 ロール割り当て

```powershell
# matakahablobupload001 に対して
az role assignment create `
  --assignee $PRINCIPAL_ID `
  --role "Storage Blob Data Contributor" `
  --scope "/subscriptions/<SUBSCRIPTION_ID>/resourceGroups/rg-uploadsampleapp/providers/Microsoft.Storage/storageAccounts/matakahablobupload001"

# matakahablobupload002 に対して
az role assignment create `
  --assignee $PRINCIPAL_ID `
  --role "Storage Blob Data Contributor" `
  --scope "/subscriptions/<SUBSCRIPTION_ID>/resourceGroups/rg-uploadsampleapp/providers/Microsoft.Storage/storageAccounts/matakahablobupload002"
```

> **注意**: `<SUBSCRIPTION_ID>` を実際のサブスクリプションIDに置き換えてください。

> **注意**: ロール割り当てが反映されるまで最大5分かかる場合があります。

---

## Step 4: アプリケーションコードのデプロイ

### 4.1 ZIP デプロイ

> **注意**: `Compress-Archive` はWindows形式のバックスラッシュをZIP内パスに使用するため、Linux (App Service) でディレクトリ構造が壊れます。Python の `shutil.make_archive` を使用してください。

```powershell
Push-Location app
python -c "import shutil; shutil.make_archive('../deploy', 'zip', '.')"
Pop-Location

az webapp deploy `
  --resource-group rg-uploadsampleapp `
  --name matakahauploadsample `
  --src-path deploy.zip `
  --type zip
```

### 4.2 デプロイの確認

```powershell
az webapp log tail `
  --resource-group rg-uploadsampleapp `
  --name matakahauploadsample
```

---

## Step 5: blob_access.json の設定

デプロイ後、アプリ内の `data/blob_access.json` にユーザーのアクセス情報を設定します。

### フォーマット

```json
[
  {
    "user_id": "user@yourdomain.com",
    "subscription_id": "サブスクリプションID",
    "resource_group": "rg-uploadsampleapp",
    "storage_account": "matakahablobupload001",
    "container_name": "containerA"
  }
]
```

- `user_id`: Entra ID の UPN（メールアドレス形式、例: `user@yourdomain.com`）
  - アプリは `X-MS-CLIENT-PRINCIPAL` ヘッダーの claims（`preferred_username`, `upn`, `emailaddress`）から UPN を解決します
  - `X-MS-CLIENT-PRINCIPAL-NAME` が表示名を返す場合があるため、claims ベースの解決を優先しています
- コンテナ名は**小文字のみ**使用してください（Azure Blob Storage の制約）
- ファイルを編集後、再デプロイすると反映されます

---

## Step 6: 動作確認

1. ブラウザで `https://matakahauploadsample.azurewebsites.net` にアクセス
2. Entra IDのログイン画面が表示 → ログイン
3. ログイン後:
   - 右上にユーザー名が表示される
   - 左上のリストボックスに利用可能なコンテナが表示される
4. コンテナを選択 → 下部に第一階層の一覧が表示される
5. ファイルをアップロード → プログレスバーで進捗確認 → 完了後に一覧が更新される
6. Application Insights でログを確認:
   ```powershell
   az monitor app-insights query `
     --app appi-matakahauploadsample `
     --resource-group rg-uploadsampleapp `
     --analytics-query "requests | order by timestamp desc | take 20"
   ```

---

## トラブルシューティング

| 問題 | 対処法 |
|------|--------|
| 認証後に 401 (SubStatus 71) | クライアントシークレットが未設定。Step 1.3 を確認し、`MICROSOFT_PROVIDER_AUTHENTICATION_SECRET` アプリ設定と Easy Auth の `clientSecretSettingName` を設定 |
| 認証後に 401 (コールバック失敗) | App Registration で ID トークン発行が無効。Step 1.4 で `enableIdTokenIssuance` を `true` に設定 |
| 認証後に 403 | App Registration のリダイレクト URI を確認 |
| コンテナリストが空 | `blob_access.json` の `user_id` が UPN と一致しているか確認。`X-MS-CLIENT-PRINCIPAL-NAME` が表示名を返す場合があるため、`/api/user` エンドポイントで claims を確認 |
| Blob 一覧取得エラー | Managed Identity へのロール割り当てを確認（反映に最大5分） |
| アップロード失敗 | `Storage Blob Data Contributor` ロールが付与されているか確認 |
| アプリ起動しない (exit code 3) | ZIP 内のパス区切りを確認。`Compress-Archive` は Windows のバックスラッシュを使うため Linux で壊れる。Python `shutil.make_archive` を使用 |
| アプリ起動しない (ModuleNotFoundError) | ZIP パスの問題（上記と同じ原因）か、`requirements.txt` の依存関係不足 |
