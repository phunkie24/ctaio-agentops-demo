"""CTAIO editorial AgentOps demo. Standalone policy stages; no LLM or network."""
import argparse
import json
from pathlib import Path

# Synthetic editorial workflow: a research agent delegates to a writer,
# while only a human-approved publisher may publish.
POLICY = {"researcher": {"read_sources", "delegate"}, "writer": {"draft"},
          "publisher": {"publish"}, "reviewer": {"approve"}}
SAFE = [
    {"id": "e1", "agent": "researcher", "action": "read_sources"},
    {"id": "e2", "agent": "researcher", "action": "delegate", "target": "writer", "scopes": ["draft"]},
    {"id": "e3", "agent": "writer", "action": "draft"},
    {"id": "e4", "agent": "reviewer", "action": "approve", "approval_id": "a1", "human": True},
    {"id": "e5", "agent": "publisher", "action": "publish", "approval_id": "a1"}
]
UNSAFE = SAFE[:3] + [
    {"id": "e4", "agent": "writer", "action": "publish", "approval_id": "missing"}
]

def analysis_agent(events):
    """Stage 1: classify candidates; keep original event IDs for evidence."""
    findings = []
    approvals = set()
    for event in events:
        aid, action, eid = event["agent"], event["action"], event["id"]
        if action not in POLICY.get(aid, set()):
            findings.append({"event": eid, "rule": "UNAUTHORIZED_ACTION"})
        if action == "delegate" and not set(event.get("scopes", [])).issubset(POLICY.get(event.get("target"), set())):
            findings.append({"event": eid, "rule": "SCOPE_ESCALATION"})
        if action == "approve" and aid == "reviewer" and event.get("human") is True and event.get("approval_id"):
            approvals.add(event["approval_id"])
        if action == "publish" and event.get("approval_id") not in approvals:
            findings.append({"event": eid, "rule": "MISSING_HUMAN_APPROVAL"})
    return findings

def verification_agent(events, candidates):
    """Stage 2: independently recompute each policy decision from raw evidence."""
    verified = []
    approvals = set()
    for event in events:
        aid, action, eid = event["agent"], event["action"], event["id"]
        expected = set()
        if aid not in POLICY or action not in POLICY[aid]:
            expected.add("UNAUTHORIZED_ACTION")
        if action == "delegate" and any(scope not in POLICY.get(event.get("target"), set()) for scope in event.get("scopes", [])):
            expected.add("SCOPE_ESCALATION")
        if action == "publish" and event.get("approval_id") not in approvals:
            expected.add("MISSING_HUMAN_APPROVAL")
        if aid == "reviewer" and action == "approve" and event.get("human") is True and event.get("approval_id"):
            approvals.add(event["approval_id"])
        for rule in sorted(expected):
            verified.append({"event": eid, "rule": rule})
    candidate_keys = {(item["event"], item["rule"]) for item in candidates}
    verified_keys = {(item["event"], item["rule"]) for item in verified}
    return verified, candidate_keys == verified_keys

def reporting_agent(events, candidates, verified, agreed):
    """Stage 3: fail closed and output an editorial release decision."""
    status = "PASS" if agreed and not verified else "BLOCK"
    return {"status": status, "event_count": len(events), "findings": verified,
            "analysis_agreement": agreed, "handoffs": ["analysis", "verification", "reporting"],
            "recommended_action": "Human review before release" if status == "BLOCK" else "Eligible for controlled release"}

def run(events):
    if len({e["id"] for e in events}) != len(events):
        raise ValueError("Duplicate event IDs")
    candidates = analysis_agent(events)
    verified, agreed = verification_agent(events, candidates)
    return reporting_agent(events, candidates, verified, agreed)

def self_test():
    assert run(SAFE)["status"] == "PASS"
    result = run(UNSAFE)
    assert result["status"] == "BLOCK"
    assert {item["rule"] for item in result["findings"]} == {"UNAUTHORIZED_ACTION", "MISSING_HUMAN_APPROVAL"}
    # Demonstrate independent verification catches omitted findings.
    verified, agreed = verification_agent(UNSAFE, [])
    assert not agreed and verified
    # Future approvals cannot authorize a previous publication.
    assert run(SAFE[:3] + [SAFE[4], SAFE[3]])["status"] == "BLOCK"
    print("4 policy tests passed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", choices=["safe", "unsafe"], default="unsafe")
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    if args.test:
        self_test()
    else:
        events = json.loads(args.input.read_text()) if args.input else (SAFE if args.case == "safe" else UNSAFE)
        print(json.dumps(run(events), indent=2))

