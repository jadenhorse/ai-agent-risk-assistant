"""
AI Agent Risk Assistant — 金融风控AI助手

基于ReAct推理框架的智能风控Agent，
集成多工具调用能力，实现风险评估、舆情监控、客户画像的对话式交互。

Author: Ma Zhibin (马志斌)
Background: Applied Statistics MS, Financial Risk Control Data PM
"""

from .core import ReactEngine
from .tools import ToolRegistry, RiskAssessmentTool, SentimentSearchTool, CustomerProfileTool, FeatureComputeTool
from .guardrails import Guardrails
from .conversation import ConversationManager

__all__ = [
    "ReactEngine",
    "ToolRegistry",
    "RiskAssessmentTool",
    "SentimentSearchTool",
    "CustomerProfileTool",
    "FeatureComputeTool",
    "Guardrails",
    "ConversationManager",
]
