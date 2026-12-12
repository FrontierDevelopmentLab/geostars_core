# `geostars-citations` MCP Server

Local containerized `stdio` MCP server (`network = "bridge"`) providing provenance verification
and claim-to-source entailment auditing for non-code Earth Observation answers:

- **Citation Verification (`CIT-00..04`)**: `verify_citations(answer_text, sources=None, verify_online=True)`
  — extracts DOIs, arXiv IDs, URLs, and author-year citations; verifies DOIs via keyless CrossRef /
  OpenAlex, arXiv via Atom XML, and URLs via HTTP (with `--offline` / `verify_online=False` fallback).
- **Claim-to-Source Entailment (`ENT-00..04`)**: `prepare_entailment(...)` and `evaluate_entailment(...)`
  — host-agent review rubric and canonical evaluator verifying claim support, scope faithfulness,
  and misattribution/fabrication checks.
