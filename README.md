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
| `/` | Hero over a warm dusk photo with a floating facts card (15+ years, ABAD, PEC, 5 projects), keyword marquee, company story, project photo tiles with status & type filters (dark band), why buy from us, Ali's Twin Tower teaser, Twin Tower payment cards, services, 5-step buying rail, booking office card + call/WhatsApp band, 6 FAQs, black closing band |
| `/projects` | Photo banner, filterable project tiles, Twin Tower teaser, booking office, CTA |
| `/projects/[slug]` | Photo banner, facts & highlights, gallery, contact card + enquiry form, related projects (dark band), CTA |
| `/payment-plans` | Six payment basics, Type A/B/C comparison table (dark band, from `APARTMENTS`), payment cards, extra charges & notes, call/WhatsApp band, CTA |
| `/buying-guide` | 5-step rail, payment basics, document checklist, possession (dark band), 6 FAQs, CTA |
| `/about` | Story collage with a 15+ years badge, how we work (icon cards), leadership, ABAD & PEC memberships, timeline (dark band), booking office, CTA |
| `/services` | 4 service photo cards with tags & links, 5-step buying rail, booking office, CTA |
| `/updates` | Booking announcement (real) + example post format as photo cards |
| `/contact` | Contact card + validated site-visit form, map, booking office card |
| `/faq` | Grouped accordion (Company, Buying, Payment) + `FAQPage` JSON-LD |
| `/careers` | Enquiry note + contact card |
| `/privacy`, `/terms` | Draft legal pages (`noindex`, excluded from `sitemap.xml`) |

| Project site (`/alistwintower`) | Content |
| --- | --- |
| `/alistwintower` | Hero with logo, story, highlights, apartment cards, payment snapshot, lifestyle, amenities, location |
| `/alistwintower/apartments` | Type A/B/C cards and comparison table |
| `/alistwintower/apartments/type-a` (`-b`, `-c`) | Floor plan, room-by-room close-ups, full payment schedule |
| `/alistwintower/apartments/3d-tour` (Type A), `/type-b`, `/type-c`, `/rooftop` | 3D tour: film with a button for every room, full tour, free walk (joysticks, W A S D, arrow keys, map), 3D view from above with 360° rooms |
| `/alistwintower/payment-plans` | All three payment schedules, extra charges and notes |
| `/alistwintower/lifestyle` | Room cards and salient features |
| `/alistwintower/location` | Site office, Google Maps link |
| `/alistwintower/contact` | Book a visit form (tagged "Ali's Twin Tower site") |

## Real vs dummy content

**Real (confirmed by the client):**
- Company name `Ali Zeeshan Enterprises`, `"Builder & Real Estate Developer"`, `15+ years of experience` (the registration year is not shown)
- Memberships: `ABAD` (no. `F.M.2540`) and `PEC` (registration category still to confirm)
- Phone `+92 320 9281567`; office `Sector 25B, Deh Songhal, near Sumaira Chowk, Scheme-33, Karachi`; open `7 days a week, 10:00 am – 8:00 pm`
- Emails: `info@alizeeshanenterprises.com` (company), `alitwintower@alizeeshanenterprises.com` (Twin Tower), `sales@alizeeshanenterprises.com`; domain `alizeeshanenterprises.com`
- Services: Commercial Buildings, Real Estate Development, Residential Apartments
- Projects: `Ali's Twin Tower` (booking, handover expected 2031), `Ali's Tower` (completed 2025), `Ali's Heights` (completed 2020), `Jiwani Heights` (completed 2012), all three at 17B near Sachal Mor, Scheme-33; `Ali's Bridge View` (upcoming, near Jamali Bridge, Scheme-33)
- Photos of Ali's Tower, Ali's Heights and Jiwani Heights
- Owner names: `Kamran Ali Khan`, `Shariq Aziz` (roles are sample placeholders)
- All `Ali's Twin Tower` pricing, payment schedules, floor plans, features and FAQ in `src/lib/site.ts` and `src/lib/plans.ts`. Type A has 4 bathrooms and the building has a standby generator (confirmed). The Type C "On finishing" amount (Rs 600,000) is still to confirm.

**Still placeholder:**
- Ali's Bridge View image (stock photo), director roles, `Booking & Sales Support` wording
- Document checklist on `/buying-guide`, two example progress posts on `/updates`
- `/privacy` and `/terms` drafts (awaiting lawyer review), the exact office map pin, the PEC category, and whether the WhatsApp number matches the phone number

## 3D tour

- Page: `src/app/alistwintower/apartments/3d-tour/`. Parts: `src/components/tour3d/` (`Tour3D.tsx` the page with the film, `FreeWalk.tsx` the free walk, `walk3d.js` its WebGL engine, `tour-player.js` the film player, which is the owner's file and stays unchanged). Names, sizes and texts: `src/lib/tour3d.ts`.
- Files: `public/tour3d/film/` (302 MB) and `public/tour3d/walk/` (25 MB). A visitor only loads the apartment that is open: the still picture, the first loop (about 1 MB on a phone), a room's clips when its button is pointed at or pressed, and the free walk (4 to 6 MB) when it is started.
- After changing any of these files run `node tour3d/walk/manifest.mjs`: it writes `src/lib/tour3d-media.json` (order, times, sizes and the version in every address).
- How they are made and checked: `tour3d/walk/README.md` and `tour3d/walk/free/README.md`. Everything shown is an artist's impression; the rooftop is a first concept.

## Forms and email

Both forms post to Netlify Forms (registered in `public/__forms.html`): `company-visit` (company site) and `twin-tower` (Twin Tower site). Who receives the emails is set in the Netlify dashboard under Forms, then Form notifications.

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

## Deploy (Hostinger)

This site is deployed to Hostinger Node.js hosting. These points come from a crash on another Next.js site; the reasons are recorded here so they are not lost.

- **Build with webpack, not Turbopack.** `package.json` sets `"build": "next build --webpack"`. Hostinger's build servers crash when Turbopack runs `globals.css` through PostCSS (`node process exited before we could connect to it`). `"dev"` stays on Turbopack.
- **Build-time packages go in `dependencies`.** If this project ever adds Tailwind, put `tailwindcss` and `@tailwindcss/postcss` in `dependencies` (not `devDependencies`) so the build server installs them. It does not use Tailwind today, so there is nothing to move.
- **Standalone output is not used.** The site starts with `npm start` (`next start`) and `next.config.ts` has no `output: "standalone"`. If standalone output is ever turned on and the site is started with `server.js`, a Turbopack build leaves the site without CSS, scripts or images (404s). In that case add `scripts/copy-standalone-assets.mjs` and run it as the `postbuild` script. It copies `public/` to `.next/standalone/public` and `.next/static/` to `.next/standalone/.next/static`, only if `.next/standalone` exists:

  ```js
  import { cpSync, existsSync } from "node:fs";
  const out = ".next/standalone";
  if (existsSync(out)) {
    cpSync("public", `${out}/public`, { recursive: true });
    cpSync(".next/static", `${out}/.next/static`, { recursive: true });
  }
  ```
- **Keep `next` and `eslint-config-next` on the latest patched version** (both are on 16.5.0 now) and run `npm audit` before each deploy. It reports 0 vulnerabilities today.
- **Form emails** are set in the Netlify dashboard (see "Forms and email" above), which applies only if the site is also served through Netlify. On Hostinger the forms need their own handler: Netlify Forms do not work on Hostinger.
