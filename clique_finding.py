"""Find cliques of mutually compatible people in the silver-bullet data.

The JSON's conflict graph has an edge between two people when either one
silver-bulleted the other. For team-building we want edges that mean "these
two *can* work together": two people are compatible when they have different
majors AND neither has silver-bulleted the other. A clique in this graph is a
group of people where everyone has a different major and no pair is in
conflict.

With three majors, the largest such clique is a triangle: one ECE, one ME and
one ERobo person. This script splits people into as many of those triangles
as possible, with no one on two teams. The smallest major limits how many
teams there can be; whoever is left over is listed as unassigned.
"""

import json
import sys

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.patches import Patch, Polygon

JSON_PATH = sys.argv[1] if len(sys.argv) > 1 else "silver-bullet-graphs-2026-12-08.json"
OUT_PATH = "teams.png"

# --- 1. Parse the JSON ----------------------------------------------------
with open(JSON_PATH) as f:
    data = json.load(f)

people = {n["id"]: n for n in data["nodes"]}

conflict = nx.Graph()
for pid, p in people.items():
    conflict.add_node(pid, name=p["name"], major=p["major"])
conflict.add_edges_from((e["source"], e["target"]) for e in data["conflict_edges"])

# --- 2. Compatible graph: different majors and no silver bullet ------------
compatible = nx.Graph()
compatible.add_nodes_from(conflict.nodes(data=True))
compatible.add_edges_from(
    (u, v)
    for u in people for v in people
    if u < v
    and people[u]["major"] != people[v]["major"]
    and not conflict.has_edge(u, v)
)
# Should agree with the edge list the export tool computed with the same rule
assert compatible.number_of_edges() == len(data["compatible_edges"])

print(f"People: {compatible.number_of_nodes()}")
print(f"Conflict edges: {conflict.number_of_edges()}")
print(f"Compatible edges (different major, no silver bullet): {compatible.number_of_edges()}")

# --- 3. Split into teams of 3, one per major --------------------------------
MAJORS = sorted({p["major"] for p in people.values()},
                key=lambda m: sum(p["major"] == m for p in people.values()))
by_major = {m: sorted(pid for pid in people if people[pid]["major"] == m)
            for m in MAJORS}
smallest, *others = MAJORS  # build each team around one person of the rarest major


def name(pid):
    return people[pid]["name"]


def find_teams():
    """Backtracking search for the most disjoint one-per-major triangles.

    Every team needs someone from the smallest major, so that major's size is
    the upper bound. Go through those people, most constrained first, and try
    each compatible triangle that uses no one already placed.
    """
    anchors = sorted(by_major[smallest], key=compatible.degree)
    goal = len(anchors)
    best = []

    def options(a, used):
        for b in compatible[a]:
            if people[b]["major"] != others[0] or b in used:
                continue
            for c in compatible[a]:
                if (people[c]["major"] == others[1] and c not in used
                        and compatible.has_edge(b, c)):
                    yield (a, b, c)

    def search(i, used, teams):
        nonlocal best
        if len(teams) > len(best):
            best = list(teams)
        if len(best) == goal or len(teams) + (goal - i) <= len(best):
            return  # done, or can't beat the best found so far
        a = anchors[i]
        for t in options(a, used):
            teams.append(t)
            search(i + 1, used | set(t), teams)
            teams.pop()
            if len(best) == goal:
                return
        search(i + 1, used, teams)  # leave this person without a team

    search(0, set(), [])
    return best


teams = find_teams()
placed = {p for t in teams for p in t}
unassigned = sorted((p for p in people if p not in placed),
                    key=lambda p: (people[p]["major"], name(p)))

# Sanity check: one per major, no silver bullets, no one on two teams
for t in teams:
    assert {people[p]["major"] for p in t} == set(MAJORS)
    assert conflict.subgraph(t).number_of_edges() == 0
assert len(placed) == 3 * len(teams)

print(f"\nMajors: " + ", ".join(f"{m} {len(by_major[m])}" for m in MAJORS))
print(f"Teams of 3 (one per major): {len(teams)}")
for i, t in enumerate(teams, 1):
    members = sorted(t, key=lambda p: MAJORS.index(people[p]["major"]))
    print(f"  Team {i}: " + ", ".join(f"{name(p)} ({people[p]['major']})"
                                      for p in members))
print(f"\nUnassigned: {len(unassigned)}")
for p in unassigned:
    print(f"  {name(p)} ({people[p]['major']})")

# --- 4. Visualize -----------------------------------------------------------
MAJOR_COLORS = {"ECE": "#257de0", "ME": "#f47230", "ERobo": "#00b894"}
TEAM_FILL = "#f2f2f2"
EDGE_GRAY = "#9a9a9a"
TEXT = "#0b0b0b"
TEXT_2 = "#6b6b6b"

# Each team is drawn as a triangle (its three compatible edges), in a grid.
# Corner order is fixed by major so every triangle reads the same way.
CORNERS = {"ERobo": (0.0, 0.62), "ECE": (-0.55, -0.32), "ME": (0.55, -0.32)}
COLS = 3
rows = -(-len(teams) // COLS)
SPACING_X, SPACING_Y = 2.1, 2.0

fig_h = 2.2 * rows + 1.6
fig, ax = plt.subplots(figsize=(13, fig_h))

for i, t in enumerate(teams):
    cx = (i % COLS) * SPACING_X
    cy = -(i // COLS) * SPACING_Y
    pts = {p: (cx + CORNERS[people[p]["major"]][0],
               cy + CORNERS[people[p]["major"]][1]) for p in t}
    ax.add_patch(Polygon(list(pts.values()), closed=True, facecolor=TEAM_FILL,
                         edgecolor=EDGE_GRAY, linewidth=1.2, zorder=1))
    ax.text(cx, cy, f"Team {i + 1}", ha="center", va="center",
            fontsize=10, color=TEXT_2, zorder=2)
    for p, (x, y) in pts.items():
        major = people[p]["major"]
        ax.scatter(x, y, s=220, color=MAJOR_COLORS[major],
                   edgecolors="white", linewidths=2, zorder=3)
        above = major == "ERobo"
        # Bottom corners sit side by side, so split long names over two lines
        label = name(p) if above else name(p).replace(" ", "\n", 1)
        ax.annotate(label, (x, y), xytext=(0, 13 if above else -15),
                    textcoords="offset points", ha="center",
                    va="bottom" if above else "top", fontsize=9, color=TEXT,
                    zorder=4)

# Unassigned people, listed under the grid by major
left = -0.9
right = (COLS - 1) * SPACING_X + 0.9
top = -(rows - 1) * SPACING_Y - 1.0
ax.text(left, top, f"Unassigned ({len(unassigned)})", fontsize=11,
        fontweight="bold", color=TEXT, va="top")
per_row = 4
for k, p in enumerate(unassigned):
    x = left + 0.1 + (k % per_row) * (right - left) / per_row
    y = top - 0.35 - (k // per_row) * 0.3
    ax.scatter(x, y, s=90, color=MAJOR_COLORS[people[p]["major"]],
               edgecolors="white", linewidths=1.5, zorder=3)
    ax.text(x + 0.09, y, name(p), va="center", fontsize=9, color=TEXT)

handles = [Patch(facecolor=c, edgecolor="white", label=m)
           for m, c in MAJOR_COLORS.items()]
# Sits on the "Unassigned" heading line, at the right edge
ax.legend(handles=handles, loc="center right", ncol=3, frameon=False,
          fontsize=10, bbox_to_anchor=(right, top - 0.07),
          bbox_transform=ax.transData)
ax.set_title(
    f"{len(teams)} teams of 3, one person per major, no silver bullets inside a team\n"
    f"Limited by the {len(by_major[smallest])} {smallest} students; "
    f"the other {len(unassigned)} are unassigned",
    fontsize=12, loc="left", pad=24,
)
ax.set_aspect("equal")
ax.autoscale_view()
ax.margins(0.03)
ax.axis("off")

plt.tight_layout()
plt.savefig(OUT_PATH, dpi=150, bbox_inches="tight")
print(f"\nSaved {OUT_PATH}")
plt.show()
