import unittest

from abdm_fhir_check import (
    validate_abdm_webhook,
    validate_abha_address,
    validate_abha_number,
    validate_fhir_bundle,
)


class ValidatorTests(unittest.TestCase):
    def test_abha_number_valid(self) -> None:
        r1 = validate_abha_number("91123456789012")
        self.assertTrue(r1.valid)
        self.assertEqual(r1.normalized, "91-1234-5678-9012")

        r2 = validate_abha_number("91-1234-5678-9012")
        self.assertTrue(r2.valid)
        self.assertEqual(r2.normalized, "91-1234-5678-9012")

    def test_abha_number_invalid(self) -> None:
        self.assertFalse(validate_abha_number("1234").valid)
        self.assertFalse(validate_abha_number("00000000000000").valid)
        self.assertFalse(validate_abha_number("91-1234-5678-901a").valid)

    def test_abha_address(self) -> None:
        ok = validate_abha_address("Asha.Verma@ABDM")
        self.assertTrue(ok.valid)
        self.assertEqual(ok.normalized, "asha.verma@abdm")

        self.assertTrue(validate_abha_address("patient_01@sbx").valid)
        self.assertFalse(validate_abha_address("short@abdm").valid)
        self.assertFalse(validate_abha_address("asha..verma@abdm").valid)
        self.assertFalse(validate_abha_address("asha.verma@gmail.com").valid)

    def test_abdm_webhook(self) -> None:
        ok = validate_abdm_webhook(
            {
                "requestId": "8f14e45f-eaab-4c9a-9c5d-1a2b3c4d5e6f",
                "timestamp": "2026-12-07T04:30:00Z",
                "resp": {"requestId": "11111111-2222-4333-8444-555555555555"},
            }
        )
        self.assertTrue(ok.valid)
        self.assertEqual(ok.errors, [])

        bad = validate_abdm_webhook({"requestId": "not-a-uuid", "timestamp": "bad"})
        self.assertFalse(bad.valid)
        self.assertEqual(len(bad.errors), 2)

    def test_fhir_bundle(self) -> None:
        ok = validate_fhir_bundle(
            {
                "resourceType": "Bundle",
                "id": "b1",
                "type": "document",
                "timestamp": "2026-12-07T10:00:00Z",
                "entry": [
                    {
                        "resource": {
                            "resourceType": "Composition",
                            "id": "c1",
                            "status": "final",
                            "type": {"text": "Discharge Summary"},
                            "subject": {"reference": "Patient/p1"},
                            "title": "Discharge Summary",
                        }
                    },
                    {
                        "resource": {
                            "resourceType": "Patient",
                            "id": "p1",
                            "name": [{"text": "Asha Verma"}],
                            "gender": "female",
                        }
                    },
                ],
            }
        )
        self.assertTrue(ok.valid)
        self.assertEqual(ok.errors, [])
        self.assertEqual(ok.warnings, [])

        bad = validate_fhir_bundle({"resourceType": "Patient", "type": "document", "entry": []})
        self.assertFalse(bad.valid)


if __name__ == "__main__":
    unittest.main()
