from __future__ import annotations

from .rules import (
    v01_claim_reference,
    v02_numbers_match,
    v03_field_allowed,
    v04_first_touch_fields,
    v05_no_commitments,
    v06_certification_claims,
    v07_absolute_claims,
    v08_buyer_evidence,
    v09_optout_footer,
    v10_sender_identity,
    v11_length_limit,
    v12_single_cta,
    v13_language_match,
    v14_subject_not_deceptive,
    v15_attachments_valid,
    v16_links_allowed,
    v17_no_placeholders,
    v18_test_marker,
    v19_escalation_holding,
)

RULES = (
    v01_claim_reference,
    v02_numbers_match,
    v03_field_allowed,
    v04_first_touch_fields,
    v05_no_commitments,
    v06_certification_claims,
    v07_absolute_claims,
    v08_buyer_evidence,
    v09_optout_footer,
    v10_sender_identity,
    v11_length_limit,
    v12_single_cta,
    v13_language_match,
    v14_subject_not_deceptive,
    v15_attachments_valid,
    v16_links_allowed,
    v17_no_placeholders,
    v18_test_marker,
    v19_escalation_holding,
)


def get_rules():
    return RULES
