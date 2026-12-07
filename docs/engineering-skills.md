# Engineering skill provenance and usage

Machine-readable paths, versions/commit identities and skill SHA-256 hashes are
in [engineering-skills.json](engineering-skills.json). No remote install script
was executed; no project dependency was added for these tools.

| Skill | Installation and official source | Use and concrete contribution | Compatibility |
|---|---|---|---|
| Superpowers | Reviewed skill files copied into user-level Codex skills from [obra/superpowers](https://github.com/obra/superpowers), v7.0.2, commit `22f0b463e7a5e579904dd6211a520321035526f7` | writing-plans produced the checked-in M1–M3 plan; systematic-debugging traced Make/shell status behavior; test-driven-development produced observed failing regressions before fixes; verification-before-completion requires fresh evidence; requesting-code-review produced a fresh independent review | Upstream now recommends the Codex plugin marketplace. Native plugin discovery found it available but uninstalled. This session uses inspected skill files directly; marketplace hooks/plugin registration are not claimed. New skill discovery applies on subsequent turns. User authorization to implement overrides the skill's optional separate plan approval handoff. |
| Ponytail | Already installed plugin cache v5.3.3; [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail), local skill hash recorded | Kept driver/ABI unchanged; reused the guest suite and standard library, shared protocol validation, and deferred new operations and sanitizer work | No plugin reinstall or telemetry hook execution was needed. |
| Graphify | Already installed CLI 0.9.92 and Codex skill; [safishamsi/graphify](https://github.com/safishamsi/graphify), local skill hash recorded | Ran `graphify update . --no-cluster` (200 nodes, 298 edges) and queried submission/worker/release/queue/test relationships; source inspection confirmed ownership before confining changes to harness and CI | Extractor fell back to sequential processing under sandbox restrictions. UAPI header and extractor script yielded no symbols, so inspected them directly. No claim that the installed skill matches current upstream HEAD. Generated graph stays ignored. |
| Napkin | Official [blader/napkin](https://github.com/blader/napkin) Codex installation is a user-level skill clone; inspected checkout installed at commit `27fa60a895de4383b26a539136bc983155cb979c`, skill v6.0.0 | Maintained `.claude/napkin.md`: separate evidence gates, GNU make exit semantics, matching guest files, sandbox authentication diagnosis, and stale inherited initramfs correction | Despite the `.claude` runbook path, upstream explicitly supports Codex. Read/applied directly this session. |
| OpenAI security-best-practices | Reviewed official [openai/skills](https://github.com/openai/skills) skill copied into user-level Codex skills at commit `49f948faa9258a0c61caceaf225e179651397431` | Applied its language/scope discovery and boundary-validation guidance to Python log parsing and exclusive artifact creation; supplemented by independent kernel, shell and CI source review | Supports Python, JS/TS and Go. Bundled Python references target web frameworks; there is no matching CLI, kernel-C, shell or CI-specific reference. Those checks are manual source review, not claimed skill coverage. |

The optional OpenAI security-threat-model skill was installed from the same
pinned repository but not invoked: the task requests security review, not a
standalone threat model. No usage claim is made for it.

Local ShellCheck 0.11.0 and Actionlint 1.7.12 were downloaded from their official
GitHub releases into `/tmp`, checked against the GitHub-published asset SHA-256,
and used for shell/workflow checks. These are validation tools, not installed
agent plugins. Skills themselves were inspected as text; executable hooks from
third-party skills were not activated.
