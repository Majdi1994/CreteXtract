"""Lightweight evidence graph for auditable scientific reconstruction.

The graph is an output artifact, not a reasoning authority.  It records which
source locators support each manifest observation and which extracted row was
assigned to that observation.
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Any, Dict, List, Sequence


def _node_id(prefix: str, payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return f"{prefix}_{hashlib.sha256(encoded.encode('utf-8')).hexdigest()[:20]}"


def build_evidence_graph(
    source_name: str,
    observation_specs: Sequence[Dict[str, Any]],
    rows: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    source_id = _node_id("source", source_name)
    nodes: List[Dict[str, Any]] = [
        {"id": source_id, "type": "Source", "properties": {"name": source_name}}
    ]
    edges: List[Dict[str, Any]] = []
    observation_node_by_id: Dict[str, str] = {}

    for spec in observation_specs:
        observation_id = str(spec.get("id") or "").strip()
        if not observation_id:
            continue
        observation_node = _node_id("observation", [source_name, observation_id])
        observation_node_by_id[observation_id] = observation_node
        nodes.append(
            {
                "id": observation_node,
                "type": "Observation",
                "properties": {
                    "observation_id": observation_id,
                    "descriptor": spec.get("desc") or spec.get("descriptor") or "",
                    "dimensions": spec.get("dimensions") or {},
                    "target_availability": spec.get("target_availability") or {},
                    "confidence": spec.get("confidence"),
                    "risks": spec.get("risks") or [],
                },
            }
        )
        edges.append({"from": source_id, "to": observation_node, "type": "CONTAINS"})

        for evidence_index, evidence in enumerate(spec.get("evidence") or [], 1):
            evidence_payload = [source_name, observation_id, evidence_index, evidence]
            evidence_node = _node_id("evidence", evidence_payload)
            nodes.append(
                {
                    "id": evidence_node,
                    "type": "EvidenceLocator",
                    "properties": dict(evidence) if isinstance(evidence, dict) else {"locator": str(evidence)},
                }
            )
            edges.append({"from": source_id, "to": evidence_node, "type": "REPORTS"})
            edges.append({"from": evidence_node, "to": observation_node, "type": "SUPPORTS"})

    for row_index, row in enumerate(rows):
        observation_id = str(row.get("__observation_id") or "").strip()
        row_node = _node_id("row", [source_name, row_index, observation_id])
        nodes.append(
            {
                "id": row_node,
                "type": "ReconstructedRow",
                "properties": {
                    "row_index": row_index,
                    "observation_id": observation_id or None,
                    "provenance_class": row.get("__provenance_class"),
                },
            }
        )
        edges.append({"from": source_id, "to": row_node, "type": "RECONSTRUCTED"})
        observation_node = observation_node_by_id.get(observation_id)
        if observation_node:
            edges.append({"from": observation_node, "to": row_node, "type": "POPULATED_AS"})

    return {
        "schema_version": "evidence-graph-v0.1",
        "source": source_name,
        "nodes": nodes,
        "edges": edges,
        "summary": {
            "node_count": len(nodes),
            "edge_count": len(edges),
            "observation_count": len(observation_node_by_id),
            "row_count": len(rows),
        },
    }


def write_evidence_graph(graph: Dict[str, Any], output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(graph, handle, indent=2, ensure_ascii=False)
