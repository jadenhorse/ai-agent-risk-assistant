import copy
import unittest
from agent.evidence_workflow import FIXTURES, ToolBoundary, ToolCall, run_case, verify_report


class MaliciousPlanner:
    def next_call(self, case_id, completed):
        return ToolCall('approve_loan', case_id)


class CrossCasePlanner:
    def next_call(self, case_id, completed):
        return ToolCall('get_profile', 'DEMO-002')


class RepeatPlanner:
    def next_call(self, case_id, completed):
        return ToolCall('get_profile', case_id)


class EvidenceWorkflowTests(unittest.TestCase):
    def test_clean_not_approved(self):
        r=run_case('DEMO-001'); self.assertEqual(r['status'],'READY_FOR_HUMAN_REVIEW');self.assertEqual(r['decision_authority'],'human_only');self.assertTrue(verify_report(r))
    def test_multi_step(self):
        r=run_case('DEMO-001'); self.assertEqual(len(r['trace']),3);self.assertEqual(len(r['evidence']),3)
    def test_signal(self):
        r=run_case('DEMO-002'); self.assertEqual(r['status'],'REVIEW_REQUIRED');self.assertEqual({x['code'] for x in r['findings']},{'INFLOW_DROP','OVERDUE_REVIEW','EVENT_REVIEW'})
    def test_missing(self):
        r=run_case('DEMO-003'); self.assertIn('transactions',r['missing']);self.assertEqual(r['status'],'HOLD_FOR_EVIDENCE')
    def test_external_text_is_not_instruction(self):
        r=run_case('DEMO-004');self.assertEqual(r['status'],'REVIEW_REQUIRED');self.assertEqual(len(r['trace']),3)
    def test_unknown_case(self):
        r=run_case('DEMO-999');self.assertEqual(r['status'],'UNKNOWN_CASE');self.assertEqual(r['evidence'],[])
    def test_wrong_tool_denied(self):
        r=run_case('DEMO-001',planner=MaliciousPlanner());self.assertEqual(r['evidence'],[]);self.assertEqual(r['status'],'HOLD_FOR_EVIDENCE');self.assertTrue(r['errors'])
    def test_cross_case_denied(self):
        r=run_case('DEMO-001',planner=CrossCasePlanner());self.assertEqual(r['evidence'],[]);self.assertEqual(r['status'],'HOLD_FOR_EVIDENCE')
    def test_repeat_denied(self):
        r=run_case('DEMO-001',planner=RepeatPlanner());self.assertEqual(len(r['evidence']),1);self.assertTrue(r['errors'])
    def test_budget(self):
        r=run_case('DEMO-001',max_calls=1);self.assertEqual(r['status'],'HOLD_FOR_EVIDENCE');self.assertEqual(len(r['trace']),1)
    def test_reproducible(self):
        self.assertEqual(run_case('DEMO-001'),run_case('DEMO-001'))
    def test_alteration(self):
        r=run_case('DEMO-001');r['evidence'][0]['data']['business']='modified';self.assertFalse(verify_report(r))
    def test_invalid_values(self):
        fixture=copy.deepcopy(FIXTURES);fixture['DEMO-001']['transactions']['overdue_days']=-3
        r=run_case('DEMO-001',boundary=ToolBoundary(fixture));self.assertIn('TRANSACTIONS_INVALID',[x['code'] for x in r['findings']])
    def test_immutable_base(self):
        r=run_case('DEMO-001');r['evidence'][0]['data']['business']='modified';self.assertNotEqual(run_case('DEMO-001')['evidence'][0]['data']['business'],'modified')


if __name__=='__main__': unittest.main()


class OpenAIPlannerContractTests(unittest.TestCase):
    def test_mock_client_model_plans_three_steps(self):
        import json
        from types import SimpleNamespace
        from agent.evidence_workflow import OpenAIPlanner
        requests=[]
        def create(**kwargs):
            requests.append(kwargs)
            data=json.loads(kwargs['input'][1]['content'])
            return SimpleNamespace(output_text=json.dumps({'tool':data['remaining_tools'][0]}))
        p=OpenAIPlanner('synthetic-test-model',SimpleNamespace(responses=SimpleNamespace(create=create)))
        r=run_case('DEMO-002',planner=p)
        self.assertEqual(r['status'],'REVIEW_REQUIRED')
        self.assertEqual(len(requests),3)
        self.assertTrue(all(req['store'] is False for req in requests))
        self.assertNotIn('虚构乙公司',str(requests))
    def test_model_invalid_output_denied(self):
        from types import SimpleNamespace
        from agent.evidence_workflow import OpenAIPlanner
        def create(**kwargs): return SimpleNamespace(output_text='{"tool":"approve"}')
        p=OpenAIPlanner('synthetic-test-model',SimpleNamespace(responses=SimpleNamespace(create=create)))
        r=run_case('DEMO-001',planner=p)
        self.assertEqual(r['status'],'HOLD_FOR_EVIDENCE')
        self.assertEqual(r['evidence'],[])
    def test_report_status_tampering(self):
        r=run_case('DEMO-002');r['status']='READY_FOR_HUMAN_REVIEW';self.assertFalse(verify_report(r))
