"""
多轮对话管理器 — 上下文感知的对话历史管理

功能：
1. 滑动窗口保持最近N轮对话
2. 关键信息提取（实体、意图）
3. 对话上下文摘要
"""

from typing import Optional


class ConversationManager:
    """多轮对话管理器"""

    def __init__(self, max_turns: int = 10):
        """
        Args:
            max_turns: 保留的最大对话轮数
        """
        self.max_turns = max_turns
        self.history: list[dict] = []
        self.entities: dict = {}  # 提取的实体缓存

    def add_message(self, role: str, content: str) -> None:
        """
        添加消息到对话历史

        Args:
            role: 消息角色（user/assistant/system）
            content: 消息内容
        """
        self.history.append({"role": role, "content": content})
        # 滑动窗口裁剪
        if len(self.history) > self.max_turns * 2:
            self.history = self.history[-(self.max_turns * 2):]

    def get_context(self, last_n: Optional[int] = None) -> list[dict]:
        """
        获取对话上下文

        Args:
            last_n: 获取最近N条消息（默认全部）

        Returns:
            对话消息列表
        """
        if last_n:
            return self.history[-last_n:]
        return self.history

    def extract_and_cache_entities(self, text: str) -> dict:
        """
        从文本中提取实体并缓存

        Args:
            text: 输入文本

        Returns:
            提取的实体字典
        """
        import re

        entities = {}

        # 提取客户ID
        cid_match = re.search(r"[Cc](\d{3,})", text)
        if cid_match:
            entities["customer_id"] = f"C{cid_match.group(1)}"

        # 提取企业名称
        company_match = re.search(
            r"([\u4e00-\u9fa5]{2,10}(?:有限公司|集团|科技|股份))", text
        )
        if company_match:
            entities["company"] = company_match.group(1)

        # 更新缓存（不覆盖已有值）
        for key, value in entities.items():
            if key not in self.entities:
                self.entities[key] = value

        return entities

    def get_relevant_context(self, current_input: str) -> str:
        """
        获取与当前输入相关的上下文摘要

        Args:
            current_input: 当前用户输入

        Returns:
            相关上下文的文本摘要
        """
        # 提取当前输入的实体
        current_entities = self.extract_and_cache_entities(current_input)

        # 收集相关历史
        relevant_parts = []
        if self.entities.get("customer_id"):
            relevant_parts.append(f"之前讨论的客户ID: {self.entities['customer_id']}")
        if self.entities.get("company"):
            relevant_parts.append(f"之前讨论的企业: {self.entities['company']}")

        # 最近一轮对话
        if len(self.history) >= 2:
            last_user = self.history[-2]["content"] if len(self.history) >= 2 else ""
            last_assistant = self.history[-1]["content"] if self.history else ""
            relevant_parts.append(f"上轮对话: Q={last_user[:50]} A={last_assistant[:50]}")

        return " | ".join(relevant_parts) if relevant_parts else ""

    def clear(self) -> None:
        """清空对话历史和实体缓存"""
        self.history = []
        self.entities = {}

    @property
    def turn_count(self) -> int:
        """当前对话轮数"""
        return len([m for m in self.history if m["role"] == "user"])
