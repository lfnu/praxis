import json

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from praxis.athena import Scope, read_snapshot

SCOPE = Scope("test-campus", "user-1", "physics", "experiment-1")
FIXTURE = dict(vars(SCOPE), aud="org.lfnu.praxis.snapshot.v1", revision=3, cursor=21, expires=1100)


def read(previous=None, **changes):
    key = Ed25519PrivateKey.generate()
    payload = json.dumps({**FIXTURE, **changes}).encode()
    return read_snapshot(
        payload, key.sign(payload), campus_key=key.public_key(), expected=SCOPE, now=1000, previous=previous
    )


def test_resume_and_conflict():
    snapshot = read()
    assert read(snapshot, cursor=22).cursor == 22
    for changes in ({"cursor": 20}, {"revision": 4}):
        with pytest.raises(ValueError, match="reconcile"):
            read(snapshot, **changes)


@pytest.mark.parametrize("field", ["tenant", "subject", "course", "mission", "aud", "grade", "role"])
def test_no_scope_substitution_or_authority(field):
    with pytest.raises(ValueError):
        read(**{field: "other"})


@pytest.mark.parametrize("changes", [{"expires": 1000}, {"expires": 1301}, {"cursor": True}, {"revision": -1}])
def test_invalid_snapshot(changes):
    with pytest.raises(ValueError):
        read(**changes)


def test_signed_bytes_and_unique_fields():
    key = Ed25519PrivateKey.generate()
    data = json.dumps(FIXTURE).encode()
    opts = dict(campus_key=key.public_key(), expected=SCOPE, now=1000)
    with pytest.raises(InvalidSignature):
        read_snapshot(data + b" ", key.sign(data), **opts)
    ambiguous = b'{"tenant":"other",' + data[1:]
    with pytest.raises(ValueError, match="duplicate"):
        read_snapshot(ambiguous, key.sign(ambiguous), **opts)
