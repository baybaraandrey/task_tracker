# Milestone 4 · The Intellectual Universe

Implement the second collection in the existing Exercise Tracker. Keep the entire Jellyfish → Alien collection. A learner who reaches level 420 should discover Donatello alongside the creature already assigned to 420. At level 1,000 the learner should see both Alien and The Ultimate Mind. The same exercises earn both discoveries.

Inspect the repository instructions, current Statistics view, level engine, storage, migrations, existing collection assets, tests and build conventions. Then implement, populate and verify this feature in the application. Deliver the working experience, catalog and artwork together. A design proposal, schema, scraper or small demo is insufficient. Work incrementally and keep the application usable throughout. Preserve unrelated changes.

## 1. Keep one progression system

- Reuse the actual global practice level, XP thresholds, earned history and existing Continue action. Preserve chapter weights, book progress, academic objectives, comparison text, selected goals, scenarios and all creature identities, images and credits. Keep the two catalogs separate. Continue applying the original art and taxonomy rules to the biological collection alone.
- Provide 1,001 distinct intellectual identities at integer keys 0 through 1,000 inclusive. Keep 1,000 biological identities at keys 1 through 1,000.
- **Level 0 is a prologue.** The existing engine starts at level 1 with zero XP. Make Zombie available in the character gallery from the start and mark it “Prologue · Always available”. At zero XP, show the existing level 1 creature and the new level 1 character as current. The character count starts at 2 / 1,001 and the creature count at 1 / 1,000. Never create a new XP threshold, shift level numbers, invent a creature 0 or announce a prologue unlock.
- Use stable, versioned identities. The same level always maps to the same two rewards across accounts, subjects, language changes, reinstalls and rebuilds. Never reroll a reward. If earlier collection functionality is incomplete, adapt to the actual level engine and preserve the existing scope. Report any pre-existing gaps precisely.
- This is a playful editorial ranking of characters. Keep all IQ estimates, population percentiles and claims about the learner's intelligence out of this feature. Use one short explanation in the gallery, such as “Rankings reflect how these characters solve problems. Your level tracks practice.” Say “You unlocked Batman” rather than equating the learner with Batman.

## 2. Build the full cast

Use the table below as the authoritative set of fixed placements. Keep these keys and names, including unexpected placements. Richer labels, translations and search aliases are welcome. All remaining integer levels need individually selected, named identities. Treat each row's last column as an editorial direction for original writing.

| Level | Display name | Source | Focus |
| ---: | --- | --- | --- |
| 0 | Zombie | The Walking Dead | Instinctive pursuit with little flexible planning |
| 10 | Slimer | Ghostbusters | Appetite, curiosity and simple goals |
| 20 | Patrick Star | SpongeBob SquarePants | Literal reasoning and surprising associations |
| 35 | Doomsday | DC | Distinguish biological adaptation from conscious strategy |
| 50 | Solomon Grundy | DC | Simple goals and fragmented memory in the chosen portrayal |
| 65 | Bizarro | DC | Inverted conventions and inconsistent logic |
| 80 | Bebop | Teenage Mutant Ninja Turtles | Following plans and improvising under pressure |
| 90 | Rocksteady | Teenage Mutant Ninja Turtles | Practical combat experience |
| 100 | Homer Simpson | The Simpsons | Familiar routines and flashes of ingenuity |
| 125 | Killer Croc | DC | Navigation and survival in familiar terrain |
| 150 | Rhino | Marvel | Direct tactics and practical experience |
| 170 | Harley Quinn | DC | Psychological insight and unpredictable improvisation |
| 190 | Raphael | Teenage Mutant Ninja Turtles | Tactical improvisation |
| 210 | Wolverine | Marvel | Accumulated experience and survival judgement |
| 230 | Deadpool | Marvel | Unexpected tactics and adaptability |
| 250 | Hawkeye | Marvel | Spatial prediction and precision |
| 270 | Black Widow | Marvel | Reading motives and managing deception |
| 290 | Green Arrow | DC | Tactical planning and resourcefulness |
| 310 | Captain America | Marvel | Leadership and battlefield coordination |
| 330 | Deathstroke | DC | Rapid tactical analysis |
| 350 | Taskmaster | Marvel | Learning movement through observation |
| 360 | Nightwing | DC | Investigation and team leadership |
| 375 | The Riddler | DC | Mathematical puzzles and formal logic |
| 390 | Joker | DC | Anticipating reactions and unconventional planning |
| 400 | Sherlock Holmes | Arthur Conan Doyle | Inference from incomplete evidence |
| 420 | Donatello | Teenage Mutant Ninja Turtles | Robotics, electronics and mechanical design |
| 440 | Peter Parker | Marvel | Physics, chemistry and invention |
| 460 | Barbara Gordon | DC | Computing and information analysis |
| 475 | Nikola Tesla | History | Electrical engineering and visualization |
| 490 | Doctor Octopus | Marvel | Robotics and advanced physics |
| 500 | Batman | DC | Investigation, preparation and multidisciplinary reasoning |
| 515 | Leonardo da Vinci | History | Observation across art, anatomy and engineering |
| 530 | Beast | Marvel | Genetics, chemistry and mathematics |
| 550 | Isaac Newton | History | Mathematical abstraction and mechanics |
| 560 | Albert Einstein | History | Thought experiments and theoretical physics |
| 575 | John von Neumann | History | Mathematics, computation and game theory |
| 590 | Hank Pym | Marvel | Molecular science and artificial intelligence |
| 600 | Tony Stark | Marvel | Integration of robotics, energy and control systems |
| 620 | Lex Luthor | DC | Invention and long-range strategy |
| 640 | Bruce Banner | Marvel | Nuclear physics and radiation science |
| 660 | Black Panther | Marvel | Advanced technology and multidisciplinary science |
| 675 | Professor X | Marvel | Genetics, psychology and cognition |
| 690 | Doctor Doom | Marvel | Science, engineering and mystical knowledge |
| 710 | Mister Terrific | DC | Breadth across scientific fields |
| 725 | Reed Richards | Marvel | Dimensional physics and invention |
| 740 | Valeria Richards | Marvel | Abstract reasoning and scientific intuition |
| 750 | Amadeus Cho | Marvel | Rapid mathematical modelling |
| 760 | The Thinker | DC | Computational reasoning |
| 775 | Metron | DC | Pursuit of cosmic knowledge |
| 790 | Ultron | Marvel | Machine learning and self-improvement |
| 800 | Brainiac 5 | DC | Advanced analytical intelligence |
| 815 | Kang the Conqueror | Marvel | Temporal engineering and historical strategy |
| 830 | Brainiac | DC | Processing knowledge across civilizations |
| 845 | Thanos | Marvel | Cosmic science and long-term strategy |
| 860 | Rick Sanchez | Rick and Morty | Interdimensional engineering |
| 875 | The High Evolutionary | Marvel | Genetic engineering and directed evolution |
| 890 | The Maker | Marvel | Scientific innovation and manipulation |
| 900 | Doctor Manhattan | Watchmen | Nonlinear time perception and physical insight |
| 910 | The Watcher | Marvel | Comparing civilizations across history |
| 920 | Galactus | Marvel | Cosmic knowledge and energy systems |
| 930 | The Grandmaster | Marvel | Probability and strategy |
| 940 | The Worldmind | Marvel | Collective intelligence of a civilization |
| 950 | The Anti-Monitor | DC | Reasoning across universes |
| 960 | Eternity | Marvel | Universal consciousness |
| 970 | The Living Tribunal | Marvel | Multiversal judgement |
| 980 | The Beyonder | Marvel | Reasoning beyond conventional reality |
| 990 | Lucifer Morningstar | DC / Vertigo | Metaphysical reasoning and foresight |
| 995 | The Presence | DC | Supreme cosmic awareness |
| 999 | The One Above All | Marvel | Fictional omniscience |
| 1000 | The Ultimate Mind | Exercise Tracker original | Hypothetical intelligence without intellectual limits |

### Fill the spaces between milestones

Aim for roughly 650 comic-book identities, 200 cartoon or anime identities, 100 from other fiction including novels, films, television and games, and 50 real historical figures. Reserve the final slot for the original character. Use one primary category for counting each identity, with additional franchise tags for search. Keep comics dominant. Include heroes, villains, supporting characters, nonhuman creatures, robots and collective minds. Spread recognizable characters throughout the early levels too.

| Inclusive range | Main theme | Selection guidance |
| --- | --- | --- |
| 0–150 | Instinct and everyday reasoning | Immediate goals, learned routines, simple tactics |
| 151–350 | Resourcefulness and training | Observation, adaptation, leadership, practical expertise |
| 351–550 | Exceptional specialists | Investigation, invention, engineering, research |
| 551–750 | Scientific breakthroughs | Original theory, synthesis, advanced fictional technology |
| 751–900 | Beyond human limitations | Machine cognition, extreme modelling, unfamiliar physics |
| 901–1,000 | Cosmic intelligence | Civilizations, collective minds, time and universal reasoning |

Within each range, compare the character's demonstrated reasoning, creativity, adaptability, depth, breadth and scale of problems solved. A power, book of facts, long lifespan or weapon alone does not establish intellectual ability. Include one concrete example of how the character thinks. Explain the rough placement through a strength and a limit, tradeoff or difference from a nearby milestone. Avoid pretending a one-point gap proves superiority. Treat historical figures respectfully and use documented contributions. Never invent IQ values, quotes, achievements, issue numbers or sources.

Use canonical identity keys and normalized aliases to reject duplicate people, renamed versions, costumes, ages and alternate artwork. Peter Parker also matches Spider-Man, Tony Stark matches Iron Man and Batman matches Bruce Wayne. Use an alias lookup that can handle shared titles. Keep the explicitly requested Reed Richards and The Maker as a documented exception for distinct continuities. Use Earth-616 Reed at 725 and Earth-1610 Reed at 890. Explain their different approaches. Never fill unused slots with alternate-universe copies. Identify specific portrayals for variable characters. Keep the generic prologue Zombie as the one requested introductory archetype.

## 3. Give each character a useful card

Create a typed, validated, versioned local catalog. Follow the project's existing formats. Separate concise gallery data from larger detail text when useful. Keep learner state outside the shared catalog.

Each entry needs a stable ID, level, display name, aliases, short epithet, primary media category, franchise or historical context, continuity where needed, range, rarity, primary ability, one-sentence preview, intellectual profile, placement rationale, optional-for-the-learner challenge, six integer attributes, portrait references, alt text, attribution and a reliable reference for factual or fictional claims. Reference the original design brief for The Ultimate Mind. Keep catalog facts and image licensing records distinct.

- Write the profile and placement rationale separately, about 25–55 words each. Use concrete original language. Distinguish observed accomplishments from editorial interpretations. Keep spoilers modest. Avoid repeating standardized filler with a different name.
- Give every entry one short, answerable challenge inspired by that character. Favour puzzles, estimation, engineering, mathematics and scientific reasoning. Make it possible to begin immediately without equipment. Keep it optional, unscored and separate from the book's actual exercise and XP route.
- Rate logical reasoning, mathematics, scientific knowledge, engineering, creativity and strategic thinking independently from 0 to 100. Show accessible labelled bars with numeric values. If an existing chart component is suitable, a radar view may supplement them. Treat ratings as editorial estimates of demonstrated skills. Do not calculate levels or XP from the scores. Leave room for specialists to outrank more advanced characters in individual skills.
- Show the next few major milestones based on the ordered fixed placements. Exclude already passed levels. Avoid hard-coded next links in every record. The final card celebrates completion and keeps the academic Continue action available.

### Reference card for level 420

**Donatello · The Self-Taught Engineer**  
Teenage Mutant Ninja Turtles · Robotics and mechanical design

**Profile**  
Donatello can turn salvaged parts into a working machine. He understands how a mechanism, its electronics and the software driving it affect one another. When a prototype fails, he can investigate all three.

**Why level 420?**  
His strength is making several disciplines work together under practical constraints. He belongs above specialists who solve familiar problems with established tools. Tony Stark at 600 also invents entirely new power sources that change the limits of his designs.

**Try his way of thinking**  
A motor turns at 1,200 rpm. A wheel must turn at 100 rpm. What gear reduction do you need, and how could you achieve it with two stages?

| Logic | Mathematics | Science | Engineering | Creativity | Strategy |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 87 | 85 | 82 | 94 | 92 | 72 |

For variety, Tesla's challenge might ask why doubling transmission voltage at fixed power reduces losses in the same wire. Batman could ask which single observation would discriminate between two competing hypotheses. Doctor Manhattan could ask the learner to separate what an observer knows from what the observer can change. Give each its own wording and actual problem.

## 4. Make rarity independent of level

Use this exact distribution, fixed once in the released catalog. The colours describe an accent or small badge. Include a readable text label and maintain contrast in both themes.

| Rarity | Colour | Count |
| --- | --- | ---: |
| Common | Grey | 400 |
| Uncommon | Green | 250 |
| Rare | Blue | 170 |
| Epic | Purple | 100 |
| Legendary | Orange | 60 |
| Mythical | Red | 20 |
| Unique | Gold | 1 |

Make The Ultimate Mind the sole Unique identity. Assign Legendary to Tesla, Batman, Einstein and Doctor Doom. Spread the other rarities across levels so memorable rewards occur early as well as late. Rarity is collectible flavour. No probability rolls, paid unlocks, XP multipliers or additional prerequisites.

## 5. Keep Statistics compact

1. Reuse the existing current and next strip. Show a small paired portrait and both names for the current level and for the next goal. Use a single progress bar, one XP gap, one remaining exercise count and one Continue action. Keep the existing exercise question and action easy to find. Avoid a second dashboard.
2. Extend “My collection” with **Creatures** and **Characters** tabs, independent counts, and the last selected tab remembered per learner. Preserve the creature gallery. In Characters support search by name, alias, universe or exact level including 0, plus filters for discovered status, rarity and source category. Allow jumping to current, next milestone and level 1,000. Use pagination or virtualization.
3. Hover, focus, tap or select an existing curve level to preview both rewards. Use the selected collection for the larger detail view. Keep the same level selected when switching tabs for levels 1–1,000. From the prologue, switching to Creatures opens the current creature. Previews show future portraits with a discreet lock. Exploring a future level changes neither the actual level nor the pinned study goal.
4. Put the longer card in the existing detail surface or a compact drawer. Show the portrait, name, level, epithet, universe, rarity and primary ability first. Then show the short profile, why it belongs here, six attributes, challenge, upcoming milestones and credits. Support keyboard navigation, touch, focus return, reduced motion and both themes. On mobile stack or collapse details while preserving the main study action.
5. Use one accessible, dismissible discovery message per actual credit event for both collections. A jump from 418 to 421 awards all three pairs once and highlights Donatello. Show a single summary with a way to review each discovery. Never interrupt the next exercise with consecutive dialogs.

## 6. Preserve discoveries and existing accounts

Reuse the existing permanent discovery history wherever possible. If the creature system already records every attained level, project both collections from that history. Avoid a second mutable XP ledger. If separate records are required, use the existing storage model, uniqueness constraints, transactions and idempotency conventions.

On upgrade, include all previously attained levels, even when the current level has since fallen. Use actual progress when prior discovery history is unavailable. Never replay historical celebrations. Corrections move the active pair but keep previously discovered cards available and labelled “Previously reached”. Rebounds, retries, concurrent updates and refreshes must not duplicate rewards. Preserve explicit full reset semantics and privacy across learners. Filtering, hypothetical XP, viewing cards and changing books cannot grant discoveries.

At level 1,000 retain both final rewards and allow continued practice. Never request 1,001 as a level. Keep the prologue in the character count only.

## 7. Deliver a distinct portrait for every identity

Use consistent square portraits, expressive silhouettes, clear faces where appropriate, uncluttered backgrounds and readable framing at thumbnail size. Draw rarity frames, lock icons and text in the UI. Give The Ultimate Mind an original design distinct from the existing Alien, for example a translucent face built from nested orbital paths with a luminous geometric core.

Use authorized project assets, appropriately licensed art, suitable public-domain historical portraits or original illustrations with the necessary rights for the intended distribution. Check rights to the depicted subject and artwork separately. Never assume that public web availability permits redistribution. Keep real source, creator, license, attribution and modification metadata. Provide visible credits. Do not spend money without approval.

Prepare optimized local thumbnails and detail renditions, for example 96 px and 384 px WebP or efficient vectors. Use a resumable production workflow with cached inputs, a manifest, decode and path checks, normalized image hashes, near-duplicate review and contact sheets covering all ranges. No generic avatars, masks reused across identities, palette swaps, stock initials, silhouettes standing in for finished art or duplicate crops. Never substitute a different identity for a fixed placement to avoid an artwork problem.

Keep runtime offline-capable. Fetch only the portraits required by the current view, reserve layout space and preload the next pair. Keep learning usable if an image fails. If legitimate assets or verified facts are genuinely unavailable, finish all independent work, provide an exact gap report by level and reason, and report partial completion. Do not fabricate art credits or mark temporary fallbacks as complete.

## 8. Implementation sequence and acceptance checks

Start with regression tests around the current level engine and creature collection. Build a working slice with the prologue, current/next levels, Donatello, a historical figure and both final rewards. Then fill all intervening levels, validate the entire catalog and inspect the integrated UI. Continue through all stages in this task.

- **Catalog** — verify every integer 0–1,000 exactly once, all fixed rows against a separately maintained fixture, unique identity keys and alias review, proper source categories, exactly six valid scores, complete original descriptions and challenges, exact rarity counts and required Legendary and Unique assignments. Report media totals. Review repetitive prose and verify representative factual claims in every band.
- **Artwork** — require 1,001 unique working character portraits and intact original creature assets. Detect missing files, broken decodes, path traversal, duplicate decoded content, missing credits and unresolved visual flags. Confirm that final Alien and The Ultimate Mind remain distinct.
- **Progress** — cover zero XP, one credit, the existing 290 → 300 → 310 XP fixture if applicable, level jumps, migration after an earlier reversal, retries, concurrency, reset, two accounts, offline reload, exploration, and 999 → 1,000 and beyond. Check that no XP threshold or historical data changed.
- **UI** — verify searches for “0”, “Spider-Man”, “Iron Man”, “Tesla” and “The Maker”, all filters, switching tabs, returning to current, viewing locked rewards and continuing an actual exercise. Inspect desktop and mobile, dark and light themes, keyboard access, reduced motion and network requests. Avoid mounting or downloading the whole portrait collection on first paint.
- **Handoff** — run the repository's tests, lint and production build. Provide screenshots of the paired strip, Donatello detail, Tesla detail, the filtered gallery, a multi-level unlock and the final pair. Report actual counts, compressed asset size, tests run and outcomes, migration behaviour, any missing levels or rights issues and the commands to validate and safely regenerate assets. Distinguish functioning features from unfinished content.
