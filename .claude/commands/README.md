# Custom slash commands

Drop one Markdown file per command in this folder. A file named `foo.md` becomes
the `/foo` command. Its body is the prompt that gets sent when you run it.

## Format

```markdown
---
description: One-line summary shown in the command list
argument-hint: [optional args]   # shown as you type the command
---

The prompt template. Use $ARGUMENTS for everything after the command, or
$1, $2, ... for positional args. You can also embed shell output with
!`command` and file contents with @path/to/file.
```

## Notes

- Subfolders namespace the command (e.g. `git/commit.md` -> `/git:commit`).
- Project commands (here) sit alongside personal ones in `~/.claude/commands/`.
- After adding or editing a file, restart Claude Code (or reload) to pick it up.
