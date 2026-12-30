"""decision_receipt: the receipt CNS signs for a decision, in the bytes STACK-Kernel's issuer verifies.

Keys here are TEST FIXTURES derived from a public label. The module under test holds no key and imports no crypto
library; `cryptography` is imported by this test only, to play the deployer's signer and the issuer's verifier.
"""

import dataclasses
import hashlib
import json
import math
import re
import struct
import threading
from pathlib import Path

import pytest
from cns.gate import GateOutcome, GatePosition, subject_digest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from cns_composition import decision_receipt as dr
from cns_composition.decision_guard import DecisionGuard
from cns_composition.decision_receipt import ReceiptRefused, build_receipt, key_id_of, signed_bytes
from cns_composition.super_gate import SuperGate, _proof
from cns_composition.tests.test_super_gate import FakeGate, bindings, reads

ROOT = Path(__file__).resolve().parents[2]
VECTORS = json.loads((ROOT / "contracts" / "decision-receipt-vectors.json").read_text(encoding="utf-8"))
A, OM = GatePosition.ALPHA, GatePosition.OMEGA
DOOR, JUDGE = "Governance_Gateway:door", "DIT:judge"
DIGEST = subject_digest({"document": "the change under review"})
NOW = 1_800_000_000.0


def fixture_key(label="cns-attester"):
    seed = hashlib.sha256(f"stack-issuer TEST FIXTURE key: {label}".encode()).digest()
    return Ed25519PrivateKey.from_private_bytes(seed)


def public_bytes(key):
    return key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


KEY = fixture_key()
KEY_ID = key_id_of(public_bytes(KEY))


def signer(key=KEY):
    return lambda data: key.sign(data)


class Clock:
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now


def decide(clock=None, ttl=3600, door=GateOutcome.PASS, digest=DIGEST, context=None):
    """A roster with a `same_subject` check, so the decision records the document every seat judged."""
    clock = clock or Clock(NOW)
    seats = [("Governance_Gateway", FakeGate("door", A, door)), ("DIT", FakeGate("judge", OM))]
    given = {DOOR: ("doc-1", digest), JUDGE: ("doc-1", digest)}
    return SuperGate(seats, required=(DOOR, JUDGE, "CNS:same_subject"), same_subject={DOOR: reads, JUDGE: reads},
                     binding_of=bindings(DOOR, JUDGE), clock=clock).decide(given, ttl=ttl, context=context)


class Bound(FakeGate):
    """A FakeGate whose PASS is bound to a digest the test chooses."""

    def __init__(self, name, position, digest):
        super().__init__(name, position)
        self._digest = digest

    def check(self, candidate):
        return dataclasses.replace(super().check(candidate), subject_digest=self._digest)


def plain_decision(clock=None, ttl=3600, digests=("same", "same")):
    """A roster with no `same_subject` check, so the decision records no `subject`; the subject is what the verdicts bind."""
    clock = clock or Clock(NOW)
    door, judge = (subject_digest({"d": d}) for d in digests)
    seats = [("Governance_Gateway", Bound("door", A, door)), ("DIT", Bound("judge", OM, judge))]
    return SuperGate(seats, required=(DOOR, JUDGE), clock=clock,
                     binding_of={DOOR: lambda c: ("door", door), JUDGE: lambda c: ("judge", judge)}).decide({DOOR: "x", JUDGE: "x"}, ttl=ttl)


def parse(wire):
    """Reads a receipt the way the Rust verifier does: fixed offsets, no optional parts."""
    assert len(wire) == 193
    return {"version": wire[0], "key_id": wire[1:33], "subject": wire[33:65], "root": wire[65:97],
            "issued": struct.unpack(">Q", wire[97:105])[0], "expires": struct.unpack(">Q", wire[105:113])[0],
            "nonce": wire[113:129], "signature": wire[129:193], "body": wire[:129]}


def make(decision=None, clock=None, sign=None, **kw):
    kw.setdefault("receipt_life_s", 300)
    return build_receipt(decision or decide(), sign or signer(), KEY_ID, clock=clock or Clock(NOW), **kw)


# ------------------------------------------------------------------- the format

def test_the_format_constants_are_the_ones_the_issuer_reads():
    assert dr.RECEIPT_VERSION == 1
    assert dr.RECEIPT_DOMAIN == b"stack-issuer/cns-decision-receipt/1\n"
    assert dr.RECEIPT_LEN == 193 == 1 + 32 + 32 + 32 + 8 + 8 + 16 + 64


@pytest.mark.parametrize("vector", VECTORS["vectors"], ids=lambda v: v["name"])
def test_the_shared_vectors_are_reproduced_byte_for_byte(vector):
    key_id = bytes.fromhex(vector["key_id"])
    assert key_id == KEY_ID, "the vectors' key is the fixture key"
    assert public_bytes(KEY).hex() == VECTORS["key"]["public_key"]
    region = signed_bytes(key_id, bytes.fromhex(vector["subject_digest"]), bytes.fromhex(vector["decision_root"]),
                          vector["issued_at_ms"], vector["expires_at_ms"], bytes.fromhex(vector["nonce"]))
    assert region.hex() == vector["signed_region"]
    assert dr.encode(region, KEY.sign(region)).hex() == vector["wire"]


def test_the_key_id_is_the_one_stack_authority_gives_a_key():
    assert key_id_of(public_bytes(KEY)) == hashlib.sha256(b"stack-authority/key-id/1\n" + public_bytes(KEY)).digest()
    with pytest.raises(ValueError):
        key_id_of(b"short")


# ------------------------------------------------------------------- a real decision

def test_a_real_decision_gets_a_receipt_that_verifies_and_names_what_the_decision_decided():
    decision = decide()
    f = parse(make(decision))
    assert f["version"] == 1 and f["key_id"] == KEY_ID
    assert f["subject"] == bytes.fromhex(decision.subject.digest) == bytes.fromhex(DIGEST)
    assert f["root"] == bytes.fromhex(decision.root)
    KEY.public_key().verify(f["signature"], dr.RECEIPT_DOMAIN + f["body"])
    with pytest.raises(InvalidSignature):
        KEY.public_key().verify(f["signature"], f["body"])  # not without the domain label


def test_a_roster_with_no_same_subject_check_takes_the_subject_from_what_every_verdict_bound():
    decision = plain_decision()
    assert decision.subject is None and decision.allowed and decision.issued
    f = parse(make(decision))
    assert f["subject"] == bytes.fromhex(subject_digest({"d": "same"}))
    assert f["root"] == bytes.fromhex(decision.root)


def test_verdicts_that_bound_different_subjects_give_no_receipt():
    with pytest.raises(ReceiptRefused, match="one subject digest"):
        make(plain_decision(digests=("one", "two")))


def test_the_receipt_is_stamped_when_cns_makes_it_not_when_the_decision_was_issued():
    clock = Clock(NOW)
    decision = decide(clock, ttl=3600)
    clock.now = NOW + 120
    f = parse(make(decision, clock=clock, receipt_life_s=300))
    assert f["issued"] == int((NOW + 120) * 1000)
    assert f["expires"] == int((NOW + 120 + 300) * 1000)


def test_the_receipt_never_outlives_the_decision():
    clock = Clock(NOW)
    f = parse(make(decide(clock, ttl=60), clock=clock, receipt_life_s=300))
    assert f["expires"] == int((NOW + 60) * 1000)
    assert f["expires"] - f["issued"] == 60_000


def test_times_are_rounded_down_so_a_receipt_never_claims_a_millisecond_the_decision_did_not_have():
    clock = Clock(1000.0007)
    decision = decide(clock, ttl=60.0009)  # expires at 1060.0016
    f = parse(make(decision, clock=clock, receipt_life_s=3600))
    assert f["issued"] == 1_000_000
    assert f["expires"] == 1_060_001
    assert f["expires"] / 1000 <= decision.expires_at


def test_every_receipt_has_its_own_nonce_and_the_nonce_can_be_fixed_for_a_test():
    decision = decide()
    assert parse(make(decision))["nonce"] != parse(make(decide()))["nonce"]
    assert parse(make(decide(), nonce=bytes(range(16))))["nonce"] == bytes(range(16))
    with pytest.raises(ValueError):
        make(decision, nonce=b"short")


def test_the_nonce_is_not_the_decisions_own_one_use_token():
    decision = decide()
    assert bytes.fromhex(decision.nonce) not in make(decision)


# ------------------------------------------------------------------- what it refuses

def test_a_decision_that_was_not_issued_here_is_refused():
    real = decide()
    with pytest.raises(ReceiptRefused, match="not issued"):
        make(dataclasses.replace(real, proof=""))
    with pytest.raises(ReceiptRefused, match="not issued"):
        make(dataclasses.replace(real, expires_at=real.expires_at + 1_000_000))


def test_something_that_is_not_a_decision_is_refused():
    for bogus in (None, "decision", {"root": "x"}, object()):
        with pytest.raises(ReceiptRefused, match="not a Decision"):
            build_receipt(bogus, signer(), KEY_ID, clock=Clock(NOW), receipt_life_s=300)


@pytest.mark.parametrize("outcome", [GateOutcome.RETRY, GateOutcome.TERMINAL_BREACH])
def test_a_decision_that_did_not_pass_is_refused(outcome):
    with pytest.raises(ReceiptRefused, match="not allowed"):
        make(decide(door=outcome))


def test_a_decision_made_for_a_context_is_refused_for_now():
    with pytest.raises(ReceiptRefused, match="context"):
        make(decide(context={"action": "deploy"}))


def test_a_decision_that_lists_the_agreement_seat_but_records_no_subject_is_refused():
    # No roster issues one, so the proof is remade here: the receipt does not rest on the roster's refusal alone.
    d = decide()
    d = dataclasses.replace(d, subject=None, proof=_proof(d.run, d.root, None, d.nonce, d.issued_at, d.expires_at,
                                                            strict_binding=d.strict_binding))
    assert d.issued and d.allowed
    with pytest.raises(ReceiptRefused, match="records no agreed subject"):
        make(d)


def test_a_decision_with_no_expiry_is_refused():
    with pytest.raises(ReceiptRefused, match="no expiry"):
        make(decide(ttl=None))


def test_an_expired_decision_is_refused_at_the_expiry_second_and_not_before():
    clock = Clock(NOW)
    decision = decide(clock, ttl=60)
    clock.now = NOW + 59.999
    make(decision, clock=clock)
    clock.now = NOW + 60
    with pytest.raises(ReceiptRefused, match="expired"):
        make(decision, clock=clock)


def test_a_decision_from_the_future_is_refused():
    with pytest.raises(ReceiptRefused, match="future"):
        make(decide(Clock(NOW + 10)), clock=Clock(NOW))


@pytest.mark.parametrize("digest", ["abc", "A" * 64, "g" * 64, "a" * 63, "a" * 65])
def test_a_subject_digest_that_is_not_64_lowercase_hex_is_refused(digest):
    # FakeGate does not check the digest's shape; a decision can carry any text there. A receipt cannot.
    with pytest.raises(ReceiptRefused, match="subject digest"):
        make(decide(digest=digest))


def test_a_decision_with_an_empty_subject_digest_is_refused_one_way_or_another():
    # An empty digest is not a bound verdict, so the decision is not allowed; either way no receipt exists.
    with pytest.raises(ReceiptRefused):
        make(decide(digest=""))


@pytest.mark.parametrize("life", [0, -1, True, False, None, "300", math.nan, math.inf, 86_401])
def test_a_receipt_life_that_is_not_a_sane_number_of_seconds_is_refused(life):
    with pytest.raises(ValueError, match="receipt_life_s"):
        make(receipt_life_s=life)


def test_the_receipt_life_is_required_so_the_caller_has_to_choose_one():
    with pytest.raises(TypeError):
        build_receipt(decide(), signer(), KEY_ID, clock=Clock(NOW))  # type: ignore[call-arg]


def test_a_key_id_of_the_wrong_length_is_refused():
    with pytest.raises(ValueError, match="key_id"):
        build_receipt(decide(), signer(), b"short", clock=Clock(NOW), receipt_life_s=300)


def test_a_signer_that_returns_the_wrong_thing_or_fails_produces_no_receipt():
    for bad in (lambda d: b"x" * 63, lambda d: b"x" * 65, lambda d: "text", lambda d: None):
        with pytest.raises(ReceiptRefused, match="signer"):
            make(sign=bad)

    def boom(data):
        raise RuntimeError("the HSM is unreachable: secret detail")

    with pytest.raises(ReceiptRefused, match="signer") as caught:
        make(sign=boom)
    assert "secret detail" not in str(caught.value), "the refusal text does not repeat the signer's own words"


def test_a_signer_that_is_not_callable_is_refused():
    with pytest.raises(ValueError, match="sign"):
        build_receipt(decide(), "not callable", KEY_ID, clock=Clock(NOW), receipt_life_s=300)


def test_the_signer_is_asked_to_sign_exactly_the_domain_label_and_the_body():
    seen = []

    def spy(data):
        seen.append(data)
        return KEY.sign(data)

    wire = make(sign=spy)
    assert seen == [dr.RECEIPT_DOMAIN + parse(wire)["body"]]


# ------------------------------------------------------------------- what it is, and is not

def test_the_module_imports_no_crypto_library_and_holds_no_key():
    text = (ROOT / "cns_composition" / "decision_receipt.py").read_text(encoding="utf-8")
    imports = re.findall(r"^\s*(?:from|import)\s+([\w.]+)", text, flags=re.M)
    assert not [m for m in imports if m.split(".")[0] in {"cryptography", "nacl", "ecdsa", "Crypto", "Cryptodome"}], imports
    assert "PrivateKey" not in text and "private_key" not in text


def test_the_cns_package_is_untouched_by_this_module():
    # The receipt producer lives beside the shapes-only `cns` package, never inside it.
    assert not (ROOT / "cns" / "decision_receipt.py").exists()
    assert dr.__name__ == "cns_composition.decision_receipt"


# ------------------------------------------------------------------- one use per decision

def test_a_decision_gets_one_receipt_and_a_fresh_decision_gets_its_own():
    decision = decide()
    assert len(make(decision)) == 193
    for _ in range(3):
        with pytest.raises(ReceiptRefused, match="already used"):
            make(decision)
    assert len(make(decide())) == 193


def test_a_copy_of_the_decision_does_not_get_a_second_receipt():
    decision = decide()
    make(decision)
    with pytest.raises(ReceiptRefused, match="already used"):
        make(dataclasses.replace(decision))
    with pytest.raises(ReceiptRefused, match="not issued"):
        make(dataclasses.replace(decision, nonce="0" * 32))


def test_callers_racing_for_one_decision_get_one_receipt_between_them():
    decision, start = decide(), threading.Barrier(16)
    made, refused = [], []

    def ask():
        start.wait()
        try:
            made.append(make(decision))
        except ReceiptRefused:
            refused.append(1)

    threads = [threading.Thread(target=ask) for _ in range(16)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(made) == 1 and len(refused) == 15


def test_a_refusal_before_signing_leaves_the_decision_its_receipt():
    decision = decide(ttl=3600)
    with pytest.raises(ReceiptRefused, match="in the future"):
        make(decision, clock=Clock(NOW - 5))
    assert len(make(decision)) == 193


def test_a_signer_that_failed_may_have_signed_so_the_decision_is_used():
    decision = decide()

    def broken(data):
        raise RuntimeError("the line dropped")

    with pytest.raises(ReceiptRefused, match="signer failed"):
        make(decision, sign=broken)
    with pytest.raises(ReceiptRefused, match="already used"):
        make(decision)


def a_guard(**kw):
    return DecisionGuard(reads, clock=Clock(NOW), **kw)


def test_a_decision_that_opened_a_guard_gets_no_receipt_whatever_became_of_the_guard():
    decision, guard, asked = decide(), a_guard(), []

    def sign(data):
        asked.append(data)
        return signer()(data)

    guard.authorize(decision)
    for step in (lambda: None, lambda: guard(("doc-1", DIGEST)), guard.abort):
        step()
        with pytest.raises(ReceiptRefused, match="already used"):
            make(decision, sign=sign)
    assert asked == []


def test_a_decision_that_got_a_receipt_opens_no_guard():
    decision, guard = decide(), a_guard()
    make(decision)
    with pytest.raises(ValueError, match="been given a receipt"):
        guard.authorize(decision)
    assert not guard.authorized and guard(("doc-1", DIGEST)) is False


def test_a_refusal_by_one_leaves_the_decision_for_the_other():
    for_guard, for_receipt = decide(), decide()
    with pytest.raises(ReceiptRefused, match="in the future"):
        make(for_guard, clock=Clock(NOW - 5))
    guard = a_guard()
    guard.authorize(for_guard)
    assert guard(("doc-1", DIGEST)) is True
    with pytest.raises(ValueError, match="roster lacks"):
        a_guard(expected_seats=("DGK:perimeter",)).authorize(for_receipt)
    assert len(make(for_receipt)) == 193


def test_guards_and_receipts_racing_for_one_decision_get_one_use_between_them():
    decision, start, won = decide(), threading.Barrier(16), []

    def use(n):
        start.wait()
        try:
            if n % 2:
                make(decision)
            else:
                a_guard().authorize(decision)
            won.append(n)
        except ValueError:  # ReceiptRefused is one
            pass

    threads = [threading.Thread(target=use, args=(n,)) for n in range(16)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(won) == 1
