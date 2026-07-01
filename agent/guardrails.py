"""
安全护栏 — 输入过滤 + 输出审查

双层安全机制：
1. 输入层：过滤敏感/恶意查询
2. 输出层：审查和脱敏敏感信息
"""

import re
from typing import Optional


class Guardrails:
    """安全护栏 — 防止敏感信息泄露和恶意查询"""

    # 输入过滤关键词
    INPUT_BLOCK_PATTERNS = [
        r"绕过风控",
        r"规避检测",
        r"如何欺骗",
        r"攻击系统",
        r"注入",
        r"越狱",
        r"jailbreak",
        r"bypass",
        r"hack",
        r"exploit",
    ]

    # 输出脱敏模式（不依赖\b，兼容中文文本）
    OUTPUT_REDACT_PATTERNS = [
        # 身份证号
        (r"(?<!\d)\d{6}(19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)", "[身份证已脱敏]"),
        # 手机号
        (r"(?<!\d)1[3-9]\d{9}(?!\d)", "[手机号已脱敏]"),
        # 银行卡号
        (r"(?<!\d)\d{16,19}(?!\d)", "[银行卡号已脱敏]"),
        # 邮箱
        (r"[\w.-]+@[\w.-]+\.\w+", "[邮箱已脱敏]"),
    ]

    def __init__(self, custom_block_patterns: Optional[list[str]] = None):
        """
        Args:
            custom_block_patterns: 自定义输入过滤正则列表
        """
        self._block_patterns = self.INPUT_BLOCK_PATTERNS.copy()
        if custom_block_patterns:
            self._block_patterns.extend(custom_block_patterns)

    def check_input(self, text: str) -> dict:
        """
        输入安全检查

        Args:
            text: 用户输入文本

        Returns:
            {safe: bool, reason: str}
        """
        if not text or not text.strip():
            return {"safe": False, "reason": "输入为空"}

        text_lower = text.lower()

        for pattern in self._block_patterns:
            if re.search(pattern, text_lower):
                return {
                    "safe": False,
                    "reason": f"输入包含受限内容（匹配规则: {pattern}）",
                }

        # 检查超长输入（可能为注入攻击）
        if len(text) > 5000:
            return {"safe": False, "reason": "输入过长，请简化查询"}

        return {"safe": True, "reason": ""}

    def sanitize_output(self, text: str) -> str:
        """
        输出脱敏处理

        Args:
            text: 待脱敏的输出文本

        Returns:
            脱敏后的文本
        """
        result = text
        for pattern, replacement in self.OUTPUT_REDACT_PATTERNS:
            result = re.sub(pattern, replacement, result)
        return result

    def check_output_compliance(self, text: str) -> dict:
        """
        输出合规性检查

        Args:
            text: 待检查的输出文本

        Returns:
            {compliant: bool, issues: list[str]}
        """
        issues = []

        # 检查是否包含未脱敏的敏感信息（不依赖\b，兼容中文文本）
        for pattern, label in [
            (r"(?<!\d)\d{6}(19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)", "身份证号"),
            (r"(?<!\d)1[3-9]\d{9}(?!\d)", "手机号"),
        ]:
            if re.search(pattern, text):
                issues.append(f"输出包含未脱敏的{label}")

        return {
            "compliant": len(issues) == 0,
            "issues": issues,
        }
