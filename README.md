# CTAIO Editorial AgentOps Guard
A task-specific, AI-assisted proof of concept for CTAIO's newsletter publishing workflow. It illustrates the delegation-audit approach behind Funke Yusuf's existing Apify Agent Delegation & Permission Auditor without exposing the commercial implementation.

## Run
Requires Python 3.10+; no dependencies, keys, or network.
```sh
python agentops.py --test
python agentops.py --case unsafe
python agentops.py --case safe
```

## Chain
1. Analysis stage inspects synthetic editorial execution traces and proposes policy violations.
2. Independent verification stage recomputes findings from the source events; missing findings fail the agreement check.
3. Reporting stage outputs a release decision and actionable evidence, blocking unauthorized publication.

These are deterministic policy-processing agents, not live LLM agents. The fixture simulates an editorial workflow rather than accessing CTAIO data or deploying to its platform. The safe fixture contains a human approval event; the unsafe fixture deliberately attempts publication by a writer without approval. No publication or external API action occurs.

## Design judgement
The release gate is independent of the analyzing agent's self-reported success. In production, identity and human approval must come from authenticated, immutable events rather than trusting the fixture's fields. The tests include an omitted-finding regression and a future-approval ordering regression.

Existing related product: https://apify.com/phunkie/agent-delegation-permission-auditor

Before submitting the assessment, review the implementation, run the tests, and add your own decision about an editorial policy or failure case. This project is a new illustrative demo, prepared with AI assistance, not a copy of the existing commercial Actor.

