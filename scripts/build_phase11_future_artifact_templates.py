#!/usr/bin/env python3
"""Build safe templates for future Phase 11 evidence artifacts.

The templates are intentionally invalid evidence: they include `template_only`
and placeholder values that the artifact validators reject. They are meant to
show the required shape without creating authorization or certification.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase11_holdout_unlock_gate import (  # noqa: E402
    AUTHORIZATION_SCHEMA_VERSION,
)
from build_phase11_target_machine_handoff import (  # noqa: E402
    TARGET_MACHINE_CERTIFICATION_SCHEMA_VERSION,
)
from validate_phase11_holdout_authorization_artifact import (  # noqa: E402
    HOLDOUT_GATE_PROTOCOL,
    HOLDOUT_MANIFEST,
)
from validate_phase11_target_machine_certification_artifact import (  # noqa: E402
    REPRODUCTION_MANIFEST,
    TARGET_HANDOFF_PROTOCOL,
)


DEFAULT_AUTHORIZATION_TEMPLATE = ROOT / "docs" / "templates" / "phase11_final_holdout_unlock_authorization.template.json"
DEFAULT_TARGET_CERTIFICATE_TEMPLATE = ROOT / "docs" / "templates" / "phase11_target_machine_certification.template.json"


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    templates = build_template_payloads()
    if args.json:
        print(json.dumps(templates, indent=2, sort_keys=True))
    if args.dry_run:
        return 0
    write_templates(
        templates,
        authorization_path=Path(args.authorization_template),
        target_certificate_path=Path(args.target_certificate_template),
    )
    print(f"wrote {_display(Path(args.authorization_template))}")
    print(f"wrote {_display(Path(args.target_certificate_template))}")
    return 0


def build_template_payloads() -> dict[str, dict[str, Any]]:
    return {
        "holdout_authorization": {
            "template_only": True,
            "schema_version": AUTHORIZATION_SCHEMA_VERSION,
            "authorization_id": "REPLACE_WITH_UNIQUE_AUTHORIZATION_ID",
            "authorized_by": "REPLACE_WITH_AUTHORIZING_PERSON_OR_BODY",
            "authorized_on_utc": "REPLACE_WITH_UTC_TIMESTAMP",
            "scope": "phase11_final_holdout_evaluation_only",
            "purpose": "REPLACE_WITH_EXPLICIT_FINAL_HOLDOUT_AUTHORIZATION_PURPOSE",
            "holdout_manifest_path": HOLDOUT_MANIFEST,
            "holdout_manifest_sha256": "REPLACE_WITH_CURRENT_HOLDOUT_MANIFEST_SHA256",
            "phase11_gate_protocol_path": HOLDOUT_GATE_PROTOCOL,
            "phase11_gate_protocol_sha256": "REPLACE_WITH_CURRENT_PHASE11_GATE_PROTOCOL_SHA256",
            "authorize_final_holdout_execution": True,
            "authorize_performance_inspection_after_execution": True,
            "code_config_metric_seed_split_freeze_attested": True,
            "technical_prerequisites_attested": True,
            "non_tuning_acknowledgement": True,
            "changes_allowed_after_authorization": False,
            "one_time_use": True,
        },
        "target_machine_certificate": {
            "template_only": True,
            "schema_version": TARGET_MACHINE_CERTIFICATION_SCHEMA_VERSION,
            "certificate_id": "REPLACE_WITH_UNIQUE_TARGET_MACHINE_CERTIFICATE_ID",
            "certified_by": "REPLACE_WITH_EXTERNAL_TARGET_MACHINE_OPERATOR",
            "certified_on_utc": "REPLACE_WITH_UTC_TIMESTAMP",
            "target_machine_label": "REPLACE_WITH_TARGET_MACHINE_LABEL",
            "target_machine_os": "REPLACE_WITH_TARGET_MACHINE_OS",
            "target_machine_cpu": "REPLACE_WITH_TARGET_MACHINE_CPU",
            "repository_commit": "REPLACE_WITH_REPRODUCED_REPOSITORY_COMMIT",
            "phase11_handoff_protocol_path": TARGET_HANDOFF_PROTOCOL,
            "phase11_handoff_protocol_sha256": "REPLACE_WITH_CURRENT_PHASE11_HANDOFF_PROTOCOL_SHA256",
            "phase11_reproduction_manifest_path": REPRODUCTION_MANIFEST,
            "phase11_reproduction_manifest_sha256": "REPLACE_WITH_CURRENT_PHASE11_REPRODUCTION_MANIFEST_SHA256",
            "all_phase11_commands_reran": True,
            "all_phase11_validators_passed": True,
            "final_holdout_unlocked": False,
            "external_target_machine_certified": True,
            "notes": "REPLACE_WITH_EXTERNAL_RERUN_NOTES",
        },
    }


def write_templates(
    templates: dict[str, dict[str, Any]],
    *,
    authorization_path: Path,
    target_certificate_path: Path,
) -> None:
    authorization_path.parent.mkdir(parents=True, exist_ok=True)
    target_certificate_path.parent.mkdir(parents=True, exist_ok=True)
    _write_json(authorization_path, templates["holdout_authorization"])
    _write_json(target_certificate_path, templates["target_machine_certificate"])


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authorization-template", default=str(DEFAULT_AUTHORIZATION_TEMPLATE))
    parser.add_argument("--target-certificate-template", default=str(DEFAULT_TARGET_CERTIFICATE_TEMPLATE))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
