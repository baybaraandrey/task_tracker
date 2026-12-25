# Exercise Tracker — Review solved exercises inline

Implement this feature in the existing repository. Locate the Solved History route, its data query, the exercise detail view and existing pagination controls. Follow project conventions and reuse the exercise preview renderer. Make the changes, run the tests and verify the UI.

## What the user should experience

I can filter my history to Mathematics → Calculus → Chapter 8, unfold exercise 8.4-18, read the original question, enlarge my handwritten solution and review my comments without leaving the table. I can collapse it and immediately review another exercise. Use these examples only for verification.

## Keep the compact table

- Preserve the existing Solved History title, count, theme, row density and columns in order — Solved, Exercise, Subject, Book, Chapter, Action. Keep the Open link to the full exercise page for editing.
- Start with all rows collapsed on every fresh load. Add a small disclosure button beside the exercise number. Clicking the button or any non-interactive part of the summary row toggles its details. Open and other links must keep their own behavior without toggling the row. Support Enter and Space on the button, visible focus, an accessible name including the exercise number, aria-expanded and aria-controls.
- Insert one full-width detail row immediately below the selected row. Allow several rows to stay open independently. Key expansion and detail requests by stable record identifiers so repeated exercise numbers across books cannot mix content. Keep the current scroll position when opening a row.

## Inline review

- Show all saved exercise images, solution images, solution text or notes, and comments, including image captions or comments where present. Preserve the existing order, image associations and formatting. Some entries have only photos of handwritten work. Never require text before showing images.
- Use the same safe Markdown and LaTeX rendering as the exercise preview, including after asynchronous loading. Fit images within the available width, preserve aspect ratio and let users enlarge a photo to read handwriting without losing their place. Reuse the existing image viewer if available.
- Skip empty sections. If the entire entry is empty, show a short message and keep Open available. Show loading and retry states within the affected row. A missing image must leave the rest of the solution readable.
- Keep review read-only. Expanding a row must never change solved status, timestamps, XP or notes. Reuse existing authorized data access. Load heavy details and images on demand, avoid per-row detail requests on initial load and reuse loaded data on repeat expansions within the page. Prevent stale responses from populating another row.

## Find and order exercises

- Place three compact dropdowns above the table for Subject, Book and Chapter, each defaulting to All. Include a single Clear filters action. Allow individual filters and combinations. Narrow book and chapter options using the chosen parent filters. Clear dependent selections only when invalid. Distinguish duplicate titles and chapter numbers using their parent context and stable IDs.
- Derive filter choices from the user's full solved history, including records on other pages. Keep the original total visible and show the matching count when filtered. Provide a clear way to reset an empty result.
- Make Solved, Subject, Book and Chapter headers sortable in both directions. Default to most recently solved first. Show the active direction visually and with aria-sort. Use actual solve timestamps, case-insensitive title ordering and natural chapter order so 2 precedes 10. Prefer the book's existing chapter order for appendices and special chapters. Break ties consistently with solve time and a unique record ID.
- Reuse pagination if present. Otherwise use 25 exercises per page with Previous, Next, page number and total pages. Disable unavailable actions. Detail rows never count toward page size.
- Apply filters, then sorting, then pagination across the complete matching dataset. Follow existing server-side query patterns where available. Validate query parameters and allow only supported sort fields. Reset to page one after filter or sort changes. Preserve filters and ordering across pages. Keep page, filters and sorting in the URL so Back from Open restores the same list. Clamp invalid pages gracefully.

## Verify before finishing

1. Test with more than one page, two books with overlapping exercise numbers, chapters 2 and 10 and equal solve timestamps. Verify every sort direction, combined filters, reset, page boundaries and stable ordering without missing or duplicated entries.
2. Expand two exercises, collapse one, reopen it and verify the correct content and image order. Check text-only, images-only, mixed content with formulas and comments, empty details and a failed request. Verify keyboard operation and Open followed by Back.
3. Confirm the collapsed view stays compact on desktop and narrow screens. Check that enlarged images and long equations remain usable. Verify no hidden detail requests on initial load and no changes to stored progress.
4. Run the relevant tests and build. Add focused regression tests using existing tooling. Report the files changed, checks passed and anything unverified. Include collapsed and expanded screenshots if browser tooling is available.

Keep the change confined to Solved History and the shared code it needs. Avoid unrelated redesigns, new dashboards and changes to the exercise editor or scoring system.
