# Milestone 3 • From Jellyfish to Alien

Implement a creature collection in the existing Exercise Tracker. Give every integer level from 1 through 1,000 exactly one distinct creature and its own distinct picture. The first creature is **Jellyfish**. The last is **Alien**. The collection should give the learner a reason to solve the next exercise tonight and an exciting destination to explore years ahead.

Inspect the repository instructions, level engine, current Statistics page, previous milestone features, asset pipeline, licensing constraints and tests first. Then implement and verify the complete feature. Keep the existing XP calculation, history, chapter weights, learning goals, real-world applications, comparisons and Continue action. If an earlier feature is missing, integrate with what exists and report the gap. Do not rebuild the entire app or reset existing progress.

## The experience

Open Statistics and immediately see your current creature, the next creature and exactly how to earn it. Explore any point on the curve to see who lives there. Solve the planned exercises and see your next creature join the collection. The creature is an additional reward for practice. The academic objective still comes from the selected book and actual exercises.

Use **900 real Earth organisms and 100 original fictional extraterrestrials** as the default creative direction. Group the route by habitat and imaginative exploration. No intelligence rankings, no implication that species evolve into one another and no suggestion that extraterrestrial organisms have been observed. Label the final 100 as fictional in the gallery, hover view and details.

## A stable one-to-one map

Ship a complete, versioned catalog and all matching local picture assets with the application. Use stable level keys, for example an entry at level 9 can refer to assets/creatures/0009.webp. File names are examples. Follow the repository's path conventions.

| Levels | Collection | Required examples |
| --- | --- | --- |
| 1–100 | Ocean shallows | 1 Jellyfish, 2 Sea star, 3 Moon snail, 4 Seahorse, 5 Sea urchin, 6 Clownfish, 7 Sea turtle, 8 Hermit crab, 9 Mantis shrimp, 10 Octopus, 100 Giant clam |
| 101–200 | Open ocean and deep water | 150 Anglerfish, 200 Giant squid |
| 201–300 | Fresh water and wetlands | 250 Axolotl, 300 Eurasian otter |
| 301–400 | Insects and other land invertebrates | 350 Dragonfly, 400 Orchid mantis |
| 401–500 | Forests, plants and fungi | 450 Fly agaric, 500 Giant sequoia |
| 501–600 | Reptiles and terrestrial amphibians | 550 Panther chameleon, 600 Komodo dragon |
| 601–700 | Birds | 650 Peregrine falcon, 700 Golden eagle |
| 701–800 | Land mammals | 750 Gray wolf, 800 African savanna elephant |
| 801–900 | Organisms in extreme environments | 850 Emperor penguin, 900 Tardigrade |
| 901–1,000 | Life beyond Earth • Fiction | 901 Glasswing drifter, 950 Aurora grazer, 999 Star weaver, 1,000 Alien |

The endpoint display names must be exactly “Jellyfish” and “Alien” in English. Resolve each broad Earth label to one specific verified representative species. Use an authoritative public taxonomy such as Catalogue of Life, GBIF or WoRMS to check accepted scientific names and synonyms. Assign each accepted taxon to only one level. For example, the species used for Octopus cannot return later under its scientific name. Avoid confusingly similar common names. Record a source identifier or URL for each Earth identity. Include a specific identifying trait and a short original description. Give fictional creatures original names, forms, habitats and fictional traits. Make the final Alien an unmistakable, original portrait. Avoid franchise characters and real-person likenesses.

Keep the manifest independent of learners. Each record needs a unique level, stable creature ID, distinct display name, collection, origin, short description, image reference, descriptive alt text, artwork credit and rights metadata. Earth entries also need the accepted taxon ID, scientific name and verification source. Mark imagined biology as fiction and omit real taxon IDs for fictional entries. Use build-time validation and path-safe values. Keep an asset provenance file with source, creator, license, modification and attribution details where relevant. Pin released identities so a new book, UI language, sorting change, timezone or catalog rebuild cannot shuffle earned creatures.

## Art production is part of the milestone

Deliver **1,000 visually distinct, recognizable portraits**. Each must depict the assigned creature, including the next locked level and final goal. Completing the database with blank thumbnails is incomplete.

- Aim for a natural-history field guide with a modern engineering interface. Use a consistent square composition, clear silhouette, generous margins, restrained background and enough contrast in both existing themes. Keep names, digits, locks and frames in the UI. Never burn text into the art.
- Prefer original illustrations or appropriately licensed imagery. A practical route for Earth species is a curated local collection of public-domain or CC0 images with consistent framing. Use other compatible licenses only when all attribution and redistribution terms can be satisfied. Save credits and expose them in the detail view. Do not assume that a species database licenses every image the same way.
- For fictional creatures, create original art with genuinely different anatomy, silhouettes and habitats. For example, Glasswing drifter has translucent sail-like fins, Aurora grazer feeds beneath luminous ice, Star weaver has a radial filament body, and Alien has a distinctive face and asymmetric crown of sensory organs. Preserve visual variety throughout. No palette swaps, mirrored duplicates, generic avatars, repeated emojis or numbered placeholders.
- Build a resumable asset preparation process with cached downloads or original source files, validation and a missing-items report. Use only authorized resources. Do not incur unapproved paid generation charges or require a paid API for the running app. Use original locally authored illustrations where external art is unavailable. If a blocker leaves gaps, list the exact missing levels, finish the available work and report the milestone as partial. Never fabricate source records.
- Generate efficient local thumbnails and a larger detail rendition, for example 96 px and 384 px WebP, or equivalently optimized original vectors. Validate that each image decodes. Compare normalized decoded image hashes to catch duplicates even under different filenames. Flag perceptual near-duplicates for visual review. Inspect contact sheets covering all ten collections for incorrect organisms, cropping and repeated art.
- Render only the portraits needed for the current view. Lazy load visible gallery entries and preload the next reward. Reserve dimensions to avoid layout shifts. The page should work offline with installed assets. A broken-image fallback should preserve the name and Continue action while reporting the missing asset. It never counts as completed artwork.

## Integrate with the existing Statistics view

1. **Current and next.** Add a compact strip beside or directly beneath the learning curve. Show current portrait, level, creature name, the existing interval progress indicator, next portrait, XP gap and actual remaining exercise count. Keep current visible while exploring. At level 1,000 show Alien, completed collection status and continued academic practice. Never request level 1,001.
2. **Explore.** Hover, keyboard focus, click or tap any level to see its portrait, name, earned or future status, brief description, goal threshold, XP gap and contextual learning objective. For a future level show the actual picture with a discreet lock label. The learner should see what they are working toward. Support individual selection through the existing level navigation even when curve marks are dense. Show a larger image in the pinned detail. Keep a one-action return to the current level. Merely viewing a creature must never unlock it or change a pinned goal.
3. **Collection.** Add one small “My collection” control with a count such as “8 / 1,000”. Open an on-demand gallery grouped by the ten collections. Allow search by level or name, filtering by earned or future, and opening the associated level. Provide an always-available “See Level 1,000” action. Show progress in the current collection and the next collection boundary. Avoid 1,000 persistent DOM nodes and 1,000 image requests on initial load.
4. **Unlock.** When a real credit crosses a new threshold, show the new portrait, a concise achievement line and the next useful study action. Avoid blocking the next exercise. Announce accessibly, honor reduced motion and dismissal, and preserve focus. For a multi-level jump, award every intervening creature and show one summary with a link to inspect them. Never celebrate on every refresh.
5. **Keep the learning story.** Preserve the prior milestone’s explanation, application, optional challenge, sourced comparison and Continue button. Put creature facts behind a short disclosure if necessary. A biological trait may inspire a relevant study question. Do not invent a connection between every organism and every chapter. Do not let collection text displace the real academic objective.

## Example using the learner’s current progress

Use only as a test fixture. Derive all production values from the existing engine.

> **Level 8 · Hermit crab**  
> 290 XP earned · 30 of 45 XP toward the next level  
> **Next creature · Mantis shrimp**  
> Two exercises stand between you and your ninth creature. You need 15 XP.
>
> **Can an oscillating curve have a tangent?**  
> In your last pair of examples, one extra factor of x changed the answer. Can you explain why without looking at your notes?
>
> **Continue with 2.7-1 · +10 XP**  
> My collection · 8 / 1,000

With two 10 XP exercises the first raises XP to 300, leaving 5. The second raises it to 310, unlocking level 9 at 305. Display the new Mantis shrimp portrait and the 5 XP already earned toward Octopus at 351. Keep the next exercise selection honest to the actual route. Use this question only when the matching exercises are present.

## Rules for progress and persistence

- Level 1 is available immediately at zero XP. Map the current global practice level to its creature. Do not change the mapping on subject filters, planned routes, weighting edits or scenarios. The same level always has the same creature for every learner.
- For existing learners, initialize the collection through their current actual level without replaying old celebrations. Store unlock history per learner with uniqueness and idempotency. Use existing transaction and persistence patterns. Never grant rewards from hypothetical XP or chart exploration.
- Default collection policy is permanent discovery. An ordinary correction can lower the active level and change the current portrait. Previously discovered creatures remain in the gallery, marked “Previously reached” where necessary. Explain this distinction in the UI. Do not re-award or re-celebrate them on rebound. Respect an explicit full progress reset using existing reset semantics. Preserve privacy between accounts.
- The catalog must never alter scores or require AI calls during normal use. No leaderboard or population rank may be inferred from a creature.

## Completion checks

- Test every integer from 1 through 1,000 for exactly one catalog entry, one distinct creature and one working unique portrait. Require 900 verified Earth identities and 100 original fictional identities, unique normalized names and IDs, no duplicated accepted taxa, no missing credits and the exact endpoints. Reject invalid levels, broken files, duplicate normalized image content and catalog holes in CI.
- Test zero XP, upgrade of an existing account, the 290 → 300 → 310 example, multiple levels in one event, retries, reversals, concurrent updates, refresh, scenario mode, and crossing 900 → 901 and 999 → 1,000. Test level 1,000 at 99,900 XP and beyond against the existing scoring version.
- Verify both themes, small screens, accessible names, reduced motion, touch, keyboard exploration and an offline run. Check that the full gallery is not fetched on opening Statistics and that the academic Continue action still works. Run existing regressions.
- Provide screenshots of the current/next strip, the Level 9 unlock, gallery, first fictional level and final Alien. Report catalog counts, distinct images, total bytes, unresolved licenses or visual review flags, migration details, tests actually run and how to regenerate the catalog safely.
