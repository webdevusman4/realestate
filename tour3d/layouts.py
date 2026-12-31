"""
Apartment layouts for Ali's Twin Tower, Type A / B / C.

Units: feet. x runs right, y runs DOWN the page (same as the floor-plan images).
Room SIZES come from the labels printed on the plans (also in src/lib/plans.ts),
because the plan images are not drawn to scale (the printed dimension lines
disagree with each other). The images are used only for which room touches which.
Everything not printed on the plans is an ASSUMPTION and is marked below.

rect = (room_id, x, y, w, h). Later rects overwrite earlier ones.
door = (x, y, width_ft)  point on the wall that gets the opening
window = (x, y, width_ft [, cill_ft, head_ft])   default cill 3'-0", head 7'-0"
"""

CEILING = 10.0  # ASSUMPTION: slab to slab 10'-0"

OPEN_PAIRS = {frozenset(p) for p in [("living", "lounge"), ("living", "corridor"), ("lounge", "corridor")]}

LOW_WALL_ROOMS = {"terrace", "balcony"}  # outer walls of these are parapets (3'-6")

LAYOUTS = {
    # ------------------------------------------------------------------ Type A
    "a": dict(
        title="Type A",
        rects=[
            ("bath1", 11.4, 0, 5, 8),            # 8' x 5'
            ("living", 0, 8, 16.4, 12),          # kitchen + dining, 16'-5" wide
            ("living", 5, 20, 11.4, 7),          # lounge part; ends at the glazed opening drawn between bath 4 and bath 3
            ("drawing", -9, 20, 14, 14),         # 14' x 14'
            ("bath4", 5, 27, 5.5, 7),            # 5'-6" x 7'
            ("bed1", 16.4, 0, 13.33, 11.5),      # 11'-6" x 13'-4"
            ("bed2", 16.4, 11.5, 13.33, 11.5),
            ("bed3", 21.4, 23, 13.33, 11.5),
            ("bed3", 16.4, 23, 5, 3.5),
            ("bath3", 16.4, 26.5, 5, 8),         # 8' x 5'
            ("bath2", 29.73, 11.5, 5, 8),        # 8' x 5'
            ("balcony", 29.73, 19.5, 8, 3),      # 8' x 3'
            ("terrace", 29.73, 0, 9, 11.5),
        ],
        # Openings read from the printed plan (public/plans/type-a.jpg), room by room.
        doors=[(0, 18.3, 2.9),        # entrance, next to the drawing room wall
               (3.35, 20, 2.8),       # living -> drawing room (open)
               (16.4, 9.9, 3),        # living -> bedroom 1 (door leaf drawn)
               (16.4, 13.05, 2.9),    # living -> bedroom 2 (open)
               (16.4, 24.7, 3),       # living -> bedroom 3 (open)
               (19.9, 26.5, 2.3),     # bedroom 3 -> bath 3
               (5, 32.7, 2.4),        # drawing room -> bath 4
               (29.73, 10.2, 2.3),    # bedroom 1 -> terrace (open)
               (29.73, 21, 2.9),      # bedroom 2 -> balcony
               (16.4, 1.8, 2.4),      # ASSUMPTION: bath 1 has no door on the plan
               (29.73, 18.3, 2.4)],   # ASSUMPTION: bath 2 has no door on the plan
        closed=[(0, 18.3), (19.9, 26.5), (5, 32.7), (16.4, 1.8), (29.73, 18.3)],   # openings with a shut door leaf (roof-on renders)
        # x, y, width [, cill, head]. Only the lounge glazing is on the plan, every other window is an ASSUMPTION
        windows=[(14.75, 27, 2.7, 1.2, 7.6), (0, 11.6, 2.9, 4.1, 7.3), (8.4, 8, 4, 3.0, 7.3),
                 (-9, 27, 4), (-4, 34, 4), (-5, 20, 4),
                 (34.73, 32.4, 3.2, 1.6, 7.6), (27.2, 0, 3.2, 1.6, 7.6)],
    ),
    # ------------------------------------------------------------------ Type B
    "b": dict(
        title="Type B",
        rects=[
            ("living", 0, 0, 16.4, 11.5),        # kitchen + dining 16'-5" x 11'-6"
            ("living", 5, 11.5, 11.4, 7),        # lounge
            ("corridor", 16.4, 11.5, 16, 7),
            ("drawing", -7.5, 11.5, 12.5, 14),     # 12'-6" x 14'
            ("bath2", 5, 18.5, 5, 7),            # 7' x 5'
            ("bed1", 16.4, 0, 16, 11.5),         # 11'-6" x 16'
            ("bath1", 32.4, 0, 5, 7),
            ("terrace", 32.4, 7, 8.6, 9.4),      # 8'-7" wide, 9'-5" long
            ("bed2", 16.4, 18.5, 16, 11.5),
            ("bath3", 32.4, 23, 5, 7),
        ],
        doors=[(0, 9.5, 3.5), (5, 13.5, 3), (7.5, 18.5, 2.5), (16.4, 8, 3), (22, 18.5, 3), (24, 11.5, 3),
               (32.4, 12.5, 3), (32.4, 5, 2.5), (32.4, 26, 2.5)],
        windows=[(0, 3, 3), (-7.5, 18, 4), (-1, 25.5, 4), (25, 0, 4), (25, 30, 4), (37.4, 3.5, 3), (37.4, 26.5, 3)],
    ),
    # ------------------------------------------------------------------ Type C
    "c": dict(
        title="Type C",
        rects=[
            ("drawing", 0, 0, 12.33, 13.5),      # 12'-4" x 13'-6"
            ("bath1", 12.33, 0, 5, 7),           # 5' x 7'
            ("lounge", 12.33, 7, 7.5, 6.5),
            ("living", 5, 13.5, 15, 11.5),       # kitchen, dining, TV lounge 15' x 11'-6"
            ("bed", 17.33, 0, 16, 11.5),         # 11'-6" x 16'
            ("bath2", 33.33, 0, 7, 7),           # 7' x 7'
            ("terrace", 33.33, 7, 5, 5.5),       # 5' x 5'-6"
        ],
        doors=[(5, 16.5, 3.5), (8, 13.5, 3), (14.8, 7, 2.5), (12.33, 10, 3), (17.33, 9.2, 3), (33.33, 3.5, 2.5), (33.33, 9.5, 2.8)],
        windows=[(0, 6, 4), (6, 0, 4), (26, 0, 4), (27, 11.5, 4), (5, 22, 4), (16.5, 25, 4), (40.33, 3.5, 3)],
    ),
}
