"""Praxis Profiles (preview): the schema, the safety floor and signatures.

A profile declares; it never lowers Praxis's own safety floor. These tests pin
that down and check every reference profile shipped in profiles/.
"""

import copy
import json
from pathlib import Path

import pytest

from praxis import profiles as gp
from praxis.cli import main

ROOT = Path(__file__).resolve().parents[1]
SHIPPED = sorted((ROOT / "profiles").rglob("*.praxis.toml"))

MINIMAL = {
    "apiVersion": gp.API_VERSION,
    "kind": gp.KIND,
    "metadata": {"id": "org.example.minimal", "version": "0.1.0", "publisher": "org.example"},
    "authority": {"denyByDefault": True},
}


def errors(doc):
    return gp.check(doc)[0]


def with_(**parts):
    doc = copy.deepcopy(MINIMAL)
    doc.update(parts)
    return doc


def test_the_reference_profiles_ship_and_are_valid():
    assert len(SHIPPED) >= 4
    for path in SHIPPED:
        rep = gp.validate_file(path)
        assert rep.errors == [], (path, rep.errors)
        assert rep.signature == "unsigned"


def test_a_minimal_profile_is_valid():
    assert errors(MINIMAL) == []


def test_allow_by_default_is_refused():
    assert errors(with_(authority={"denyByDefault": False}))


def test_unknown_fields_cannot_switch_anything_off():
    for doc in (
        with_(authority={"denyByDefault": True, "confirmations": False}),
        with_(execution={"skipSafetyGate": True}),
        with_(observation={"readPasswords": True}),
        with_(osPermissions=["accessibility"]),
    ):
        assert errors(doc), doc


def test_the_safety_floor_is_always_in_the_effective_policy():
    eff = gp.effective_policy(MINIMAL)
    assert set(gp.SAFETY_FLOOR) <= set(eff["alwaysConfirm"])
    doc = with_(authority={"denyByDefault": True, "confirmationRequired": ["document.publish"]})
    eff = gp.effective_policy(doc)
    assert "document.publish" in eff["alwaysConfirm"]
    assert set(gp.SAFETY_FLOOR) <= set(eff["alwaysConfirm"])


def test_wrong_api_version_or_kind_is_refused():
    assert errors(with_(apiVersion="lfnu.org/praxis/v1"))
    assert errors(with_(kind="Profile"))


def test_capability_names_and_conflicts():
    assert errors(with_(capabilities={"required": ["Browser Read"]}))
    assert errors(with_(capabilities={"required": ["browser.read"], "optional": ["browser.read"]}))
    doc = with_(capabilities={"required": ["git.push"]}, authority={"denyByDefault": True, "deny": ["git.push"]})
    assert any("denied" in e for e in errors(doc))


def test_local_only_means_local_models_and_no_remote_frames():
    ok = with_(intelligence={"providerPolicy": "local-only", "preferredModels": ["ollama:qwen3-vl"]})
    assert errors(ok) == []
    assert errors(with_(intelligence={"providerPolicy": "local-only", "preferredModels": ["openai:gpt-6"]}))
    assert errors(with_(intelligence={"providerPolicy": "local-only"}, observation={"remoteFrames": True}))
    assert gp.effective_policy(with_(intelligence={"providerPolicy": "local-only"}))["remoteFrames"] is False


def test_hermon_only_refuses_other_vendors_and_says_hermon_is_not_built_in_yet():
    errs, warns = gp.check(with_(intelligence={"providerPolicy": "hermon-only", "preferredModels": ["openai:x"]}))
    assert errs
    errs, warns = gp.check(with_(intelligence={"providerPolicy": "hermon-only", "preferredModels": ["hermon:x"]}))
    assert errs == [] and any("phase 3" in w for w in warns)


def test_private_mode_needs_a_target_app_and_modes_must_agree():
    assert errors(with_(observation={"capture": "app"}))
    assert errors(with_(observation={"capture": "app", "targetApps": ["a"], "excludeApps": ["a"]}))
    assert errors(with_(execution={"allowedModes": ["dry-run"], "defaultMode": "drive"}))
    _, warns = gp.check(with_(execution={"allowedModes": ["drive"], "defaultMode": "drive"}))
    assert any("Allow Drive mode" in w for w in warns)


def test_duplicate_knowledge_packs_are_refused():
    pack = {"id": "org.example.pack", "version": "1.0.0"}
    assert errors(with_(intelligence={"knowledgePacks": [pack, pack]}))


def test_toml_and_json_spellings_sign_the_same(tmp_path):
    src = SHIPPED[0]
    doc = gp.load(src)
    as_json = tmp_path / "p.praxis.json"
    as_json.write_text(json.dumps(doc), encoding="utf-8")
    assert gp.canonical_bytes(gp.load(as_json)) == gp.canonical_bytes(doc)


def test_signatures_verify_only_against_a_trusted_key(tmp_path):
    priv, pub = gp.new_keypair()
    _, other = gp.new_keypair()
    doc = copy.deepcopy(MINIMAL)
    record = gp.sign(doc, priv, "pub-1")
    assert gp.verify(doc, record, {"pub-1": pub}) == "verified"
    assert gp.verify(doc, record, {}) == "untrusted"
    assert gp.verify(doc, record, {"pub-1": other}) == "invalid"
    tampered = copy.deepcopy(doc)
    tampered["authority"]["deny"] = []
    tampered["metadata"]["version"] = "0.1.1"
    assert gp.verify(tampered, record, {"pub-1": pub}) == "invalid"
    assert gp.verify(doc, {**record, "algorithm": "rsa"}, {"pub-1": pub}) == "invalid"


def test_cli_keygen_sign_validate_roundtrip(tmp_path, capsys):
    prof = tmp_path / "p.praxis.toml"
    prof.write_text((SHIPPED[0]).read_text(encoding="utf-8"), encoding="utf-8")
    key = tmp_path / "publisher.key"
    assert main(["profile", "keygen", "--out", str(key)]) == 0
    pub = capsys.readouterr().out.strip()
    assert (key.stat().st_mode & 0o777) == 0o600
    assert main(["profile", "sign", str(prof), "--key", str(key), "--key-id", "k1"]) == 0
    capsys.readouterr()
    assert main(["profile", "validate", "--json", "--trusted-key", f"k1={pub}", str(prof)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] and out["signature"] == "verified"
    assert set(gp.SAFETY_FLOOR) <= set(out["effective"]["alwaysConfirm"])
    # Edit the profile after signing: the signature no longer holds.
    prof.write_text(
        prof.read_text(encoding="utf-8").replace('version = "0.1.0"', 'version = "0.1.9"', 1), encoding="utf-8"
    )
    assert main(["profile", "validate", "--trusted-key", f"k1={pub}", str(prof)]) == 1
    assert "signature: invalid" in capsys.readouterr().out


def test_cli_reports_unreadable_and_invalid_files(tmp_path, capsys):
    bad = tmp_path / "bad.praxis.toml"
    bad.write_text("apiVersion = [", encoding="utf-8")
    assert main(["profile", "validate", str(bad), str(tmp_path / "missing.praxis.toml")]) == 1
    out = capsys.readouterr().out
    assert out.count("FAIL") == 2
    assert main(["profile", "show", str(SHIPPED[0])]) == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["id"].startswith("org.lfnu.")


@pytest.mark.parametrize("bad_key", ["k1", "=abc", "k1="])
def test_cli_rejects_malformed_trusted_keys(bad_key, capsys):
    assert main(["profile", "validate", "--trusted-key", bad_key, str(SHIPPED[0])]) == 2
