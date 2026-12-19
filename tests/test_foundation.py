import json
import tomllib
from pathlib import Path

import pytest

from praxis.authority import SessionPolicy
from praxis.migrate import migrate
from praxis.profiles import ProfileError


def test_old_settings_are_opt_in_and_no_authority_is_inherited(tmp_path):
    source = tmp_path / ".config/glide/config.toml"
    source.parent.mkdir(parents=True)
    old = 'stt_language = "zh"\nexclude_bundle_ids = ["private"]\nconfirmations=false\nprovider="cloud:old"\n'
    source.write_text(old)
    notes = tmp_path / ".glide/app-notes.json"
    notes.parent.mkdir()
    notes.write_text('{"apps":{"Lab":["Use SI units"]}}')
    [dest] = migrate(tmp_path, apply=False, notes=False)
    assert not dest.exists()
    config, copied = migrate(tmp_path, apply=True, notes=True)
    assert tomllib.loads(config.read_text()) == {"stt_language": "zh", "exclude_bundle_ids": ["private"]}
    assert json.loads(copied.read_text())["apps"] == {"Lab": ["Use SI units"]}
    assert source.read_text() == old
    dest.write_text("mine")
    with pytest.raises(ValueError, match="overwrite"):
        migrate(tmp_path, apply=True, notes=True)
    assert dest.read_text() == "mine"


def test_university_examples_are_restrictive_and_require_real_signatures_when_pinned():
    examples = list((Path(__file__).parents[1] / "profiles/university").glob("*.praxis.toml"))
    assert len(examples) == 9
    for path in examples:
        policy = SessionPolicy.from_profile(path)
        assert policy.deny_by_default and policy.check_mode("drive") and policy.check_mode("background")
        assert not policy.check_mode("guide") and not policy.check_mode("dry-run")
        assert "academic.grade" in policy.denied
        with pytest.raises(ProfileError):
            SessionPolicy.from_profile(path, {"org.lfnu": "untrusted"})
