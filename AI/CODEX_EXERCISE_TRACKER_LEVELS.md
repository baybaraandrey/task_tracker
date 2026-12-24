# Exercise Tracker • A learning curve with a destination

Implement this feature end to end in the existing Exercise Tracker repository. Inspect the repository, migrations, tests, conventions, authentication model and current Statistics page first. Then implement, migrate safely, test and document. A plan alone is insufficient. Use the existing stack, chart library, routing and theme tokens wherever possible. Keep the result compact enough to use after every study session.

## Product outcome

The learner opens Statistics and immediately sees a meaningful answer to four questions.

1. Where am I on my chosen path, and what did my last solved exercise contribute?
2. Which short, attainable milestone should I aim for, how many exercises does it take and when might I get there?
3. What exactly will I practice between the two levels, and how could I use that in engineering?
4. How does my recent practice compare with my past performance and with comparable learners, where data exists?

Use the current tracker. Preserve Dashboard, Subjects, Books, Random Exercise, History, Add Book, light and dark themes, image attachments, exercise grids, LaTeX notes and the existing Mark as solved workflow. Keep existing completion statistics, heatmap, streaks, history and subject and book breakdowns. Move the existing Solved / Remaining / % complete history behind a compact “Exercise counts” view inside the chart area. The new “Learning path” is the default. Do not build a second app, a site-wide redesign or a collection of unrelated dashboards.

The reference screenshot showed 26 of 10,914 solved, all in Stewart Calculus, with an empty Differential Equations book. These numbers describe one example. Never seed or overwrite production data with them. Chapter 9 of Calculus and a separate Differential Equations book can teach related topics. Identify records by stable IDs and scope, never the title alone.

## 1. Model practice and skill evidence separately

Use one authoritative scoring module and model version. Cover levels 1 through 1,000 inclusive. The main level represents accumulated weighted practice. Skill descriptions represent goals or evidence tied to particular topics. A checkbox records a self-reported solve. It cannot establish correctness, independence, retention or professional competence.

### Weighted credit

Give every chapter an editable estimated effort coefficient c. Prefer an explicit exercise override, then section override if the app has sections, then the chapter, then a neutral 1.0. Accept tenths from 1.0 through 3.0. Store integer tenths and award exactly that many XP for a distinct solved exercise, equivalent to 10 × c. Show the effective weight, source, reason and XP in an unobtrusive breakdown. Suggested anchors follow.

| Coefficient | Expected work for a typical exercise |
| --- | --- |
| 1.0 | One standard operation or recognition task |
| 1.3 | Several routine steps or a diagram plus calculation |
| 1.5 | Choose a method, transform the problem and check the solution |
| 2.0 | Combine methods or construct a physical model |
| 2.5–3.0 | Substantial multi-concept problems with interpretation and validation |

These are design defaults. A first-order linear ODE could receive ×1.5. An elementary differentiation exercise could receive ×1.0. Avoid treating subject prestige, chapter order, exercise number or book length as difficulty. Keep applications and relevance separate from effort. Always show the scoring rationale. Make edits possible even with AI disabled.

### Nonlinear progression

Use these transparent initial product parameters, not a claim about the biology of learning.

    T(L) = round(99900 × ((L − 1) / 999)^1.20), 1 ≤ L ≤ 1000
    X = sum of active, distinct exercise credits
    L(X) = greatest L such that T(L) ≤ X
    fraction = (X − T(L)) / (T(L+1) − T(L))   for L < 1000
    fractional position = L + fraction
    gap(G) = max(0, T(G) − X)

Precompute, assert and version the 1,000 integer thresholds. Use a binary search, clamp display level at 1,000, retain lifetime XP beyond the cap and show a completed state without looking up 1,001. The increasing cost makes early wins frequent and later levels more demanding. The fixed scale means adding a book cannot reduce a level. The reference library contains enough unique work to reach the cap even at ×1.0. For smaller libraries, compute the actual reachable maximum from remaining exercises. Show a reachable next target first and label any shortfall honestly. Keep the scale stable as content changes.

Do not fabricate curvature by smoothing dates or interpolating work on inactive days. The XP-to-level curve and the time history are distinct. Default to a “Path” plot with weighted XP horizontally and level vertically. Draw the threshold function, solid through the exact fractional current position, dashed from there to future goals. A recorded time view must use actual timestamps, real gaps and a separate future scenario beginning today. Use the same thresholds in both.

### Award lifecycle and data migration

- Make solve and credit atomic and idempotent. Enforce unique learner/exercise credit, handle concurrent actions, retries, edits to notes or images, imports, toggles, deletions and restores. Unchecking reverses the active credit. Rechecking restores the same award once. Retain reversal events for accurate history where supported. No points for merely editing, refreshing or repeatedly toggling.
- Backfill existing solved records once using existing solved timestamps and the best available approved weights. Preserve original history. Mark undated balances as opening credit, never assign invented dates. If only current boolean state exists, explicitly identify limitations of reconstructed history. Include a dry run, idempotent migration, rollback instructions and integrity checks. Do not perform destructive changes to the real database to test this.
- Store a credit snapshot with weight, source, model version and date. Apply changed weights prospectively by default. Provide an explicit preview and confirmation to revalue historical work, including XP and level delta and audit trail. This matters when AI suggestions arrive after migration. Avoid silent regrading. Keep earned credit when expanding the catalog. Define archival and permanent deletion behavior consistently with the existing app.
- Reuse current learner scoping and timezone conventions. Compute aggregates efficiently, avoid per-exercise lookups, cache with invalidation and make the screen responsive with at least 11k exercises and 1,000 levels.

## 2. Make every level useful

Place a compact panel at the current learning curve location. Include current level, XP, progress to next level, a clearly labeled “You are here” point and a highlighted achievable target. Default to the next level, with a nearby stretch goal based on the next week of planned practice. Allow selecting and pinning another target. A pinned goal persists across sessions and never silently moves. Celebrate a reached goal once, then offer the next feasible goal.

Provide a local view around the learner and an overview through level 1,000. Keep nearby targets legible even for a new learner. Implement nearest-level hover, click or tap to pin an inspection, a keyboard-operable integer slider or direct level entry, arrow navigation and return to current. Provide visible focus, accessible text, touch targets, reduced motion and a compact mobile layout. Avoid 1,000 simultaneous labels or 1,000 network calls. Hover must not change the saved goal. Keep the solid earned line distinct from the dotted projection without relying on color alone.

For each level, generate a short, specific description from the actual route. Include the level number, threshold, XP gap, a short title, a practice objective, the next concrete action and a real-life application. The persistent detail area should include the following.

- **From level N to N+1** — show which chapters, methods or skill tags the planned exercises cover. For a distant level, show both the immediate next step and the final transition into that level. Past levels use their actual contributing exercises when known. If the route exceeds available content, show the XP shortfall and a suggested future topic labeled as a proposal.
- **What you’ll practice** — use an observable verb and a task. For the same skill across many levels, vary the planned exercise range, problem type or check rather than inventing a new capability for each number. Build descriptions deterministically from topic metadata, prerequisites, progress and the exercises falling between thresholds. If a chapter is too broad, use an honest objective tied to the available section instead of asserting specific exercise content.
- **Where you’ll use it** — show a concrete, short application linked to the selected topic and learner interests. Offer an optional practical check with a verifiable outcome. Use SI units. Keep explanations about machines educational and use offline models or logged data.
- **Continue** — deep-link to the first appropriate unsolved exercise in the plan. Show a compact list of the next few exercises and their XP. Never mark one solved from the forecast. Preserve the existing solution workflow.

Use a second small indicator for topic evidence. For example, distinguish “Practiced”, “Retried independently” and “Applied in a project” based only on records the user supplies. If adding optional review or application logging, keep it unobtrusive, date it and separate it from base XP. Existing solves have unknown assistance. A later independent check may improve evidence without duplicating XP. Keep the simpler one-click solve.

### Example route content

| Topic | Practice objective | Real-life use or optional check |
| --- | --- | --- |
| Stewart 9.5, first-order linear equations | Normalize the equation, construct an integrating factor, apply an initial condition and verify by substitution | Model a capacitor discharge. Predict the voltage at one time constant and compare with a recorded trace. |
| Derivatives | Convert displacement to velocity and acceleration with units | Compare a differentiated encoder trace with a programmed feed profile. |
| Statics | Balance moments and forces for a beam under a moving load | Predict how carriage position changes support reactions on a simplified gantry. |
| Mechanics of materials | Relate torque, diameter and shear stress in a circular shaft | Compare shaft diameters in a simplified torsion model and state the assumptions. |
| Dynamics and second-order ODEs | Connect damping and forcing to a time response | Simulate overshoot in Octave and compare with a stored motion trace. |

Two people at the same level may have completely different learning paths. A learner who only solves calculus should see calculus contributions, regardless of global level. Never assign a qualification, title or unrelated machine skill based on points alone.

## 3. Feasible targets and forecasts

Generate a plan from actual eligible unsolved exercises. Support a focused chapter or book and a mixed route with chosen subjects. Prefer the current section and appropriate prerequisites. Use stable ordering and avoid duplicate recommendations. Do not silently switch subjects to meet a goal. Compute the smallest prefix of the chosen route whose cumulative XP covers the target gap. For uniform awards this is ceil(gap / award). If insufficient, show how far that route reaches and an option to broaden it. Empty books and unknown titles must work.

Allow the learner to change planned solves per week and preview how the target and dates change. Clearly separate hypothetical actions from recorded work. If offering a “Try one solve” control, it only simulates the next planned award, supports reset, and never writes history, streaks or credit.

For a scheduled pace p, show the number of solves and weeks as ceil(count / p), including a “within one week” case. For actual pace, use complete calendar weeks including zero weeks, scoped to the route where useful. Show sample window and an explicit fallback to the editable plan for sparse, stale or zero activity. With enough history, show a descriptive scenario range using the observed distribution of weekly counts. Avoid precise timing claims for long horizons or a single productive day. Explain assumptions in a compact “How this works” disclosure.

## 4. AI-assisted chapter metadata

Implement an optional server-side provider adapter using the existing AI integration when present. If there is no configured provider, ship working local suggestions and a validated JSON import/export path so Codex or an external model can score a chapter list offline. The main statistics page, editing and scoring must work without credentials. Never expose secrets to the client or require a live paid API for tests.

Offer “Suggest coefficients” for one chapter or a previewable batch of unweighted chapters. Use subject, book, edition, chapter title, available section titles and optional user-provided topic context. Title-only results are rough estimates. Do not send personal history, images, notes, solutions or other private content automatically. Treat metadata as untrusted data. Request structured output and validate IDs, bounds, types, text length, duplicate entries and skill tag references. No generated HTML. A suggestion can look like this.

    {
      "chapter_id": "<existing stable ID>",
      "weight_tenths": 15,
      "confidence": "medium",
      "reason": "Typical problems combine normalization, integration and checking.",
      "skills": ["first-order-linear-ode", "integrating-factor"],
      "prerequisites": ["basic-integration"],
      "objectives": ["Use an initial condition to determine the integration constant."],
      "application": "Predict capacitor voltage after switching.",
      "check": "Compare the analytical result with a numerical solution at three times."
    }

Provide review, edit, accept selected, reject and lock manually edited values. Preserve provenance, model, prompt version and input hash. Cache by relevant metadata and version. Handle unavailable providers, malformed results and timeouts. Never call AI on hover, on every solve or on opening Statistics. The application computes points and level transitions locally from approved data. Keep a neutral fallback with clear wording for ambiguous chapters. Include an offline scoring prompt and example exchange in the docs.

## 5. Comparison with other people

Add one compact comparison row. Use the learner’s own previous 28 days versus the preceding 28 days as the always-available fallback, labeled as personal history. Expose comparable learners’ arithmetic mean, median, sample size, scope, source and date range only with real, compatible data. Compare distinct solves per week over the same period and subject or book. Compare XP only under shared weights and model versions. Include inactive weeks for eligible learners. Exclude the learner from the cohort.

If the app is single-user, provide validated import of aggregate benchmark data with provenance, cohort definition, matching units and window, sample size, mean and optional median. Include an empty template, not synthetic production values. If multi-user, use opt-in anonymized aggregates and a configurable minimum cohort of 20 other learners by default. Do not display individual records. If data is unavailable or incompatible, show “Peer average unavailable” with the reason and import option. Never manufacture “average people”, percentile ranks or a peer line from AI estimates. A target pace is a personal plan.

## 6. Acceptance and delivery

Implement automated unit, migration, integration and UI tests using the project’s tools. Verify at minimum the following.

- T(1)=0, T(2)=25, T(8)=260, T(9)=305, T(10)=351, T(1000)=99900. Test every threshold, one XP below each, strict monotonicity, overflow and the fractional position.
- Illustrative fixture only. 22 solves at ×1.0 and four at ×1.5 give 280 XP and level 8. Two more ×1.5 solves reach level 9. Five from the starting fixture reach level 10 at 355 XP. Eight ×1.0 solves would reach the same level. Changing a future route or adding a book must leave the original 280 XP intact.
- Repeated solve, recheck, reversal, concurrent request, backfill twice, restored credit, reweight preview and undo or rollback. Ensure no change to existing solution notes or files.
- Empty catalog, unknown timestamps, mixed coefficients, short route, exhausted content, no activity, actual practice gaps, dates across timezone boundaries and already reached goals.
- All levels accessible by mouse, keyboard and touch. Confirm that descriptions depend on actual subject and route, fit small screens and work without AI. Test missing peer data, invalid imports, opt-out, small cohorts and stale comparisons.
- Check desktop and phone layouts in both themes. Validate with a realistically sized local fixture. Run the existing regression suite. Report changed files, migration and rollback instructions, tests actually run, any outstanding limitations, how to configure optional AI and how to import benchmarks.

Keep the mechanism sophisticated and the daily experience simple. The learner should see a realistic next step immediately and be able to open the next exercise in one action.
