# Working on Astroverse

Astroverse is a public research notebook for reproducible experiments in space physics and robotics. When asked for a demonstration, tell the user which window to watch and what to look for before running the experiment.

## Repository language

Write all repository content in English. This includes documentation, research logs, agent instructions, code comments, docstrings, identifiers, UI text, examples, test descriptions, commit messages, issues and pull requests. Preserve exact technical identifiers, commands and measured values. Translate or summarize non-English source material in English. Use the user's preferred language in conversation.

## Assign a recorder automatically

- At the start of each new task, the **primary agent** calls one `recorder` subagent without waiting for a separate request. Reuse an existing recorder for the same task. This applies to implementation, setup, experiments, troubleshooting, technical explanations, documentation and changes of direction.
- **Subagents must never delegate recursively.** If delegation is unavailable or restricted, the primary agent writes the entry in the same format and notes the fallback. Respect read-only requests by leaving files and publication state unchanged.
- Check `git status --short --branch` and the latest log first. Give the recorder the goal, public context, baseline commit and path to today's log. Continue working and share decisions and evidence as they become available. Do not assume that one agent sees another agent's tool results.
- Before finishing, send the recorder the actual file changes, commands, verification results, failures and outstanding warnings. Request the final update and wait for it. Compare the entry with the evidence and fill gaps. Expected outcomes in the log are never proof of a passing test.

### Recorder brief

> Write a chronological entry in English for this Astroverse task. Edit only the assigned log. If you cannot write it, return Markdown for the primary agent to apply. Preserve earlier entries and update only the current task. Distinguish observations from interpretations. Report only supported measurements and outcomes. Do not delegate, run tests, install packages, perform Git writes or publish. Summarize the draft and final changes and flag any gaps.

## Maintaining the notebook

Use one file per local calendar day at `docs/log/YYYY-MM-DD.md`. Add a heading per task. Link each new date in the [log index](docs/log/README.md). Preserve historical context when correcting an entry and explain why it changed.

```markdown
## Task title
- Goal and reasons for decisions
- Files, settings, relevant references and baseline commit
- Commands, environment, physical assumptions and units
- Expected and observed results, tolerances and outcome
- Failures, recovery, unknowns and the next verification step
```

For an explanation, briefly record the question, conclusion, supporting evidence and what was left untested. Keep reusable procedures in the [setup guide](docs/setup.md) and the physics and validation method in the [experiment guide](docs/gravity.md). Give new experiments their own guide and link it from the project's README. Update stale commands and links when behavior changes.

### Simulation results

- Put each simulation's media, key measurements, limitations, data links and reproduction steps in its own project README under `experiments/`. Make playback easy to find near the top of the page.
- Keep an `Omniverse stack` section in each project README. At the first run and after stack changes, identify what handled physics, scene authoring, rendering and playback where applicable. Link the implementation and distinguish tested components from proposals and optional viewers.
- For a published video, embed the playable GitHub attachment when available and link to the original recording. For local outputs, give the paths and explain how to generate and open them. Keep generated files out of Git.
- Use the root README as a short catalog linking to project READMEs. Keep players, release downloads and detailed results on the project pages. Check the catalog links and preserve access to earlier recordings when moving content.

Record only public technical facts. Keep secrets, personal paths, internal company material, raw conversations, full logs, private instructions and private reasoning out of commits. Generalize paths with `$HOME` or `$env:ISAACSIM_PATH`.

Run checks appropriate to the change, verify relative links, run `git diff --check` and inspect staged changes. Report the log location and any checks that could not run. These instructions alone grant no permission to publish externally.

## Runtime

Run `.\.venv\Scripts\python.exe -m unittest -v` in PowerShell to test the drop generator. Run `viewer.py` with Isaac Sim's `python.bat`. For P10 follow the [rover test instructions](experiments/surface-exploration/P10-lunar-rover/README.md). The launcher regenerates either the drop scenes or the rover scene in `out/`. Save hand-edited scenes separately. Preserve existing user changes and exclude generated output, installers and virtual environments from Git.
