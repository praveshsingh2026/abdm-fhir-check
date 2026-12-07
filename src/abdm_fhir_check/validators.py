"""Zero-dependency validators for ABDM identifiers, callbacks, and FHIR R4 bundles."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

_ABHA_DIGITS_RE = re.compile(r"^\d{14}$")
_ABHA_FORMATTED_RE = re.compile(r"^\d{2}-\d{4}-\d{4}-\d{4}$")
_ABHA_LOCAL_RE = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9._]{6,16})[a-zA-Z0-9]$")
_VALID_ABHA_DOMAINS = frozenset({"abdm", "sbx"})
_VALID_BUNDLE_TYPES = frozenset(
    {
        "document",
        "message",
        "transaction",
        "transaction-response",
        "batch",
        "batch-response",
        "history",
        "searchset",
        "collection",
    }
)
_VALID_GENDERS = frozenset({"male", "female", "other", "unknown"})


@dataclass
class ValidationResult:
    """Structured outcome returned by all validators."""

    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    normalized: str | None = None


def validate_abha_number(value: str) -> ValidationResult:
    """Validate and normalize a 14-digit ABDM ABHA Number."""
    if not isinstance(value, str):
        return ValidationResult(valid=False, errors=["ABHA number must be a string."])

    raw = value.strip()
    if "-" in raw:
        if not _ABHA_FORMATTED_RE.match(raw):
            return ValidationResult(
                valid=False,
                errors=["Formatted ABHA number must match XX-XXXX-XXXX-XXXX."],
            )
        digits = raw.replace("-", "")
    else:
        if not _ABHA_DIGITS_RE.match(raw):
            return ValidationResult(
                valid=False,
                errors=["ABHA number must be 14 digits or XX-XXXX-XXXX-XXXX."],
            )
        digits = raw

    if len(set(digits)) == 1:
        return ValidationResult(
            valid=False,
            errors=["ABHA number cannot consist of a single repeated digit."],
        )

    normalized = f"{digits[0:2]}-{digits[2:6]}-{digits[6:10]}-{digits[10:14]}"
    return ValidationResult(valid=True, normalized=normalized)


def validate_abha_address(value: str) -> ValidationResult:
    """Validate and normalize an ABHA Address (e.g., name@abdm or name@sbx)."""
    if not isinstance(value, str):
        return ValidationResult(valid=False, errors=["ABHA address must be a string."])

    raw = value.strip().lower()
    if "@" not in raw:
        return ValidationResult(
            valid=False,
            errors=["ABHA address must contain '@' (e.g., user@abdm)."],
        )

    local, domain = raw.split("@", 1)
    errors: list[str] = []
    if domain not in _VALID_ABHA_DOMAINS:
        errors.append("ABHA address domain must be 'abdm' (prod) or 'sbx' (sandbox).")
    if not (8 <= len(local) <= 18):
        errors.append("ABHA address username must be between 8 and 18 characters.")
    elif not _ABHA_LOCAL_RE.match(local):
        errors.append(
            "ABHA address username may only use letters, digits, '.', and '_' "
            "and must start and end with an alphanumeric character."
        )
    if ".." in local or "__" in local or "._" in local or "_." in local:
        errors.append("ABHA address username cannot contain consecutive '.' or '_' characters.")

    if errors:
        return ValidationResult(valid=False, errors=errors)
    return ValidationResult(valid=True, normalized=f"{local}@{domain}")


def _is_iso_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    candidate = value.strip()
    if candidate.endswith("Z"):
        candidate = candidate[:-1] + "+00:00"
    try:
        datetime.fromisoformat(candidate)
        return True
    except ValueError:
        return False


def _is_uuid(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        uuid.UUID(value.strip())
        return True
    except ValueError:
        return False


def validate_abdm_webhook(payload: dict[str, Any]) -> ValidationResult:
    """Validate core envelope fields of an ABDM M1/M2/M3 async callback."""
    if not isinstance(payload, dict):
        return ValidationResult(valid=False, errors=["Webhook payload must be a JSON object."])

    errors: list[str] = []
    warnings: list[str] = []

    req_id = payload.get("requestId")
    if not _is_uuid(req_id):
        errors.append("'requestId' must be a valid UUID string.")

    if not _is_iso_timestamp(payload.get("timestamp")):
        errors.append("'timestamp' must be a valid ISO-8601 timestamp string.")

    resp = payload.get("resp")
    err = payload.get("error")
    if resp is None and err is None:
        warnings.append("Neither 'resp' nor 'error' block is present on callback payload.")
    if isinstance(resp, dict) and "requestId" in resp and not _is_uuid(resp.get("requestId")):
        errors.append("'resp.requestId' must be a valid UUID string.")
    if isinstance(err, dict) and "code" not in err:
        warnings.append("'error' block is missing an ABDM 'code' field.")

    return ValidationResult(valid=not errors, errors=errors, warnings=warnings)


def validate_fhir_bundle(bundle: dict[str, Any]) -> ValidationResult:
    """Validate essential HL7 FHIR R4 Bundle invariants for ABDM clinical records."""
    if not isinstance(bundle, dict):
        return ValidationResult(valid=False, errors=["FHIR Bundle must be a JSON object."])

    errors: list[str] = []
    warnings: list[str] = []

    if bundle.get("resourceType") != "Bundle":
        errors.append("Root 'resourceType' must be 'Bundle'.")

    btype = bundle.get("type")
    if btype not in _VALID_BUNDLE_TYPES:
        errors.append(f"Bundle 'type' must be one of: {', '.join(sorted(_VALID_BUNDLE_TYPES))}.")

    if not bundle.get("id"):
        warnings.append("Bundle 'id' is recommended for ABDM health record tracing.")

    if btype == "document" and not _is_iso_timestamp(bundle.get("timestamp")):
        warnings.append("Document Bundle should include an ISO-8601 'timestamp'.")

    entries = bundle.get("entry")
    if not isinstance(entries, list) or not entries:
        errors.append("Bundle 'entry' must be a non-empty list.")
        return ValidationResult(valid=False, errors=errors, warnings=warnings)

    has_composition = False
    has_patient = False

    for idx, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(f"entry[{idx}] must be an object.")
            continue
        resource = entry.get("resource")
        if not isinstance(resource, dict):
            errors.append(f"entry[{idx}] is missing a 'resource' object.")
            continue
        rtype = resource.get("resourceType")
        if not isinstance(rtype, str) or not rtype:
            errors.append(f"entry[{idx}].resource is missing 'resourceType'.")
            continue

        if rtype == "Composition":
            has_composition = True
            if not resource.get("status"):
                errors.append(f"entry[{idx}] (Composition) is missing 'status'.")
            if not resource.get("type"):
                errors.append(f"entry[{idx}] (Composition) is missing 'type'.")
            if not resource.get("subject"):
                errors.append(f"entry[{idx}] (Composition) is missing 'subject'.")
            if not resource.get("title"):
                warnings.append(f"entry[{idx}] (Composition) has no 'title'.")
        elif rtype == "Patient":
            has_patient = True
            gender = resource.get("gender")
            if gender is not None and gender not in _VALID_GENDERS:
                errors.append(f"entry[{idx}] (Patient) has invalid gender '{gender}'.")
            if not resource.get("name"):
                warnings.append(f"entry[{idx}] (Patient) has no 'name'.")

    if btype == "document":
        if not has_composition:
            errors.append("ABDM document Bundle must contain a 'Composition' resource.")
        if not has_patient:
            warnings.append("ABDM document Bundle usually includes a 'Patient' resource.")

    return ValidationResult(valid=not errors, errors=errors, warnings=warnings)
