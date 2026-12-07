import networkx as nx
import matplotlib.pyplot as plt

nodes = list(range(30))

edges = [
    (0, 1), (0, 2), (0, 4), (0, 7), (0, 12), (0, 28),
    (1, 2), (1, 3), (1, 5), (1, 8), (1, 29),
    (2, 3), (2, 6), (2, 9),
    (3, 4), (3, 5), (3, 10), (3, 28),
    (4, 5), (4, 7), (4, 11), (4, 29),
    (5, 6), (5, 12),
    (6, 7), (6, 8), (6, 13),
    (7, 8), (7, 14),
    (8, 9), (8, 15),
    (9, 10), (9, 11), (9, 16),
    (10, 11), (10, 12), (10, 17),
    (11, 12), (11, 18),
    (12, 13),
    (13, 14), (13, 15), (13, 19),
    (14, 15), (14, 16), (14, 20),
    (15, 16), (15, 21),
    (16, 17), (16, 22),
    (17, 18), (17, 19), (17, 23),
    (18, 19), (18, 20), (18, 24),
    (19, 20), (19, 25),
    (20, 21), (20, 26),
    (21, 22), (21, 23), (21, 27),
    (22, 23), (22, 24), (22, 28),
    (23, 24), (23, 29),
    (24, 25), (24, 26),
    (25, 26), (25, 27), (25, 28),
    (26, 27), (26, 29),
    (27, 28), (27, 29),
    (28, 29)
]

# Create NetworkX graph
G = nx.Graph()
G.add_nodes_from(nodes)
G.add_edges_from(edges)

# Check properties
print("Nodes:", G.number_of_nodes())
print("Edges:", G.number_of_edges())
print("Connected:", nx.is_connected(G))

# ---------------------------------------------------------------------------
# Find every size-3 clique (triangle)
# ---------------------------------------------------------------------------
# enumerate_all_cliques yields cliques in order of increasing size, so we can
# stop as soon as we pass size 3.
triangles = []
for clique in nx.enumerate_all_cliques(G):
    if len(clique) > 3:
        break
    if len(clique) == 3:
        triangles.append(sorted(clique))
triangles.sort()

print(f"Size-3 cliques: {len(triangles)}")
for i, t in enumerate(triangles, 1):
    print(f"  T{i}: {t}")

# ---------------------------------------------------------------------------
# Visualize the triangles
# ---------------------------------------------------------------------------
from matplotlib.patches import Polygon, Patch
from matplotlib.lines import Line2D

ACCENT = "#257de0"
GRAY = "#c2c2c2"

# Which edges / nodes take part in at least one triangle
tri_edges = {frozenset(e) for t in triangles
             for e in ((t[0], t[1]), (t[0], t[2]), (t[1], t[2]))}
tri_count = {n: 0 for n in G.nodes}
for t in triangles:
    for n in t:
        tri_count[n] += 1

pos = nx.spring_layout(G, seed=42, k=0.6, iterations=200)

fig, ax = plt.subplots(figsize=(12, 10))

# 1. Shade each triangle (translucent, so shared corners/edges stay readable)
for t in triangles:
    ax.add_patch(Polygon([pos[n] for n in t], closed=True, facecolor=ACCENT,
                         alpha=0.18, edgecolor="none", zorder=0))

# 2. Edges: solid if part of a triangle, dashed gray otherwise
for u, v in G.edges:
    xs, ys = zip(pos[u], pos[v])
    if frozenset((u, v)) in tri_edges:
        ax.plot(xs, ys, color=ACCENT, linewidth=2, zorder=1)
    else:
        ax.plot(xs, ys, color=GRAY, linewidth=1, linestyle="--", zorder=1)

# 3. Nodes: filled if in any triangle, gray if in none
r = 0.045
for n, (x, y) in pos.items():
    in_tri = tri_count[n] > 0
    ax.add_patch(plt.Circle((x, y), r, zorder=2,
                            facecolor="#bcd8f6" if in_tri else "#e7e7e7",
                            edgecolor=ACCENT if in_tri else "white",
                            linewidth=1.5))
    ax.text(x, y, str(n), ha="center", va="center", fontsize=9,
            fontweight="bold", color="#0b0b0b", zorder=3)

# 4. Label each triangle at its centroid
for i, t in enumerate(triangles, 1):
    cx = sum(pos[n][0] for n in t) / 3
    cy = sum(pos[n][1] for n in t) / 3
    ax.text(cx, cy, f"T{i}", ha="center", va="center", fontsize=8,
            fontweight="bold", color="#0b0b0b", zorder=4,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=ACCENT,
                      lw=0.8, alpha=0.9))

handles = [Patch(facecolor="none", edgecolor="none", label=f"T{i}: {t}")
           for i, t in enumerate(triangles, 1)]
handles += [
    Line2D([], [], color=ACCENT, linewidth=2, label="Edge in a triangle"),
    Line2D([], [], color=GRAY, linewidth=1, linestyle="--",
           label="Edge in no triangle"),
]
ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1),
          frameon=False, title="Size-3 cliques", handlelength=1.5)

ax.set_title(f"Size-3 cliques (triangles): {len(triangles)} found", fontsize=14)
ax.set_aspect("equal")
ax.autoscale_view()
ax.margins(0.08)
ax.axis("off")
plt.tight_layout()
plt.savefig("size3_cliques.png", dpi=150, bbox_inches="tight")
plt.show()
