# Financial Fraud Ring & Graph Network Analytics

A topological Anti-Money Laundering (**AML**) analytics engine built with **Python**, **NetworkX**, **Matplotlib**, and **Streamlit** that models weighted directed transfer networks to uncover organized laundering rings via **Directed Cycle Detection**, **Weighted PageRank**, **Betweenness Centrality**, and **Modularity Community Clustering**.

🚀 **Live Demo:** [Try the Graph Fraud Detector Here](https://oscar-fraud-graph.streamlit.app/)

## Graph Analytics Architecture
```mermaid
flowchart LR
    A[Weighted Directed Transfers<br/>Accounts & Transaction Flows] --> B[Topological Feature Extraction<br/>PageRank • Betweenness • Pass-Through]
    A --> C[Bounded Cycle & Community Search<br/>Simple Cycles (3–7 Hops) • Greedy Modularity]
    B --> D[Composite Graph Risk Scoring<br/>0–100 Mule Account Ranking]
    C --> D
    D --> E[Streamlit AML Explorer<br/>Network Topology & Ring Chains]
```

## Project Structure
* `src/graph_fraud.py` — Generates synthetic directed payment graphs combining organic retail transfers with multi-hop circular laundering rings (`smurfing` / `layering`), computes weighted PageRank, normalized Betweenness Centrality, pass-through flow ratios, bounded simple cycles, and modularity communities.
* `app.py` — Interactive Streamlit dashboard visualizing highlighted laundering subgraphs, centrality separation plots, high-risk mule rankings, and extracted transfer cycles.
* `requirements.txt` — Project dependencies.

## Key Technical Highlights
* **Circular Layering Detection:** Uses length-bounded elementary cycle enumeration (`nx.simple_cycles`) to expose closed money-laundering loops invisible to row-level tabular classifiers.
* **Pass-Through Mule Ratio:** Quantifies flow symmetry ($\min(\text{in}, \text{out}) / \max(\text{in}, \text{out})$) to pinpoint intermediary mule accounts forwarding funds rapidly.
* **Multi-Signal Topological Risk Score:** Combines cycle membership, flow pass-through symmetry, weighted PageRank, and betweenness centrality into an interpretable `0–100` AML risk score.
<img width="935" height="416" alt="image" src="https://github.com/user-attachments/assets/274cdf47-84fd-4380-9de4-aac5db06d853" />
