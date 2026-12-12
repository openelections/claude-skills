"""Worked example: repair a 2-precinct x 2-candidate grid from the report's own identities.

Run: uv run --with scipy python3 demo.py   (or any env with scipy + numpy)
"""
from grid_solver import solve

# Printed report:        Smith  Jones  Write-in | TVC(total votes cast)
#   Precinct 1             120     85      4    |  209
#   Precinct 2              64    141      0    |  205
#   Contest total          184    226      4    |  414
# OCR read each cell several ways (multiple variants/crops); '85' came out as 83, '141' as 14l -> 147/141 mix.
cells = {
    "p1_smith": [120, 120, 120], "p1_jones": [83, 85, 83], "p1_wi": [4, 4], "p1_tvc": [209, 209],
    "p2_smith": [64, 64],        "p2_jones": [147, 141, 147], "p2_wi": [0, 0], "p2_tvc": [205, 205],
    "t_smith": [184, 184],       "t_jones": [226, 226],       "t_wi": [4, 4], "t_tvc": [414, 414],
}
# each constraint: sum(coef * cell) == 0
constraints = [
    {"p1_smith": 1, "p1_jones": 1, "p1_wi": 1, "p1_tvc": -1},    # row identity
    {"p2_smith": 1, "p2_jones": 1, "p2_wi": 1, "p2_tvc": -1},
    {"p1_smith": 1, "p2_smith": 1, "t_smith": -1},                # column identity
    {"p1_jones": 1, "p2_jones": 1, "t_jones": -1},
    {"p1_wi": 1, "p2_wi": 1, "t_wi": -1},
    {"p1_tvc": 1, "p2_tvc": 1, "t_tvc": -1},
]
fixed = {}            # e.g. {"t_tvc": 414} for cells you typed from the page image
sol = solve(cells, constraints, fixed=fixed)
print(sol)
assert sol["p1_jones"] == 85 and sol["p2_jones"] == 141, "majority read was wrong; identities fix it"
for c in constraints:
    assert sum(k * sol[n] for n, k in c.items()) == 0
print("ok: all identities hold")
