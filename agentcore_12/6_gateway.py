# 必要なライブラリをインポート
import httpx
import urllib3
import requests
from strands import Agent

# verify=False 利用時の InsecureRequestWarning を抑制（開発・検証用）
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient
from mcp.client.streamable_http import streamablehttp_client

# モデルを設定
model=BedrockModel(
    model_id="global.amazon.nova-2-lite-v1:0",
    max_tokens=4096
)

# Cognitoからアクセストークンを取得
# verify=False: Python 3.13 の SSL 厳格化による CERTIFICATE_VERIFY_FAILED (Missing Authority Key Identifier) 回避用。
# 本番環境では verify=True（デフォルト）に戻すか、適切な CA バンドルを指定すること。
response = requests.post(
    "https://my-domain-885i7w14.auth.ap-northeast-1.amazoncognito.com/oauth2/token", # Gatewayのマネコンから取得1
    data={
        "grant_type": "client_credentials",
        "client_id": "214fn4qifmuos1m3i6forok6pf", # Gatewayのマネコンから取得2
        "client_secret": "19lsa9qrcvq2t36ogmjkgiuajlbit5oqrimmboaavh6dv1c9tqi5", # Gatewayのマネコンから取得3
    },
    headers={"Content-Type": "application/x-www-form-urlencoded"},
    timeout=10,
    verify=False,
)
access_token = response.json().get("access_token")

def _mcp_http_client_factory(
    headers: dict[str, str] | None = None,
    timeout: httpx.Timeout | None = None,
    auth: httpx.Auth | None = None,
) -> httpx.AsyncClient:
    """SSL検証をスキップするMCP用HTTPクライアント（開発・検証用）"""
    kwargs = {
        "follow_redirects": True,
        "verify": False,  # SSL証明書検証をスキップ（本番では true 推奨）
        "timeout": timeout or httpx.Timeout(30, read=300),
        "headers": headers or {},
    }
    if auth is not None:
        kwargs["auth"] = auth
    return httpx.AsyncClient(**kwargs)


# MCPクライアントを作成
# 重要: 以下の MCP_URL を AWS マネジメントコンソールの Gateway から取得した実際の MCP エンドポイント URL に差し替えてください。
# 「All connection attempts failed」は URL 未設定・誤りやホストに到達できない場合に発生します。
MCP_URL = "https://otake-gateway-quick-start-2c1629-q9jq3him0d.gateway.bedrock-agentcore.ap-northeast-1.amazonaws.com/mcp"  # Gatewayのマネコンから取得4 → 実エンドポイントに置き換え
mcp_client = MCPClient(
    lambda: streamablehttp_client(
        MCP_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        httpx_client_factory=_mcp_http_client_factory,  # SSL検証スキップ（開発・検証用）
    )
)

# エージェントを作成
agent = Agent(
    model=model,
    tools=[mcp_client]
)

# エージェントを起動
agent("minorun365って誰？")
#agent("大嵩洋喜って誰?")
