"""
Knowledge Graph Module - Aspect Relationship Mapping

Uses SpaCy dependency parsing to map relationships between aspects
and creates interactive knowledge graph visualizations.
"""

from __future__ import annotations

from collections import defaultdict, Counter
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import spacy
from spacy.matcher import PhraseMatcher

try:
    import networkx as nx
    HAS_NETWORKX = True
except ImportError:
    HAS_NETWORKX = False


def load_nlp_model():
    """Load SpaCy NLP model."""
    try:
        nlp = spacy.load("en_core_web_sm")
        return nlp
    except OSError:
        print("SpaCy model not found. Run: python -m spacy download en_core_web_sm")
        return None


def extract_aspect_relations(
    reviews: pd.DataFrame,
    aspect_terms: list[str],
    nlp=None,
) -> dict[str, set[str]]:
    """
    Extract relationships between aspects using dependency parsing.
    
    Args:
        reviews: DataFrame with 'review_text' column
        aspect_terms: List of aspects to track (e.g., ['battery', 'camera', 'charging'])
        nlp: SpaCy NLP model
        
    Returns:
        Dictionary mapping each aspect to related terms
    """
    if nlp is None:
        nlp = load_nlp_model()
        if nlp is None:
            return {}
    
    # Create phrase matcher for aspects
    matcher = PhraseMatcher(nlp.vocab)
    patterns = [nlp.make_doc(term) for term in aspect_terms]
    matcher.add("ASPECTS", patterns)
    
    relations = defaultdict(set)
    
    # Process reviews
    for text in reviews["review_text"].dropna().unique():
        doc = nlp(text.lower())
        matches = matcher(doc)
        
        for match_id, start, end in matches:
            aspect = doc[start:end].text.lower()
            
            # Find related terms using dependencies
            for token in doc:
                if token.dep_ in ["nsubj", "obj", "amod", "conj"]:
                    if token.text not in aspect_terms and len(token.text) > 2:
                        relations[aspect].add(token.text)
                
                # Check for compound nouns related to the aspect
                if token.head.text.lower() in aspect_terms:
                    relations[aspect].add(token.text)
    
    return relations


def build_aspect_network(
    aspect_matrix: pd.DataFrame,
    relations: dict[str, set[str]],
) -> dict:
    """
    Build a network representation of aspect relationships.
    
    Returns:
        Dictionary with nodes and edges for visualization
    """
    if not HAS_NETWORKX:
        return {"nodes": [], "edges": []}
    
    G = nx.Graph()
    
    # Add aspect nodes
    for _, row in aspect_matrix.iterrows():
        aspect = row["aspect"]
        sentiment = row["avg_sentiment"]
        color = "#10b981" if sentiment > 0 else ("#f59e0b" if sentiment > -0.2 else "#ef4444")
        
        G.add_node(aspect, sentiment=sentiment, color=color, size=max(20, row["mentions"]))
    
    # Add relationship edges
    for aspect, related_terms in relations.items():
        if aspect in G.nodes():
            for term in list(related_terms)[:5]:  # Limit to top 5 related terms
                G.add_node(term, sentiment=0, color="#64748b", size=15)
                G.add_edge(aspect, term)
    
    # Calculate positions using spring layout
    pos = nx.spring_layout(G, k=0.5, iterations=50)
    
    # Prepare node data
    nodes = []
    for node, (x, y) in pos.items():
        node_data = G.nodes[node]
        nodes.append({
            "label": node,
            "x": x,
            "y": y,
            "color": node_data.get("color", "#64748b"),
            "size": node_data.get("size", 15),
            "sentiment": node_data.get("sentiment", 0),
        })
    
    # Prepare edge data
    edges = []
    for source, target in G.edges():
        edges.append({
            "source": source,
            "target": target,
            "source_pos": pos[source],
            "target_pos": pos[target],
        })
    
    return {"nodes": nodes, "edges": edges}


def create_knowledge_graph_visualization(
    aspect_matrix: pd.DataFrame,
    relations: dict[str, set[str]],
) -> go.Figure:
    """Create interactive Plotly visualization of knowledge graph."""
    network = build_aspect_network(aspect_matrix, relations)
    
    if not network["nodes"]:
        return go.Figure().add_annotation(text="No relationships found")
    
    # Create edge traces
    edge_traces = []
    for edge in network["edges"]:
        x = [edge["source_pos"][0], edge["target_pos"][0], None]
        y = [edge["source_pos"][1], edge["target_pos"][1], None]
        
        edge_traces.append(go.Scatter(
            x=x, y=y,
            mode='lines',
            line=dict(width=0.5, color='#cbd5e1'),
            hoverinfo='none',
            showlegend=False,
        ))
    
    # Create node trace
    node_x = [node["x"] for node in network["nodes"]]
    node_y = [node["y"] for node in network["nodes"]]
    node_text = [node["label"] for node in network["nodes"]]
    node_color = [node["color"] for node in network["nodes"]]
    node_size = [node["size"] for node in network["nodes"]]
    
    node_trace = go.Scatter(
        x=node_x, y=node_y,
        mode='markers+text',
        text=node_text,
        textposition="top center",
        hoverinfo='text',
        hovertext=node_text,
        marker=dict(
            size=node_size,
            color=node_color,
            line_width=2,
            line_color='white',
        ),
        showlegend=False,
    )
    
    # Create figure
    fig = go.Figure(data=edge_traces + [node_trace])
    
    fig.update_layout(
        title="Aspect Relationship Knowledge Graph",
        showlegend=False,
        hovermode='closest',
        margin=dict(b=20, l=5, r=5, t=40),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        plot_bgcolor='white',
        height=500,
    )
    
    return fig


def get_aspect_neighbors(
    aspect: str,
    relations: dict[str, set[str]],
) -> list[str]:
    """Get related terms for a specific aspect."""
    return sorted(list(relations.get(aspect.lower(), set())))
