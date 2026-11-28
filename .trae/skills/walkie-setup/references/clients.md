# Native clients

One portable skill source is installed into each client's documented discovery
directory. Walkie does not modify account, provider, model, permission, hook,
`CLAUDE.md`, `AGENTS.md`, or `GEMINI.md` configuration.

| Client | Project target | User target | Invocation |
|---|---|---|---|
| Codex | `.agents/skills` | `~/.agents/skills` | `$walkie-setup` |
| Claude Code | `.claude/skills` | `~/.claude/skills` | `/walkie-setup` |
| Kimi Code | `.agents/skills` | `~/.agents/skills` | `/skill:walkie-setup` |
| OpenCode | `.opencode/skills` | `~/.config/opencode/skills` | `@walkie-setup` |
| Gemini CLI | `.agents/skills` | `~/.agents/skills` | Ask to activate `walkie-setup` |

Codex, Kimi and Gemini share the documented interoperable path. Selecting more
than one writes each shared file once. OpenCode also reads compatibility paths;
the adapter uses its native directory. Native permissions and duplicate-skill
precedence still apply. Check the installed client's skill list after setup.

Use repeated `--agent` options, for example:

```bash
python3 scripts/setup.py plan --project /absolute/project \
  --agent codex --agent claude --agent kimi --agent opencode --agent gemini \
  --skill-scope user --output /absolute/plan.json
```

If no dedicated Codex application is present, or the user only wants native
skills, add `--skills-only`. This installs skills without configuring Voxt.
It does not infer a CLI session from a foreground terminal or change ordinary
terminal dictation. Dedicated Codex app binding remains the only automated Voxt
scene adapter; other clients use Voxt's ordinary input path.

Sources checked for this adapter:

- [Codex skills](https://developers.openai.com/codex/skills)
- [Claude Code skill locations](https://code.claude.com/docs/en/skills#where-skills-live)
- [Kimi Code Agent Skills](https://github.com/MoonshotAI/kimi-code/blob/main/docs/en/customization/skills.md)
- [OpenCode skills](https://opencode.ai/docs/skills/)
- [Gemini CLI skills](https://geminicli.com/docs/cli/skills/)
