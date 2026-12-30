"""decision_receipt: a signed statement that CNS decided, in the bytes STACK-Kernel's issuer verifies.

WHY THIS EXISTS

STACK-Kernel's issuer signs a permission slip only for a decision that CNS really made. It cannot tell by looking: CNS's own
proof on a `Decision` is an HMAC under a key that never leaves this process (`super_gate._proof`), so nothing outside can check
it, and a decision written by hand with the same roster and verdicts looks the same. This module is the CNS half of the answer.
When a decision this process issued is allowed, `build_receipt` writes a short fixed-length statement, "CNS decided this root
about this subject, between these two times", and has it signed. The issuer holds the matching public key and checks it
(`CnsReceiptVerifier` in STACK-Kernel's `crates/stack-issuer`). The two sides are held to one set of bytes by
`contracts/decision-receipt-vectors.json`.

A RECEIPT IS EVIDENCE, NOT PERMISSION. It says CNS decided; it does not say anything may run. CNS is not an authority and this
does not make it one. The issuer applies its own policy and its own authorizer after it.

NO KEY LIVES HERE. This module builds the bytes and calls a `sign` function it is handed, the way Delta's receipts do (see
`chains/receipt_keys.py`, a reference deployer). It imports no crypto library. The key, where it is kept (an HSM or a KMS), who
may use it and how it is rotated are the deployer's. It must be a different key from the issuer's: one compromise must not give
both.

THE FORMAT (version 1, 193 bytes, fixed length, nothing optional)

    1   version, 1
    32  key id of the CNS key (SHA-256 over b"stack-authority/key-id/1\\n" and the 32-byte public key)
    32  subject digest as raw bytes: the decision's recorded subject, else the one digest every verdict bound
    32  decision root, as raw bytes
    8   issued at, milliseconds since the Unix epoch, big endian
    8   expires at, milliseconds since the Unix epoch, big endian
    16  nonce, fresh random bytes (not the decision's own one-use nonce)
    64  Ed25519 signature over RECEIPT_DOMAIN followed by the first 129 bytes

WHAT IT REFUSES, and why

  A value that is not a `Decision`; a decision this process did not issue (copied, hand built or edited after issue: `issued`);
  one that is not `allowed`; one whose roster was built with `strict_binding=False` (its verdicts were not checked against what
  their seats were handed, and the receipt has no field to say so); one made for a context (the issuer's root recompute has no context entry yet, so its receipt would be
  refused as a root mismatch even though the decision is genuine; refusing here says so honestly); one that lists
  `CNS:same_subject` but records no agreed subject (the comparison that seat names did not run); one whose subject digest is not
  64 lowercase hex characters, or whose verdicts do not all bind one subject digest (when the roster recorded no subject); one with
  no expiry (a receipt must have an end); one already expired or issued after now; a `receipt_life_s` that is not a sane number
  of seconds; a decision a receipt was already made for; a signer that fails or returns anything but 64 bytes.

ONE RECEIPT PER DECISION. A decision gets one receipt, for the life of the process that issued it (no other process honours the
decision at all). The decision is marked just before the signer is asked, under a lock, so two callers racing for it cannot both
be signed for. None of the refusals above marks it, but a signer that fails does: it may have signed before it failed, so the
answer is a new decision and not a second try. The mark is this module's own: it does not count what a `DecisionGuard` did with
the same decision.

TIME. The receipt is stamped when it is made, not when the decision was: the statement is "CNS says so now". It ends at the
earlier of the decision's own expiry and `receipt_life_s` after now, both rounded DOWN to a millisecond, so a receipt never claims
a millisecond the decision did not have. `receipt_life_s` has no default; the caller chooses it, and should keep it under the
verifier's maximum (minutes).

WHAT IT DOES NOT DO. A compromised signer signs anything. One receipt can still back several requests inside its life (the issuer's caps
bound that). It does not check its own signature; the issuer's verifier is the judge, and the tests check it with a real one.
"""

from __future__ import annotations

import hashlib
import math
import secrets
import threading
import time
from typing import Callable, Optional, Set

from cns_composition.super_gate import SUBJECT_SEAT, Decision

__all__ = ["RECEIPT_DOMAIN", "RECEIPT_VERSION", "RECEIPT_LEN", "ReceiptRefused", "build_receipt", "encode", "key_id_of",
           "signed_bytes"]

#: The label signed in front of every receipt, so a signature made for anything else cannot be read as one.
RECEIPT_DOMAIN = b"stack-issuer/cns-decision-receipt/1\n"
RECEIPT_VERSION = 1
KEY_ID_DOMAIN = b"stack-authority/key-id/1\n"
KEY_ID_BYTES = 32
SIGNATURE_BYTES = 64
NONCE_BYTES = 16
_BODY_LEN = 1 + KEY_ID_BYTES + 32 + 32 + 8 + 8 + NONCE_BYTES
RECEIPT_LEN = _BODY_LEN + SIGNATURE_BYTES
#: The longest life this producer will stamp: a day. The verifier's own maximum is what matters, and is far smaller.
MAX_RECEIPT_LIFE_S = 86_400
_U63 = 2 ** 63
_HEX64 = frozenset("0123456789abcdef")

#: Nonces of decisions a receipt was made for, checked and marked together under the lock. Kept for the life of the process.
_RECEIPTED: Set[str] = set()
_RECEIPTED_LOCK = threading.Lock()


class ReceiptRefused(ValueError):
    """No receipt was made. The text says which rule; it never repeats a signer's own words."""


def key_id_of(public_key: bytes) -> bytes:
    """The id `stack-authority` gives a 32-byte Ed25519 public key. A label for lookup, not a MAC and not a secret."""
    if not isinstance(public_key, (bytes, bytearray)) or len(public_key) != 32:
        raise ValueError("a public key is exactly 32 bytes")
    return hashlib.sha256(KEY_ID_DOMAIN + bytes(public_key)).digest()


def _body(key_id: bytes, subject_digest: bytes, root: bytes, issued_at_ms: int, expires_at_ms: int, nonce: bytes) -> bytes:
    return (bytes([RECEIPT_VERSION]) + key_id + subject_digest + root + issued_at_ms.to_bytes(8, "big")
            + expires_at_ms.to_bytes(8, "big") + nonce)


def signed_bytes(key_id: bytes, subject_digest: bytes, root: bytes, issued_at_ms: int, expires_at_ms: int,
                 nonce: bytes) -> bytes:
    """The bytes the signature covers: the domain label, then the body. Exposed so a test or a reference signer can
    reproduce the vectors."""
    if (len(key_id), len(subject_digest), len(root), len(nonce)) != (KEY_ID_BYTES, 32, 32, NONCE_BYTES):
        raise ValueError("key_id, subject digest and root are 32 bytes, the nonce 16")
    for ms in (issued_at_ms, expires_at_ms):
        if type(ms) is not int or not 0 <= ms < 2 ** 64:
            raise ValueError("times are whole milliseconds that fit eight bytes")
    return RECEIPT_DOMAIN + _body(key_id, subject_digest, root, issued_at_ms, expires_at_ms, nonce)


def encode(signed_region: bytes, signature: bytes) -> bytes:
    """The wire form: the body (the signed region without its domain label), then the signature."""
    if not signed_region.startswith(RECEIPT_DOMAIN) or len(signed_region) != len(RECEIPT_DOMAIN) + _BODY_LEN:
        raise ValueError("not a signed region of this format")
    if len(signature) != SIGNATURE_BYTES:
        raise ValueError("a signature is 64 bytes")
    return signed_region[len(RECEIPT_DOMAIN):] + signature


def _hex32(text: object, what: str) -> bytes:
    if type(text) is not str or len(text) != 64 or not set(text) <= _HEX64:
        raise ReceiptRefused(f"the {what} is not 64 lowercase hex characters")
    return bytes.fromhex(text)


def _subject_digest(decision: Decision) -> object:
    """What the decision decided about. A roster with a `same_subject` check records it (`decision.subject`). One without
    leaves that None, and the subject is what every verdict bound: the issuer already refuses a decision whose verdicts bind
    anything but the subject digest it recomputes, so the producer reads the one digest they all carry, or refuses."""
    if decision.subject is not None:
        return decision.subject.digest
    digests = {r.subject_digest for r in decision.run.results}
    if len(digests) != 1:
        raise ReceiptRefused("the verdicts do not all bind one subject digest")
    return next(iter(digests))


def _floor_ms(seconds: float) -> int:
    return math.floor(seconds * 1000)


def _number(value: object) -> bool:
    if type(value) is int or type(value) is float:  # not bool, not a subclass
        return math.isfinite(value)
    return False


def build_receipt(decision: Decision, sign: Callable[[bytes], bytes], key_id: bytes, *, receipt_life_s: float,
                  clock: Optional[Callable[[], float]] = None, nonce: Optional[bytes] = None) -> bytes:
    """The 193-byte receipt for `decision`, signed by `sign`, or a `ReceiptRefused` and no receipt.

    `sign(data) -> bytes` is handed exactly the bytes to sign and must return a raw 64-byte Ed25519 signature. `key_id` is the
    32-byte id of the key it signs with (see `key_id_of`). `receipt_life_s`, in seconds, is the longest the receipt may live;
    there is no default. `clock` is the time in seconds, `time.time` when None. `nonce` is for tests; it is 16 fresh random
    bytes otherwise."""
    if not callable(sign):
        raise ValueError("sign must be a function from bytes to a 64-byte signature")
    if not isinstance(key_id, (bytes, bytearray)) or len(key_id) != KEY_ID_BYTES:
        raise ValueError("key_id is exactly 32 bytes (see key_id_of)")
    if not _number(receipt_life_s) or not 0 < receipt_life_s <= MAX_RECEIPT_LIFE_S:
        raise ValueError(f"receipt_life_s must be a number of seconds above 0 and at most {MAX_RECEIPT_LIFE_S}")
    if nonce is None:
        nonce = secrets.token_bytes(NONCE_BYTES)
    elif not isinstance(nonce, (bytes, bytearray)) or len(nonce) != NONCE_BYTES:
        raise ValueError("nonce is exactly 16 bytes")
    if clock is not None and not callable(clock):
        raise ValueError("clock must be a function that returns the time in seconds")
    if not isinstance(decision, Decision):
        raise ReceiptRefused("this is not a Decision")
    if not decision.issued:
        raise ReceiptRefused("this decision was not issued by this process, or was edited after issue")
    if not decision.allowed:
        raise ReceiptRefused("this decision is not allowed")
    if not decision.strict_binding:  # the receipt has no field for it, so its reader could not tell
        raise ReceiptRefused("this decision's roster did not check each verdict against its own candidate "
                             "(strict_binding=False)")
    if decision.context_digest:
        raise ReceiptRefused("this decision was made for a context; receipts for those are not supported yet")
    if SUBJECT_SEAT in decision.seats and decision.subject is None:
        raise ReceiptRefused(f"this decision lists {SUBJECT_SEAT} but records no agreed subject")
    if decision.expires_at is None:
        raise ReceiptRefused("this decision has no expiry, and a receipt must have an end")
    subject = _hex32(_subject_digest(decision), "subject digest")
    root = _hex32(decision.root, "decision root")
    if not _number(decision.issued_at) or not _number(decision.expires_at):
        raise ReceiptRefused("this decision's times are not numbers")

    now = float((clock or time.time)())
    if not math.isfinite(now):
        raise ReceiptRefused("the clock did not return a time")
    if now < decision.issued_at:
        raise ReceiptRefused("this decision was issued in the future")
    if now >= decision.expires_at:
        raise ReceiptRefused("this decision has expired")
    issued_ms = _floor_ms(now)
    expires_ms = min(_floor_ms(decision.expires_at), _floor_ms(now + receipt_life_s))
    if not 0 <= issued_ms < expires_ms < _U63:
        raise ReceiptRefused("the receipt would have no life left")

    with _RECEIPTED_LOCK:
        if decision.nonce in _RECEIPTED:
            raise ReceiptRefused("a receipt was already made for this decision; one decision gets one receipt")
        _RECEIPTED.add(decision.nonce)
    region = signed_bytes(bytes(key_id), subject, root, issued_ms, expires_ms, bytes(nonce))
    try:
        signature = sign(region)
    except Exception as err:  # the signer is the deployer's; whatever it says stays out of the refusal text
        raise ReceiptRefused("the signer failed") from err
    if not isinstance(signature, (bytes, bytearray)) or len(signature) != SIGNATURE_BYTES:
        raise ReceiptRefused("the signer did not return a 64-byte signature")
    return encode(region, bytes(signature))
