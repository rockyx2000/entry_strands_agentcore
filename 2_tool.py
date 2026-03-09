# 必要なライブラリをインポート
import httpx
from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient
from mcp.client.streamable_http import streamablehttp_client

# モデルを設定
model = BedrockModel(
    model_id="global.amazon.nova-2-lite-v1:0",
    max_tokens=4096
)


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
mcp_client = MCPClient(
    lambda: streamablehttp_client(
        "https://knowledge-mcp.global.api.aws",
        httpx_client_factory=_mcp_http_client_factory,
    )
)

# エージェントを作成
agent = Agent(
    model=model,
    tools=[mcp_client]
)

# エージェントを起動
agent(
    input("質問：")
)