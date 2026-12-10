# Hermes design

Read this before any change to `docs/` (the landing page at https://hermes.solarityai.com) or `design/og.html` (the share card).

## Brief

| Point | Answer |
|---|---|
| Product | Hermes copies big open-weight AI models from Hugging Face into the user's own Google Drive, on a free Google Cloud VM |
| User | AI hobbyists, local-LLM people and ML engineers who are at ease in a terminal |
| Moment | They tapped a link in a social post, often on a phone, and decide in about 5 seconds |
| Decision | "Can I archive my models for $0, how many TB and days, and does my Drive plan fit?" |
| Primary action | Plan my archive, then Download queue.json, then Set up in 4 steps |
| Hardest screen | The first screen plus the archive planner: 20 rows, long repo names, live totals |

The full brief is in [design/brief.md](design/brief.md). The page has 7 parts in this order: hero, how it works, planner, setup, cost, questions, footer.

## Direction: Capacity map

A drafting-table page: a cool grey canvas with a faint 32 px grid, ink outlines, and 1 orange for the action. The signature is the block map: 1 block is 100 GB of Drive, 1 row is 1 TB, and the frame around the rows is the Google One plan that fits. The same blocks appear in the hero diagram, the planner, the favicon and the share card.

Why it won: owner pick on 2026-12-10. It is the only direction that shows the planner's answer (TB, plan, headroom) as a picture.

| Direction | Result | Reason |
|---|---|---|
| Capacity map | Picked | Shows the process and the plan size at a glance |
| Courier's ledger | Lost | Cleanest, but no process visual and the planner was hidden |
| Night relay console | Lost | Credible, but crowded on a phone |

## References

| Reference | Borrow | Belongs to the source |
|---|---|---|
| Disk-usage block maps (defragmenter views) | Storage drawn as equal blocks you can count | The animated shuffling |
| Engineering graph paper | A faint grid as the page ground | Blue-line printing, hand lettering |
| Transit and wiring diagrams | Labelled end stations joined by 1 line with an arrow | Route colors, station dots |
| Seat and capacity pickers | Tick an item, the map fills at once | Prices on seats |
| Printed data tables (IBM manuals) | Mono for ids and figures, rules instead of boxes | The corporate blue |

## Tokens

Defined in [docs/style.css](docs/style.css). Components use the roles, never raw values.

```css
:root{
  --canvas:#E9EEF3; --grid:#DCE3EB;      /* page ground and its 32 px grid lines */
  --panel:#F7F9FB; --raised:#FFFFFF;     /* quiet fills; card surfaces */
  --ink:#0E1B2C; --muted:#44536A;        /* text; metadata (on solid surfaces only) */
  --line:#C9D2DC; --control-line:#6A788C;/* dividers; field and control edges */
  --action:#FF5A1F; --action-hover:#FF7A47; --action-pressed:#0E1B2C; --on-action:#0E1B2C;
  --link:#0E1B2C; --focus:#0E1B2C; --selection:#0E1B2C;
  --success:#0F6B3E; --error:#A4161A; --disabled:#D5DBE3; --on-disabled:#4C586A;
  --label-hf:#FFD21E; --label-drive:#1A73E8;                       /* end labels only */
  --map-1:#0E1B2C; --map-2:#9AA7B6; --map-3:#44536A; --map-4:#C9D2DC; /* block tones */
  --font-display:"Bricolage Grotesque"; --font-body:"IBM Plex Sans"; --font-data:"IBM Plex Mono";
  --type-meta:.875rem; --type-body:1rem; --type-reading:1.125rem; --type-subhead:1.25rem;
  --type-section:1.5rem;                                   /* 14 16 18 20 24 px */
  --type-page:clamp(1.75rem,1.25rem + .75vw,2.25rem);      /* 28-36 px */
  --type-hero:clamp(2.5rem,1rem + 2.1vw,3.5rem);           /* 40-56 px */
  --leading-body:1.5; --leading-heading:1.25; --measure:68ch;
  --space-1:.25rem; --space-2:.5rem; --space-3:.75rem; --space-4:1rem;
  --space-6:1.5rem; --space-8:2rem; --space-12:3rem; --space-16:4rem;
  --space-inline:var(--space-2); --space-stack:var(--space-4);
  --space-card:var(--space-6);      /* 16 px on a phone */
  --space-section:var(--space-12);  /* 32 px on a phone, as padding on each side of a rule */
  --radius-control:.375rem; --radius-surface:.75rem;
  --motion-feedback:120ms;
}
```

| Pair | Ratio |
|---|---|
| Ink on canvas, grid, panel, raised | 13.3:1 or more |
| Muted on panel, raised | 7.3:1 or more |
| Ink on action orange | 5.5:1 |
| White on Drive blue (label, 16 px semibold) | 4.5:1 |
| Ink on Hugging Face yellow | 11.9:1 |

## Layout

| View | Composition |
|---|---|
| 360 px | 1 column, 16 px gutters. Map, then list, with the totals and Download as a bar fixed to the bottom of the planner |
| 1536 px | Hero: copy beside the flow diagram. Planner: totals and map (sticky) beside the list |
| 2560 px | The planner widens: bigger blocks, and license, task, likes and downloads become columns. Setup sits beside cost and questions. Prose stays at 68 characters |

- The model list is 1 panel with divider rows, never 1 card per model.
- Setup is 4 collapsible cards; questions are collapsible rows in 1 card.
- Section rules are 2 px ink lines; cards have a 2 px outline and no shadow.

## Brand invariants

- The brand is the text mark "Solarity AI". No logo, no mascot, no Greek clichés (columns, laurels).
- Never pink or magenta.
- Hugging Face yellow `#FFD21E` and Google Drive blue `#1A73E8` are third-party colors: use them only as the 2 end labels of the flow, never as Hermes' own color.
- Orange `#FF5A1F` has 1 job: the action (primary button, link underline, step marker).
- Real numbers only, from `docs/models.json` and the README. Days are `ceil(GB / 730)`.

## Do and don't

| Do | Don't |
|---|---|
| Put muted or 14 px text on a solid panel | Put small grey text straight on the grid |
| Use the 7 type roles (14, 16, 18, 20, 24, page, hero) | Add a one-off size such as 15 or 17 px |
| Take every gap from 4, 8, 12, 16, 24, 32, 48, 64 px | Use 10, 20 or 28 px |
| Keep targets 44 px on a phone, 24 px on desktop; pad inline links or make them a full row | Leave a bare text link as a tap target |
| Give each block tone a second cue (its number) | Rely on tone alone to tell models apart |
| Use commas or columns for row metadata | Chain facts with middle dots |
| Write verb + object ("Download queue.json") | Use "Unlock", "Seamless", "Supercharge", emoji or sparkle icons |
| Load data with `<script src="models.js">` | Fetch data at run time |

## States

Every planner state has a fixture: `?state=typical` (the default: 10 frontier models), `empty`, `sparse`, `dense`, `loading`, `error`, `long`, `success`. Keep them: the checks use them. The selection lives in the address as `?m=1,2,5`.

## Checks before a change ships

1. Run the design lint at 360, 1536 and 2560 px for `typical` and `dense`: 0 failed checks.
2. No sideways scroll at 360 px with every collapsible open.
3. Typical totals read 7.36 TB, 11 days, 10 TB; dense reads 9.50 TB, 14 days, 10 TB.
4. `docs/planner.js` stays under 20 KB, with no framework.

## Taste

- Owner picked Capacity map (2026-12-10).
- Cards keep their own height at 2560 px; a lone card never spans full width.
