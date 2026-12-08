import networkx as nx
import numpy as np
import pandas as pd


def build_transaction_network(
    n_legit_accounts: int = 65,
    n_fraud_rings: int = 3,
    seed: int = 42,
):
  """Construye un grafo dirigido ponderado con transacciones orgánicas y anillos de lavado."""
  rng = np.random.default_rng(seed)
  G = nx.DiGraph()

  legit_nodes = [f"ACC-{1000 + i}" for i in range(n_legit_accounts)]
  for node in legit_nodes:
    G.add_node(node, ground_truth="Legitimate")

  # 1. Tráfico legítimo orgánico (comercio y transferencias habituales)
  n_legit_tx = n_legit_accounts * 3
  for _ in range(n_legit_tx):
    u, v = rng.choice(legit_nodes, size=2, replace=False)
    amount = float(np.round(rng.lognormal(mean=5.4, sigma=0.8), 2))
    if G.has_edge(u, v):
      G[u][v]["weight"] += amount
      G[u][v]["tx_count"] += 1
    else:
      G.add_edge(u, v, weight=amount, tx_count=1, is_ring_edge=False)

  # 2. Inyectar anillos de fraude circular (layering / smurfing entre cuentas mula)
  ring_nodes_all = []
  for r_idx in range(n_fraud_rings):
    ring_size = int(rng.integers(4, 7))
    ring_accounts = [f"MULE-R{r_idx+1}-{j+1}" for j in range(ring_size)]
    for node in ring_accounts:
      G.add_node(node, ground_truth="Fraud Ring")
      ring_nodes_all.append(node)

    # Flujo circular cerrado: M1 -> M2 -> ... -> Mk -> M1 con montos altos y fraccionados
    base_launder_amount = float(rng.uniform(8500, 16000))
    for j in range(ring_size):
      u = ring_accounts[j]
      v = ring_accounts[(j + 1) % ring_size]
      # Pequeña retención/comisión por salto (2% - 5%)
      hop_amount = float(np.round(base_launder_amount * (0.97**j), 2))
      G.add_edge(u, v, weight=hop_amount, tx_count=int(rng.integers(3, 8)), is_ring_edge=True)

    # Enlaces puente hacia cuentas legítimas para camuflar salida/entrada
    bridge_in = str(rng.choice(legit_nodes))
    bridge_out = str(rng.choice(legit_nodes))
    G.add_edge(bridge_in, ring_accounts[0], weight=round(base_launder_amount * 1.02, 2), tx_count=2, is_ring_edge=True)
    G.add_edge(ring_accounts[-1], bridge_out, weight=round(base_launder_amount * 0.85, 2), tx_count=2, is_ring_edge=True)

  return G


def analyze_fraud_graph(
    n_legit_accounts: int = 65,
    n_fraud_rings: int = 3,
    risk_threshold: float = 60.0,
):
  """Calcula PageRank, Betweenness Centrality, ciclos cerrados y comunidades sospechosas."""
  G = build_transaction_network(
      n_legit_accounts=n_legit_accounts, n_fraud_rings=n_fraud_rings
  )

  # 1. Métricas de centralidad topológica
  pagerank = nx.pagerank(G, alpha=0.85, weight="weight")
  betweenness = nx.betweenness_centrality(G, weight=None, normalized=True)

  # 2. Detección de ciclos dirigidos (anillos de lavado de 3 a 7 saltos)
  detected_cycles = [
      c for c in nx.simple_cycles(G, length_bound=7) if 3 <= len(c) <= 7
  ]
  cycle_membership = {node: 0 for node in G.nodes()}
  for cycle in detected_cycles:
    for node in cycle:
      cycle_membership[node] += 1

  # 3. Detección de comunidades mediante modularidad voraz
  undirected_G = G.to_undirected()
  communities = list(nx.community.greedy_modularity_communities(undirected_G, weight="weight"))
  node_community = {}
  for comm_id, comm_nodes in enumerate(communities):
    for node in comm_nodes:
      node_community[node] = comm_id

  # 4. Construir tabla de características de grafo y puntaje compuesto de riesgo (0 - 100)
  records = []
  max_pr = max(pagerank.values()) if pagerank else 1.0
  max_bt = max(betweenness.values()) if max(betweenness.values()) > 0 else 1.0

  for node in G.nodes():
    in_vol = sum(d["weight"] for _, _, d in G.in_edges(node, data=True))
    out_vol = sum(d["weight"] for _, _, d in G.out_edges(node, data=True))
    total_vol = in_vol + out_vol

    # Índice de cuenta de paso (pass-through mule ratio: entrada ≈ salida)
    if max(in_vol, out_vol) > 0:
      pass_through_ratio = min(in_vol, out_vol) / max(in_vol, out_vol)
    else:
      pass_through_ratio = 0.0

    pr_norm = pagerank[node] / max_pr
    bt_norm = betweenness[node] / max_bt
    in_cycle = 1.0 if cycle_membership[node] > 0 else 0.0

    risk_score = (
        42.0 * in_cycle
        + 26.0 * pass_through_ratio
        + 18.0 * pr_norm
        + 14.0 * bt_norm
    )
    risk_score = float(np.clip(risk_score, 0.0, 100.0))

    records.append({
        "account_id": node,
        "community_id": f"C-{node_community[node]+1}",
        "in_volume": round(in_vol, 2),
        "out_volume": round(out_vol, 2),
        "total_volume": round(total_vol, 2),
        "pass_through_ratio": round(pass_through_ratio, 3),
        "pagerank": round(pagerank[node], 5),
        "betweenness": round(betweenness[node], 4),
        "cycles_count": cycle_membership[node],
        "graph_risk_score": round(risk_score, 1),
        "flagged": risk_score >= risk_threshold,
    })

  nodes_df = pd.DataFrame(records).sort_values(
      by="graph_risk_score", ascending=False
  ).reset_index(drop=True)

  flagged_df = nodes_df[nodes_df["flagged"]]
  suspicious_volume = float(flagged_df["total_volume"].sum() / 2.0)

  summary = {
      "total_accounts": len(nodes_df),
      "total_edges": G.number_of_edges(),
      "detected_cycles_count": len(detected_cycles),
      "flagged_accounts_count": len(flagged_df),
      "suspicious_volume": suspicious_volume,
      "communities_count": len(communities),
  }

  return G, nodes_df, detected_cycles, summary


if __name__ == "__main__":
  _, df_nodes, cycles, stats_summary = analyze_fraud_graph()
  print("Graph Fraud Analytics Summary:", stats_summary)
  print("\nTop 10 Highest-Risk Accounts:\n", df_nodes.head(10).to_string(index=False))
