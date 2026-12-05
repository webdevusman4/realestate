/**
 * Single source of truth for the sample site's content.
 * Items marked SAMPLE or CONFIRM are placeholders for the mock-up: replace them with the client's real details.
 */

export const SITE = {
  name: "Ali Zeeshan Enterprises",
  short: "Ali Zeeshan",
  tagline: "Builders & Real Estate Developers", // from the client's form: "Builder & Real Estate Developer"
  url: "https://alizeeshanenterprises.com", // confirmed by the client
  description:
    "Ali Zeeshan Enterprises is a Karachi-based builder and real estate developer, delivering commercial buildings and residential projects such as Ali's Twin Tower.",
  phone: "+92 320 9281567", // CONFIRM: this is the Twin Tower site office mobile from the brochure
  phoneHref: "tel:+923209281567",
  whatsappHref: "https://wa.me/923209281567", // CONFIRM: same number on WhatsApp?
  email: "info@alizeeshanenterprises.com", // confirmed by the client
  salesEmail: "sales@alizeeshanenterprises.com", // confirmed by the client
  hours: "7 days a week, 10:00 am – 8:00 pm", // confirmed by the client: open every day, no Friday break
  hoursOnly: "10:00 am – 8:00 pm",
  area: "Karachi",
  mapsHref: "https://www.google.com/maps/search/?api=1&query=Sector+25B+Deh+Songhal+Sumaira+Chowk+Scheme+33+Karachi", // CONFIRM: replace with the exact office pin
  mapEmbed: "https://www.google.com/maps?q=Sector+25B+Deh+Songhal+Sumaira+Chowk+Scheme+33+Karachi&z=15&output=embed", // CONFIRM: replace with the exact office pin
  /** Office address confirmed by the client. */
  address: "Sector 25B, Deh Songhal, near Sumaira Chowk, Scheme-33, Karachi",
  experience: "15+ years", // confirmed by the client; the registration year is not shown
};

/**
 * Public origin used for canonical links, social previews, the sitemap and llms.txt.
 * Netlify sets URL at build time; set NEXT_PUBLIC_SITE_URL once the real domain is live.
 */
export const SITE_ORIGIN = (process.env.NEXT_PUBLIC_SITE_URL || process.env.URL || SITE.url).replace(/\/$/, "");

export const NAV = [
  { label: "Home", href: "/" },
  { label: "About", href: "/about" },
  { label: "Services", href: "/services" },
  { label: "Projects", href: "/projects" },
  { label: "Contact", href: "/contact" },
] as const;

/** Real facts from the Twin Tower brochure and payment schedules. */
export const TOWER_STATS = [
  { value: 8, suffix: "", label: "Speedy lifts" },
  { value: 3, suffix: "", label: "Apartment types" },
  { value: 60, suffix: "", label: "Monthly instalments" },
  { value: 10, suffix: "%", label: "Off on full cash payment" },
];

export const TOWER_KEYWORDS = [
  "3, 4 & 5 Room Apartments",
  "American Kitchen",
  "Wooden Flooring",
  "Elegant False Ceiling",
  "Tiled Washrooms",
  "Covered Car Parking",
  "24/7 Security",
  "Speedy Lifts",
  "Easy Instalments",
  "Bank Loan Option",
];


export const TOWER_PROMISES = [
  { icon: "quote", title: "Clear, written prices", text: "Every payment is in the schedule: booking, instalments, finishing and possession." },
  { icon: "materials", title: "Premium finishes", text: "Wooden flooring, elegant false ceilings, sleek cabinetry and tiled washrooms." },
  { icon: "updates", title: "Easy instalments", text: "60 monthly and 10 half-yearly instalments, with a bank loan option." },
  { icon: "schedule", title: "10% off for cash", text: "A 10% discount on full cash payment at the time of booking." },
] as const;

/** How buying works, in general terms (confirmed by the client). Overseas buyers are welcome. */
export const PROCESS = [
  { title: "Visit", text: "Come to our office or call us. See the plans and ask anything you like." },
  { title: "Choose and book", text: "Pick your apartment or unit and pay the booking amount." },
  { title: "Pay in instalments", text: "Follow the payment schedule with monthly and half-yearly instalments." },
  { title: "Bank finance", text: "Bank financing is available. The office will explain the steps." },
  { title: "Possession", text: "Final payment, then keys in your hand. Overseas buyers are welcome to purchase too." },
];

export const PROJECT_TYPES = [
  "Apartment: Type A (3 bedrooms)",
  "Apartment: Type B (2 bedrooms)",
  "Apartment: Type C (1 bedroom)",
  "Commercial space or showroom",
  "Another project",
  "Something else",
];

/* ------------------------------------------------------------------------------------------------
 * Ali's Twin Tower: new apartment project (figures copied from the client's payment-schedule brochures).
 * CONFIRM items need checking with the client before going live.
 * ---------------------------------------------------------------------------------------------- */

export const TWIN_TOWER = {
  slug: "alistwintower",
  name: "Ali's Twin Tower",
  short: "Twin Tower",
  tagline: "Where Prestige Lives, Future Belongs.",
  kind: "Luxury Apartments & Showroom",
  summary:
    "Ultra luxury 3, 4 and 5 room apartments in Scheme-33, Karachi, with an American kitchen, wooden flooring and elegant false ceilings.",
  /** Text from the brochure ("The Project"). */
  story: [
    "Ali's Twin Tower is a prestigious and landmark development by Ali Zeeshan Enterprises, crafted with a vision to redefine the standards of modern living and commercial excellence. Standing tall as a symbol of architectural brilliance and thoughtful design, the project offers a perfect blend of luxury, comfort and functionality for discerning buyers and investors.",
    "The tower proudly presents 3, 4 & 5 Rooms Ultra Luxury Apartments, meticulously designed to cater to the refined tastes of modern families. Every apartment features spacious layouts, premium finishes, elegant interiors and abundant natural light, creating an environment where comfort meets sophistication.",
  ],
  location: "Scheme-33, Karachi",
  status: "Now booking",
  handover: "Expected 2031", // confirmed by the client
  features: [
    { title: "American kitchen", text: "Open kitchen joined to the dining and lounge area." },
    { title: "Wooden flooring", text: "Warm wooden floors in the bedrooms and living areas." },
    { title: "Elegant false ceiling", text: "Finished ceilings with lighting built in." },
    { title: "Private terrace", text: "A terrace attached to the bedrooms in every type." },
  ],
};

/** Salient features from the brochure. */
export const AMENITIES = [
  { icon: "masjid", title: "Masjid" },
  { icon: "parking", title: "Covered car parking" },
  { icon: "cctv", title: "CCTV cameras" },
  { icon: "security", title: "24/7 security system" },
  { icon: "lifts", title: "8 speedy lifts" },
  { icon: "play", title: "Children play area" },
  { icon: "lobby", title: "Lobby" },
  { icon: "standby", title: "Standby generator" }, // confirmed by the client
] as const;

/** "Unmatched Lifestyle" text from the brochure, one card per space. Images go in public/renders/<id>.jpg. */
export const LIFESTYLE = [
  { id: "kitchen", title: "American kitchen", text: "A modern American kitchen with premium fittings, sleek cabinetry and a smart layout." },
  { id: "washroom", title: "Tiled washrooms", text: "Elegantly finished with high-quality tiles and contemporary fixtures: clean, stylish and refreshing." },
  { id: "bedroom", title: "Main bedroom", text: "A private retreat with spacious dimensions, premium flooring and ample natural light." },
  { id: "living", title: "Living room", text: "A generous layout for relaxation and entertainment, made for family gatherings and social events." },
  { id: "drawing", title: "Drawing room", text: "A sophisticated, separate space for hosting guests with elegance and privacy." },
] as const;

export type PayRow = { label: string; amount: number };

export type Apartment = {
  slug: "type-a" | "type-b" | "type-c";
  type: string;
  rooms: number;
  beds: number;
  baths: number;
  headline: string;
  planAlt: string;
  /** Sizes read from the floor plan. */
  rooms_list: { name: string; size: string }[];
  schedule: PayRow[];
  /** Monthly instalment (paid 60 times). */
  monthly: number;
  cashPayable: number;
  loan: number;
  total: number;
};

/** Extra charges, same for every type. */
export const EXTRA_CHARGES = [
  { label: "Road facing charges", amount: 300000 },
  { label: "Corner charges", amount: 300000 },
  { label: "West open charges", amount: 300000 },
];

export const PAYMENT_NOTES = [
  "All installments must be paid by the 10th of each month.",
  "Allocation of the unit shall remain provisional until the company receives the full and final payment.",
  "All extra charges must be paid within 90 days from the date of booking.",
  "The cost of the unit does not include Ground Rent, Sub-Lease Execution, Documentation, Registration Charges, Connection and Meter Deposit Charges for Gas, Electricity, Water and Sewerage, etc. These additional charges and expenses, including any miscellaneous costs incurred by the Builder/Company in fulfilling departmental formalities, are payable separately by the Allottee on demand, as they are not included in the above-mentioned cost.",
  "The Terms & Conditions mentioned in the Application Form are an integral part of this Payment Schedule, and the Applicant/Allottee agrees to abide by them.",
  "A 10% discount is offered on full cash payment at the time of booking.",
  "All discounts are subject to regular payment compliance and will be adjusted in the final installments.",
];

export const APARTMENTS: Apartment[] = [
  {
    slug: "type-a",
    type: "Type A",
    rooms: 5,
    beds: 3,
    baths: 4, // confirmed by the client
    headline: "Three bedrooms, drawing room and a large kitchen and dining lounge.",
    planAlt: "Floor plan of Type A: three bedrooms with attached baths, terrace, drawing room and kitchen with dining lounge",
    rooms_list: [
      { name: "Bedrooms (3)", size: "11'-6\" × 13'-4\"" },
      { name: "Drawing room", size: "14' × 14'" },
      { name: "Baths (4)", size: "8' × 5' (three), 5'-6\" × 7'" },
      { name: "Kitchen, dining & lounge", size: "Open plan" },
      { name: "Terrace", size: "Large terrace" },
      { name: "Balcony", size: "8' × 3'" },
    ],
    schedule: [
      { label: "Booking", amount: 750000 },
      { label: "On allocation", amount: 750000 },
      { label: "On confirmation", amount: 750000 },
      { label: "On start of work", amount: 750000 },
      { label: "60 monthly installments (150,000 × 60)", amount: 9000000 },
      { label: "10 half-yearly installments (200,000 × 10)", amount: 2000000 },
      { label: "12 slab casting (150,000 × 12)", amount: 1800000 },
      { label: "On finishing", amount: 850000 },
      { label: "On possession", amount: 850000 },
    ],
    monthly: 150000,
    cashPayable: 17500000,
    loan: 7500000,
    total: 25000000,
  },
  {
    slug: "type-b",
    type: "Type B",
    rooms: 4,
    beds: 2,
    baths: 3,
    headline: "Two bedrooms with attached baths, drawing room and an open kitchen and dining lounge.",
    planAlt: "Floor plan of Type B: two bedrooms with attached baths, terrace, drawing room and kitchen with dining lounge",
    rooms_list: [
      { name: "Bedrooms (2)", size: "11'-6\" × 16'" },
      { name: "Drawing room", size: "12'-6\" × 14'" },
      { name: "Baths (3)", size: "7' × 5'" },
      { name: "Kitchen, dining & lounge", size: "16'-5\" × 11'-6\"" },
      { name: "Terrace", size: "8'-7\" × 4'-1\"" },
    ],
    schedule: [
      { label: "Booking", amount: 650000 },
      { label: "On allocation", amount: 650000 },
      { label: "On confirmation", amount: 650000 },
      { label: "On start of work", amount: 650000 },
      { label: "60 monthly installments (100,000 × 60)", amount: 6000000 },
      { label: "10 half-yearly installments (150,000 × 10)", amount: 1500000 },
      { label: "12 slab casting (100,000 × 12)", amount: 1200000 },
      { label: "On finishing", amount: 650000 },
      { label: "On possession", amount: 681000 },
    ],
    monthly: 100000,
    cashPayable: 12631000,
    loan: 5000000,
    total: 17631000,
  },
  {
    slug: "type-c",
    type: "Type C",
    rooms: 3,
    beds: 1,
    baths: 2,
    headline: "One bedroom with a wardrobe, drawing room and a kitchen with dining and TV lounge.",
    planAlt: "Floor plan of Type C: one bedroom with bath and terrace, drawing room and kitchen with dining and TV lounge",
    rooms_list: [
      { name: "Bedroom", size: "11'-6\" × 16', with wardrobe" },
      { name: "Drawing room", size: "12'-4\" × 13'-6\"" },
      { name: "Baths (2)", size: "7' × 7' and 5' × 7'" },
      { name: "Kitchen, dining & TV lounge", size: "15' × 11'-6\"" },
      { name: "Terrace", size: "5' × 5'-6\"" },
    ],
    schedule: [
      { label: "Booking", amount: 350000 },
      { label: "On allocation", amount: 350000 },
      { label: "On confirmation", amount: 350000 },
      { label: "On start of work", amount: 350000 },
      { label: "60 monthly installments (75,000 × 60)", amount: 4500000 },
      { label: "10 half-yearly installments (100,000 × 10)", amount: 1000000 },
      { label: "12 slab casting (100,000 × 12)", amount: 1200000 },
      { label: "On finishing", amount: 600000 }, // CONFIRM: photo is blurry; 600,000 makes the cash total add up
      { label: "On possession", amount: 414000 },
    ],
    monthly: 75000,
    cashPayable: 9114000,
    loan: 3900000,
    total: 13014000,
  },
];

export const rs = (n: number) => `Rs ${n.toLocaleString("en-PK")}`;

/* ------------------------------------------------------------------------------------------------
 * Company-level content for the Ali Zeeshan Enterprises portfolio site (the project site has its own, above).
 * ---------------------------------------------------------------------------------------------- */

export const KEYWORDS = [
  "Commercial Buildings",
  "Real Estate Development",
  "Residential Apartments",
  "Plazas & Showrooms",
  "ABAD Member",
  "PEC Registered",
  "Booking & Sales",
  "Project Management",
];

/** Company values, from the brochure's About text. */
export const PROMISES = [
  { icon: "quote", title: "Integrity", text: "Clear prices and honest dealing, written down for every client." },
  { icon: "materials", title: "Quality products", text: "Quality products and reliable services for our valued customers." },
  { icon: "updates", title: "Customer satisfaction", text: "A dedicated team and a customer-centric approach." },
  { icon: "schedule", title: "Timely delivery", text: "Long-term relationships built on trust and on-time delivery." },
] as const;

/** Base path of the Ali's Twin Tower project site. */
export const TT = "/alistwintower";

export const TOWER_NAV = [
  { label: "Home", href: TT },
  { label: "Apartments", href: `${TT}/apartments` },
  { label: "Payment plans", href: `${TT}/payment-plans` },
  { label: "Lifestyle", href: `${TT}/lifestyle` },
  { label: "Location", href: `${TT}/location` },
  { label: "Contact", href: `${TT}/contact` },
] as const;

/** Site office, from the brochure. */
export const TOWER_OFFICE = {
  name: "Ali's Twin Towers site office",
  address: "Sector 25B, Deh Songhal, near Sumaira Chowk, Scheme-33, Karachi",
  phone: "+92 320 9281567",
  phoneHref: "tel:+923209281567",
  whatsappHref: "https://wa.me/923209281567", // CONFIRM: same number on WhatsApp?
  mapsHref: "https://www.google.com/maps/search/?api=1&query=Sector+25B+Deh+Songhal+Sumaira+Chowk+Scheme+33+Karachi",
  /** Embeddable map (no API key). CONFIRM the pin lands on the site; send a Google Maps link or coordinates if not. */
  mapEmbed: "https://www.google.com/maps?q=Sector+25B+Deh+Songhal+Sumaira+Chowk+Scheme+33+Karachi&z=14&output=embed",
  email: "alitwintower@alizeeshanenterprises.com", // confirmed by the client
  hours: "7 days a week, 10:00 am – 8:00 pm", // confirmed by the client
};

/** WhatsApp link that opens with a ready-typed message. */
export const waLink = (href: string, text: string) => `${href}?text=${encodeURIComponent(text)}`;

/** FAQ for the project site. Every answer uses confirmed brochure / payment-schedule facts only. */
export const TOWER_FAQ: { q: string; a: string }[] = [
  {
    q: "Where is Ali's Twin Tower?",
    a: `Ali's Twin Tower is at ${TOWER_OFFICE.address}. The site office number is ${TOWER_OFFICE.phone}.`,
  },
  {
    q: "What apartment types are available, and what do they cost?",
    a: APARTMENTS.map((a) => `${a.type} is a ${a.rooms}-room apartment with ${a.beds} bedroom${a.beds > 1 ? "s" : ""} and ${a.baths} bathrooms, total cost ${rs(a.total)}`).join("; ") + ".",
  },
  {
    q: "How does the payment plan work?",
    a: "You pay a booking amount, then on allocation, confirmation and start of work, followed by 60 monthly instalments, 10 half-yearly instalments, 12 slab-casting payments, and the final payments on finishing and possession. The full schedule for each type is on the Payment plans page.",
  },
  {
    q: "Is a bank loan available?",
    a: `Each payment schedule shows an expected bank loan: ${APARTMENTS.map((a) => `${a.type} ${rs(a.loan)}`).join(", ")}. Please ask the site office for the loan details that apply to you.`,
  },
  {
    q: "Is there a discount for paying in cash?",
    a: "Yes. A 10% discount is offered on full cash payment at the time of booking. Discounts are subject to regular payment compliance and are adjusted in the final instalments.",
  },
  {
    q: "Are there any extra charges?",
    a: `Road facing, corner and west open units each carry an extra charge of ${rs(EXTRA_CHARGES[0].amount)}, payable within 90 days of booking. The unit cost does not include ground rent, sub-lease execution, documentation, registration, or gas, electricity, water and sewerage connection and meter deposits, which are paid separately.`,
  },
  {
    q: "What comes with each apartment?",
    a: "Every apartment has a modern American kitchen, wooden flooring, elegant false ceilings, tiled washrooms, a separate drawing room and a terrace or balcony, with plenty of natural light.",
  },
  {
    q: "What facilities does the building have?",
    a: "A masjid, covered car parking, CCTV cameras, a 24/7 security system, 8 speedy lifts, a children's play area and a lobby.",
  },
  {
    q: "Can I rent an apartment?",
    a: "The project's brochure and payment schedules cover buying an apartment. For anything else, please call the site office.",
  },
  {
    q: "How do I book a visit?",
    a: `Call ${TOWER_OFFICE.phone}, message the site office on WhatsApp, or send the form on the Contact page, and the team will arrange a visit.`,
  },
];
