"""
Network association graphing service.
"""

from __future__ import annotations

from app.repositories.network_repository import NetworkRepository


class NetworkService:
    """Builds node-link association charts for mapping suspect networks."""

    def __init__(self, network_repo: NetworkRepository) -> None:
        self.network_repo = network_repo

    def generate_suspect_network(self, accused_id: int) -> dict:
        """
        Compiles the co-accused, victim, and case connections of a suspect
        into a structured node-link network graph.
        """
        raw_net = self.network_repo.get_accused_networks(accused_id)
        if not raw_net.get("target_accused"):
            return {"nodes": [], "edges": []}

        nodes = []
        edges = []
        seen_nodes = set()

        # Helper to safely register nodes
        def add_node(node_id: str, label: str, node_type: str, sub_text: str | None = None):
            if node_id not in seen_nodes:
                seen_nodes.add(node_id)
                nodes.append({
                    "id": node_id,
                    "label": label,
                    "type": node_type,
                    "sub_text": sub_text
                })

        # Helper to safely register edges
        def add_edge(source_id: str, target_id: str, relation: str):
            edge_id = f"edge_{source_id}_{target_id}"
            edges.append({
                "id": edge_id,
                "source": source_id,
                "target": target_id,
                "relation": relation
            })

        # 1. Add linked cases
        for case in raw_net.get("linked_cases", []):
            case_id = str(case.get("CaseMasterID") or case.get("ROWID"))
            case_node_id = f"case_{case_id}"
            cat_id = case.get("CaseCategoryID")
            add_node(
                node_id=case_node_id,
                label=case.get("CrimeNo") or case.get("CaseNo") or f"Case-{case_id}",
                node_type="case",
                sub_text=f"Category: {cat_id}" if cat_id else None
            )

        # 2. Add all accused suspects and their links to cases
        for acc in raw_net.get("all_accused", []):
            acc_id = str(acc.get("AccusedMasterID") or acc.get("ROWID"))
            acc_node_id = f"accused_{acc_id}"

            details_parts = []
            if acc.get("AgeYear"):
                details_parts.append(f"Age: {acc['AgeYear']}")
            if acc.get("Gender"):
                details_parts.append(f"Gender: {acc['Gender']}")
            sub_text = " | ".join(details_parts) if details_parts else None

            add_node(
                node_id=acc_node_id,
                label=acc.get("AccusedName") or "Unknown Suspect",
                node_type="accused",
                sub_text=sub_text
            )

            # Link accused to their respective case
            case_master_id = acc.get("CaseMasterID")
            if case_master_id:
                case_node_id = f"case_{case_master_id}"
                if case_node_id in seen_nodes:
                    is_target = (
                        str(acc.get("AccusedMasterID")) == str(accused_id)
                        or str(acc.get("ROWID")) == str(accused_id)
                    )
                    relation = "PRIMARY_SUSPECT" if is_target else "CO_ACCUSED"
                    add_edge(acc_node_id, case_node_id, relation)

        # 3. Add victims and their links to cases
        for vic in raw_net.get("all_victims", []):
            vic_id = str(vic.get("VictimMasterID") or vic.get("ROWID"))
            vic_node_id = f"victim_{vic_id}"

            details_parts = []
            if vic.get("AgeYear"):
                details_parts.append(f"Age: {vic['AgeYear']}")
            if vic.get("Gender"):
                details_parts.append(f"Gender: {vic['Gender']}")
            sub_text = " | ".join(details_parts) if details_parts else None

            add_node(
                node_id=vic_node_id,
                label=vic.get("VictimName") or "Unknown Victim",
                node_type="victim",
                sub_text=sub_text
            )

            case_master_id = vic.get("CaseMasterID")
            if case_master_id:
                case_node_id = f"case_{case_master_id}"
                if case_node_id in seen_nodes:
                    add_edge(vic_node_id, case_node_id, "VICTIM_OF")

        return {
            "nodes": nodes,
            "edges": edges
        }
