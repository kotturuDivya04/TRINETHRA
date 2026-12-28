"""
Network analysis graph schemas.
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class NetworkNode(BaseModel):
    """A single vertex/entity in the network graph."""
    id: str = Field(..., description="Unique entity identifier (e.g. accused_123, case_456)")
    label: str = Field(..., description="Display name or label for the node")
    type: str = Field(..., description="Type of entity (e.g. accused, case, phone, vehicle)")
    sub_text: Optional[str] = Field(None, description="Optional secondary text description")


class NetworkEdge(BaseModel):
    """A connection/edge between two network nodes."""
    id: str = Field(..., description="Unique connection identifier (e.g. edge_123_456)")
    source: str = Field(..., description="The ID of the source node")
    target: str = Field(..., description="The ID of the target node")
    relation: str = Field(..., description="Type of relationship or link (e.g. CO_ACCUSED_IN, VICTIM_OF)")


class NetworkGraph(BaseModel):
    """A full node-link representation of an association graph."""
    nodes: list[NetworkNode] = Field(..., description="List of all entities in the graph")
    edges: list[NetworkEdge] = Field(..., description="List of all relationships between entities")
