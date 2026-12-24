# Exercise Tracker • Give each level a purpose and a real comparison

Implement this follow-up in the existing Exercise Tracker repository. Read its instructions and inspect the current Statistics view, level engine, route builder, exercise and skill metadata, evidence records and benchmark support. Then implement and test the changes. Keep the existing app, XP thresholds, weighting, solve history, original exercise flow and compact layout. Work on the selected-level panel and its supporting data. Do not replace the whole Statistics page or add dependencies on a paid service.

## What is failing today

The captured panel says “Level 9 · 305 XP · differentiation”, reports 15 XP remaining and two exercises, then lists a long mixed trail of exercise numbers. It offers a generic rate-of-change sentence and a vague reference to a carriage. It also displays internal data quality messages at the same prominence as the goal. The user wants a reason to come back tomorrow and a meaningful comparison with other people.

The first screen should answer three questions in the learner’s language.

1. What did I just figure out that I can build on?
2. What can I try before I close the book, and where will I use it?
3. How did real people do on a related task, and how can I compare my own result?

Do not solve this with a paragraph of praise, extra decorative badges or a leaderboard of invented learners. Ship meaningful content for the current calculus route immediately, including offline mode and a single-user installation.

## Reference state and target copy

Use this state in a test fixture only. The screenshot implies 290 XP earned, with level 8 starting at 260 and level 9 at 305. The learner has earned 30 of the 45 XP between levels, or 66.7%. With two remaining awards of 10 XP each, the first brings the total to 300 and the second to 310. Preserve the 5 XP surplus. Read actual exercise weights from the existing route. At seven planned solves per week, two solves represent about two days at an evenly distributed pace. “Within a week” is an acceptable conservative forecast. Do not display the final day of a rounded week as a precise deadline unless the learner chose it.

Use this as a quality standard for the active Stewart 7th edition §2.7 exercise pair 53 and 54. Bind this content to identified edition and section metadata or a confirmed mapping. Keep prerequisite activities separate from upcoming unsolved items.

> **Level 9 • When does an oscillating curve have a tangent?**
>
> **2 exercises left · 15 XP to go**  
> 290 / 305 XP · about 2 days at your planned pace
>
> **What changed**  
> In 2.7-53 and 2.7-54, a single extra factor of x changes the answer. Both curves reach the origin. Only one has a tangent there. Can you explain why without using a differentiation rule?
>
> **Try it on your CNC data**  
> Two encoder readings differ by 0.20 mm over 2 ms. That gives 100 mm/s, or 6,000 mm/min. Would you trust that as the speed at the exact midpoint? What other readings would you want?
>
> **Continue with 2.7-1 · +10 XP**    **Try the challenge**
>
> **Compare with others**  
> On a related continuity question, 8% of Norway’s TIMSS Advanced maths participants earned credit. The international average was 22%. Can you justify your answer to that question?
>
> **Try the published question**    **View sources**

In the challenge reveal, explain that the calculation gives the interval average. The trace could speed up or slow down inside the interval. For an offline extension, compare estimates around one timestamp using 10 ms, 5 ms and 2 ms windows from an existing position log. Ask how a change of one encoder count affects the estimate as the window shrinks. Finite readings cannot prove a mathematical limit. Do not connect to live machinery or suggest changing the controller.

For the mathematical check, reveal the reasoning only on request. After division by h, the two quotients at zero are sin(1/h) and h sin(1/h). In the first, sequences approaching zero can produce +1 and −1. Boundedness alone does not establish divergence. In the second, the absolute value is at most |h|, forcing a zero limit. Keep “explain it without notes” optional. A self-reported solve does not establish mastery.

## Make the route readable

- On hover or focus show a compact goal, progress gap and one concrete benefit. On selection or tap keep a persistent detail view. Never require hover on a phone.
- Show a headline phrased as a concrete question, decision or ability. Use the current learner’s topics, interests and recent work. Begin with one short, factual observation, then present an achievable next challenge with a checkable answer and a use in a real setting. Prefer 60–100 words of core copy, excluding comparison and buttons. Keep richer explanations accessible.
- Display the current interval’s progress, XP remaining, remaining exercise count, optional pace estimate and next action. Use “Planned pace” when observations are sparse. Keep sample counts, model explanations, assistance status and caveats available in details. Avoid the phrases “assistance unknown” and “too few recent active weeks” in the headline area.
- Inspect why a card with two solves remaining lists exercises from multiple sections. Distinguish credits already earned in this transition from the actual shortest remaining plan. Use two collapsible groups, “Already counted” and “Next 2 exercises”. Do not suppress genuine mixed-topic credit. Deduplicate IDs, group by section, preserve order and show each award. Never call a completed solve a future task. Show one next-exercise button with the actual destination and reward.
- After the first solve, update the remaining XP, exercise count and button immediately. On crossing a threshold, acknowledge the specific activity once, carry over surplus and reveal the next useful objective. No XP reward for changing screens, revealing a hint or repeatedly toggling solved.
- For a distant level, preview the skill on that part of the selected route and one step the learner can take today. For an earned level, show the contributing work and a recall challenge. Support all 1,000 levels. If the future route runs out of work, disclose the gap instead of inventing a course.
- Let the learner choose interests such as CNC and motion control, circuits, marine systems, machining or general mathematics. Keep one primary action and secondary disclosures. Preserve both themes and a readable mobile view.

## Provide real comparisons on day one

Implement a small versioned collection of published benchmarks, with topic tags, assessment and item IDs, year, country or population, exact metric, numerator and denominator definitions, publisher, URL, and date of the underlying study. Keep benchmark data in the project so the UI works offline. External links open only when clicked. No AI-generated percentages. Keep imported research benchmarks separate from user exercise records and the existing exercise-pace cohort feature.

### A. Related maths questions

Ship the following three verified entries from the University of Oslo report on TIMSS Advanced 2015 mathematics, chapter on calculus. Store the published percentages as reported, including omitted responses in the denominator. The international value is the reported international average. Do not pool participant counts or invent missing sample sizes.

| Item | Topic | Norway correct | International average correct | Printed page |
| --- | --- | ---: | ---: | ---: |
| MA33214 | Justify continuity of a piecewise function at a point | 8% | 22% | 166 |
| MA23206 | Determine the sign of a derivative from a function graph | 73% | 64% | 157 |
| MA33007 | Evaluate a rational function limit at infinity | 37% | 54% | 165 |

Source for the item tables and the question links • [University of Oslo, TIMSS Advanced 2015 mathematics report](https://www.uv.uio.no/ils/forskning/prosjekter/timss-advanced/bilder/trykk-timss_matematikk_2017.pdf). Link by item ID and printed page. Verify any PDF viewer page fragments against the actual PDF. The printed page and viewer index may differ. The report also contains solutions, so advise the user to cover the explanation until they have tried the question.

- For the current exercise pair select MA33214 as a **related** question about the distinction between a limit and a point value. It concerns continuity. It does not test the exact oscillatory derivative problem. For derivative graphs select MA23206. For limits at infinity select MA33007. Select for relevance before difficulty. Never cherry-pick a low success rate to flatter the learner.
- Use a plain language population label in the visible panel, e.g. “Advanced maths students · TIMSS Advanced 2015”. Use two direct labels with the same 0–100% scale. A short sentence or two compact bars are sufficient. Keep source and a link to try the question within one click. Prefer links to the published material over republishing examination content.
- Let the learner optionally record the original item result after checking it against the published scoring guidance. Separate first unaided attempt, assisted, review and unattempted. For MA33214 the justification matters. If completed independently, show “Your first attempt · correct, self-reported” alongside the group proportions. Do not turn a single binary answer into a percentile or state that the user is better than 92% of students. For a different exercise show “Related question” only. Never assign a result from a solved Stewart checkbox.
- For multiple matched attempts, compare the learner’s number correct with the sum of published item probabilities for the same set and population. Report the item count and make the limited scope explicit. Do not infer a population rank from this. If no math benchmark matches, provide a clearly labeled browse action and keep the general adult benchmark below accessible.

### B. General adult comparison

Include a real “Compare with adults” action accessible directly in Statistics, including in single-user mode. The initial benchmark is general science. The data apply to U.S. adults, not all adults worldwide or Norwegian calculus learners.

- [Pew Research Center, Science Knowledge Quiz](https://www.pewresearch.org/science/quiz/science-knowledge-quiz/) is an 11-question public quiz. The January 2019 survey included 4,464 U.S. adults.
- [Pew Research Center, What Americans Know About Science](https://www.pewresearch.org/science/2019/03/28/what-americans-know-about-science/) reports a mean of 6.7 correct out of 11 and a median of 7. Display these figures and the named population before any user entry.
- Link to the official quiz and let the learner enter the first result as an optional integer 0–11. Save the result with date and assessment version scoped to the learner. Keep retries separate and allow correction or deletion. Show the same-scale comparison and signed difference from the published mean. For a test fixture of 9/11, show “2.3 questions above the U.S. adult mean”. Never prefill that example in production. Never infer IQ, percentiles, engineering ability or mathematical proficiency. Keep this assessment in its own clearly labeled section.
- Never require additional users, payment, credentials or an import merely to see the published benchmarks. Never send learner data to a benchmark source. If the user cannot reach a quiz, retain the aggregate and give an option to record a result later.

### C. Your study pace

Keep the existing opt-in matched peer comparison when available. Match subject, period, eligibility and measurement. Without suitable data, show the learner’s own last 28 calendar days and previous 28 days with absolute change if meaningful, explicitly labeled “Your pace”. Distinguish actual solves, planned solves and insufficient history. Never convert quiz results into solves per week or XP. Do not let a missing peer cohort erase the published comparisons.

## Generate relevant content without boilerplate

Use the existing metadata pipeline. Add a small structured content layer, with editable fields for skill, prerequisite, concept contrast, common error, challenge, hint, worked check, practical use and related benchmark IDs. Verify edition and section before applying exercise-specific entries. Reuse approved entries. Prefer a section-specific fallback to a meaningless universal message. If a record says only “solved”, mention the activity or invite a check. Never assert that a user got stuck, improved accuracy or solved unaided without supporting data.

Implement at least these additional original examples for the local fallback. Give each a worked check behind disclosure.

- **Integration and accumulation.** “If a pump’s flow doubles steadily from 2 to 4 L/s over 10 s, how much water passes through it?” The linear ramp averages 3 L/s and delivers 30 L. Explain why multiplying by the final rate gives the wrong volume. Connect this to accumulated area and inverse questions such as Stewart 5.4-78.
- **First-order linear ODEs.** “A capacitor starts at 5 V. After one time constant of ideal discharge, will it be above or below 2 V?” Use 5/e ≈ 1.84 V. Tie the initial condition to the integration constant.
- **Statics.** “Move a 600 N carriage from midspan to one quarter of the distance from the left support. Which reaction increases?” For a simply supported beam of negligible weight, the reactions become 450 N left and 150 N right.
- **Torsion.** “With torque unchanged, what happens to maximum shear stress when a solid circular shaft diameter increases by 10%?” In the ideal elastic model, stress scales as 1/d³. The ratio is 1/1.1³ ≈ 0.751. Make the assumptions explicit.

Where AI is configured, it may suggest structured drafts from approved metadata and selected interests. Keep raw images, solutions and private history local unless explicitly authorized. Resolve XP, completion, timing and benchmark figures in code. Whitelist benchmark IDs and reject invented facts, mathematical claims without review, unsourced ranks and ungrounded personal praise. Cache approved drafts by content and version. Use deterministic content when offline. Do not invoke AI on hover, require it for a solve or call it 1,000 times. Provide a simple path to edit the saved content.

## Verify before finishing

1. Reproduce the screenshot fixture. Confirm the 15 XP gap, two pending exercises, 10 XP first award, updated 5 XP gap, completion and surplus. Test a different award mix and a partially completed transition across sections.
2. Test progression with and without timestamps, unknown exercise content, no active plan, non-calculus subjects, changed interests, completed level 1,000, and no available future exercises. Confirm that past, next and projected levels use the appropriate data.
3. Ensure each benchmark shows the correct label, population, year, source, item, scope and metric. Verify the Norway and international rates against the cited pages. No unrelated XP comparisons. Test missing cohort, no network, invalid quiz input, valid zero, deletion, retries and cross-learner isolation.
4. Check that the main action navigates to the correct exercise. Test hover, keyboard, tap, persistence, theme contrast, long text and a narrow phone screen. Inspect rendered screenshots in both themes. Verify that repeated interactions do not change XP or issue AI requests.
5. Run relevant automated tests and existing regressions. Summarize changed files, any migration, how to add benchmark entries, screenshots, test results and limitations. Do not claim unrun checks or ship a mockup in place of the implementation.
