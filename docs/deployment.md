# デプロイ手順書 — Azure Blob Upload Sample

## 前提条件

- Azure CLI (`az`) がインストール済み
- Azure サブスクリプションへのログイン済み (`az login`)
- 以下のリソースが事前作成済み:
  - リソースグループ: `rg-uploadsampleapp`
  - Storage Account: `matakahablobupload001`, `matakahablobupload002`
  - 各Storage Accountに `containerA`, `containerB` コンテナが存在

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

### 1.3 クライアントシークレットの作成（任意）

Easy Auth v2ではクライアントシークレット不要の構成も可能ですが、必要な場合:

1. **証明書とシークレット** → **新しいクライアント シークレット**
2. 説明: `EasyAuth`、有効期限: 最大2年
3. **追加** → **値** をコピー（一度しか表示されません）

### 1.4 APIの公開（任意）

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

```bash
az deployment group create \
  --resource-group rg-uploadsampleapp \
  --template-file Infra/main.bicep \
  --parameters Infra/main.bicepparam
```

### 2.3 デプロイ結果の確認

デプロイ完了後、出力から以下を確認:

- `webAppPrincipalId`: Managed IdentityのオブジェクトID（Step 3で使用）
- `webAppUrl`: WebアプリのURL

```bash
az deployment group show \
  --resource-group rg-uploadsampleapp \
  --name main \
  --query properties.outputs
```

---

## Step 3: Blob Storage へのロール割り当て

WebAppの Managed Identity に対して各 Storage Account に `Storage Blob Data Contributor` ロールを付与します。

### 3.1 Managed Identity のオブジェクトID取得

```bash
PRINCIPAL_ID=$(az webapp identity show \
  --resource-group rg-uploadsampleapp \
  --name matakahauploadsample \
  --query principalId -o tsv)
echo $PRINCIPAL_ID
```

### 3.2 ロール割り当て

```bash
# matakahablobupload001 に対して
az role assignment create \
  --assignee $PRINCIPAL_ID \
  --role "Storage Blob Data Contributor" \
  --scope "/subscriptions/<SUBSCRIPTION_ID>/resourceGroups/rg-uploadsampleapp/providers/Microsoft.Storage/storageAccounts/matakahablobupload001"

# matakahablobupload002 に対して
az role assignment create \
  --assignee $PRINCIPAL_ID \
  --role "Storage Blob Data Contributor" \
  --scope "/subscriptions/<SUBSCRIPTION_ID>/resourceGroups/rg-uploadsampleapp/providers/Microsoft.Storage/storageAccounts/matakahablobupload002"
```

> **注意**: `<SUBSCRIPTION_ID>` を実際のサブスクリプションIDに置き換えてください。

> **注意**: ロール割り当てが反映されるまで最大5分かかる場合があります。

---

## Step 4: アプリケーションコードのデプロイ

### 4.1 ZIP デプロイ

```bash
cd app
zip -r ../deploy.zip .
cd ..

az webapp deploy \
  --resource-group rg-uploadsampleapp \
  --name matakahauploadsample \
  --src-path deploy.zip \
  --type zip
```

### 4.2 デプロイの確認

```bash
az webapp log tail \
  --resource-group rg-uploadsampleapp \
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

- `user_id`: Entra IDのUPN（メールアドレス形式）— Easy Authの `X-MS-CLIENT-PRINCIPAL-NAME` ヘッダーと一致する値
- アプリを再デプロイすると反映されます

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
   ```bash
   az monitor app-insights query \
     --app appi-matakahauploadsample \
     --resource-group rg-uploadsampleapp \
     --analytics-query "requests | order by timestamp desc | take 20"
   ```

---

## トラブルシューティング

| 問題 | 対処法 |
|------|--------|
| 認証後に403 | App RegistrationのリダイレクトURIを確認 |
| コンテナリストが空 | `blob_access.json` の `user_id` がUPNと一致しているか確認 |
| Blob一覧取得エラー | Managed Identityへのロール割り当てを確認 (反映に最大5分) |
| アップロード失敗 | `Storage Blob Data Contributor` ロールが付与されているか確認 |
| アプリ起動しない | `az webapp log tail` でログを確認。startup commandが正しいか確認 |
