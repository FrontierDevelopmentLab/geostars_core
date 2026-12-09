---
name: example-geospatial-skill
description: >-
  Template skill demonstrating the agentskills.io structure with Docker-encapsulated
  script execution. Replace this name, description, and instructions before installing.
compatibility: Requires Docker on the host machine.
metadata:
  version: "0.1.0"
---

# Example Geospatial Skill

Replace this document with step-by-step instructions for the agent.

## Running Commands

Invoke the installed container-backed command wrapper from the skill directory:

```bash
./scripts/run --help
```

All code executes inside the skill's locally built Docker container with the current working directory mounted at `/workspace`.

## References

Place detailed schemas or domain documentation under `references/` and link to them here so the agent loads them only when needed.
