import os
import sys
import matplotlib.pyplot as plt
import networkx as nx
import streamlit as st

sys.path.append(os.path.join(os.path.dirname(__file__), "src"))
from graph_fraud import analyze_fraud_graph

st.set_page_config(
    page_title="Fraud Ring Graph Network Analytics", page_icon="🕸️", layout="wide"
)

st.title("🕸️ Financial Fraud Ring & Graph Network Analytics")
st.markdown(
    "Topological anti-money laundering (AML) engine built with **Python**,"
    " **NetworkX**, and **Streamlit** using **Directed Cycle Detection**,"
    " **PageRank**, **Betweenness Centrality**, and **Modularity Community"
    " Clustering**."
)

with st.sidebar:
  st.header("Transaction Network Controls")
  n_legit = st.slider("Legitimate Accounts", 35, 110, 65, 5)
  n_rings = st.slider("Injected Laundering Rings", 1, 5, 3, 1)
  risk_thresh = st.slider("Graph Fraud Risk Threshold", 40.0, 85.0, 60.0, 2.5)

G, nodes_df, detected_cycles, summary = analyze_fraud_graph(
    n_legit_accounts=n_legit,
    n_fraud_rings=n_rings,
    risk_threshold=risk_thresh,
)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Network Accounts", f"{summary['total_accounts']}")
m2.metric("Detected Circular Rings", f"{summary['detected_cycles_count']}")
m3.metric(
    "Flagged Mule Accounts",
    f"{summary['flagged_accounts_count']}",
    f"Threshold ≥ {risk_thresh:.0f}",
)
m4.metric("Flagged Flow Volume", f"${summary['suspicious_volume']:,.2f}")

st.divider()

col_graph, col_scatter = st.columns([1.25, 1])

with col_graph:
  st.subheader("1. Directed Transaction Graph & Highlighted Fraud Rings")
  fig1, ax1 = plt.subplots(figsize=(7.2, 5.0), dpi=150)

  pos = nx.spring_layout(G, k=0.42, iterations=45, seed=42)
  flagged_set = set(nodes_df[nodes_df["flagged"]]["account_id"])

  node_colors = [
      "#dc2626" if n in flagged_set else "#3b82f6" for n in G.nodes()
  ]
  node_sizes = [
      180 if n in flagged_set else 55 for n in G.nodes()
  ]

  ring_edges = [
      (u, v) for u, v, d in G.edges(data=True) if d.get("is_ring_edge", False)
  ]
  normal_edges = [
      (u, v) for u, v, d in G.edges(data=True) if not d.get("is_ring_edge", False)
  ]

  nx.draw_networkx_edges(
      G, pos, edgelist=normal_edges, edge_color="#cbd5e1", alpha=0.45, arrows=False, ax=ax1
  )
  nx.draw_networkx_edges(
      G,
      pos,
      edgelist=ring_edges,
      edge_color="#ef4444",
      width=1.8,
      alpha=0.85,
      arrows=True,
      arrowsize=11,
      ax=ax1,
  )
  nx.draw_networkx_nodes(
      G,
      pos,
      node_color=node_colors,
      node_size=node_sizes,
      edgecolors="white",
      linewidths=0.7,
      ax=ax1,
  )

  # Etiquetar únicamente cuentas marcadas de alto riesgo
  labels = {n: n for n in flagged_set}
  nx.draw_networkx_labels(
      G, pos, labels=labels, font_size=6.5, font_weight="bold", font_color="#7f1d1d", ax=ax1
  )

  ax1.set_title("Red Nodes/Edges = Flagged Laundering Rings | Blue = Organic Traffic", fontsize=9.8, fontweight="bold")
  ax1.axis("off")
  plt.tight_layout()
  st.pyplot(fig1)

with col_scatter:
  st.subheader("2. Centrality & Pass-Through Risk Space")
  fig2, ax2 = plt.subplots(figsize=(6.2, 5.0), dpi=150)

  legit_sub = nodes_df[~nodes_df["flagged"]]
  flag_sub = nodes_df[nodes_df["flagged"]]

  ax2.scatter(
      legit_sub["pagerank"],
      legit_sub["pass_through_ratio"],
      color="#3b82f6",
      alpha=0.65,
      s=45,
      label="Organic Accounts",
  )
  ax2.scatter(
      flag_sub["pagerank"],
      flag_sub["pass_through_ratio"],
      color="#dc2626",
      alpha=0.9,
      s=85,
      marker="^",
      label="Flagged Fraud Ring Nodes",
  )

  ax2.set_xlabel("Weighted PageRank Centrality")
  ax2.set_ylabel("Pass-Through Mule Ratio (min/max Flow)")
  ax2.set_title("Topological Risk Separation", fontsize=10.5, fontweight="bold")
  ax2.grid(True, linestyle="--", alpha=0.35)
  ax2.legend(fontsize=8.5)
  plt.tight_layout()
  st.pyplot(fig2)

st.divider()

c_tbl, c_cyc = st.columns([1.4, 1])

with c_tbl:
  st.subheader("3. Top Flagged Accounts by Graph Risk Score")
  st.dataframe(
      nodes_df.head(12)[
          [
              "account_id",
              "community_id",
              "in_volume",
              "out_volume",
              "pass_through_ratio",
              "cycles_count",
              "graph_risk_score",
          ]
      ],
      use_container_width=True,
      hide_index=True,
  )

with c_cyc:
  st.subheader("4. Extracted Circular Laundering Cycles")
  if detected_cycles:
    for idx, cyc in enumerate(detected_cycles[:8], start=1):
      chain = " → ".join(cyc + [cyc[0]])
      st.warning(f"**Ring #{idx} ({len(cyc)} hops):** `{chain}`")
  else:
    st.info("No closed circular transfer cycles detected.")
