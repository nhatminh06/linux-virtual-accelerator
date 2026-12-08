# Engineering skill provenance and usage

Machine-readable paths, versions/commit identities and skill SHA-256 hashes are
in [engineering-skills.json](engineering-skills.json). No remote install script
was executed; no project dependency was added for these tools.

| Skill | Installation and official source | Use and concrete contribution | Compatibility |
|---|---|---|---|
| Superpowers | Reviewed skill files copied into user-level Codex skills from [obra/superpowers](https://github.com/obra/superpowers), v7.0.2, commit `22f0b463e7a5e579904dd6211a520321035526f7` | writing-plans produced the checked-in M1–M3 plan; systematic-debugging traced Make/shell status behavior; test-driven-development produced observed failing regressions before fixes; verification-before-completion requires fresh evidence; requesting-code-review produced a fresh independent review | Upstream now recommends the Codex plugin marketplace. Native plugin discovery found it available but uninstalled. This session uses inspected skill files directly; marketplace hooks/plugin registration are not claimed. New skill discovery applies on subsequent turns. User authorization to implement overrides the skill's optional separate plan approval handoff. |
| Ponytail | Already installed plugin cache v5.3.3; [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail), local skill hash recorded | Kept driver/ABI unchanged; reused the guest suite and standard library, shared protocol validation, and deferred new operations and sanitizer work | No plugin reinstall or telemetry hook execution was needed. |
| Graphify | Already installed CLI 0.9.92 and Codex skill; official repository [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify), local skill hash recorded | Ran `graphify update . --no-cluster` (316 nodes, 480 edges) and queried allocation paths and guest dependencies. The query surfaced guest test entry points but not the allocator calls, so source inspection established `vaccel_open` ownership and `vaccel_submit` allocation directly. | Installed version is compatible with its Codex skill but older than the current upstream release; it worked for this graph build/query. Extractor fell back to sequential processing under sandbox restrictions. Generated graph stays ignored. |
| Napkin | Official [blader/napkin](https://github.com/blader/napkin) Codex installation is a user-level skill clone; inspected checkout installed at commit `27fa60a895de4383b26a539136bc983155cb979c`, skill v6.0.0 | Maintained `.claude/napkin.md`: separate evidence gates, GNU make exit semantics, matching guest files, sandbox authentication diagnosis, and stale inherited initramfs correction | Despite the `.claude` runbook path, upstream explicitly supports Codex. Read/applied directly this session. |
| OpenAI security-best-practices | Reviewed official [openai/skills](https://github.com/openai/skills) skill copied into user-level Codex skills at commit `49f948faa9258a0c61caceaf225e179651397431` | Used language/scope discovery to confirm the skill has no applicable CLI, kernel-C, shell or CI reference; reviewed those boundaries manually instead. | Supports Python, JS/TS and Go. Bundled Python references target web frameworks; no C or CLI guidance applies. Manual source review is not claimed as skill coverage. |

The optional OpenAI security-threat-model skill was installed from the same
pinned repository but not invoked: the task requests security review, not a
standalone threat model. No usage claim is made for it.

Local ShellCheck 0.11.0 and Actionlint 1.7.12 were downloaded from their official
GitHub releases into `/tmp`, checked against the GitHub-published asset SHA-256,
and used for shell/workflow checks. These are validation tools, not installed
agent plugins. Skills themselves were inspected as text; executable hooks from
third-party skills were not activated.

## M5 usage evidence

- **Superpowers:** systematic debugging traced the first client fault attempt to
  a missing stack-filter Kconfig option and the later non-injection to
  `failslab/ignore-gfp-wait=Y`. TDD produced observed failing tests for the
  KASAN evidence protocol, RCU stall detection, contradictory fault markers,
  duplicate fields and malformed markers before the validator fixes. The exact-head
  hosted run exposed QEMU TCG host warnings sharing the serial stream; an exact
  line-format regression now accepts those warnings while rejecting kernel WARNINGs.
- **Ponytail:** the driver and UAPI remain unchanged. Work stayed in the guest
  harness, protocol validators and tests; existing QEMU/kernel artifacts were
  reused except for the one config option required to prove call-stack targets.
- **Graphify:** its query identified the guest entry-point neighborhood, while
  explicit source and `objdump` inspection resolved allocations that the graph
  did not connect. No graph-derived relationship was treated as proof.
- **Napkin:** added the recurring rule that PID 1 must request KASAN evidence
  while the host validator confirms the actual kernel boot record.
- **OpenAI security-best-practices:** language and framework scope discovery
  found no matching reference for this C kernel/userspace, shell or Python CLI
  validator. Manual boundary review confirmed that fault controls run only in
  disposable QEMU, scenario input is restricted to two fixed values, and the
  host validators reject unknown, duplicated or contradictory protocol data.
  This is not a claim of C or kernel security coverage from that skill.
- **Independent review:** the current diff and final guest logs were reviewed
  separately; findings led to strict marker parsing, RCU-stall rejection,
  optional ordinary-mode debugfs and generated-binary ignore coverage.

## M5.5 usage evidence

- **Superpowers v7.0.2:** systematic-debugging and source/disassembly crosswalk
  tied the historical KCSAN report to `hrtimer_clock_base.running`; the
  bounded recovery stopped when the headless self-test found a second
  unrelated KCSAN report. Verification retains that failure and leaves later
  runtime gates unrun; no KCSAN runtime PASS is claimed.
- **Ponytail 5.3.3:** reused the Kbuild tree and existing guest tools, making
  only the requested PS/2 config change. No driver/ABI code or dependency was
  added.
- **Graphify 0.9.92:** queried shared client lifetime, queue/worker ownership,
  and `test_concurrent`; graph edges were treated as navigation, with the
  driver and test sources inspected directly before changing the open mode.
- **Napkin v6.0.0:** recorded the exact-address KCSAN method, genuine GNU bc
  signature/version rule, and the lesson to give every runtime attempt a fresh
  log path. A fresh bc 1.08.2 binary was built from its verified GNU archive;
  Kbuild generated a byte-identical `timeconst.h` using the normal recipe.
- **OpenAI security-best-practices, pinned commit
  `49f948faa9258a0c61caceaf225e179651397431`:** checked language/reference
  coverage. The installed skill contains Python web-framework guidance, not
  Python CLI, kernel C, Bash, or Actions guidance. It therefore contributed no
  applicable rule; those boundaries were manually reviewed for argument
  validation, fixed subprocess argv, exact profile checks, initramfs paths,
  and diagnostic handling. No C/kernel security coverage is claimed.
- **Installation status:** Superpowers, Ponytail, Graphify, Napkin, and OpenAI
  skill files were already installed at the recorded sources/versions above.
  No install script ran, no dependency was added, and no marketplace plugin
  registration is claimed. ShellCheck 0.11.0 and Actionlint 1.7.12 ran from
  `/tmp/vaccel-tools`; Sparse v0.6.5-rc1 checked the changed driver translation
  unit. Coccinelle's `spatch` executable was unavailable; its source checkout
  was present, and network access prevented installing a reviewed binary.

## Final M5 qualification usage

- **Superpowers v7.0.2:** systematic debugging traced the two failed failslab
  validations to the always-emitted `VACCEL_PROFILE` marker. Test-driven
  development added a profile fixture and reject cases first, observed the
  expected failures, then made the validator accept only the supported
  `ordinary` and `kernel-a` profiles. Verification reran the full host suite
  and strict QEMU validation; the preserved raw runs were validated without
  rerunning the workloads.
- **Ponytail 5.3.3:** reused the matching Kernel A Kbuild tree/image and existing
  runtime/fault harness. No driver, ABI, or new abstraction was added. The
  M5.6 workflow is separately manual/scheduled, so its long instrumented job
  does not gate ordinary pull requests.
- **Graphify 0.9.92:** queried the existing graph for the build-guest to
  guest-init to QEMU to validator path and fault tests. It confirmed the
  existing harness path; source and runtime logs were used as evidence.
- **Napkin v6.0.0:** recorded the fault-validator profile-marker mismatch as a
  regression lesson with a fixture rule.
- **OpenAI security-best-practices, pinned commit
  `49f948faa9258a0c61caceaf225e179651397431`:** its Python web-framework
  references do not cover kernel C, Bash, or GitHub Actions. I made no skill
  coverage claim for those areas. Manual workflow review checked read-only
  repository permissions, pinned action commits and kernel source/config
  hashes, bounded jobs, no secrets, strict validators, and failure artifact
  upload.
- **Installation:** all compatible skills were already installed at the
  versions above; none were downloaded or reinstalled. No project dependency
  changed.

## M5 closure usage

- **Superpowers v7.0.2:** systematic debugging traced the missing hosted config
  artifact to upload-artifact's default dotfile exclusion. Exact PR heads,
  hosted run SHAs, and the post-retarget diff were checked before merges. No
  upstream KCSAN investigation was reopened.
- **Ponytail 5.3.3:** kept the follow-up to visible config artifact handling,
  sanitizer-symbol checks, execution bounds, and the owner decision record. No
  kernel rebuild or driver feature was added.
- **Graphify 0.9.92:** reused the verified guest build → init → QEMU → validator
  dependency query; this closure changed evidence handling, not driver
  architecture.
- **Napkin v6.0.0:** recorded the dotfile artifact rule for future workflows.
- **OpenAI security skill:** its Python web-framework guidance does not cover
  Actions or kernel C. Manual review kept workflow paths explicit, permissions
  read-only, and action/source inputs pinned; no unsupported skill coverage is
  claimed.
- **Installation:** existing official-source skill installations were reused;
  no installer or dependency change was needed.

## M6-B evidence and documentation usage

- **Superpowers v7.0.2:** verification-before-completion guided exact SHA,
  archive, serial, fault, CSV, and output checks before recording M5 closure.
  The user's one-pass instruction supplied the execution method; no separate
  design or implementation approval cycle was inserted.
- **Ponytail 5.3.3:** reused the existing `analysis.py`, validators, and hosted
  campaigns; the driver, UAPI, runtime harness, and CI remain unchanged. The
  documentation PR carries only the 14 ordinary raw CSVs, not large ZIPs.
- **Graphify 0.9.92:** queried the existing ownership/worker/read graph for
  architecture navigation, then checked the current `driver/vaccel.c` source
  before writing the diagram. Graph edges were not treated as proof of runtime
  results.
- **Napkin 6.0.0:** retained the exact-commit evidence gate and added a
  recurring rule for preserving hosted archives outside disposable worktrees.
- **OpenAI security-best-practices, pinned commit
  `49f948faa9258a0c61caceaf225e179651397431`:** inspected its scope and
  reference inventory. It has Python web-framework, JS/TS web, and Go backend
  guidance, with no applicable Linux kernel C, Python CLI, shell, or CI reference.
  Secret and workflow checks were performed directly; no unsupported skill
  coverage is claimed.
- **Installation:** all five existing skill installations matched the recorded
  hashes in `engineering-skills.json`; no reinstall or project dependency was
  needed. The official sources, versions, and compatibility limits in the table
  above remain accurate for this pass.

## M7 release-preparation usage

- **Superpowers v7.0.2:** verification-before-completion required fresh main/tree,
  artifact, checksum, test, documentation-link, and PR-CI evidence before
  readiness claims. The source and release documents were audited against
  executable paths and hosted logs; no separate reviewer agent was used.
- **Ponytail 5.3.3:** kept the driver, UAPI, kernel configs, validators, and CI
  frozen; reused the existing QEMU evidence and analysis. No new demo guest or
  kernel rebuild was introduced.
- **Graphify 0.9.92:** queried the worker, submit, read, poll, and close graph to
  locate audit paths, then verified ownership and locking in current source.
- **Napkin 6.0.0:** preserved the evidence-isolation rule and added the
  corresponding-source packaging lesson.
- **OpenAI security-best-practices, pinned commit
  `49f948faa9258a0c61caceaf225e179651397431`:** confirmed the installed
  references still do not cover Linux kernel C, Python CLI, shell, or Actions.
  No framework rule was applied or claimed; secret patterns and trust-boundary
  behavior were checked directly.
- **Installation and compatibility:** existing skill files matched the pinned
  hashes in `engineering-skills.json`; no official-source download or reinstall
  was necessary. The generated Graphify graph is navigational, not runtime
  proof.
