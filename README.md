# abdm-fhir-check

Zero-dependency Python library and CLI for validating **Ayushman Bharat Digital Mission (ABDM)** identifiers, M1/M2/M3 webhook envelopes, and **HL7 FHIR R4** clinical bundles.

Maintained by **[Pravesh Singh](https://praveshsingh.com/)** (Founder & CTO at **[SoftEdge Technology Solutions](https://softedgetechnology.com/)**).

- **ABDM Integration Consulting:** [praveshsingh.com/abdm-integration-consultant.html](https://praveshsingh.com/abdm-integration-consultant.html)
- **Developer Field Guide:** [What ABDM Integration Involves in Practice](https://praveshsingh.com/writing/abdm-integration-developer-guide.html)
- **Healthcare Case Study (iCare):** [praveshsingh.com/icare.html](https://praveshsingh.com/icare.html)

## Installation

```bash
pip install abdm-fhir-check
```

## Quick Usage (Python)

```python
from abdm_fhir_check import (
    validate_abha_address,
    validate_abha_number,
    validate_abdm_webhook,
    validate_fhir_bundle,
)

# 1. Validate & normalize a 14-digit ABHA Number
res = validate_abha_number("91123456789012")
print(res.valid, res.normalized)  # True '91-1234-5678-9012'

# 2. Validate an ABHA Address
addr = validate_abha_address("asha.verma@abdm")
print(addr.valid, addr.normalized)  # True 'asha.verma@abdm'

# 3. Validate an HL7 FHIR R4 Bundle
bundle_res = validate_fhir_bundle({
    "resourceType": "Bundle",
    "id": "bundle-001",
    "type": "document",
    "timestamp": "2026-12-07T10:00:00Z",
    "entry": [
        {
            "fullUrl": "urn:uuid:comp-1",
            "resource": {
                "resourceType": "Composition",
                "id": "comp-1",
                "status": "final",
                "type": {"text": "Discharge Summary"},
                "subject": {"reference": "Patient/pat-1"},
                "title": "Clinical Discharge Summary",
            },
        },
        {
            "fullUrl": "urn:uuid:pat-1",
            "resource": {
                "resourceType": "Patient",
                "id": "pat-1",
                "name": [{"text": "Asha Verma"}],
                "gender": "female",
            },
        },
    ],
})
print(bundle_res.valid, bundle_res.errors, bundle_res.warnings)

# 4. Validate an ABDM M1/M2/M3 async callback payload
hook = validate_abdm_webhook({
    "requestId": "8f14e45f-eaab-4c9a-9c5d-1a2b3c4d5e6f",
    "timestamp": "2026-12-07T04:30:00.000Z",
    "resp": {"requestId": "11111111-2222-4333-8444-555555555555"},
})
print(hook.valid)
```

## CLI Usage

```bash
abdm-fhir-check abha-number 91-1234-5678-9012
abdm-fhir-check abha-address asha.verma@abdm
abdm-fhir-check fhir-bundle ./sample_bundle.json
abdm-fhir-check webhook ./callback.json
```

## License

MIT — built by [Pravesh Singh](https://praveshsingh.com/) & [SoftEdge Technology Solutions](https://softedgetechnology.com/).
