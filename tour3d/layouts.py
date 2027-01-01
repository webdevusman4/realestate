"""
Apartment layouts for Ali's Twin Tower, Type A / B / C.

Units: feet. x runs right, y runs DOWN the page (same as the floor-plan images).
Room SIZES come from the labels printed on the plans (also in src/lib/plans.ts),
because the plan images are not drawn to scale (some printed dimension lines
disagree with each other). The images are used only for which room touches which.
Everything not printed on the plans is an ASSUMPTION and is marked below.

rect = (room_id, x, y, w, h). Later rects overwrite earlier ones.
Rects run from wall centre to wall centre and walls are 6 inches thick, so
    rect size = printed size + 0.5 ft        (the printed size is the clear space inside, see check_sizes.py)
door = (x, y, width_ft)  point on the wall that gets the opening
window = (x, y, width_ft [, cill_ft, head_ft])   default cill 3'-0", head 7'-0"
"""

CEILING = 10.0  # ASSUMPTION: slab to slab 10'-0"

OPEN_PAIRS = {frozenset(p) for p in [("living", "lounge"), ("living", "corridor"), ("lounge", "corridor"), ("tower 1", "middle"), ("middle", "tower 2")]}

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
            ("living", 0, 0, 17, 12),            # kitchen + dining 16'-5" x 11'-6"
            ("lounge", 6, 12, 11, 4.5),          # 10'-5" wide, open to the dining side
            ("drawing", -8.5, 12, 14.5, 13),     # 12'-6" x 14' (12'-6" is up and down the page)
            ("bath3", 6, 16.5, 7.5, 7.5),        # label 7' x 5', see note
            ("bed1", 17, 0, 16.5, 12),           # 11'-6" x 16'
            ("bed1", 33.5, 7.5, 4, 4.5),         # its passage to the terrace
            ("bath1", 33.5, 0, 7.5, 7.5),
            ("bed2", 17, 12, 16.5, 12),          # 11'-6" x 16'
            ("bath2", 33.5, 16.5, 7.5, 7.5),
            ("terrace", 37.5, 7.5, 5, 9),        # 4'-5" wide, 8'-7" long inside (outside 9'-5")
            ("terrace", 33.5, 12, 4, 4.5),       # lower part 4'-1"; together 8'-7" from bedroom 2 to the railing
        ],
        # NOTES, to CONFIRM with the architect: baths are labelled 7' x 5', but the outer dimensions (7'-5" beside them, 24'-3" below) only fit 7' x 7'.
        # The drawing room is labelled 12'-6", the outer dimension next to it is 12'-4". The room label is used.
        # Openings read from the printed plan (public/plans/type-b.jpg), room by room.
        doors=[(0, 9.6, 3.2),         # entrance
               (4.25, 12, 2.9),       # dining -> drawing room (open)
               (-6.7, 12, 2.9),       # drawing room, own door to the outside
               (17, 10.2, 2.8),       # lounge side -> bedroom 1
               (17, 13.75, 2.9),      # lounge side -> bedroom 2
               (37.5, 8.9, 2.3),      # bedroom 1 -> terrace
               (33.5, 14.25, 3.8),    # bedroom 2 -> terrace (wide opening)
               (6, 22.5, 2.4),        # drawing room -> bath 3
               (33.5, 22.5, 2.3),     # bedroom 2 -> bath 2
               (34.95, 7.5, 2.2)],    # ASSUMPTION: bath 1 has no door on the plan
        closed=[(0, 9.6), (-6.7, 12), (6, 22.5), (33.5, 22.5), (34.95, 7.5)],
        # windows drawn on the plan: drawing room, glazing beside the lounge sofa, small one from bath 1 to the terrace
        windows=[(-8.5, 18.0, 4), (15.25, 16.5, 2.7, 1.2, 7.6), (39.75, 7.5, 1.4, 5.0, 7.0)],
    ),
    # ------------------------------------------------------------------ Type C
    "c": dict(
        title="Type C",
        rects=[
            ("drawing", 0, 0, 14, 12.75),        # 12'-4" x 13'-6" (12'-4" is up and down the page)
            ("bath1", 14, 0, 7.5, 8.5),          # label 5' x 7', see note
            ("lounge", 14, 8.5, 11.25, 4.25),    # 10'-10" wide
            ("living", 9.75, 12.75, 15.5, 12),   # kitchen, dining, TV lounge 15' x 11'-6"
            ("bed", 25.25, 0, 16.5, 12),         # 11'-6" x 16'
            ("bath2", 41.75, 0, 7.5, 7.5),       # 7' x 7'
            ("terrace", 41.75, 7.5, 3.5, 4.5),   # part next to the bedroom, 4'-1" deep
            ("terrace", 45.25, 7.5, 5.5, 6),     # 5' x 5'-6"
        ],
        # NOTES, to CONFIRM with the architect: the kitchen is labelled 15'-0", the outer dimension below it (17'-3") would give 16'-5"; the room label is used.
        # Bath 1 is labelled 5' x 7', the outer dimension 8'-5" gives 7' x 8'. The left 24'-3" on top does not fit the rooms under it (21'-9").
        # Openings read from the printed plan (public/plans/type-c.jpg), room by room.
        doors=[(9.75, 14.6, 2.9),     # entrance
               (12.2, 12.75, 2.9),    # living -> drawing room (open)
               (25.25, 10.2, 2.9),    # lounge -> bedroom
               (14, 1.4, 2.2),        # drawing room -> bath 1
               (41.75, 1.4, 2.2),     # bedroom -> bath 2
               (41.75, 10.6, 2.2)],   # bedroom -> terrace
        closed=[(9.75, 14.6), (14, 1.4), (41.75, 1.4)],
        # windows drawn on the plan: drawing room, glazing beside the lounge sofa, long window at the dining table (two parts), kitchen side, beside the entrance, bedroom
        windows=[(0, 6.1, 4), (23.4, 8.5, 2.9, 1.2, 7.6), (25.25, 15.9, 4.4, 2.4, 7.7), (25.25, 20.9, 4.4, 2.4, 7.7), (19.9, 24.75, 3.7), (9.75, 17.1, 1.9, 3.6, 7.0), (35.0, 12, 4)],
    ),
    # The rooftop: no drawing yet. Sizes are estimates, see build_roof.py. Later entries lie on top of earlier ones. Only used to check the way of the camera.
    "roof": dict(
        rects=[("tower 1", 0, -8, 46, 104), ("middle", 46, 0, 64, 88), ("tower 2", 110, -8, 46, 104), ("court", 10.5, 12.25, 33, 65.5)],
        doors=[(43.5, 47.35, 4.0)], closed=[], windows=[]),          # the gate of the padel court
}
