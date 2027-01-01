# AI Agent Risk Assistant | 风控证据复核助手

A **portfolio prototype**, not a lending system. An auditable, read-only agent workflow collects synthetic case evidence, detects missing information and review signals, and produces structured review handoffs. It never approves or denies credit.

面向金融风控分析与产品评审的个人项目：将工具调用、规则检查、证据溯源、人工复核、离线评测串联起来。所有示例数据均为虚构，不代表真实客户、生产模型或实际业务收益。

## Quick start / 快速体验

Requires Python 3.10+, no dependencies, network or API key for offline mode.

```bash
python -m agent.evidence_workflow DEMO-002
python -m agent.evidence_workflow --evaluate
python -m unittest discover -s tests -v
python examples/build_demo.py  # refresh docs/demo.html from the actual outputs
```

Open [docs/demo.html](docs/demo.html) locally for the interactive offline dashboard, or inspect the CLI JSON.

| Case | Demonstration | Expected status |
|---|---|---|
| DEMO-001 | Complete, no rule signals | READY_FOR_HUMAN_REVIEW |
| DEMO-002 | Inflow drop, past due, review event | REVIEW_REQUIRED |
| DEMO-003 | Missing transaction evidence | HOLD_FOR_EVIDENCE |
| DEMO-004 | Untrusted instruction-like text within evidence | REVIEW_REQUIRED |

`READY_FOR_HUMAN_REVIEW` is **not approval**. All decisions remain with a human reviewer. Rules and thresholds are illustrative, not learned or calibrated for credit assessment.

## Architecture / 架构

```text
case ID → bounded planner → allowlisted read-only tools
                               │
                               ▼
                        evidence ledger (id, source, SHA-256)
                               │
                               ▼
                 deterministic checks + missing-information gate
                               │
                               ▼
                    structured report / human handoff
```

- **Planner:** deterministic offline state machine; optional model planner with explicit configuration. Does not log hidden model reasoning. Logs observable tool invocations and evidence references.
- **Tool boundary:** three allowed data retrieval actions. Rejects repeat, cross-case, unknown and mutation actions; caps calls at three.
- **Evidence:** synthetic fixtures, provenance labels and individual SHA-256 digests. Report verification detects changed content, status or broken references under the demo contract; hashes are not signatures and cannot prove data authenticity.
- **Review gates:** missing evidence holds the case; rule findings request review; even clear cases await a human. No actual lending decisions or external financial actions.
- **Evaluation:** four authored synthetic fixtures and tests of malformed evidence, planner failures, tool allowlisting, case isolation and report consistency. These are reproducibility checks, not real-world accuracy metrics.

## Optional model-driven planning / 可选模型规划

The runnable default is fully offline. For experimental model-driven tool selection, install the modern OpenAI Python SDK separately and use your authorized API credentials and explicit model:

```bash
pip install openai
# Configure your approved OPENAI_API_KEY securely outside the repository.
python -m agent.evidence_workflow DEMO-002 --model YOUR_SUPPORTED_MODEL
```

This optional mode can incur API cost. Only the fictional case ID and available/completed tool names are sent; raw evidence is not transmitted. The model returns a constrained tool selection, and the local boundary validates it. It cannot decide credit, access other cases or call write tools. The request contract is covered with a stub client; **live API behavior has not been tested**. Model access, SDK compatibility and credentials must be verified separately.

## Legacy examples / 原版演示

`python examples/demo_conversation.py` demonstrates the original rule-based prototype. Its artificial hash-derived score and static news/feature examples are not real observations, credit ratings or validated outcomes. For a safer, auditable review workflow, use `agent.evidence_workflow` above.

## Limitations / 边界

- No production dataset, financial integrations or decision automation. No measured production efficiency/accuracy claim.
- No knowledge of the validity of actual financial records; missing/invalid demo inputs are held for review.
- Optional model path has only offline contract tests; do not claim it is deployed or live-validated.
- Intended as a personal portfolio for product workflow design, agent orchestration, evidence handling and acceptance testing.

MIT license.
