/** Types of walk3d.js, as far as the page uses it. Places are metres, map and rooms are feet of the plan (y down). */
export type WalkRoom = { id: string; x: number; y: number; w: number; h: number; at?: [number, number]; stand?: [number, number, number, number] };
export type WalkCam = { x: number; y: number; h: number; p: number };

export class Walk3D {
  constructor(
    stage: HTMLElement,
    opt: { base: string; common: string; sizes?: Record<string, number>; url?: (u: string) => string; signal?: AbortSignal; small?: boolean; speed?: number; fixed?: boolean },
  );
  /** scene.json, there after load() */
  S: { map: { x0: number; y0: number; k: number; w: number; h: number }; rooms: WalkRoom[] };
  cam: WalkCam;
  move: { f: number; s: number };
  look: { x: number; y: number };
  keys: Set<string>;
  gl?: WebGL2RenderingContext;
  dirty?: boolean;
  /** The browser has taken the picture away (webglcontextlost), or destroy() was called. */
  dead?: boolean;
  load(progress?: (share: number) => void): Promise<this>;
  start(): void;
  destroy(): void;
  size(): void;
  /** Tells the listeners again where the visitor is. */
  where(): void;
  room: number;
  place(x: number, y: number, h?: number, p?: number): void;
  free(x: number, y: number, far?: number): [number, number] | null;
  on_(name: "room", f: (room: WalkRoom | null) => void): this;
  on_(name: "move", f: (cam: WalkCam) => void): this;
  on_(name: "lost" | "back", f: () => void): this;
}
