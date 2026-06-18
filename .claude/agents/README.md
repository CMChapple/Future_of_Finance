# Custom subagents

Drop one Markdown file per agent in this folder. Each file is a subagent that
Claude Code can dispatch via the Agent tool. Filename (minus `.md`) is ignored;
the `name:` in the frontmatter is what's used.

## Format

```markdown
---
name: my-agent                 # how you invoke/reference it
description: Use this agent when ...   # tells Claude WHEN to pick it
tools: Read, Grep, Glob, Bash  # optional — omit to inherit ALL tools
model: sonnet                  # optional — sonnet | opus | haiku | inherit
---

The system prompt for the agent goes here. Describe its role, how it should
work, what to return, and any constraints.
```

- `name` and `description` are required. A precise `description` (with "use
  PROACTIVELY when..." style guidance) makes the agent get picked correctly.
- `tools` is a comma-separated allowlist. Omit it to give the agent every tool.
- `model` is optional; omit to inherit the session model.

## Notes

- Project agents (here) override personal agents of the same name in
  `~/.claude/agents/`.
- After adding or editing a file, restart Claude Code (or reload) so it's
  picked up.
