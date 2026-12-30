"""Every way in to the CCC door needs the handoff's key, or the one named value that takes the record keeper's word."""

import inspect

import pytest
from cns.gate import GateOutcome

from cns_composition import ccc_admission, guarded_admission, triad_admission
from cns_composition.ccc_admission import (
    ACCEPT_UNVERIFIED_RECORD_KEEPER,
    SOURCE,
    TriadOutput,
    UnrecordedTriadOutput,
    handoff_stamp,
    text_digest,
)
from cns_composition.resubmission import ResubmissionGuard

ITEM = TriadOutput(candidate_id="c1", text="The config exposes a secret.")
KEY = b"k" * 32
STAMP = handoff_stamp(KEY, source=SOURCE, candidate_id="c1", text_digest=text_digest(ITEM.text))


class Store:
    def __init__(self, *stamps):
        self._stamps, self.asked = stamps, 0

    def status(self, source, candidate_id, text_digest):
        self.asked += 1
        return "held"

    def stamps(self, source, candidate_id, text_digest):
        return self._stamps


def _receipt(key):
    return triad_admission.admit_with_receipts([ITEM], lambda: None, Store(STAMP), ResubmissionGuard(),
                                               attestation_key=key)[0]


WAYS_IN = {
    "CccRecordGate": lambda store, **kw: ccc_admission.CccRecordGate(store, **kw).check(ITEM),
    "admit": lambda store, **kw: ccc_admission.admit(ITEM, store, **kw),
    "GuardedCccRecordGate": lambda store, **kw: guarded_admission.GuardedCccRecordGate(
        store, ResubmissionGuard(), **kw).check(ITEM),
    "guarded_admit": lambda store, **kw: guarded_admission.guarded_admit(ITEM, store, ResubmissionGuard(), **kw),
    "admit_candidates": lambda store, **kw: triad_admission.admit_candidates(
        [ITEM], lambda: None, store, ResubmissionGuard(), **kw),
    "admit_with_receipts": lambda store, **kw: triad_admission.admit_with_receipts(
        [ITEM], lambda: None, store, ResubmissionGuard(), **kw),
    "recheck": lambda store, **kw: triad_admission.recheck(_receipt(KEY), store, **kw),
    "use": lambda store, **kw: triad_admission.use(_receipt(KEY), store, **kw),
}


def test_the_list_above_is_every_public_callable_that_takes_the_key():
    takes = {name for module in (ccc_admission, guarded_admission, triad_admission) for name in module.__all__
             if inspect.isroutine(getattr(module, name)) or inspect.isclass(getattr(module, name))
             if "attestation_key" in inspect.signature(getattr(module, name)).parameters}
    assert takes == set(WAYS_IN)


@pytest.mark.parametrize("way", sorted(WAYS_IN))
def test_leaving_the_key_out_is_refused_before_the_store_is_asked(way):
    store = Store(STAMP)
    with pytest.raises(TypeError, match="attestation_key"):
        WAYS_IN[way](store)
    for unset in (None, False, "", ACCEPT_UNVERIFIED_RECORD_KEEPER.value):
        with pytest.raises(ValueError, match="ACCEPT_UNVERIFIED_RECORD_KEEPER"):
            WAYS_IN[way](store, attestation_key=unset)
    assert store.asked == 0


@pytest.mark.parametrize("way", sorted(WAYS_IN))
def test_with_the_key_a_real_stamp_gets_in(way):
    WAYS_IN[way](Store(STAMP), attestation_key=KEY)


def test_an_item_let_in_on_the_record_keepers_word_says_so_and_a_reader_with_the_key_refuses_it():
    taken_on_trust = triad_admission.admit_with_receipts(
        [ITEM], lambda: None, Store(), ResubmissionGuard(), attestation_key=ACCEPT_UNVERIFIED_RECORD_KEEPER)[0]
    assert taken_on_trust.attested is False and _receipt(KEY).attested is True
    assert triad_admission.recheck(taken_on_trust, Store(), attestation_key=KEY).outcome is GateOutcome.TERMINAL_BREACH
    with pytest.raises(UnrecordedTriadOutput, match="stamp"):
        triad_admission.use(taken_on_trust, Store(), attestation_key=KEY)
