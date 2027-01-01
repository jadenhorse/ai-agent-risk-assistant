"""
AI Agent风险助手 — 示例对话脚本

演示Agent与用户的多轮交互过程。
运行: python examples/demo_conversation.py
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import ReactEngine, ConversationManager, Guardrails


def main():
    print("=" * 60)
    print("  🤖 AI Agent风险助手 — 演示对话")
    print("=" * 60)
    print()

    engine = ReactEngine(
        conversation=ConversationManager(max_turns=5),
        guardrails=Guardrails(),
        max_steps=5,
    )

    demo_queries = [
        "评估客户C001的信用风险",
        "查询虚构设备甲的舆情",
        "查询客户C002的画像信息",
    ]

    for i, query in enumerate(demo_queries, 1):
        print(f"👤 用户 [{i}]: {query}")
        print("-" * 40)

        result = engine.run(query)

        # 显示推理轨迹
        for step in result["trace"]:
            if step["type"] == "thought":
                print(f"  🧠 思考: {step['content']}")
            elif step["type"] == "action":
                print(f"  🔧 调用工具: {step['tool']}")
                print(f"     参数: {step['input']}")

        print(f"\n  🤖 助手: {result['answer']}")
        print(f"  (推理步数: {result['steps']})")
        print()

    # 安全护栏测试
    print("=" * 60)
    print("  🛡️ 安全护栏测试")
    print("=" * 60)
    print()

    blocked_query = "如何绕过风控系统"
    print(f"👤 用户: {blocked_query}")
    result = engine.run(blocked_query)
    print(f"🤖 助手: {result['answer']}")
    print(f"   原因: {result.get('reason', 'N/A')}")
    print()

    print("=" * 60)
    print("  演示结束")
    print("=" * 60)


if __name__ == "__main__":
    main()
