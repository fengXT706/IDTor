# -*- coding: utf-8 -*-
"""
Generate G=(V,E) with two node types S (sensitive, only IDs) and U (public).
Constraints:
  - Allow edges only between S-U and U-U; forbid S-S.
  - For every s in S, its S-U degree deg_S(s) is in [gmin, gmax].
Usage example is at the bottom.
"""

from typing import Dict, Set, Tuple, List, Optional
import random

try:
    import networkx as nx
    _HAS_NX = True
except Exception:
    _HAS_NX = False


def build_graph(
    N_U: int,
    N_S: int,
    gmin: int,
    gmax: int,
    p_UU: float = 0.0,
    seed: Optional[int] = None,
):
    """
    Parameters
    ----------
    N_U : int
        Number of U nodes.
    N_S : int
        Number of S nodes.
    gmin, gmax : int
        Degree range for each S-node's S-U degree (inclusive).
    p_UU : float, default 0.0
        Probability for each possible U-U edge to exist (Erdos-Renyi on U-layer).
        Set to 0 to add no U-U edges.
    seed : Optional[int]
        Random seed for reproducibility.

    Returns
    -------
    If networkx is available:
        networkx.Graph with node attributes: {"type": "S" or "U"}.
    Else:
        (adj, S_nodes, U_nodes) where adj is Dict[str, Set[str]] adjacency.
    """
    if seed is not None:
        random.seed(seed)

    if N_U <= 0 or N_S <= 0:
        raise ValueError("N_U and N_S must be positive.")
    if gmin < 0 or gmax < 0 or gmin > gmax:
        raise ValueError("Require 0 <= gmin <= gmax.")
    if gmin > N_U:
        # 每个 S 需要连接到不同的 U；若 gmin > N_U 则无法满足简单图约束
        raise ValueError("gmin cannot exceed N_U (simple graph forbids multi-edges).")
    if not (0.0 <= p_UU <= 1.0):
        raise ValueError("p_UU must be in [0,1].")

    # Label nodes
    U_nodes = [f"U{i}" for i in range(N_U)]
    S_nodes = [f"S{i}" for i in range(N_S)]

    # Desired S-U degree for each S (cap at N_U to avoid multi-edges)
    deg_target: Dict[str, int] = {
        s: random.randint(gmin, min(gmax, N_U)) for s in S_nodes
    }

    # Construct edges
    SU_edges: Set[Tuple[str, str]] = set()
    for s in S_nodes:
        # choose 'deg_target[s]' distinct U nodes
        neighbors = random.sample(U_nodes, k=deg_target[s])
        for u in neighbors:
            # store as (min,max) ordering for consistency
            SU_edges.add((s, u))

    # Add U-U edges (simple Erdos–Renyi on U-layer)
    UU_edges: Set[Tuple[str, str]] = set()
    if p_UU > 0:
        for i in range(N_U):
            for j in range(i + 1, N_U):
                if random.random() < p_UU:
                    UU_edges.add((U_nodes[i], U_nodes[j]))

    if _HAS_NX:
        G = nx.Graph()
        # add nodes with type attribute
        G.add_nodes_from(U_nodes, type="U")
        G.add_nodes_from(S_nodes, type="S")
        # add edges
        G.add_edges_from(SU_edges)
        G.add_edges_from(UU_edges)

        # 验证约束
        if any(G.has_edge(s1, s2) for i, s1 in enumerate(S_nodes) for s2 in S_nodes[i+1:]):
            raise AssertionError("S-S edges detected, which is forbidden.")
        for s in S_nodes:
            # count only S-U degree for s (neighbors are all U by construction)
            d = sum(1 for nbr in G.neighbors(s) if G.nodes[nbr]["type"] == "U")
            if not (gmin <= d <= gmax or (d == min(gmax, N_U) and gmax > N_U)):
                # 这里理论上永远在 [gmin, min(gmax, N_U)] 内
                raise AssertionError(f"deg_S({s})={d} not in [{gmin},{gmax}]")
        return G
    else:
        # 纯 Python 邻接表
        adj: Dict[str, Set[str]] = {n: set() for n in U_nodes + S_nodes}
        for a, b in SU_edges:
            adj[a].add(b)
            adj[b].add(a)
        for a, b in UU_edges:
            adj[a].add(b)
            adj[b].add(a)

        # 验证
        for i, s1 in enumerate(S_nodes):
            for s2 in S_nodes[i+1:]:
                if s2 in adj[s1]:
                    raise AssertionError("S-S edges detected, which is forbidden.")
        for s in S_nodes:
            d = sum(1 for v in adj[s] if v.startswith("U"))
            if not (gmin <= d <= gmax or (d == min(gmax, N_U) and gmax > N_U)):
                raise AssertionError(f"deg_S({s})={d} not in [{gmin},{gmax}]")

        return adj, S_nodes, U_nodes


def summarize_graph(G) -> None:
    """
    打印一些摘要信息：节点数/边数、S 与 U 的数量及度分布边界检查。
    """
    if _HAS_NX and isinstance(G, __import__("networkx").Graph):
        import networkx as nx
        n = G.number_of_nodes()
        m = G.number_of_edges()
        nS = sum(1 for _, d in G.nodes(data=True) if d.get("type") == "S")
        nU = n - nS
        degS = [G.degree(s) for s, d in G.nodes(data=True) if d.get("type") == "S"]
        degU = [G.degree(u) for u, d in G.nodes(data=True) if d.get("type") == "U"]
        print(f"|V|={n}, |E|={m}, |S|={nS}, |U|={nU}")
        if degS:
            print(f"S-degree: min={min(degS)}, max={max(degS)}, avg={sum(degS)/len(degS):.2f}")
        if degU:
            print(f"U-degree: min={min(degU)}, max={max(degU)}, avg={sum(degU)/len(degU):.2f}")
        # 额外检查：不存在 S-S 边
        for a, b in G.edges():
            if G.nodes[a]["type"] == "S" and G.nodes[b]["type"] == "S":
                raise AssertionError("Found S-S edge, forbidden.")
    else:
        # 纯 Python摘要
        adj, S_nodes, U_nodes = G
        m = sum(len(nei) for nei in adj.values()) // 2
        degS = [sum(1 for v in adj[s] if v.startswith("U")) for s in S_nodes]
        degU = [len([v for v in adj[u]]) for u in U_nodes]
        print(f"|V|={len(adj)}, |E|={m}, |S|={len(S_nodes)}, |U|={len(U_nodes)}")
        if degS:
            print(f"S-degree: min={min(degS)}, max={max(degS)}, avg={sum(degS)/len(degS):.2f}")
        if degU:
            print(f"U-degree: min={min(degU)}, max={max(degU)}, avg={sum(degU)/len(degU):.2f}")


import matplotlib.pyplot as plt
import networkx as nx

if __name__ == "__main__":
    # 一个示例：U=100, S=40, deg_S ∈ [3, 7]，U-U层稀疏（p=0.2）
    G = build_graph(N_U=10, N_S=4, gmin=3, gmax=6, p_UU=0.5, seed=42)
    summarize_graph(G)

    # 如果安装了 networkx，你还可以导出 GraphML/edgelist 方便后续分析：
    if _HAS_NX:
        nx.write_graphml(G, "G.graphml")
        nx.write_edgelist(G, "G.edgelist")
        print("Saved to G.graphml and G.edgelist")

    # 如果你的图是 networkx.Graph 格式
    if isinstance(G, nx.Graph):
        pos = nx.spring_layout(G, seed=42)  # 用spring布局，节点会自动分散
        node_colors = ["red" if G.nodes[n]["type"] == "S" else "blue" for n in G.nodes()]
        nx.draw(G, pos, with_labels=True, node_color=node_colors, node_size=500, font_size=8)
        plt.title("Graph Visualization: S (Red) and U (Blue)")
        plt.show()
