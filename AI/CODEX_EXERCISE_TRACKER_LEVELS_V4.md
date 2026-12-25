# Exercise Tracker V4 — Simplify the Levels dashboard

Implement this change in the current repository. Inspect the existing Levels view and its data sources, make the edits, and verify the result. This request supersedes earlier milestone instructions for the features listed below.

The dashboard should answer three questions at a glance. Where am I on the graph? How much XP do I need for the next level? Which animal have I unlocked and which one comes next?

## Remove completely

Remove each feature from the Levels experience in every layout, language and state. Delete the underlying implementation wherever it serves only a removed feature. Do not hide it with CSS, a feature flag, a collapsed panel or a new settings page.

| Feature | Remove all associated elements |
|---|---|
| Question browsing | “Browse maths questions”, “Browse math questions”, “Browse questions”, matching questions, suggested questions and the no-match fallback |
| Adult comparison | “Compare with adults”, benchmark scores, population averages and peer comparison messages |
| Route and pace | “Route & pace”, “Your pace”, weekly targets, “Week plan”, “Route reaches”, planned pace, solves per week, time-to-go estimates and projected scenarios. Preserve actual level history and XP thresholds. |
| Explanations | “How this works” and effort estimates |
| Exercise recommendations | “Next 1 exercise” and all plural variants, recommendation lists, “Continue with 9-1 · +10 XP” and every dynamically generated equivalent |
| Lessons and challenges | “Evidence, assumptions and lesson”, “What changed”, “Try this”, “Try this too”, “Try the challenge”, challenge dialogs, prompts and lesson-specific headings such as “Which support carries more load?” |

Remove the associated links, shortcuts, tooltips, empty states and separators. Check both the overview and selected-level details. Remove only the planning portion of combined rows such as “Level history and 12-week scenario”. Keep the historical data accessible.

## Preserve the working parts

- Keep the existing graph, weighted XP axis, “You are here” marker, overview, level input, slider, Current control and level navigation. Preserve the difference between previewing a level and earning it.
- Keep current level, total XP, progress bar, progress within the level, percentage, XP remaining to the next level and numeric XP thresholds. Preserve the existing XP rules, level curve, solve history and calculation precision.
- Keep all 1,000 level-to-creature assignments, images, names, current and next cards, selected creature, lock states, collection, field notes and credits.
- Preserve unrelated working controls and information, including pinning a level, last solve, already-counted exercises and interests where independently useful. Remove any dependency on deleted features. Keep the regular exercise library, solving, notes and navigation intact.
- Keep existing styling. Compact the remaining content so no empty panel, large gap, orphan heading or blank mobile row survives. The target panel can show the selected level number, XP progress and creature details without a lesson title. Do not add replacement widgets, advice, challenges or new scoring systems.

## Implementation boundaries

Trace each removed feature through the UI, state, requests and server code. Delete unused components, handlers, styles, translations, tests for discarded behavior and dedicated data generation. Stop fetching or calculating removed content. If a shared endpoint also supplies progress or creatures, preserve those fields and other consumers. Check callers before deleting shared code. Avoid unrelated refactors, new dependencies and destructive migrations. Existing saved profiles must load unchanged even if they contain obsolete preferences.

## Verify before finishing

1. Run the relevant tests, lint and build using the repository's own commands. Add focused regression coverage for the simplified view and retained interactions.
2. Check desktop and narrow layouts with a fresh profile and an existing profile. Inspect the overview, a locked level, an unlocked level and level 1,000. Confirm no removed content or actions remain, including in expandable sections. Check that no requests run solely for deleted features.
3. Compare the same profile before and after. For the screenshot example, Level 8 at 300 XP should still show 40/45 XP, 88.9%, 5 XP to Level 9, Hermit crab and Mantis shrimp. Use existing test data or a temporary fixture. Never hard-code these values.
4. Preview another level and return to Current. Confirm the earned level, XP and collection stay unchanged. With test data, record a solve that crosses a threshold and verify the marker, XP and animal unlock update correctly and persist after reload. At maximum level, check that no Level 1,001 appears.
5. Report what was removed, what was preserved, tests run and any checks you could not perform. Include a screenshot of the simplified dashboard if browser tooling is available.
