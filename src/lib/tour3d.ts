/**
 * The 3D tour page (/alistwintower/apartments/3d-tour): what can be visited, and the names and sizes shown there.
 * The films are in public/tour3d/film, the files of the free walk in public/tour3d/walk. tour3d-media.json lists both;
 * after changing any of them run: node tour3d/walk/manifest.mjs
 */
import media from "./tour3d-media.json";
import { PLANS } from "./plans";
import { TT } from "./site";

export type SetKey = "type-a" | "type-b" | "type-c" | "rooftop";
export const SET_KEYS: readonly SetKey[] = ["type-a", "type-b", "type-c", "rooftop"];

/** Name of a place and the line under it (its size, as printed on the plan). */
export type Place = readonly [name: string, info: string];

export type TourSet = {
  key: SetKey;
  name: string;
  /** Under the name on its tab. */
  short: string;
  title: string;
  about: string;
  note: string;
  /** Places of the film, by the id of their clips. */
  film: Record<string, Place>;
  /** Places of the free walk, by the id of the room in scene.json, in the order of the list. */
  walk: Record<string, Place>;
  /** Walking speed: the rooftop is large. */
  speed?: number;
  /** Name for the ground between the places. */
  between?: string;
  /** Apartment shown by the 3D view from above (public/tour3d/index.html). There is none of the rooftop. */
  view?: "a" | "b" | "c";
};

const size = (type: keyof typeof PLANS, id: string) => PLANS[type].rooms.find((r) => r.id === id)?.size ?? "";

const APARTMENT = "Artist's impression. Room sizes follow the printed floor plan. Furniture, colours, bathrooms and finishes show how the apartment can look and may differ.";
const ROOF = "Artist's impression. The rooftop is a first concept: its layout, sizes and equipment may change.";

export const SETS: Record<SetKey, TourSet> = {
  "type-a": {
    key: "type-a",
    name: "Type A",
    short: "3 bedrooms",
    title: "Step inside Type A.",
    about: "Three bedrooms, a drawing room, lounge, kitchen, four baths and a terrace.",
    note: APARTMENT,
    view: "a",
    film: {
      lounge: ["Lounge", "Kitchen and dining"],
      drawing: ["Drawing room", size("type-a", "drawing")],
      "bedroom-1": ["Bedroom 1", size("type-a", "bed-1")],
      "bedroom-2": ["Bedroom 2", size("type-a", "bed-2")],
      "bedroom-3": ["Bedroom 3", size("type-a", "bed-3")],
      terrace: ["Terrace", "Open air"],
    },
    walk: {
      living: ["Kitchen and dining", "16'-5\" wide"],
      lounge: ["Lounge", "10' wide"],
      drawing: ["Drawing room", size("type-a", "drawing")],
      bed1: ["Bedroom 1", size("type-a", "bed-1")],
      bed2: ["Bedroom 2", size("type-a", "bed-2")],
      bed3: ["Bedroom 3", size("type-a", "bed-3")],
      bath1: ["Bath 1", size("type-a", "bath-1")],
      bath2: ["Bath 2", size("type-a", "bath-2")],
      bath3: ["Bath 3", size("type-a", "bath-3")],
      bath4: ["Bath 4", size("type-a", "bath-4")],
      balcony: ["Balcony", size("type-a", "balcony")],
      terrace: ["Terrace", "9' × 11'-11\""],
    },
  },
  "type-b": {
    key: "type-b",
    name: "Type B",
    short: "2 bedrooms",
    title: "Step inside Type B.",
    about: "Two bedrooms, a drawing room, lounge, kitchen, three baths and a terrace.",
    note: APARTMENT,
    view: "b",
    film: {
      lounge: ["Lounge", "Kitchen and dining"],
      drawing: ["Drawing room", size("type-b", "drawing")],
      "bedroom-1": ["Bedroom 1", size("type-b", "bed-1")],
      "bedroom-2": ["Bedroom 2", size("type-b", "bed-2")],
      terrace: ["Terrace", size("type-b", "terrace")],
    },
    // The sizes printed for the baths do not fit the measurements around them, so none are shown.
    walk: {
      living: ["Kitchen and dining", size("type-b", "living")],
      lounge: ["Lounge", ""],
      drawing: ["Drawing room", size("type-b", "drawing")],
      bed1: ["Bedroom 1", size("type-b", "bed-1")],
      bed2: ["Bedroom 2", size("type-b", "bed-2")],
      bath1: ["Bath 1", ""],
      bath2: ["Bath 2", ""],
      bath3: ["Bath 3", ""],
      terrace: ["Terrace", size("type-b", "terrace")],
    },
  },
  "type-c": {
    key: "type-c",
    name: "Type C",
    short: "1 bedroom",
    title: "Step inside Type C.",
    about: "One bedroom, a drawing room, lounge, kitchen, two baths and a terrace.",
    note: APARTMENT,
    view: "c",
    film: {
      lounge: ["Lounge", "Kitchen and dining"],
      drawing: ["Drawing room", size("type-c", "drawing")],
      bedroom: ["Bedroom", size("type-c", "bed")],
      terrace: ["Terrace", size("type-c", "terrace")],
    },
    walk: {
      living: ["Kitchen, dining and TV lounge", size("type-c", "living")],
      lounge: ["Lounge", ""],
      drawing: ["Drawing room", size("type-c", "drawing")],
      bed: ["Bedroom", size("type-c", "bed")],
      bath1: ["Bath 1", ""],
      bath2: ["Bath 2", size("type-c", "bath-2")],
      terrace: ["Terrace", size("type-c", "terrace")],
    },
  },
  rooftop: {
    key: "rooftop",
    name: "Rooftop",
    short: "Garden and sports",
    title: "Step out onto the rooftop.",
    about: "Garden, padel court, jogging track and children's play area on top of the two connected towers.",
    note: ROOF,
    speed: 1.35,
    between: "Rooftop",
    film: {
      garden: ["Rooftop garden", "Lawn, plants and seating"],
      padel: ["Padel court", "10 × 20 m, standard size"],
      track: ["Jogging track", "Around both towers"],
      play: ["Children's play area", "Slides, swings, climbing"],
    },
    walk: {
      garden: ["Rooftop garden", ""],
      padel: ["Padel court", "10 × 20 m"],
      track: ["Jogging track", ""],
      play: ["Children's play area", ""],
    },
  },
};

// ---------------------------------------------------------------- addresses

/** Address of the page for one set. Type A is the page itself. */
export const TOUR_PATH = `${TT}/apartments/3d-tour`;
export const tourPath = (key: SetKey) => (key === "type-a" ? TOUR_PATH : `${TOUR_PATH}/${key}`);
/** Which set an address of the page shows. */
export const setOfPath = (path: string): SetKey => SET_KEYS.find((k) => path.endsWith(`/${k}`)) ?? "type-a";

/** Order of the places, their times in the film and its length in seconds. */
export const filmInfo = (key: SetKey) => media[key].film;
export const filmUrl = (key: SetKey, clip: string, height: "1080" | "720") => `/tour3d/film/${key}/${height}/${clip}.mp4?v=${media[key].film.v}`;
export const stillUrl = (key: SetKey, place: string) => `/tour3d/film/${key}/still/${place}.webp?v=${media[key].film.v}`;
export const mapUrl = (key: SetKey) => `/tour3d/walk/${key}/map.webp?v=${media[key].walk.v}`;

/** Everything walk3d.js needs to load a set: where it is, how large each file is, and the version in the address. */
export function walkFiles(key: SetKey) {
  const base = `/tour3d/walk/${key}/`;
  const common = "/tour3d/walk/common/";
  const sizes: Record<string, number> = {};
  for (const [name, bytes] of Object.entries(media[key].walk.files)) sizes[base + name] = bytes;
  for (const [name, bytes] of Object.entries(media.common.files)) sizes[common + name] = bytes;
  const url = (u: string) => `${u}?v=${u.startsWith(common) ? media.common.v : media[key].walk.v}`;
  return { base, common, sizes, url };
}

/** MB that "Start walking" downloads. Phones get a smaller picture of the light and of the sky. */
export function walkMegabytes(key: SetKey, small: boolean) {
  const other = small ? /^(light|sky)\.webp$/ : /^(light|sky)-s\.webp$/;
  const bytes = [media[key].walk.files, media.common.files].flatMap((files) => Object.entries(files).filter(([name]) => !other.test(name)));
  return Math.max(1, Math.round(bytes.reduce((sum, [, n]) => sum + n, 0) / 1e6));
}

/** Phones and other small or touch devices: lighter pictures for the free walk. Only for the browser. */
export const isSmall = () => matchMedia("(pointer: coarse)").matches || Math.min(screen.width, screen.height) < 700;
