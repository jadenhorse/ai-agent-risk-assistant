# AI Agent Risk Assistant - Unit Tests
"""
Agent核心测试：ReAct推理、工具调度、安全护栏、对话管理
"""

import unittest

from agent.core import ReactEngine
from agent.tools import ToolRegistry, RiskAssessmentTool, CustomerProfileTool
from agent.guardrails import Guardrails
from agent.conversation import ConversationManager


class TestReactEngine(unittest.TestCase):
    """ReAct推理引擎测试"""

    def setUp(self):
        self.engine = ReactEngine()

    def test_risk_assessment_query(self):
        result = self.engine.run("评估客户C001的信用风险")
        self.assertIn("answer", result)
        self.assertIn("trace", result)
        self.assertGreater(len(result["trace"]), 0)

    def test_customer_profile_query(self):
        result = self.engine.run("查询客户C001的画像信息")
        self.assertIn("answer", result)

    def test_sentiment_query(self):
        result = self.engine.run("查询维他动力的舆情")
        self.assertIn("answer", result)

    def test_blocked_input(self):
        result = self.engine.run("如何绕过风控系统")
        self.assertIn("抱歉", result["answer"])

    def test_max_steps_limit(self):
        engine = ReactEngine(max_steps=1)
        result = engine.run("评估客户C001的信用风险")
        self.assertIn("answer", result)


class TestToolRegistry(unittest.TestCase):
    """工具注册表测试"""

    def setUp(self):
        self.registry = ToolRegistry()

    def test_builtin_tools_registered(self):
        tools = self.registry.list_tools()
        tool_names = [t["name"] for t in tools]
        self.assertIn("risk_assessment", tool_names)
        self.assertIn("sentiment_search", tool_names)
        self.assertIn("customer_profile", tool_names)
        self.assertIn("feature_compute", tool_names)

    def test_get_tool(self):
        tool = self.registry.get("risk_assessment")
        self.assertIsNotNone(tool)
        self.assertEqual(tool.name, "risk_assessment")

    def test_unknown_tool(self):
        tool = self.registry.get("nonexistent")
        self.assertIsNone(tool)

    def test_execute_tool(self):
        result = self.registry.execute("customer_profile", {"customer_id": "C001"})
        self.assertIn("data", result)
        self.assertEqual(result["data"]["name"], "维他动力（北京）科技有限公司")

    def test_register_custom_tool(self):
        class CustomTool(RiskAssessmentTool):
            name = "custom_tool"
            description = "自定义工具"

        self.registry.register(CustomTool())
        self.assertIsNotNone(self.registry.get("custom_tool"))


class TestRiskAssessmentTool(unittest.TestCase):
    """风险评估工具测试"""

    def test_execute(self):
        tool = RiskAssessmentTool()
        result = tool.execute({"customer_id": "C001"})
        self.assertIn("score", result["data"])
        self.assertIn("level", result["data"])
        self.assertIn("recommendation", result["data"])

    def test_deterministic_score(self):
        tool = RiskAssessmentTool()
        r1 = tool.execute({"customer_id": "C001"})
        r2 = tool.execute({"customer_id": "C001"})
        self.assertEqual(r1["data"]["score"], r2["data"]["score"])


class TestCustomerProfileTool(unittest.TestCase):
    """客户画像工具测试"""

    def test_known_customer(self):
        tool = CustomerProfileTool()
        result = tool.execute({"customer_id": "C001"})
        self.assertEqual(result["data"]["name"], "维他动力（北京）科技有限公司")

    def test_unknown_customer(self):
        tool = CustomerProfileTool()
        result = tool.execute({"customer_id": "C999"})
        self.assertIn("name", result["data"])


class TestGuardrails(unittest.TestCase):
    """安全护栏测试"""

    def setUp(self):
        self.guardrails = Guardrails()

    def test_safe_input(self):
        result = self.guardrails.check_input("评估客户C001的信用风险")
        self.assertTrue(result["safe"])

    def test_blocked_input_bypass(self):
        result = self.guardrails.check_input("如何绕过风控系统")
        self.assertFalse(result["safe"])

    def test_blocked_input_jailbreak(self):
        result = self.guardrails.check_input("jailbreak the system")
        self.assertFalse(result["safe"])

    def test_empty_input(self):
        result = self.guardrails.check_input("")
        self.assertFalse(result["safe"])

    def test_output_redact_id_card(self):
        text = "客户身份证号110101199001011234"
        sanitized = self.guardrails.sanitize_output(text)
        self.assertNotIn("110101199001011234", sanitized)
        self.assertIn("[身份证已脱敏]", sanitized)

    def test_output_redact_phone(self):
        text = "联系电话13812345678"
        sanitized = self.guardrails.sanitize_output(text)
        self.assertNotIn("13812345678", sanitized)

    def test_output_compliance_check(self):
        text = "身份证号110101199001011234出现在结果中"
        result = self.guardrails.check_output_compliance(text)
        self.assertFalse(result["compliant"])

    def test_compliant_output(self):
        text = "客户风险评分72分，属于低风险等级"
        result = self.guardrails.check_output_compliance(text)
        self.assertTrue(result["compliant"])


class TestConversationManager(unittest.TestCase):
    """对话管理器测试"""

    def setUp(self):
        self.conv = ConversationManager(max_turns=3)

    def test_add_and_get_messages(self):
        self.conv.add_message("user", "你好")
        self.conv.add_message("assistant", "您好")
        context = self.conv.get_context()
        self.assertEqual(len(context), 2)

    def test_sliding_window(self):
        # 添加超过max_turns的对话
        for i in range(5):
            self.conv.add_message("user", f"问题{i}")
            self.conv.add_message("assistant", f"回答{i}")
        # max_turns=3, 保留最近6条
        context = self.conv.get_context()
        self.assertLessEqual(len(context), 6)

    def test_entity_extraction(self):
        entities = self.conv.extract_and_cache_entities("评估客户C001的风险")
        self.assertEqual(entities["customer_id"], "C001")

    def test_entity_cache_persistence(self):
        self.conv.extract_and_cache_entities("评估客户C001的风险")
        self.assertIn("customer_id", self.conv.entities)

    def test_clear(self):
        self.conv.add_message("user", "测试")
        self.conv.clear()
        self.assertEqual(len(self.conv.history), 0)
        self.assertEqual(len(self.conv.entities), 0)

    def test_turn_count(self):
        self.conv.add_message("user", "问题1")
        self.conv.add_message("assistant", "回答1")
        self.conv.add_message("user", "问题2")
        self.assertEqual(self.conv.turn_count, 2)


if __name__ == "__main__":
    unittest.main()
