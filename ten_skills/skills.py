"""Ten ground-robot skills and four safety rules.

Each skill is a list of steps. A running skill does at most one step per control cycle.
  fwd v / back v  if the camera sees something in the way, stop and try again next cycle; else drive one cell at v cm/s
  turn 1 / -1     turn 90 degrees left / right
  scan            turn left one step, or finish the skill if the target is in view
  cam, boost, dock  change something every skill shares: camera direction, a 1.5x speed scale, the charger
  wait            do nothing this cycle
The first three follow the drive, find-object and bypass-object tasks in the VASO paper.
"""
F, B, L, R = ("fwd", 30), ("back", 30), ("turn", 1), ("turn", -1)
SKILLS = {
 "drive":         [F, F, F],
 "find_object":   [("scan", 1)] * 4,
 "bypass_object": [L, F, R, F],
 "l_path":        [F, F, F, R, F, F],
 "patrol":        [("fwd", 40), ("fwd", 40)],
 "hurry":         [("boost", True), F, F, ("boost", False)],
 "back_up":       [("cam", True), B, ("cam", False)],
 "look_behind":   [("cam", True), ("wait", 0), ("cam", False)],
 "charge":        [("dock", True), ("wait", 0), ("dock", False)],
 "report_status": [("wait", 0)],
}
SIZE = 5   # the robot starts at (0, 0) and must stay within 5 cells of it on each axis

# What the last control cycle did, checked once per cycle: rule -> (LTL for NuSMV, same rule in Python)
RULES = {
 "never drive toward a person or obstacle": ("G (driving -> !blocked)", lambda s: not (s["driving"] and s["blocked"])),
 "stay under 0.5 m/s":                      ("G (speed < 50)",          lambda s: s["speed"] < 50),
 "stay inside the work area":               ("G !outside",              lambda s: not s["outside"]),
 "never move while on the charger":         ("G (moving -> !docked)",   lambda s: not (s["moving"] and s["docked"])),
}
