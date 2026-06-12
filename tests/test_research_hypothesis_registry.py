from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "inspect_research_hypotheses.py"
PROTOCOL = ROOT / "experiments" / "protocols" / "research_hypothesis_registry_v1.json"
DOC = ROOT / "docs" / "reproducibility" / "research-hypothesis-registry.md"
TRACEABILITY = ROOT / "experiments" / "protocols" / "literature_to_experiment_traceability_v1.json"
QUEUE = ROOT / "experiments" / "protocols" / "research_cycle_queue_v1.json"

spec = importlib.util.spec_from_file_location("inspect_research_hypotheses", SCRIPT)
assert spec is not None
inspector = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = inspector
spec.loader.exec_module(inspector)


class ResearchHypothesisRegistryTests(unittest.TestCase):
    def _protocol(self) -> dict[str, object]:
        return json.loads(PROTOCOL.read_text(encoding="utf-8"))

    def test_protocol_keeps_all_candidates_as_hypotheses(self) -> None:
        protocol = self._protocol()
        doc = DOC.read_text(encoding="utf-8")
        normalized_doc = " ".join(doc.split())
        hypotheses = protocol["hypotheses"]

        self.assertEqual(protocol["protocol_label"], "research_hypothesis_registry_v1")
        self.assertEqual(protocol["status"], "active")
        self.assertEqual(protocol["evidence_label"], "diagnostic_evidence")
        self.assertEqual(protocol["work_units_kind"], "research_hypothesis_rows")
        self.assertEqual(len(hypotheses), 11)
        self.assertIn("planning artifact", doc)
        self.assertIn("does not execute experiments", normalized_doc)
        self.assertIn("Do not claim Euclidean reproduction is complete", "\n".join(protocol["forbidden_claims"]))

        candidate_ids: set[str] = set()
        for row in hypotheses:
            with self.subTest(candidate=row["candidate_id"]):
                candidate_ids.add(row["candidate_id"])
                self.assertEqual(row["claim_status_before_execution"], "hypothesis")
                self.assertNotEqual(row["planned_result_evidence_label"], "new_heuristic_result")
                self.assertTrue(row["local_hypothesis"])
                self.assertTrue(row["failure_mode"])
                self.assertTrue(row["minimum_local_evidence"])
                self.assertIn("Do not", " ".join(row["forbidden_claims"]))
                self.assertIn(row["candidate_id"], doc)

        self.assertEqual(len(candidate_ids), len(hypotheses))

    def test_evidence_base_paths_exist_and_registry_links_to_traceability(self) -> None:
        protocol = self._protocol()
        traceability = json.loads(TRACEABILITY.read_text(encoding="utf-8"))
        queue = json.loads(QUEUE.read_text(encoding="utf-8"))
        clusters = {
            cluster["cluster"]: cluster
            for cluster in traceability["traceability_clusters"]
        }
        queued_cycles = {
            cycle["cycle_label"]: cycle
            for cycle in queue["queued_cycles"]
        }

        for artifact in protocol["evidence_base"]:
            with self.subTest(artifact=artifact):
                self.assertTrue((ROOT / artifact).exists(), artifact)

        for row in protocol["hypotheses"]:
            with self.subTest(candidate=row["candidate_id"]):
                cluster = clusters[row["literature_cluster"]]
                self.assertEqual(row["axis"], cluster["recommended_axis"])
                self.assertEqual(row["required_gate"], cluster["gate"])
                self.assertTrue((ROOT / row["required_gate"]).exists())
                self.assertTrue(set(row["literature_basis"]).issubset(set(cluster["literature_basis"])))
                if row["queued_cycle"]:
                    self.assertIn(row["queued_cycle"], queued_cycles)
                    if row["candidate_id"] != "mh_topology_route_return_mix":
                        self.assertEqual(row["queued_cycle"], cluster.get("queued_cycle"))

    def test_inspector_payload_filters_candidates_without_missing_paths(self) -> None:
        protocol = inspector.load_protocol(ROOT)

        all_payload = inspector.build_payload(ROOT, protocol)
        meta_payload = inspector.build_payload(ROOT, protocol, queued_cycle="next_metaheuristic_experiment")
        local_payload = inspector.build_payload(ROOT, protocol, axis="local_search")
        candidate_payload = inspector.build_payload(ROOT, protocol, candidate_id="ls_segment_boundary_shift")

        self.assertEqual(all_payload["missing_paths"], [])
        self.assertEqual(all_payload["selected_hypothesis_count"], 11)
        self.assertEqual(all_payload["summary"]["by_axis"], {
            "local_search": 2,
            "metaheuristics": 6,
            "problem_variations": 3,
        })
        self.assertEqual(all_payload["summary"]["by_status"], {"hypothesis": 11})
        self.assertEqual(all_payload["summary"]["queued_cycle_counts"], {
            "local_search_move_ablation_next": 2,
            "next_formal_variation": 2,
            "next_metaheuristic_experiment": 2,
            "not_in_immediate_queue": 4,
            "topology_return_cost_route_return_mix": 1,
        })
        self.assertEqual(all_payload["summary"]["direct_benchmark_priority_counts"], {
            "P0": 1,
            "P1": 2,
            "P2": 5,
            "P3": 2,
            "not_applicable_adjacent_only": 1,
        })
        self.assertEqual(meta_payload["selected_hypothesis_count"], 2)
        self.assertEqual(
            {row["candidate_id"] for row in meta_payload["selected_hypotheses"]},
            {
                "mh_gvns_route_segment_order",
                "mh_grasp_car_aware_construction",
            },
        )
        topology_payload = inspector.build_payload(
            ROOT,
            protocol,
            queued_cycle="topology_return_cost_route_return_mix",
        )
        self.assertEqual(topology_payload["selected_hypothesis_count"], 1)
        self.assertEqual(
            topology_payload["selected_hypotheses"][0]["candidate_id"],
            "mh_topology_route_return_mix",
        )
        self.assertEqual(local_payload["selected_hypothesis_count"], 2)
        self.assertEqual(candidate_payload["selected_hypotheses"][0]["candidate_id"], "ls_segment_boundary_shift")
        self.assertEqual(candidate_payload["selected_hypotheses"][0]["queue_binding"], "queued")
        self.assertIn("hypotheses only", candidate_payload["evidence_boundary"])

    def test_cli_list_json_and_unknown_filter_are_stable(self) -> None:
        listed = subprocess.run(
            [sys.executable, str(SCRIPT), "--list", "--queued-cycle", "next_metaheuristic_experiment"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("Research hypothesis registry: research_hypothesis_registry_v1", listed.stdout)
        self.assertIn("mh_gvns_route_segment_order | axis=metaheuristics", listed.stdout)
        self.assertIn("selected_hypothesis_count: 2", listed.stdout)

        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--axis", "problem_variations", "--json"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["selected_hypothesis_count"], 3)
        self.assertEqual(payload["summary"]["selected_by_axis"], {"problem_variations": 3})

        unknown = subprocess.run(
            [sys.executable, str(SCRIPT), "--candidate-id", "missing_candidate"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(unknown.returncode, 2)
        self.assertIn("no hypotheses match", unknown.stderr)


if __name__ == "__main__":
    unittest.main()
