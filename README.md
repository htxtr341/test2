# AWS AI Cost Advisor - ハンズオン

Strands Agents SDK + Bedrock AgentCore + Amplify (Next.js) で構築する、AI コストアドバイザーアプリケーションのハンズオン教材です。

## アーキテクチャ概要

```
┌─────────────────┐     ┌──────────────┐     ┌───────────────────┐
│   Next.js App   │────>│ API Gateway  │────>│  Lambda (Proxy)   │
│  (AWS Amplify)  │     │  (HTTP API)  │     │                   │
└────────┬────────┘     └──────┬───────┘     └────────┬──────────┘
         │                     │                      │
         │              ┌──────┴───────┐     ┌────────▼──────────┐
         │              │   Cognito    │     │  Bedrock AgentCore│
         │              │  User Pool   │     │    Runtime        │
         └──────────────┤  (OIDC/SAML) │     │  ┌─────────────┐ │
                        └──────────────┘     │  │Strands Agent │ │
                                             │  │  (Python)    │ │
                                             │  └──────┬──────┘ │
                                             └─────────┼────────┘
                                                       │
                                             ┌─────────▼────────┐
                                             │  AWS Cost        │
                                             │  Explorer API    │
                                             └──────────────────┘
                                                       │
                                             ┌─────────▼────────┐
                                             │  Amazon Bedrock  │
                                             │  (Claude Sonnet) │
                                             └──────────────────┘
```

## プロジェクト構成

```
.
├── README.md                    # このファイル
├── infrastructure/
│   └── template.yaml            # CloudFormation テンプレート
├── agent/
│   ├── agent.py                 # Strands Agent メインファイル
│   ├── tools/
│   │   ├── __init__.py
│   │   └── cost_explorer.py     # AWS Cost Explorer ツール
│   ├── requirements.txt         # Python 依存パッケージ
│   ├── Dockerfile               # コンテナデプロイ用
│   ├── deploy.sh                # デプロイスクリプト
│   └── .bedrock_agentcore.yaml  # AgentCore 設定
└── frontend/
    ├── src/
    │   ├── app/
    │   │   ├── layout.tsx       # ルートレイアウト
    │   │   ├── page.tsx         # メインページ
    │   │   └── globals.css      # グローバルCSS
    │   ├── components/
    │   │   ├── AuthProvider.tsx  # 認証プロバイダー
    │   │   ├── ChatWindow.tsx   # チャットウィンドウ
    │   │   ├── ChatMessage.tsx  # メッセージ表示
    │   │   └── ChatInput.tsx    # 入力フォーム
    │   └── lib/
    │       ├── amplify-config.ts # Amplify 設定
    │       └── api.ts           # API クライアント
    ├── package.json
    ├── tsconfig.json
    ├── next.config.ts
    ├── amplify.yml              # Amplify ビルド設定
    └── .env.local.example       # 環境変数テンプレート
```

## 前提条件

- AWS アカウント
- AWS CLI v2 がインストール・設定済み
- Node.js 20 以上
- Python 3.10 以上
- Docker（コンテナデプロイの場合）

### AWS サービスの有効化

以下の AWS サービスへのアクセスが必要です:

1. **Amazon Bedrock** - Claude モデルのアクセスを有効化
   - AWS Console > Amazon Bedrock > Model access から `Anthropic Claude Sonnet` を有効化
2. **AWS Cost Explorer** - コストデータの取得
   - AWS Console > Billing > Cost Explorer から有効化（初回は24時間後にデータ利用可能）

---

## ハンズオン手順

### Step 1: CloudFormation スタックのデプロイ

AWS リソース（Cognito, API Gateway, Lambda, IAM ロール等）を作成します。

```bash
# スタックのデプロイ（OIDC の場合）
aws cloudformation deploy \
  --template-file infrastructure/template.yaml \
  --stack-name ai-cost-advisor-dev \
  --parameter-overrides \
    ProjectName=ai-cost-advisor \
    Environment=dev \
    IdentityProviderType=OIDC \
    OIDCIssuerURL=https://your-idp.example.com \
    OIDCClientId=your-client-id \
    OIDCClientSecret=your-client-secret \
    CallbackURL=http://localhost:3000 \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-west-2
```

```bash
# スタックのデプロイ（SAML の場合）
aws cloudformation deploy \
  --template-file infrastructure/template.yaml \
  --stack-name ai-cost-advisor-dev \
  --parameter-overrides \
    ProjectName=ai-cost-advisor \
    Environment=dev \
    IdentityProviderType=SAML \
    SAMLMetadataURL=https://your-idp.example.com/saml/metadata \
    CallbackURL=http://localhost:3000 \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-west-2
```

> **Note**: 外部 IdP をまだ用意していない場合は、`OIDCIssuerURL` 等を空のままデプロイし、Cognito のネイティブ認証（メール/パスワード）で動作確認が可能です。

スタック出力の確認:

```bash
aws cloudformation describe-stacks \
  --stack-name ai-cost-advisor-dev \
  --query "Stacks[0].Outputs" \
  --output table \
  --region us-west-2
```

### Step 2: Strands Agent のローカル開発・テスト

```bash
cd agent

# Python 仮想環境の作成
python -m venv .venv
source .venv/bin/activate

# 依存パッケージのインストール
pip install -r requirements.txt

# ローカルモードで起動（対話テスト）
python agent.py --local
```

ローカルモードでは、ターミナル上でエージェントと対話できます:

```
AWS Cost Advisor Agent (Local Mode)
Type 'quit' to exit.

You: 先月のAWSコストを教えて
Assistant: ...
```

### Step 3: Bedrock AgentCore へのデプロイ

#### 方法 A: Direct Code Deploy（開発向け）

```bash
cd agent

# AgentCore Starter Toolkit のインストール
pip install bedrock-agentcore-starter-toolkit

# 設定（対話形式で IAM ロール等を自動作成）
agentcore configure --entrypoint agent.py

# デプロイ
agentcore launch
```

#### 方法 B: コンテナデプロイ（本番向け）

```bash
cd agent

# デプロイスクリプトを実行
./deploy.sh container
```

デプロイ後、AgentCore Runtime ARN を取得して CloudFormation を更新します:

```bash
# AgentCore Runtime ARN を取得
AGENT_ARN=$(agentcore list | grep ai-cost-advisor | awk '{print $2}')

# CloudFormation スタックを更新
aws cloudformation deploy \
  --template-file infrastructure/template.yaml \
  --stack-name ai-cost-advisor-dev \
  --parameter-overrides \
    AgentCoreRuntimeArn=$AGENT_ARN \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-west-2
```

### Step 4: Next.js フロントエンドのセットアップ

```bash
cd frontend

# 依存パッケージのインストール
npm install

# 環境変数ファイルを作成
cp .env.local.example .env.local
```

CloudFormation の出力値で `.env.local` を更新します:

```bash
# CloudFormation 出力から値を取得して設定
STACK_NAME="ai-cost-advisor-dev"
REGION="us-west-2"

USER_POOL_ID=$(aws cloudformation describe-stacks \
  --stack-name $STACK_NAME --region $REGION \
  --query "Stacks[0].Outputs[?OutputKey=='UserPoolId'].OutputValue" --output text)

CLIENT_ID=$(aws cloudformation describe-stacks \
  --stack-name $STACK_NAME --region $REGION \
  --query "Stacks[0].Outputs[?OutputKey=='UserPoolClientId'].OutputValue" --output text)

API_ENDPOINT=$(aws cloudformation describe-stacks \
  --stack-name $STACK_NAME --region $REGION \
  --query "Stacks[0].Outputs[?OutputKey=='ApiEndpoint'].OutputValue" --output text)

COGNITO_DOMAIN=$(aws cloudformation describe-stacks \
  --stack-name $STACK_NAME --region $REGION \
  --query "Stacks[0].Outputs[?OutputKey=='CognitoDomain'].OutputValue" --output text)

# .env.local に書き込み
cat > .env.local << EOF
NEXT_PUBLIC_COGNITO_USER_POOL_ID=${USER_POOL_ID}
NEXT_PUBLIC_COGNITO_USER_POOL_CLIENT_ID=${CLIENT_ID}
NEXT_PUBLIC_COGNITO_DOMAIN=$(echo ${COGNITO_DOMAIN} | sed 's|https://||')
NEXT_PUBLIC_API_ENDPOINT=${API_ENDPOINT}
NEXT_PUBLIC_REDIRECT_SIGN_IN=http://localhost:3000
NEXT_PUBLIC_REDIRECT_SIGN_OUT=http://localhost:3000
NEXT_PUBLIC_IDP_NAME=ExternalOIDC
EOF
```

ローカル開発サーバーの起動:

```bash
npm run dev
```

ブラウザで http://localhost:3000 を開き、ログイン画面が表示されることを確認します。

### Step 5: AWS Amplify へのデプロイ

```bash
# Amplify CLI でホスティング設定
# AWS Console から Amplify Hosting を使う方法が推奨です

# 1. AWS Console > Amplify を開く
# 2. 「新しいアプリ」>「ウェブアプリケーションをホスト」を選択
# 3. Git リポジトリを接続
# 4. ビルド設定は amplify.yml が自動検出される
# 5. 環境変数を設定（.env.local の内容を Amplify Console で登録）
# 6. デプロイ
```

デプロイ後、Amplify が発行した URL を CloudFormation の `CallbackURL` パラメータに設定して再デプロイします:

```bash
AMPLIFY_URL="https://main.xxxxxxxxxx.amplifyapp.com"

aws cloudformation deploy \
  --template-file infrastructure/template.yaml \
  --stack-name ai-cost-advisor-dev \
  --parameter-overrides \
    CallbackURL=$AMPLIFY_URL \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-west-2
```

---

## 外部 IdP との認証連携

### OIDC プロバイダーの設定例

以下は代表的な OIDC プロバイダーの設定例です。

#### Microsoft Entra ID (Azure AD)

1. Azure Portal > App registrations > New registration
2. Redirect URI: `https://<cognito-domain>/oauth2/idpresponse`
3. Client ID と Client Secret を取得
4. CloudFormation パラメータに設定:
   - `OIDCIssuerURL`: `https://login.microsoftonline.com/<tenant-id>/v2.0`
   - `OIDCClientId`: Application (client) ID
   - `OIDCClientSecret`: Client secret value

#### Okta

1. Okta Admin > Applications > Create App Integration > OIDC
2. Sign-in redirect URI: `https://<cognito-domain>/oauth2/idpresponse`
3. CloudFormation パラメータに設定:
   - `OIDCIssuerURL`: `https://<okta-domain>/oauth2/default`
   - `OIDCClientId`: Client ID
   - `OIDCClientSecret`: Client Secret

### SAML プロバイダーの設定例

1. IdP 側で SAML アプリケーションを登録
2. ACS URL: `https://<cognito-domain>/saml2/idpresponse`
3. Entity ID: `urn:amazon:cognito:sp:<user-pool-id>`
4. IdP の SAML Metadata URL を CloudFormation の `SAMLMetadataURL` に設定

---

## 使い方

ログイン後、チャット画面で AWS のコストに関する質問をすると AI が回答します。

### 質問例

| 質問 | 説明 |
|------|------|
| 先月のAWSコストを教えて | 直近1ヶ月のサービス別コスト内訳を表示 |
| EC2のコストの推移を見せて | EC2に絞った日別コスト推移 |
| 来月のコスト予測を出して | 過去のトレンドに基づくコスト予測 |
| タグ別のコストを見たい | コスト配分タグでグループ化した内訳 |
| どのサービスが一番お金かかっている？ | コスト上位サービスの分析 |
| コスト削減のアドバイスが欲しい | AI によるコスト最適化の提案 |

---

## クリーンアップ

ハンズオン終了後、以下の手順でリソースを削除します:

```bash
# 1. AgentCore Runtime の削除
agentcore delete

# 2. ECR イメージの削除
aws ecr delete-repository \
  --repository-name ai-cost-advisor-dev-agent \
  --force --region us-west-2

# 3. Amplify アプリの削除 (Console から実施)

# 4. CloudFormation スタックの削除
aws cloudformation delete-stack \
  --stack-name ai-cost-advisor-dev \
  --region us-west-2
```

---

## トラブルシューティング

### Cost Explorer のデータが取得できない

- AWS Cost Explorer を初めて有効化した場合、データが利用可能になるまで最大24時間かかります
- Lambda / AgentCore の IAM ロールに `ce:GetCostAndUsage` 等の権限があることを確認してください

### Cognito ログインでエラーが発生する

- Callback URL が正しく設定されているか確認してください
- OIDC/SAML プロバイダーの Redirect URI に Cognito のドメインが設定されているか確認してください
- ブラウザの開発者ツールでエラー詳細を確認してください

### AgentCore デプロイが失敗する

- IAM ロールに必要な権限があるか確認してください
- Bedrock のモデルアクセスが有効化されているか確認してください
- `agentcore logs` でログを確認してください
