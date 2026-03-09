# 必要なライブラリをインポート
import os, boto3, json, uuid, time
import streamlit as st
from botocore.exceptions import ClientError

# セッションIDを維持（同一チャットセッションで再利用）
if "runtime_session_id" not in st.session_state:
    st.session_state["runtime_session_id"] = str(uuid.uuid4())

# サイドバーを描画
with st.sidebar:
    agent_runtime_arn = st.text_input("AgentCoreランタイムのARN")
    qualifier = st.text_input("エンドポイント名（qualifier）", value="DEFAULT")

# タイトルを描画
st.title("AWS情報収集エージェント")
st.write("Strands AgentsがMCPサーバーを使って情報収集します！")

# チャットボックスを描画
if prompt := st.chat_input("メッセージを入力してね"):
    if not (agent_runtime_arn or agent_runtime_arn.strip()):
        st.error("サイドバーで「AgentCoreランタイムのARN」を入力してください。")
        st.stop()

    # ユーザーのプロンプトを表示
    with st.chat_message("user"):
        st.markdown(prompt)

    # エージェントの回答を表示
    with st.chat_message("assistant"):
        # AgentCoreランタイムを呼び出し（qualifier, runtimeSessionId 必須）
        agentcore = boto3.client("bedrock-agentcore")
        payload_str = json.dumps({"prompt": prompt}, ensure_ascii=False)

        # ストリーミング受信のため Accept ヘッダーを付与
        def add_accept_header(request, **kwargs):
            request.headers.add_header("Accept", "text/event-stream, application/json")

        handler_id = agentcore.meta.events.register_first(
            "before-sign.bedrock-agentcore.InvokeAgentRuntime", add_accept_header
        )

        status_placeholder = st.empty()
        max_retries = 3
        retry_delays = [5, 15, 25]  # 初回5秒、2回目15秒、3回目25秒待機
        response = None
        last_error = None

        try:
            for attempt in range(max_retries):
                try:
                    if attempt > 0:
                        status_placeholder.info(
                            f"ランタイムの起動を待っています… ({attempt + 1}/{max_retries} 回目、{retry_delays[attempt - 1]}秒後に再試行)"
                        )
                        time.sleep(retry_delays[attempt - 1])
                        status_placeholder.empty()

                    response = agentcore.invoke_agent_runtime(
                        agentRuntimeArn=agent_runtime_arn.strip(),
                        qualifier=qualifier.strip() or "DEFAULT",
                        runtimeSessionId=st.session_state["runtime_session_id"],
                        payload=payload_str.encode("utf-8"),
                        contentType="application/json",
                    )
                    break
                except ClientError as e:
                    last_error = e
                    err_code = e.response.get("Error", {}).get("Code", "")
                    err_msg = e.response.get("Error", {}).get("Message", "")
                    if err_code == "RuntimeClientError" and "initialization time exceeded" in (err_msg or ""):
                        if attempt == max_retries - 1:
                            status_placeholder.empty()
                            raise
                        continue
                    raise
        except ClientError as e:
            status_placeholder.empty()
            st.error(f"AgentCoreの呼び出しに失敗しました: {e.response.get('Error', {}).get('Message', str(e))}")
            st.stop()
        except Exception as e:
            status_placeholder.empty()
            st.exception(e)
            st.error(f"AgentCoreの呼び出しに失敗しました: {e}")
            st.stop()
        finally:
            agentcore.meta.events.unregister(
                "before-sign.bedrock-agentcore.InvokeAgentRuntime", handler_id
            )

        if response is None:
            st.error("AgentCoreの呼び出しに失敗しました。しばらく経ってから再度お試しください。")
            st.stop()

        ### ここから下はストリーミングレスポンスの処理 ------------------------------------------
        container = st.container()
        text_holder = container.empty()
        buffer = ""

        # レスポンスを1行ずつチェック
        for line in response["response"].iter_lines():
            if line and line.decode("utf-8").startswith("data: "):
                data = line.decode("utf-8")[6:]

                # 文字列コンテンツの場合は無視
                if data.startswith('"') or data.startswith("'"):
                    continue

                # 読み込んだ行をJSONに変換
                event = json.loads(data)

                # ツール利用を検出
                if "event" in event and "contentBlockStart" in event["event"]:
                    if "toolUse" in event["event"]["contentBlockStart"].get("start", {}):
                        # 現在のテキストを確定
                        if buffer:
                            text_holder.markdown(buffer)
                            buffer = ""

                        # ツールステータスを表示
                        tool_name = event["event"]["contentBlockStart"]["start"]["toolUse"].get("name", "unknown")
                        container.info(f"🔍 {tool_name} ツールを利用しています")
                        text_holder = container.empty()

                # テキストコンテンツを検出
                if "data" in event and isinstance(event["data"], str):
                    buffer += event["data"]
                    text_holder.markdown(buffer)
                elif "event" in event and "contentBlockDelta" in event["event"]:
                    buffer += event["event"]["contentBlockDelta"]["delta"].get("text", "")
                    text_holder.markdown(buffer)

        # 最後に残ったテキストを表示
        text_holder.markdown(buffer)
        ### ------------------------------------------------------------------------------

