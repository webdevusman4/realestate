"""
Apartment layouts for Ali's Twin Tower, Type A / B / C.

Units: feet. x runs right, y runs DOWN the page (same as the floor-plan images).
Room SIZES come from the labels printed on the plans (also in src/lib/plans.ts),
because the plan images are not drawn to scale (the printed dimension lines
disagree with each other). The images are used only for which room touches which.
Everything not printed on the plans is an ASSUMPTION and is marked below.

rect = (room_id, x, y, w, h). Later rects overwrite earlier ones.
Rects run from wall centre to wall centre and walls are 6 inches thick, so
    rect size = printed size + 0.5 ft        (the printed size is the clear space inside, see check_sizes.py)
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
            ("bath1", 11.5, 0, 5.5, 8.5),        # 8' x 5'
            ("living", 0, 8.5, 17, 14),          # kitchen + dining, 16'-5" wide
            ("living", 6.5, 22.5, 10.5, 7),      # lounge part, 10'-0" wide; kitchen wall to lounge wall 20'-5" (see note)
            ("drawing", -8, 22.5, 14.5, 14.5),   # 14' x 14'
            ("bath4", 6.5, 29.5, 6, 7.5),        # 5'-6" x 7'
            ("bed1", 17, 0, 13.75, 12),          # 11'-6" x 13'-4"
            ("bed2", 17, 12, 13.75, 12),
            ("bed3", 22.5, 24, 13.75, 12),
            ("bed3", 17, 24, 5.5, 3.5),          # passage between the lounge and bedroom 3
            ("bath3", 17, 27.5, 5.5, 8.5),       # 8' x 5'
            ("bath2", 30.75, 12, 5.5, 8.5),      # 8' x 5'
            ("balcony", 30.75, 20.5, 8.5, 3.5),  # 8' x 3'
            ("terrace", 30.75, -0.5, 9.5, 12.5), # 9'-0" wide, 11'-11" long
            ("terrace", 31.75, -2.25, 8.5, 1.75), # the longer part: 8'-0" wide, 13'-8" long
        ],
        # NOTE: the plan prints two lengths on the same line, 20'-5" and 28'-5". Only 20'-5" fits with the rooms around it. CONFIRM with the architect.
        # Openings read from the printed plan (public/plans/type-a.jpg), room by room.
        doors=[(0, 20.4, 2.9),        # entrance, next to the drawing room wall
               (4.45, 22.5, 2.8),     # living -> drawing room (open)
               (17, 10.25, 2.9),      # living -> bedroom 1 (door leaf drawn)
               (17, 13.75, 2.9),      # living -> bedroom 2 (open)
               (17, 25.75, 2.95),     # living -> bedroom 3 (open)
               (21, 27.5, 2.3),       # bedroom 3 -> bath 3
               (6.5, 35.3, 2.4),      # drawing room -> bath 4
               (30.75, 10.4, 2.3),    # bedroom 1 -> terrace (open)
               (30.75, 22.25, 2.9),   # bedroom 2 -> balcony
               (17, 6.95, 2.3),       # ASSUMPTION: bath 1 has no door on the plan
               (30.75, 18.9, 2.4)],   # ASSUMPTION: bath 2 has no door on the plan
        closed=[(0, 20.4), (21, 27.5), (6.5, 35.3), (17, 6.95), (30.75, 18.9)],   # openings with a shut door leaf (roof-on renders)
        # x, y, width [, cill, head]. Only the lounge glazing is on the plan, every other window is an ASSUMPTION
        windows=[(15.1, 29.5, 2.9, 1.2, 7.6), (9.0, 8.5, 4.4, 2.9, 7.5),
                 (-8, 29.6, 4), (-1.2, 37, 4), (-4, 22.5, 4),
                 (36.25, 33.4, 2.7, 1.6, 7.6), (27.75, 0, 1.4, 1.2, 7.8)],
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
