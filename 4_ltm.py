# 必要なライブラリをインポート
from strands import Agent
from strands.models import BedrockModel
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

# セッションマネージャーを作成
session_manager = AgentCoreMemorySessionManager(
    agentcore_memory_config=memory_config
)

# エージェントを作成
agent = Agent(
    model=model,
    session_manager=session_manager
)

# エージェントを起動
agent("私が気をつけるべき破産原因は？")
