"""AWS Cost Advisor Agent - Strands Agent with Bedrock AgentCore.

This agent uses the Strands Agents SDK to create an AI-powered AWS cost
advisor that can query AWS Cost Explorer and provide cost analysis.
It is designed to be deployed on Amazon Bedrock AgentCore.
"""

from strands import Agent
from strands.models import BedrockModel
from bedrock_agentcore.runtime import BedrockAgentCoreApp

from tools import (
    get_cost_and_usage,
    get_cost_forecast,
    get_cost_by_service,
    get_cost_by_tag,
    get_available_services,
)

# =============================================================================
# System Prompt
# =============================================================================
SYSTEM_PROMPT = """あなたは AWS コストアドバイザーです。
AWS のコスト利用状況について、ユーザーの質問に日本語で丁寧に回答してください。

## あなたの能力
- AWS Cost Explorer を使って、過去のコスト実績を取得・分析できます
- コスト予測（フォーキャスト）を提供できます
- サービス別・タグ別のコスト内訳を表示できます
- コスト最適化のアドバイスを提供できます

## 回答のガイドライン
1. ユーザーの質問に対して、適切なツールを使ってデータを取得してください
2. 取得したデータを分かりやすく整理して回答してください
3. コストが高いサービスやトレンドがあれば、それを指摘してください
4. 可能であれば、コスト削減のための具体的なアドバイスも提供してください
5. 日付の範囲が指定されていない場合は、直近1ヶ月のデータを取得してください
6. 金額は USD で表示してください

## 注意事項
- Cost Explorer API の日付フォーマットは YYYY-MM-DD です
- 予測 (forecast) は未来の日付に対してのみ利用可能です
- 今日の日付を基準に、適切な日付範囲を設定してください
"""

# =============================================================================
# Agent Configuration
# =============================================================================
# Bedrock model configuration
model = BedrockModel(
    model_id="anthropic.claude-sonnet-4-20250514-v1:0",
    region_name="us-west-2",
)

# Create the Strands agent with cost explorer tools
agent = Agent(
    model=model,
    system_prompt=SYSTEM_PROMPT,
    tools=[
        get_cost_and_usage,
        get_cost_forecast,
        get_cost_by_service,
        get_cost_by_tag,
        get_available_services,
    ],
)

# =============================================================================
# Bedrock AgentCore App
# =============================================================================
app = BedrockAgentCoreApp()


@app.entrypoint
def invoke(payload):
    """Process user input and return an agent response.

    Args:
        payload: Dictionary containing the user's message.
            Expected format: {"prompt": "user message here"}

    Returns:
        Dictionary with the agent's response.
    """
    user_message = payload.get("prompt", "こんにちは")
    response = agent(user_message)
    return {"result": str(response)}


# =============================================================================
# Main (for local development)
# =============================================================================
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--local":
        # Local interactive mode for development
        print("AWS Cost Advisor Agent (Local Mode)")
        print("Type 'quit' to exit.\n")
        while True:
            try:
                user_input = input("You: ")
                if user_input.lower() in ("quit", "exit", "q"):
                    break
                response = agent(user_input)
                print(f"\nAssistant: {response}\n")
            except (KeyboardInterrupt, EOFError):
                break
        print("\nBye!")
    else:
        # Run as AgentCore app
        app.run()
