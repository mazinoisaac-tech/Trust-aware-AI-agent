# Trust-Aware AI Agent — Enterprise Upgrade

## Added capabilities
- Enterprise-style AI governance dashboard.
- Animated request-processing workflow showing LLM interpretation, verification, risk assessment and trust decision stages.
- Hybrid Trust Assessment layer combining confidence, verification, risk and lightweight behavioral anomaly signals.
- Explainable decision reports showing why a request was escalated or executed.
- Human Oversight Center with approve, reject, modify and request-clarification controls.
- Expanded sensitive/suspicious email analysis and security-event history.
- Trust score from 0–100 for each governed decision.
- Expanded audit records including parser used, trust score and anomaly signals.
- Safer `ast.literal_eval` parsing in place of `eval` for stored structured fields.

## Trust pipeline
User request → LLM Parser → Self-Verification → Confidence → Risk & Anomaly Assessment → Trust Score → Trust Decision Engine → AI / Human / Clarification → Tool Execution → Audit Log.

## Running
1. Activate the existing Python virtual environment.
2. Install the project's dependencies as already configured.
3. Make sure Ollama is running with the configured Qwen 2.5 model.
4. If using Gmail, re-authorize after the Gmail scope change because both `gmail.send` and `gmail.readonly` are required.
5. Run `python app.py` and open the local Flask address.

## Note
The anomaly layer is intentionally lightweight and transparent. It is not a trained machine-learning fraud model. It provides a baseline behavioral signal that can be replaced later with a learned anomaly model.
