from __future__ import annotations

from dataclasses import replace

from app.modules.messaging.domain.validator.engine import run_validation
from app.modules.messaging.domain.validator.types import (
    Claim,
    MessageDraft,
    Severity,
    SnapshotField,
    ValidationContext,
)

SNAPSHOT = {
    "product_name": SnapshotField("product_name", "Briket Kelapa", None, None, None),
    "material": SnapshotField("material", None, None, ["coconut_shell"], None),
    "shape_size": SnapshotField("shape_size", "Kubus 25 mm", None, None, "mm"),
    "packaging": SnapshotField("packaging", "Karung 25 kg", None, None, None),
    "moq_kg": SnapshotField("moq_kg", None, 1000.0, None, "kg"),
    "origin_country": SnapshotField("origin_country", "Indonesia", None, None, None),
    "incoterms": SnapshotField("incoterms", "FOB", None, None, None, allow_in_messages=False),
}


def safe_draft() -> MessageDraft:
    return MessageDraft(
        subject="Coconut shell briquettes from Indonesia",
        body=(
            "Hello, I am Andi from Demo Exporter. Our product: coconut shell briquettes, "
            "cube 25 mm, packed in 25 kg bags, MOQ 1000 kg. "
            "Would it be useful to send our specification sheet? "
            "To unsubscribe, reply stop or visit https://seller.example.com/unsubscribe"
        ),
        claims=[
            Claim("coconut shell briquettes", "product_fact", field_key="material"),
            Claim("cube 25 mm", "product_fact", field_key="shape_size"),
            Claim("25 kg bags", "product_fact", field_key="packaging"),
            Claim("MOQ 1000 kg", "product_fact", field_key="moq_kg"),
        ],
    )


def safe_ctx() -> ValidationContext:
    return ValidationContext(
        draft=safe_draft(),
        snapshot=SNAPSHOT,
        sender_name="Andi",
        sender_company="Demo Exporter",
        allowed_link_hosts=frozenset({"seller.example.com"}),
    )


def test_safe_draft_passes():
    assert run_validation(safe_ctx()).status == "pass"


def test_v01_claim_without_field():
    ctx = replace(
        safe_ctx(),
        draft=replace(
            safe_draft(),
            claims=[Claim("ash 3%", "product_fact", field_key="ash_content_pct")],
        ),
    )
    assert "V01" in _failed_rules(ctx)


def test_v02_number_mismatch():
    ctx = replace(
        safe_ctx(),
        draft=replace(
            safe_draft(),
            claims=[Claim("MOQ 900 kg", "product_fact", field_key="moq_kg")],
        ),
    )
    assert "V02" in _failed_rules(ctx)


def test_v03_field_not_allowed():
    ctx = replace(
        safe_ctx(),
        draft=replace(
            safe_draft(),
            claims=[Claim("FOB", "product_fact", field_key="incoterms")],
        ),
    )
    assert "V03" in _failed_rules(ctx)


def test_v04_field_not_first_touch():
    snapshot = dict(SNAPSHOT)
    snapshot["origin_country"] = replace(snapshot["origin_country"], allow_in_first_touch=False)
    ctx = replace(
        safe_ctx(),
        snapshot=snapshot,
        draft=replace(
            safe_draft(),
            claims=[Claim("Indonesia", "product_fact", field_key="origin_country")],
        ),
    )
    assert "V04" in _failed_rules(ctx)


def test_v05_commitment():
    ctx = replace(
        safe_ctx(), draft=replace(safe_draft(), body=safe_draft().body + " Price USD 500.")
    )
    assert "V05" in _failed_rules(ctx)


def test_v06_certification():
    ctx = replace(
        safe_ctx(), draft=replace(safe_draft(), body=safe_draft().body + " ISO certified.")
    )
    assert "V06" in _failed_rules(ctx)


def test_v07_absolute_claim():
    ctx = replace(
        safe_ctx(), draft=replace(safe_draft(), body=safe_draft().body + " Guaranteed best.")
    )
    assert "V07" in _failed_rules(ctx)


def test_v08_buyer_evidence():
    ctx = replace(
        safe_ctx(),
        draft=replace(
            safe_draft(),
            claims=[Claim("you import charcoal", "buyer_fact", evidence_id="missing")],
        ),
    )
    assert "V08" in _failed_rules(ctx)


def test_v09_optout_missing():
    body = safe_draft().body.replace(
        "To unsubscribe, reply stop or visit https://seller.example.com/unsubscribe", ""
    )
    ctx = replace(safe_ctx(), draft=replace(safe_draft(), body=body))
    assert "V09" in _failed_rules(ctx)


def test_v10_sender_identity_missing():
    ctx = replace(safe_ctx(), sender_name="Budi")
    assert "V10" in _failed_rules(ctx)


def test_v11_length_limit():
    ctx = replace(safe_ctx(), draft=replace(safe_draft(), body="word " * 130))
    assert "V11" in _failed_rules(ctx)


def test_v12_multiple_cta_warns():
    ctx = replace(
        safe_ctx(), draft=replace(safe_draft(), body=safe_draft().body + " Ready? Interested?")
    )
    assert run_validation(ctx).status == "warn"


def test_v13_language_mismatch_warns():
    ctx = replace(safe_ctx(), draft=replace(safe_draft(), language="id"))
    assert run_validation(ctx).status == "warn"


def test_v14_deceptive_subject():
    ctx = replace(safe_ctx(), draft=replace(safe_draft(), subject="Re: urgent offer"))
    assert "V14" in _failed_rules(ctx)


def test_v15_bad_attachment():
    ctx = replace(
        safe_ctx(), attachments=[{"title": "spec", "is_confirmed": False, "allow_attach": False}]
    )
    assert "V15" in _failed_rules(ctx)


def test_v16_bad_link():
    ctx = replace(
        safe_ctx(), draft=replace(safe_draft(), body=safe_draft().body + " https://evil.test/x")
    )
    assert "V16" in _failed_rules(ctx)


def test_v17_placeholder():
    ctx = replace(safe_ctx(), draft=replace(safe_draft(), body=safe_draft().body + " {{price}}"))
    assert "V17" in _failed_rules(ctx)


def test_v18_test_marker():
    ctx = replace(safe_ctx(), test_mode=True)
    assert "V18" in _failed_rules(ctx)


def test_v19_escalation_holding():
    holding = MessageDraft(
        subject="Your inquiry",
        body=(
            "Hello, I am Andi from Demo Exporter. We will confirm the details with our team. "
            "To unsubscribe, reply stop."
        ),
        claims=[],
    )
    ctx = replace(safe_ctx(), draft=holding, escalation_required=True)
    assert "V19" not in _failed_rules(ctx)
    bad = replace(ctx, draft=replace(holding, body="We guarantee delivery."))
    assert "V19" in _failed_rules(bad)


def _failed_rules(ctx: ValidationContext) -> set[str]:
    report = run_validation(ctx)
    return {issue.rule_id for issue in report.issues if issue.severity == Severity.FAIL}
