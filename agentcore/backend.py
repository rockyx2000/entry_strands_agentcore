# 必要なライブラリをインポート
import httpx
from strands import Agent
from strands.tools.mcp import MCPClient
from strands.models import BedrockModel
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from mcp.client.streamable_http import streamablehttp_client
from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig, RetrievalConfig
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager

# モデルを設定
model = BedrockModel(
    model_id="global.amazon.nova-2-lite-v1:0",
    max_tokens=4096
)

# メモリー設定を作成
memory_config = AgentCoreMemoryConfig(
    memory_id="memory_otake-2fpCxS4AJj", # マネコンからコピぺ
    session_id="handson",
    actor_id="me",
    retrieval_config={ # パス2階層目にマネコンから「戦略ID」をコピペ
        "/strategies/episodic_builtin_b4a8a-b174J3HV77/actors/me/sessions/handson":
            RetrievalConfig()
    }
)

# リージョン（bedrock-agentcore-control 等の boto3 クライアント用。ランタイムで環境変数が無いため固定）
AWS_REGION = "ap-northeast-1"

# セッションマネージャーを作成（region_name 必須）
session_manager = AgentCoreMemorySessionManager(
    agentcore_memory_config=memory_config,
    region_name=AWS_REGION,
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
        "https://knowledge-mcp.global.api.aws"
    )
)

# AgentCoreランタイム用のAPIサーバーを作成
app = BedrockAgentCoreApp()

# エージェント呼び出し関数を、APIサーバーのエントリーポイントに設定
@app.entrypoint
async def invoke_agent(payload, context):

    # エージェントを作成
    agent = Agent(
        model=model,
        tools=[mcp_client],
        session_manager=session_manager
    )

    # エージェントをストリーミング呼び出し
    stream = agent.stream_async(
        payload.get("prompt")
    )

    # ストリーミングレスポンスを一つずつ確認し、イベントがあればフロントに返却
    async for event in stream:
        yield event

# APIサーバーを起動
app.run()
