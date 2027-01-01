"""
可插拔工具系统 — 内置4大风控工具

工具通过统一接口注册和调用，
新增工具只需实现ToolBase并注册到ToolRegistry。
"""

from typing import Any, Optional
import hashlib


class ToolBase:
    """工具基类 — 所有工具必须实现execute方法"""

    name: str = ""
    description: str = ""
    parameters: dict = {}  # JSON Schema格式

    def execute(self, params: dict) -> dict:
        """执行工具，返回结果字典"""
        raise NotImplementedError


class RiskAssessmentTool(ToolBase):
    """风险评估工具 — 基于客户信息生成风险评分和建议"""

    name = "risk_assessment"
    description = "评估客户信用风险，生成风险评分和等级"
    parameters = {
        "type": "object",
        "properties": {
            "customer_id": {"type": "string", "description": "客户ID"},
            "factors": {"type": "object", "description": "额外风险因子"},
        },
        "required": ["customer_id"],
    }

    def execute(self, params: dict) -> dict:
        customer_id = params.get("customer_id", "")
        # Legacy demo only: stable hash-derived dummy score, not credit risk
        score = (int(hashlib.sha256(customer_id.encode()).hexdigest()[:8], 16) % 40) + 50  # 50-90范围
        level = "低风险" if score >= 75 else "中风险" if score >= 60 else "高风险"
        recommendation = {
            "低风险": "可正常开展业务，建议定期复核",
            "中风险": "建议加强监控，关注经营变化",
            "高风险": "建议审慎评估，必要时启动预警流程",
        }

        return {
            "tool": self.name,
            "data": {
                "note": "Legacy synthetic demonstration only; no real credit score or decision",
                "customer_id": customer_id,
                "score": score,
                "level": level,
                "recommendation": recommendation[level],
            },
        }


class SentimentSearchTool(ToolBase):
    """舆情查询工具 — 搜索企业相关新闻和风险信号"""

    name = "sentiment_search"
    description = "搜索企业相关舆情，识别风险信号"
    parameters = {
        "type": "object",
        "properties": {
            "company": {"type": "string", "description": "企业名称"},
            "days": {"type": "integer", "description": "回溯天数", "default": 30},
        },
        "required": ["company"],
    }

    # Demo舆情数据
    DEMO_DATA = {
        "虚构设备甲": [
            {"title": "虚构设备甲模拟融资事件", "sentiment": "positive", "date": "2026-06-28"},
            {"title": "虚构设备甲模拟产品计划事件", "sentiment": "positive", "date": "2026-06-20"},
        ],
        "虚构软件乙": [
            {"title": "虚构软件乙模拟中标事件", "sentiment": "positive", "date": "2026-06-25"},
        ],
    }

    def execute(self, params: dict) -> dict:
        company = params.get("company", "")
        days = params.get("days", 30)

        # Demo: 查找预置数据
        results = []
        for name, items in self.DEMO_DATA.items():
            if name in company or company in name:
                results = items
                break

        return {
            "tool": self.name,
            "data": results,
            "meta": {"company": company, "lookback_days": days},
        }


class CustomerProfileTool(ToolBase):
    """客户画像工具 — 查询客户基本信息和经营数据"""

    name = "customer_profile"
    description = "查询客户基本信息、经营数据和风险标签"
    parameters = {
        "type": "object",
        "properties": {
            "customer_id": {"type": "string", "description": "客户ID"},
        },
        "required": ["customer_id"],
    }

    # Demo客户数据
    DEMO_PROFILES = {
        "C001": {
            "name": "虚构设备甲公司",
            "industry": "人工智能/机器人",
            "registered_capital": "5000万元",
            "established": "2023-05",
            "employees": "50-100人",
            "risk_tags": ["高增长", "融资活跃"],
        },
        "C002": {
            "name": "虚构软件乙公司",
            "industry": "金融IT/软件开发",
            "registered_capital": "1.2亿元",
            "established": "2008-03",
            "employees": "500-1000人",
            "risk_tags": ["经营稳定", "大客户依赖"],
        },
    }

    def execute(self, params: dict) -> dict:
        customer_id = params.get("customer_id", "")
        profile = self.DEMO_PROFILES.get(customer_id, {
            "name": f"客户{customer_id}",
            "industry": "未知",
            "registered_capital": "未知",
            "established": "未知",
            "employees": "未知",
            "risk_tags": [],
        })

        return {
            "tool": self.name,
            "data": profile,
        }


class FeatureComputeTool(ToolBase):
    """特征计算工具 — 调用特征工程工具包进行计算"""

    name = "feature_compute"
    description = "计算风控特征，支持WOE/IV、时序统计、RFM等"
    parameters = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "特征计算请求描述"},
            "feature_type": {
                "type": "string",
                "enum": ["woe_iv", "temporal", "rfm", "text"],
                "description": "特征类型",
            },
        },
        "required": ["query"],
    }

    def execute(self, params: dict) -> dict:
        query = params.get("query", "")
        feature_type = params.get("feature_type", "auto")

        # Demo: 返回示例特征结果
        result = {
            "tool": self.name,
            "data": {
                "query": query,
                "feature_type": feature_type,
                "computed_features": {
                    "woe_occupation_manager": 0.23,
                    "iv_total": 0.351,
                    "tx_amount_mean_3m": 15600.0,
                    "rfm_recency_days": 3,
                    "rfm_frequency": 12,
                },
                "note": "Demo数据 — 生产环境对接feature_engineering工具包",
            },
        }
        return result


class ToolRegistry:
    """工具注册表 — 管理所有可用工具"""

    def __init__(self):
        self._tools: dict[str, ToolBase] = {}
        # 注册内置工具
        self.register(RiskAssessmentTool())
        self.register(SentimentSearchTool())
        self.register(CustomerProfileTool())
        self.register(FeatureComputeTool())

    def register(self, tool: ToolBase) -> None:
        """注册工具"""
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[ToolBase]:
        """获取工具"""
        return self._tools.get(name)

    def list_tools(self) -> list[dict]:
        """列出所有可用工具"""
        return [
            {"name": t.name, "description": t.description, "parameters": t.parameters}
            for t in self._tools.values()
        ]

    def execute(self, name: str, params: dict) -> dict:
        """按名称执行工具"""
        tool = self.get(name)
        if not tool:
            return {"error": f"Tool not found: {name}"}
        return tool.execute(params)
