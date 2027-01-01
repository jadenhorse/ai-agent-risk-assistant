"""
ReAct推理引擎核心 — Thought → Action → Observation循环

实现Agent的核心推理逻辑：
1. 解析用户意图
2. 选择并调用工具
3. 观察工具返回结果
4. 决定是否继续推理或生成最终回答
"""

import json
from typing import Optional

from .tools import ToolRegistry
from .guardrails import Guardrails
from .conversation import ConversationManager


class ReactEngine:
    """ReAct推理引擎 — 金融风控Agent核心"""

    def __init__(
        self,
        tool_registry: Optional[ToolRegistry] = None,
        guardrails: Optional[Guardrails] = None,
        conversation: Optional[ConversationManager] = None,
        max_steps: int = 5,
    ):
        """
        Args:
            tool_registry: 工具注册表
            guardrails: 安全护栏
            conversation: 对话管理器
            max_steps: 最大推理步数（防止无限循环）
        """
        self.tools = tool_registry or ToolRegistry()
        self.guardrails = guardrails or Guardrails()
        self.conversation = conversation or ConversationManager()
        self.max_steps = max_steps

    def think(self, user_input: str, context: dict) -> dict:
        """
        推理步骤：分析当前状态，决定下一步行动

        Args:
            user_input: 用户输入
            context: 当前上下文（对话历史+工具结果）

        Returns:
            推理结果：{thought, action, action_input}
        """
        # 简化版推理逻辑 — 生产环境应接入LLM
        thought = self._analyze_intent(user_input, context)

        # 选择工具
        action, action_input = self._select_tool(thought, user_input, context)

        return {
            "thought": thought,
            "action": action,
            "action_input": action_input,
        }

    def act(self, action: str, action_input: dict) -> dict:
        """
        执行工具调用

        Args:
            action: 工具名称
            action_input: 工具输入参数

        Returns:
            工具执行结果
        """
        tool = self.tools.get(action)
        if not tool:
            return {"error": f"Unknown tool: {action}"}

        result = tool.execute(action_input)
        return result

    def observe(self, tool_result: dict, context: dict) -> dict:
        """
        观察工具结果，更新上下文

        Args:
            tool_result: 工具执行结果
            context: 当前上下文

        Returns:
            更新后的上下文
        """
        context["observations"] = context.get("observations", [])
        context["observations"].append(tool_result)
        return context

    def run(self, user_input: str) -> dict:
        """
        完整ReAct循环：思考→行动→观察→...→回答

        Args:
            user_input: 用户输入

        Returns:
            最终回答和推理轨迹
        """
        # 安全护栏：输入过滤
        guard_result = self.guardrails.check_input(user_input)
        if not guard_result["safe"]:
            return {
                "answer": "抱歉，您的查询涉及敏感内容，无法处理。",
                "reason": guard_result["reason"],
                "trace": [],
            }

        # 记录用户消息
        self.conversation.add_message("user", user_input)

        context = {"user_input": user_input}
        trace = []

        for step in range(self.max_steps):
            # Think
            thought_result = self.think(user_input, context)
            trace.append({
                "step": step + 1,
                "type": "thought",
                "content": thought_result["thought"],
            })

            # 检查是否可以直接回答
            if thought_result["action"] == "direct_answer":
                answer = thought_result["action_input"].get("answer", "")
                break

            # Act
            tool_result = self.act(
                thought_result["action"],
                thought_result["action_input"],
            )
            trace.append({
                "step": step + 1,
                "type": "action",
                "tool": thought_result["action"],
                "input": thought_result["action_input"],
                "result": tool_result,
            })

            # Observe
            context = self.observe(tool_result, context)

            # 判断是否可以生成最终回答
            if self._can_answer(context):
                answer = self._synthesize_answer(user_input, context)
                break
        else:
            answer = "经过多步推理仍无法完全解答，请提供更多信息或简化查询。"

        # 安全护栏：输出审查
        answer = self.guardrails.sanitize_output(answer)

        # 记录助手回答
        self.conversation.add_message("assistant", answer)

        return {
            "answer": answer,
            "trace": trace,
            "steps": len(trace),
        }

    def _analyze_intent(self, user_input: str, context: dict) -> str:
        """分析用户意图（简化版，生产环境应接入LLM）"""
        input_lower = user_input.lower()

        if any(kw in input_lower for kw in ["风险", "评估", "评分", "信用"]):
            return "用户需要风险评估，需获取客户信息和风险评分"
        if any(kw in input_lower for kw in ["舆情", "新闻", "负面", "监控"]):
            return "用户需要舆情查询，需搜索相关企业新闻"
        if any(kw in input_lower for kw in ["画像", "客户", "信息", "背景"]):
            return "用户需要客户画像，需查询客户基本信息"
        if any(kw in input_lower for kw in ["特征", "计算", "指标", "woe", "iv"]):
            return "用户需要特征计算，需调用特征工程工具"

        return "用户意图不明确，需要更多信息"

    def _select_tool(self, thought: str, user_input: str, context: dict) -> tuple:
        """根据推理结果选择工具"""
        if "风险评估" in thought:
            # 先检查是否已有客户信息
            has_profile = any(
                obs.get("tool") == "customer_profile"
                for obs in context.get("observations", [])
            )
            if not has_profile:
                # 提取客户ID（简化版）
                customer_id = self._extract_customer_id(user_input)
                return "customer_profile", {"customer_id": customer_id}
            return "risk_assessment", {"customer_id": self._extract_customer_id(user_input)}

        if "舆情查询" in thought:
            company = self._extract_company_name(user_input)
            return "sentiment_search", {"company": company}

        if "客户画像" in thought:
            customer_id = self._extract_customer_id(user_input)
            return "customer_profile", {"customer_id": customer_id}

        if "特征计算" in thought:
            return "feature_compute", {"query": user_input}

        return "direct_answer", {"answer": "请更具体地描述您的需求，例如：'评估客户C001的信用风险'"}

    def _extract_customer_id(self, text: str) -> str:
        """从文本中提取客户ID"""
        import re
        match = re.search(r"[Cc](\d{3,})", text)
        if match:
            return f"C{match.group(1)}"
        return ""  # no silent default

    def _extract_company_name(self, text: str) -> str:
        """从文本中提取企业名称（简化版）"""
        import re
        match = re.search(r"([\u4e00-\u9fa5]{2,10}(?:有限公司|集团|科技|股份))", text)
        if match:
            return match.group(1)
        return ""

    def _can_answer(self, context: dict) -> bool:
        """判断当前信息是否足以生成回答"""
        observations = context.get("observations", [])
        if not observations:
            return False
        # 至少有一个工具返回了有效结果
        if "风险" in context.get("user_input", "") or "信用" in context.get("user_input", "") or "评分" in context.get("user_input", ""):
            return any(obs.get("tool") == "risk_assessment" and "error" not in obs for obs in observations)
        return any("error" not in obs for obs in observations)

    def _synthesize_answer(self, user_input: str, context: dict) -> str:
        """综合工具结果生成最终回答"""
        observations = context.get("observations", [])

        parts = []
        for obs in observations:
            if "error" in obs:
                continue
            if obs.get("tool") == "customer_profile":
                data = obs.get("data", {})
                parts.append(
                    f"客户：{data.get('name', '未知')}，"
                    f"行业：{data.get('industry', '未知')}，"
                    f"注册资本：{data.get('registered_capital', '未知')}"
                )
            elif obs.get("tool") == "risk_assessment":
                data = obs.get("data", {})
                parts.append(
                    f"风险评分：{data.get('score', 'N/A')}，"
                    f"风险等级：{data.get('level', 'N/A')}，"
                    f"建议：{data.get('recommendation', 'N/A')}"
                )
            elif obs.get("tool") == "sentiment_search":
                items = obs.get("data", [])
                if items:
                    parts.append(f"舆情：发现{len(items)}条相关信息")
                else:
                    parts.append("舆情：未发现负面信息")
            elif obs.get("tool") == "feature_compute":
                data = obs.get("data", {})
                parts.append(f"特征计算结果：{json.dumps(data, ensure_ascii=False)}")

        if parts:
            return "综合分析结果：\n" + "\n".join(f"- {p}" for p in parts)
        return "未能获取足够信息，请提供更多细节。"
