// ERR_HTTP2_ERROR が出る場合: まず Node 20 または 22 LTS で実行してみてください。
// それでも駄目なときは、下記の HTTP/1.1 ハンドラ指定を有効にしています。
// 必要なパッケージをインポート
import { Agent, BedrockModel } from '@strands-agents/sdk'
import { NodeHttpHandler } from '@smithy/node-http-handler'

// HTTP/2 で Protocol error が出る場合の対策: HTTP/1.1 のハンドラを指定
const model = new BedrockModel({
  modelId: 'global.amazon.nova-2-lite-v1:0',
  clientConfig: {
    requestHandler: new NodeHttpHandler(),
  },
})

// エージェントを作成
const agent = new Agent({ model });

// エージェントを起動
agent.invoke("Strandsってどういう意味？");