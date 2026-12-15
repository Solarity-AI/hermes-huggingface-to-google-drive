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

## Direction: Capacity map, Solarity AI blue brand, 2026-12-10

A night-sky page in the Solarity AI blue palette: a Deep navy ground, Midnight cards with Navy line edges, Cerulean for the action, Sky for links and focus, and 1 warm word in Sunlight. The header carries the sun mark and the 2 px Horizon line; 1 soft Sky glow sits behind the hero; the footer is the Solarity AI band. The signature is still the block map: 1 block is 100 GB of Drive, 1 row is 1 TB, and the frame around the rows is the Google One plan that fits. The same blocks appear in the hero diagram, the planner and the share card.

Every color, font and logo rule comes from the brand kit (github.com/Solarity-AI/solarity-brand-and-press-kit: `brand/colors`, `brand/typography`, `brand/logos`). The old 32 px grid is gone: the map carries the drafting idea alone.

| Direction | Result | Reason |
|---|---|---|
| Capacity map | Picked | Shows the process and the plan size at a glance |
| Courier's ledger | Lost | Cleanest, but no process visual and the planner was hidden |
| Night relay console | Lost | Credible, but crowded on a phone |

## References

| Reference | Borrow | Belongs to the source |
|---|---|---|
| Disk-usage block maps (defragmenter views) | Storage drawn as equal blocks you can count | The animated shuffling |
| Engineering graph paper | Ruled, countable squares for the map | The page-wide grid, hand lettering |
| Transit and wiring diagrams | Labelled end stations joined by 1 line with an arrow | Route colors, station dots |
| Seat and capacity pickers | Tick an item, the map fills at once | Prices on seats |
| Printed data tables (IBM manuals) | Mono for ids and figures, rules instead of boxes | The corporate blue |

## Tokens

Defined in [docs/style.css](docs/style.css). Components use the roles, never raw values.

```css
:root{
  --canvas:#0D1120; --card:#161B3D; --raised:#1F225C; --well:#0D1120; /* Deep navy; Midnight; Navy; insets in a card */
  --line:#2A2F6B; --control-line:#94A8C4;   /* Navy line dividers; Haze control edges and hatch */
  --ink:#F3F7FC; --soft:#C3D3E6; --muted:#94A8C4;   /* Cloud; Mist; Haze */
  --action:#0077B6; --action-hover:#00669A; --on-action:#FFFFFF; /* Cerulean; Deep cerulean; white only here */
  --link:#90E0EF; --focus:#90E0EF; --selection:#90E0EF;   /* Sky */
  --accent:#48CAE4; --eyebrow:#BAE6FD;   /* Azure; Ice */
  --highlight:#FFD166;   /* Sunlight: a few words or 1 badge per screen */
  --success:#48CAE4; --error:#FFD166; --disabled:#0D1120; --on-disabled:#94A8C4;
  --label-hf:#FFD21E; --label-drive:#1A73E8;   /* third-party: an 8 px dot in the 2 end labels */
  --map-1:#BAE6FD; --map-2:#94A8C4; --map-3:#0077B6; --map-4:#48CAE4;   /* Ice, Haze, Cerulean, Azure */
  --glow:rgba(0,119,182,.24);   /* Sky glow, behind the hero only */
  --horizon:linear-gradient(90deg,#90E0EF,#0077B6,#FFD166);   /* 2 px under the header */
  --font-display:Newsreader,Georgia,serif;   /* headings */
  --font-body:Manrope,Arial,sans-serif;      /* body, controls, labels, figures */
  --font-data:"IBM Plex Mono";               /* repo ids, commands and code only */
  --type-meta:.875rem; --type-body:1rem; --type-reading:1.125rem; --type-subhead:1.25rem;
  --type-section:1.5rem;                                   /* 14 16 18 20 24 px */
  --type-page:clamp(2rem,1.25rem + 1vw,2.75rem);           /* 32-44 px */
  --type-hero:clamp(2.75rem,1rem + 2.6vw,4rem);            /* 44-64 px */
  --leading-body:1.6; --leading-heading:1.25; --leading-figure:1.4; --measure:68ch; --caps:.04em;
  --space-1:.25rem; --space-2:.5rem; --space-3:.75rem; --space-4:1rem; --space-6:1.5rem;
  --space-8:2rem; --space-12:3rem; --space-16:4rem; --space-24:6rem;
  --space-card:var(--space-6);      /* 16 px on a phone */
  --space-section:var(--space-24);  /* 48 px on a phone, as padding on each side of a rule */
  --radius-control:.5rem; --radius-surface:1rem; --motion-feedback:120ms;
}
```

| Pair | Ratio |
|---|---|
| Cloud, Mist, Haze on Deep navy | 17.5, 12.3, 7.7:1 |
| Cloud, Mist, Haze on Midnight (cards) | 15.5, 11.0, 6.9:1 |
| Haze on Navy (chips), the lowest text pair | 6.0:1 |
| White on Cerulean, on Deep cerulean | 4.9, 6.2:1 |
| Sky, Sunlight on Midnight | 11.2, 11.6:1 |
| Map tones on the Deep navy well: Ice, Haze, Cerulean, Azure | 14.2, 7.7, 3.9, 9.7:1 |
| The same tones on Midnight (empty part of a cell, row swatches) | 12.6, 6.9, 3.4, 8.6:1 |
| Neighbours in turn: Ice-Haze, Haze-Cerulean, Cerulean-Azure, Azure-Ice | 1.8, 2.0, 2.5, 1.5:1 |
| Tones 2 apart: Ice-Cerulean, Haze-Azure (also differ in saturation) | 3.7, 1.3:1 |

## Layout

| View | Composition |
|---|---|
| 360 px | 1 column, 16 px gutters. Map, then list, with the totals and Download as a bar fixed to the bottom of the planner |
| 1536 px | Hero: copy beside the flow diagram. Planner: totals and map (sticky) beside the list |
| 2560 px | The planner widens: bigger blocks, and license, task, likes and downloads become columns. Setup sits beside cost and questions. Prose stays at 68 characters |

- The model list is 1 panel with divider rows, never 1 card per model.
- Setup is 4 collapsible cards; questions are collapsible rows in 1 card.
- Section rules and card outlines are 2 px Navy line; no shadows. Insets inside a card (inputs, code, the map frame) use the Deep navy well.

## Brand invariants

- Write "Solarity AI" (2 words); the legal name "Solarity AI LLC" only in the copyright line.
- The sun mark is the kit's PNG, copied byte for byte into `docs/assets/`: never redrawn, recolored or cropped, with clear space of at least a quarter of its width. It sits in the header, under the hero buttons, in the footer and on the share card, always on navy.
- No white or very light surface. White is only the text and tick on Cerulean. Cerulean is a fill, never a text color.
- Sunlight `#FFD166` is the 1 warm accent: "your Google Drive." in the hero ("Google Drive." on the share card), the "fits" plan chip in the planner, and the error notice. Sun yellow `#FFCD07` belongs to the logo.
- Never pink or magenta. The kit has no red or green, so success is Azure and an error is Sunlight, each with an icon and plain words.
- Hugging Face yellow and Google Drive blue are third-party colors. Both are now an 8 px dot inside a Navy end label, never a fill: a yellow tab next to Sunlight would read as a second warm accent and as Hermes' own color.
- Block tones are 4 different kit tones (Ice, Haze, Cerulean, Azure), so any 2 picked models differ even when the ones between them are unticked. The kit has 1 dark tone that holds 3:1 on navy (Cerulean; Deep cerulean is 2.8:1), so the light tones differ by lightness and saturation: the model number stays the second cue, and the hatch marks headroom.
- Small caps labels (the hero eyebrow, form labels, table heads, footer column titles) are Manrope caps at .04em, at most 6 on a view.
- Real numbers only, from `docs/models.json` and the README. Days are `ceil(GB / 730)`. No claims about Solarity AI beyond the kit.

## Do and don't

| Do | Don't |
|---|---|
| Keep a solid color under all text | Put body text on the glow or a gradient |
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
- Owner (2026-12-10): no white or very light pages; rich blended colors; lots of spacing; much more Solarity AI branding.
- Cards keep their own height at 2560 px; a lone card never spans full width.
- Data pages: a page whose list or table can grow past about 20 items ships with every data operation that fits its data: search, filters, sorting, grouping, paging or "show more", a count ("12 of 340"), bulk actions and filter state kept in the address; check this whenever such a page is built or changed.
