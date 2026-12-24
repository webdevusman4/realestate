"""
Apartment layouts for Ali's Twin Tower, Type A / B / C.

Units: feet. x runs right, y runs DOWN the page (same as the floor-plan images).
Room SIZES come from the labels printed on the plans (also in src/lib/plans.ts),
because the plan images are not drawn to scale (the printed dimension lines
disagree with each other). The images are used only for which room touches which.
Everything not printed on the plans is an ASSUMPTION and is marked below.

rect = (room_id, x, y, w, h). Later rects overwrite earlier ones.
door = (x, y, width_ft)  point on the wall that gets the opening
window = (x, y, width_ft)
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
            ("living", 5, 20, 11.4, 7),          # lounge part
            ("living", 10.5, 27, 5.9, 4),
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
        doors=[(0, 17, 3.5), (8, 20, 3), (16.4, 6, 3), (16.4, 17, 3), (18.9, 26.5, 2.5),
               (13, 8, 2.5), (7.5, 27, 2.5), (29.73, 16, 2.5), (29.73, 5, 3), (29.73, 21, 2.5)],
        windows=[(-9, 27, 4), (-4, 34, 4), (3, 34, 4), (4, 8, 4), (24, 34, 4), (16.4 + 6, -0.0, 4),
                 (16.4 + 6, 23 + 11.5, 4), (-9 + 4, 20, 4), (13.9, 31, 4)],
    ),
    # ------------------------------------------------------------------ Type B
    "b": dict(
        title="Type B",
        rects=[
            ("living", 0, 0, 16.4, 11.5),        # kitchen + dining 16'-5" x 11'-6"
            ("living", 5, 11.5, 11.4, 7),        # lounge
            ("corridor", 16.4, 11.5, 16, 7),
            ("drawing", -8, 11.5, 12.5, 14),     # 12'-6" x 14'
            ("bath2", 4.5, 18.5, 5, 7),          # 7' x 5'
            ("bed1", 16.4, 0, 16, 11.5),         # 11'-6" x 16'
            ("bath1", 32.4, 0, 5, 7),
            ("terrace", 32.4, 7, 8.6, 9.4),      # 8'-7" wide, 9'-5" long
            ("bed2", 16.4, 18.5, 16, 11.5),
            ("bath3", 32.4, 23, 5, 7),
        ],
        doors=[(0, 9.5, 3.5), (4.5, 12.6, 3), (7, 18.5, 2.5), (16.4, 8, 3), (16.4, 20, 3),
               (32.4, 5, 2.5), (32.4, 12, 3), (35, 18.5, 0.01), (32.4, 26, 2.5), (32.4, 14, 0.01)],
        windows=[(-8, 18, 4), (-3, 25.5, 4), (8, 0, 4), (24, 0, 4), (24, 30, 4), (37.4, 3.5, 3),
                 (37.4, 26.5, 3), (20, 18.5, 0.01)],
    ),
    # ------------------------------------------------------------------ Type C
    "c": dict(
        title="Type C",
        rects=[
            ("drawing", 0, 0, 12.33, 13.5),      # 12'-4" x 13'-6"
            ("bath1", 12.33, 0, 5, 7),           # 5' x 7'
            ("lounge", 12.33, 7, 7.5, 6.5),
            ("living", 5, 13.5, 15, 11.5),       # kitchen, dining, TV lounge 15' x 11'-6"
            ("bed", 19.83, 0, 16, 11.5),         # 11'-6" x 16'
            ("bath2", 35.83, 0, 7, 7),           # 7' x 7'
            ("terrace", 35.83, 7, 5, 5.5),       # 5' x 5'-6"
        ],
        doors=[(5, 16.5, 3.5), (8, 13.5, 3), (15, 7.5, 2.5), (19.83, 9, 3), (35.83, 3.5, 2.5), (38, 12.5 - 5.5 + 5.5, 0.01),
               (35.83, 9.5, 2.8)],
        windows=[(0, 6, 4), (6, 0, 4), (12, 13.5, 0.01), (28, 0, 4), (27, 11.5, 4), (14, 25, 4), (42.83, 3.5, 3)],
    ),
}
