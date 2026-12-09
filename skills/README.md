# Skills (`skills/`)

Place [Agent Skills](https://agentskills.io/)-compliant, Docker-encapsulated skills in subdirectories of this folder.

## Directory Convention

Each skill lives in `skills/<skill-name>/`, where `<skill-name>` matches the `name` field in `SKILL.md` (`^[a-z0-9]+(-[a-z0-9]+)*$`, max 64 chars):

```text
skills/<skill-name>/
├── SKILL.md            # Required: agentskills.io YAML frontmatter + Markdown instructions
├── container.toml      # Required: Docker image, mounts, env passthrough, and [commands]
├── Dockerfile          # Optional: extends geostars-core:base with skill-specific deps/code
├── src/                # Optional: Python code baked into the skill container image
├── references/         # Optional: agentskills.io reference docs copied during install
└── assets/             # Optional: agentskills.io static assets copied during install
```

## Quick Start

1. Copy `templates/skill/` to `skills/<your-skill-name>/`.
2. Update `SKILL.md` frontmatter (`name`, `description`, optional `compatibility`, `license`, `metadata`, `allowed-tools`) and instructions.
3. Update `container.toml` with the image tag, any host env vars (`passthrough`), mounts, and `[commands]` entries.
4. Run `./scripts/install.sh` (and select your coding agent and global/local scope, or pass `--agent ... --scope ...`) to validate `SKILL.md`, build the container locally, and install the skill with container-executing `scripts/<cmd>` wrappers.
