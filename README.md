# Ali Zeeshan Enterprises: Company & Project Website (Next.js)

Multi-page website for **Ali Zeeshan Enterprises** (Builders & Real Estate Developers, Karachi), paired with the separate **Ali's Twin Tower** project site (`/alistwintower`).

## Run it

```bash
npm install
npm run dev        # http://localhost:3000
npm run build      # production build (fully static)
```

## Stack

- Next.js 16 (App Router) + React 19, TypeScript
- **Same layouts, two themes:** the company site at `/` uses the Ali's Twin Tower site's layouts (header, photo hero with a floating facts card, cards, dark feature grid, FAQ, closing band, footer), each site in its own colours:
  - Company site, "Zeeshan Black & Gold" from the Ali Zeeshan Enterprises logo: warm black (`#15120E` / `#0F0D0A`), the logo's gold gradient, ivory `#F6F2EA` / `#EFE9DD`. Its hero is a warm dusk photo, and the closing band carries the logo's line-art towers.
  - Ali's Twin Tower site: navy (`--navy-800` / `--navy-900`) and gold.
- Shared styles: `src/components/site.module.css` + `src/app/globals.css`. The company theme and its extra pieces (payment cards, timeline, form validation states, legal text) live in `src/components/company/company.module.css`: inside the company site the shared `--navy-*` tokens point to the logo's black, so the Twin Tower pages keep their navy
- Company site components live in `src/components/company/` (`Shell`, `Parts`, `ProjectTiles`, `StepRail`, `Form`); they reuse the Twin Tower components `Header`, `PageHero`, `ProjectTeaser`, `PaymentNotes`, `Marquee`, `MobileBar` and `Reveal`
- Self-hosted variable fonts via `next/font/local`: Archivo (wide headings), Newsreader (statements & editorial headings), Inter (body & UI)
- `lucide-react` icons; no extra runtime dependencies

## Two sites in one app

| Company site (Twin Tower layouts, black & gold) | Content |
| --- | --- |
| `/` | Hero over a warm dusk photo with a floating facts card (2019, ABAD, PEC, 6 projects), keyword marquee, company story, project photo tiles with status & type filters (dark band), why buy from us, Ali's Twin Tower teaser, Twin Tower payment cards, services, 5-step buying rail, booking office card + call/WhatsApp band, 6 FAQs, black closing band |
| `/projects` | Photo banner, filterable project tiles, Twin Tower teaser, booking office, CTA |
| `/projects/[slug]` | Photo banner, facts & highlights, gallery, contact card + enquiry form, related projects (dark band), CTA |
| `/payment-plans` | Six payment basics, Type A/B/C comparison table (dark band, from `APARTMENTS`), payment cards, extra charges & notes, call/WhatsApp band, CTA |
| `/buying-guide` | 5-step rail, payment basics, document checklist, possession (dark band), 6 FAQs, CTA |
| `/about` | Story collage with 2019 badge, how we work (icon cards), leadership, ABAD & PEC memberships, timeline (dark band), booking office, CTA |
| `/services` | 4 service photo cards with tags & links, 5-step project rail, booking office, CTA |
| `/updates` | Booking announcement (real) + example post format as photo cards |
| `/contact` | Contact card + validated site-visit form, map, booking office card |
| `/faq` | Grouped accordion (Company, Buying, Payment) + `FAQPage` JSON-LD |
| `/careers` | Enquiry note + contact card |
| `/privacy`, `/terms` | Draft legal pages (`noindex`, excluded from `sitemap.xml`) |

| Project site (`/alistwintower`, unchanged) | Content |
| --- | --- |
| `/alistwintower` | Hero with logo, story, highlights, apartment cards, payment snapshot, lifestyle, amenities, location |
| `/alistwintower/apartments` | Type A/B/C cards and comparison table |
| `/alistwintower/apartments/type-a` (`-b`, `-c`) | Floor plan, room-by-room close-ups, full payment schedule |
| `/alistwintower/payment-plans` | All three payment schedules, extra charges and notes |
| `/alistwintower/lifestyle` | Room cards and salient features |
| `/alistwintower/location` | Site office, Google Maps link |
| `/alistwintower/contact` | Book a visit form (tagged "Ali's Twin Tower site") |

## Real vs dummy content

**Real (confirmed by the client):**
- Company name `Ali Zeeshan Enterprises`, `"Builder & Real Estate Developer"`, registered `2019`
- Memberships: `ABAD` and `PEC` (membership numbers/categories to confirm)
- Phone and WhatsApp `+92 320 9281567` (0320 9281567), booking office `Ali's Twin Tower, Plot 25B, Scheme-33, Deh Songhal, Karachi`, hours `10:00 am – 8:00 pm` (days to confirm; exact map pin to confirm)
- Services: `Commercial Buildings`, `Real Estate Development`
- Project names: `Ali's Twin Tower`, `Zeeshan Pride`, `Ali's Tower`, `Ali Complex`, `Ali's Bridge View`, `Ali Skyline`
- Owner: `Kamran Ali Khan` (sole owner)
- All `Ali's Twin Tower` pricing, payment schedules, floor plans, features and FAQ in `src/lib/site.ts` and `src/lib/plans.ts`

**Dummy / placeholder (tagged `sample: true` in `src/lib/company.ts` and badged with `<Tag>` in UI):**
- Project sizes, years, locations and summaries for all 5 non-tower projects (`Zeeshan Pride`, `Ali's Tower`, `Ali Complex`, `Ali's Bridge View`, `Ali Skyline`)
- Company story (`STORY`), timeline years `2020`–`2022`, `Residential Apartments` and `Booking & Sales Support` wording, `PROCESS` steps
- Document checklist on `/buying-guide`, two example progress posts on `/updates`
- Draft email `info@alizeeshan.pk`, ABAD/PEC registration numbers, `/privacy` and `/terms` drafts (awaiting lawyer review)

## Images & how to swap in real photos

All photography for non-tower projects and company sections is representative and mapped centrally via `IMAGE_MAP`, `SERVICE_V2`, and `UPDATES` in `src/lib/company.ts`. Credits and audit verdicts live in `public/photos/CREDITS.md`.

To process, crop and warm-grade replacement photos with `sharp` (banners ≤ 350 KB, cards ≤ 160 KB, max long edge ≤ 2600 px):

```bash
node scripts/prepare-images.mjs
```

To replace a stock photo with a real site photo:
1. Drop the real high-resolution photo into `public/photos/` (matching or adding a slug entry in `IMAGE_MAP`).
2. Run `node scripts/prepare-images.mjs` (or compress ≤ 350 KB for banners, ≤ 160 KB for cards).
3. Update the caption/credit in `public/photos/CREDITS.md` and remove `"Representative image"` / `sample` tags once confirmed.

## SEO, forms & optional assistant

- `SITE_ORIGIN` (in `src/lib/site.ts`) uses `NEXT_PUBLIC_SITE_URL` (or Netlify `URL`) for canonical links, OpenGraph, `/sitemap.xml`, and `/llms.txt`.
- The enquiry / visit form posts to Netlify Forms (`public/__forms.html`, form name `estimate`), with Pakistani phone validation and click-to-call / WhatsApp fallback on error.
- Root site assistant: off by default. Set `NEXT_PUBLIC_ROOT_ASSISTANT=1` to mount the existing `TowerAssistant` on company pages without modifying any assistant code.
