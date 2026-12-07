"""Command-line interface for abdm-fhir-check."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .validators import (
    ValidationResult,
    validate_abdm_webhook,
    validate_abha_address,
    validate_abha_number,
    validate_fhir_bundle,
)


def _print_result(result: ValidationResult) -> int:
    payload = {
        "valid": result.valid,
        "normalized": result.normalized,
        "errors": result.errors,
        "warnings": result.warnings,
    }
    print(json.dumps(payload, indent=2))
    return 0 if result.valid else 1


def main(argv: list[str] | None = None) -> int:
    """Entry point for the abdm-fhir-check CLI."""
    parser = argparse.ArgumentParser(
        prog="abdm-fhir-check",
        description="Validate ABDM identifiers, callback payloads, and HL7 FHIR R4 bundles.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_num = sub.add_parser("abha-number", help="Validate a 14-digit ABHA number")
    p_num.add_argument("value")

    p_addr = sub.add_parser("abha-address", help="Validate an ABHA address (user@abdm)")
    p_addr.add_argument("value")

    p_bundle = sub.add_parser("fhir-bundle", help="Validate a FHIR R4 Bundle JSON file")
    p_bundle.add_argument("file", type=Path)

    p_hook = sub.add_parser("webhook", help="Validate an ABDM callback JSON file")
    p_hook.add_argument("file", type=Path)

    args = parser.parse_args(argv)

    if args.command == "abha-number":
        return _print_result(validate_abha_number(args.value))
    if args.command == "abha-address":
        return _print_result(validate_abha_address(args.value))
    if args.command == "fhir-bundle":
        data = json.loads(args.file.read_text(encoding="utf-8"))
        return _print_result(validate_fhir_bundle(data))
    if args.command == "webhook":
        data = json.loads(args.file.read_text(encoding="utf-8"))
        return _print_result(validate_abdm_webhook(data))
    return 2


if __name__ == "__main__":
    sys.exit(main())
