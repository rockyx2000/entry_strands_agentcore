# 必要なライブラリをインポート
from strands import Agent

# エージェントを作成
# ap-northeast-1 ではオンデマンドのモデルID直接指定が不可のため、inference profile ID を使用
agent = Agent("global.amazon.nova-2-lite-v1:0")

# エージェントを起動
agent("Strandsってどういう意味？")