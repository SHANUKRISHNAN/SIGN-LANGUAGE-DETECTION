from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "ml" / "Scripts" / "train_models.py"
SPEC = importlib.util.spec_from_file_location("stage7_train_models", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def make_frame(signers_per_class=3, samples_per_signer=2):
    rows = []
    for label in ("A", "B", "C"):
        for signer_index in range(signers_per_class):
            for sample_index in range(samples_per_signer):
                rows.append({
                    "label": label,
                    "signer_id": f"signer-{signer_index}",
                })
    return pd.DataFrame(rows)


def test_group_split_keeps_signers_disjoint_and_all_classes_present():
    frame = make_frame(signers_per_class=3)
    train_idx, heldout_idx = MODULE.group_split(
        frame, test_size=0.15, random_state=42
    )
    train = frame.iloc[train_idx]
    heldout = frame.iloc[heldout_idx]

    assert set(train["label"]) == {"A", "B", "C"}
    assert set(heldout["label"]) == {"A", "B", "C"}
    assert set(train["signer_id"]).isdisjoint(set(heldout["signer_id"]))


def test_group_split_rejects_single_pseudo_signer_per_class():
    frame = pd.DataFrame({
        "label": ["A", "A", "B", "B"],
        "signer_id": ["external_A", "external_A", "external_B", "external_B"],
    })
    try:
        MODULE.group_split(frame, test_size=0.2, random_state=42)
    except ValueError as exc:
        assert "at least two distinct signers" in str(exc)
    else:
        raise AssertionError("Expected insufficient signer groups to be rejected")
