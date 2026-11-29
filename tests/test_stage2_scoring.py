"""Stage 2 scoring and precompute (specs/app.md step 3a; tests A4, A5, A6, A17, plus A2 and A7 for
Stage 2). Fixtures only; the last test runs on the real files when they are present."""
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from app import precompute as PC
from fixtures.stage2 import (STAGE2_SCORES, build_stage2_fixture, logistic_by_hand, make_b, pinned_masked,
                             stage2_inputs)
from src.model import predict as P
from src.model import train as T

warnings.filterwarnings("ignore", message="Using the public demo salt")
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    files, inp = build_stage2_fixture(tmp_path_factory.mktemp("s2"))
    return files, inp


@pytest.fixture(scope="module")
def setup(built):
    files, inp = built
    rows = files["stage2_rows.parquet"]
    return rows, inp["notes"]["masked"], inp["bundles"], inp


def _with_note(notes, **kw):
    extra = {"note_id": "N99999", "customerID": "", "invoiceNumber": "", "topic": "invoice dispute",
             "note_date": "", "author_role": "customer service", "channel": "call", "note_text": ""}
    extra.update(kw)
    out = pd.concat([notes, pd.DataFrame([extra])], ignore_index=True)
    out.attrs = {}                       # new content, new cache key
    return out


def _cust_of(inp, invoice_id):
    b = inp["frames"]["b"]
    return b.loc[b["invoice_id"] == invoice_id, "customer_id"].iloc[0]


# ---------------- Model B and Model A scoring

def test_model_b_matches_logistic_formula_on_training_features(setup):
    rows, notes, bundles, inp = setup
    out = P.score("model_b", rows, notes, bundle=bundles["model_b"])
    frame = PC.stage2_training_frame(inp["frames"]["b"], pinned_masked(inp["frames"]["b"])).set_index("invoice_id")
    want = logistic_by_hand(bundles["model_b"], frame.loc[rows["invoice_id"]])
    np.testing.assert_allclose(out["probability"].to_numpy(), want, atol=1e-9)
    assert list(out.columns) == ["invoice_id", "probability", "reasons", "signals", "notes"]
    assert list(out.index) == list(rows.index)


def test_model_a_scores_same_rows_without_notes(setup):
    rows, notes, bundles, inp = setup
    out = P.score("model_a", rows, bundle=bundles["model_a"])
    frame = PC.stage2_frame(inp["frames"]["b"]).set_index("invoice_id")
    np.testing.assert_allclose(out["probability"].to_numpy(),
                               logistic_by_hand(bundles["model_a"], frame.loc[rows["invoice_id"]]), atol=1e-9)
    assert list(out.columns) == ["invoice_id", "probability", "reasons"]
    assert all(r["group"] != "Notes" for rs in out["reasons"] for r in rs)


def test_model_b_reasons_include_notes_group_for_open_dispute(setup):
    rows, notes, bundles, _ = setup
    out = P.score("model_b", rows, notes, bundle=bundles["model_b"])
    hit = [rs for rs, s in zip(out["reasons"], out["signals"]) if s["open_dispute"] == "yes"]
    assert hit, "fixture should have an invoice with an open dispute read from notes"
    for rs in hit:
        assert {"group": "Notes", "text": "Notes show an open dispute"}.items() <= next(
            r for r in rs if r["feature"] == "s1_open_dispute").items()
        assert [r["contribution"] for r in rs] == sorted([r["contribution"] for r in rs], reverse=True)


def test_model_b_needs_notes_and_customer_key(setup):
    rows, notes, bundles, _ = setup
    with pytest.raises(ValueError, match="notes"):
        P.score("model_b", rows, bundle=bundles["model_b"])
    with pytest.raises(ValueError, match="customer_key"):
        P.score("model_b", rows.drop(columns=["customer_key"]), notes, bundle=bundles["model_b"])
    empty = P.score("model_b", rows.iloc[:0], notes, bundle=bundles["model_b"])
    assert len(empty) == 0 and list(empty.columns) == ["invoice_id", "probability", "reasons", "signals", "notes"]


def test_signals_not_available_without_notes(setup):
    rows, notes, bundles, inp = setup
    row = rows.iloc[[0]].copy()
    row["customer_key"] = P.customer_key("9999-NONOTES")          # a customer with no notes at all
    row["invoice_id"] = "0000000001"                               # and an invoice with no notes
    out = P.score("model_b", row, notes, bundle=bundles["model_b"]).iloc[0]
    s = out["signals"]
    assert s["has_invoice_note"] == "no" and out["notes"] == []
    for k in ("open_dispute", "missing_po_or_contact", "promise_to_pay", "escalation", "open_claim",
              "dispute_reason", "promised_days_vs_due", "tone"):
        assert s[k] == "not available", k
    assert s["contacts_30d"] == "0"


def test_notes_returned_are_masked_dated_and_labelled(setup):
    rows, notes, bundles, inp = setup
    out = P.score("model_b", rows, notes, bundle=bundles["model_b"])
    seen = 0
    for (_, r), ns in zip(rows.iterrows(), out["notes"]):
        for n in ns:
            seen += 1
            assert set(n) == set(P.NOTE_COLUMNS)
            assert pd.Timestamp(n["note_date"]) <= r["stage2_date"]
            assert n["source_label"] == "Synthetic note, anchored to a real dispute event"
            assert "@" not in n["note_text"] and "555" not in n["note_text"]
            assert n["scope"] in ("this invoice", "another invoice", "customer account")
            assert (n["scope"] == "this invoice") == (n["invoice_id"] == r["invoice_id"])
        assert [n["note_date"] for n in ns] == sorted(n["note_date"] for n in ns)
    assert seen > 0


# ---------------- A4: notes cut-off

@pytest.mark.parametrize("days_after", [1, 5, 9])
def test_a4_note_after_stage2_date_changes_nothing(setup, days_after):
    rows, notes, bundles, inp = setup
    row = rows.iloc[[len(rows) // 2]]
    r = row.iloc[0]
    before = P.score("model_b", row, notes, bundle=bundles["model_b"]).iloc[0]
    late = (r["stage2_date"] + pd.Timedelta(days=days_after)).strftime("%Y-%m-%d")
    planted = _with_note(notes, customerID=_cust_of(inp, r["invoice_id"]), invoiceNumber=r["invoice_id"],
                         note_date=late, note_text=f"Customer is disputing invoice {r['invoice_id']}; manager to review. Claim opened.")
    after = P.score("model_b", row, planted, bundle=bundles["model_b"]).iloc[0]
    assert after["probability"] == before["probability"]
    assert after["notes"] == before["notes"] and after["signals"] == before["signals"]
    assert after["reasons"] == before["reasons"]


def test_a4_same_note_on_the_stage2_date_does_count(setup):
    rows, notes, bundles, inp = setup
    row = rows.iloc[[len(rows) // 2]]
    r = row.iloc[0]
    before = P.score("model_b", row, notes, bundle=bundles["model_b"]).iloc[0]
    planted = _with_note(notes, customerID=_cust_of(inp, r["invoice_id"]), invoiceNumber=r["invoice_id"],
                         note_date=r["stage2_date"].strftime("%Y-%m-%d"),
                         note_text=f"Customer is disputing invoice {r['invoice_id']}; manager to review.")
    after = P.score("model_b", row, planted, bundle=bundles["model_b"]).iloc[0]
    assert after["signals"]["open_dispute"] == "yes"
    assert after["probability"] != before["probability"]
    assert any(n["note_id"] == "N99999" for n in after["notes"])


# ---------------- A5: Stage 2 population; A2 for stage2_rows

def test_a5_only_invoices_unpaid_on_their_stage2_date(built):
    files, inp = built
    rows, b = files["stage2_rows.parquet"], inp["frames"]["b"]
    paid = b.set_index("invoice_id").loc[rows["invoice_id"], "clear_date"].to_numpy()
    assert (paid > rows["stage2_date"].to_numpy()).all()
    expect = set(b.loc[b["clear_date"] > b["stage2_date"], "invoice_id"])
    assert set(rows["invoice_id"]) == expect and len(expect) < len(b)


def test_a5_build_stops_if_population_rule_breaks(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "stage2_population", lambda df: df)        # lets paid invoices through
    with pytest.raises(PC.PrecomputeError, match="D-103"):
        build_stage2_fixture(tmp_path)


def test_stage2_rows_columns_labels_and_no_outcomes(built):
    files, _ = built
    rows = files["stage2_rows.parquet"]
    assert list(rows.columns) == PC.STAGE2_ALLOWED
    for bad in ("customer_id", "clear_date", "days_late", "late", "disputed", "set", "name_customer"):
        assert bad not in rows.columns
    assert rows["customer_label"].str.match(PC.LABEL_RE).all()
    assert rows["customer_key"].str.fullmatch(r"[0-9a-f]{16}").all()
    assert set(rows["customer_label"]).isdisjoint(set(files["stage1_rows.parquet"]["customer_label"]))


def test_stage1_labels_unchanged_by_stage2(built):
    from fixtures.stage1 import build_fixture
    files, _ = built
    s1, _ = build_fixture()
    pd.testing.assert_frame_equal(files["stage1_rows.parquet"], s1["stage1_rows.parquet"])


def test_forbidden_column_in_stage2_rows_stops(tmp_path, monkeypatch):
    real = PC.stage2_rows
    monkeypatch.setattr(PC, "stage2_rows", lambda b, labels: real(b, labels).assign(disputed=0))
    with pytest.raises(PC.PrecomputeError, match="forbidden"):
        build_stage2_fixture(tmp_path)


def test_stage2_files_thresholds_manifest_whatif(built):
    files, inp = built
    th = files["thresholds.json"]
    for k in ("model_a", "model_b"):
        s = np.asarray(STAGE2_SCORES[k])
        assert th[k]["high"] == round(float(np.quantile(s, 0.8)), 6)
        assert th[k]["medium"] == round(float(np.quantile(s, 0.5)), 6)
    assert th["model_a"]["high"] == 0.74 and th["model_b"]["high"] == 0.784
    man = files["manifest.json"]
    assert man["notes_masked_sha256"] == inp["notes"]["sha256"]
    assert man["first_stage2_date"] == files["stage2_rows.parquet"]["stage2_date"].min().date().isoformat()
    assert {"stage2_rows.parquet", "whatif.json"} <= set(man["files"])
    w = files["whatif.json"]
    assert w["label"] == ("Upper bound: the value of knowing early that a dispute was logged, read by a "
                          "near-perfect rules-based reader. Validation on the training period.")
    assert w["tag"] == "What-if (hypothetical)"
    assert [p["noted_share"] for p in w["curve"]] == [0.0, 0.2, 0.4, 0.6, 0.7, 0.8, 1.0]
    assert round(w["curve"][0]["model_b_auc"], 2) == 0.78 and round(w["curve"][-1]["model_b_auc"], 2) == 0.85
    assert w["flat_lines"]["ceiling"]["label"] == "evaluation-only ceiling model"
    assert round(w["flat_lines"]["model_a"]["auc"], 2) == 0.79 and round(w["flat_lines"]["ceiling"]["auc"], 2) == 0.87
    rep = files["_report"]["stage2"]
    assert rep["live_vs_training_max_abs_diff"] == {"model_a": 0.0, "model_b": 0.0} or \
        max(rep["live_vs_training_max_abs_diff"].values()) <= 1e-12


def test_stage2_written_files_hold_no_outcome_or_name(built, tmp_path):
    files, _ = built
    files = {k: v for k, v in files.items() if not k.startswith("_")}
    PC.write(files, tmp_path)
    back = pd.read_parquet(tmp_path / "stage2_rows.parquet")
    assert list(back.columns) == PC.STAGE2_ALLOWED
    for name in ("whatif.json", "thresholds.json", "manifest.json"):
        PC.check_json_keys(name, json.loads((tmp_path / name).read_text()))
    assert not list(tmp_path.glob("*raw*"))


def test_stage2_needs_its_inputs(tmp_path):
    inp = stage2_inputs(tmp_path)
    fair = dict(inp["fairness"], model_b=None)
    with pytest.raises(PC.PrecomputeError, match="stage 2 needs"):
        PC.build(inp["frames"], inp["bundles"], fair, None, inp["notes"], stage=2,
                 stage1_scores=(np.linspace(0, 1, 10), "x"), stage2_scores=STAGE2_SCORES)


# ---------------- A6: notes safety

@pytest.mark.parametrize("plant", ["Email: jo.doe@example.com.", "Call back on 555-0199.", "Ring 555 0123 today."])
def test_a6_planted_email_or_555_number_stops_precompute(tmp_path, plant):
    inp = stage2_inputs(tmp_path)
    m = inp["notes"]["masked"].copy()
    m.loc[3, "note_text"] = m.loc[3, "note_text"] + " " + plant
    with pytest.raises(PC.PrecomputeError, match="notes safety"):
        PC.check_notes_safety(m, *_contacts(inp))
    # Through build: the safety check runs on the file even if the pinned check were bypassed.
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(PC, "check_pinned_notes", lambda c, r: {"rows": len(c), "matches_seed42_regeneration": True})
        b = inp["frames"]["b"]
        masked = pinned_masked(b)
        masked.loc[3, "note_text"] = masked.loc[3, "note_text"] + " " + plant
        (tmp_path / "x").mkdir()
        with pytest.raises(PC.PrecomputeError, match="notes safety"):
            build_stage2_fixture(tmp_path / "x", masked_override=masked)


def _contacts(inp):
    from src.data.notes_generate import generate_notes
    _, contacts = generate_notes(inp["frames"]["b"], seed=42, late_noted_share=0.3)
    return contacts, inp["notes"]["rules"]


def test_a6_safety_check_passes_on_clean_notes_and_n6_catches_a_contact_name(setup):
    rows, notes, bundles, inp = setup
    rep = PC.check_notes_safety(notes, *_contacts(inp))
    assert rep == {"N6 personal data left after masking": 0, "email pattern hits": 0, "phone pattern hits": 0}
    contacts, cfg = _contacts(inp)
    m = notes.copy()
    first = m.index[m["customerID"] == contacts.iloc[0]["customer_id"]][0]
    m.loc[first, "note_text"] = m.loc[first, "note_text"] + " Spoke with " + contacts.iloc[0]["contact_name"] + "."
    with pytest.raises(PC.PrecomputeError, match="N6 found 1"):
        PC.check_notes_safety(m, contacts, cfg)


def test_a6_raw_notes_path_refused_by_precompute_and_load_notes(tmp_path):
    raw = tmp_path / "notes_raw"
    raw.mkdir()
    inp = stage2_inputs(tmp_path, notes_path=raw / "notes_masked.csv")      # content fine, path raw
    (raw / "notes_masked.csv").write_bytes(Path(tmp_path / "notes_masked.csv").read_bytes())
    with pytest.raises(PC.PrecomputeError, match="raw notes"):
        PC.build(inp["frames"], inp["bundles"], inp["fairness"], None, inp["notes"], stage=2,
                 stage1_scores=(np.linspace(0, 1, 10), "x"), stage2_scores=STAGE2_SCORES)
    with pytest.raises(ValueError, match="raw notes"):
        P.load_notes(raw / "notes_masked.csv", inp["notes"]["sha256"])
    with pytest.raises(ValueError, match="raw notes"):
        P.check_notes_path(raw / "notes_masked.csv")          # the guard load_inputs calls first


def test_a6_hash_mismatch_refused(setup, tmp_path):
    _, notes, _, inp = setup
    p = Path(inp["notes"]["path"])
    with pytest.raises(ValueError, match="SHA-256"):
        P.load_notes(p, "f" * 64)


# ---------------- A17: pinned notes

def test_a17_one_changed_row_stops_build(tmp_path):
    b = make_b()
    masked = pinned_masked(b)
    masked.loc[5, "note_text"] = masked.loc[5, "note_text"] + " Extra words."
    with pytest.raises(PC.PrecomputeError, match="pinned notes: 1 rows differ"):
        build_stage2_fixture(tmp_path, masked_override=masked)


def test_a17_missing_or_extra_row_stops_build(tmp_path):
    b = make_b()
    masked = pinned_masked(b)
    with pytest.raises(PC.PrecomputeError, match="pinned notes"):
        build_stage2_fixture(tmp_path, masked_override=masked.drop(index=7))


def test_a17_other_seed_stops_build(tmp_path):
    from src.data.notes_generate import generate_notes
    from src.data.masking import mask_notes
    from fixtures.stage2 import rules
    b = make_b()
    raw, contacts = generate_notes(b, seed=7, late_noted_share=0.3)
    with pytest.raises(PC.PrecomputeError, match="pinned notes"):
        build_stage2_fixture(tmp_path, masked_override=mask_notes(raw, contacts, rules()))


# ---------------- real files (owner machine / build workspace only)

REAL = all((ROOT / p).exists() for p in ("data/raw/ibm_ar.csv", "data/synthetic/notes_masked.csv",
                                         "models/model_a_logistic.joblib", "models/model_b_logistic.joblib"))


@pytest.mark.skipif(not REAL, reason="needs the raw IBM file and the notebook 07 bundles")
def test_real_live_scores_match_notebook_path_on_fold4():
    """Live path (committed notes file -> load_notes -> score) equals notebook 07's path (seed-42 notes
    regenerated in memory -> extract -> aggregate -> ibm_frame -> bundle) on the fold-4 invoices."""
    from src.data.load import load_b
    from fixtures.stage2 import rules
    b = load_b(ROOT / "data/raw/ibm_ar.csv")
    sha = P.file_sha256(ROOT / "data/synthetic/notes_masked.csv")
    notes = P.load_notes(ROOT / "data/synthetic/notes_masked.csv", sha)
    regen, _ = PC.regenerate_pinned_notes(b, rules())
    PC.check_pinned_notes(notes, regen)
    frame = PC.stage2_training_frame(b, regen)
    train = frame[frame["set"] == "train"]
    d = train.sort_values("invoice_date").reset_index(drop=True)
    from sklearn.model_selection import TimeSeriesSplit
    *_, (_, va) = TimeSeriesSplit(n_splits=4).split(d)
    fold4 = set(d.iloc[va]["invoice_id"])
    assert len(fold4) == 269
    labels = PC.make_labels([], b["customer_id"])
    rows = PC.stage2_rows(b, labels)
    rows = rows[rows["invoice_id"].isin(fold4)]
    ref = frame.set_index("invoice_id").loc[rows["invoice_id"]]
    for m in ("model_a", "model_b"):
        bun = P.load_bundle(ROOT / f"models/{m}_logistic.joblib")
        live = P.score(m, rows, notes if m == "model_b" else None, bundle=bun)["probability"].to_numpy()
        want = bun["model"].predict_proba(ref[list(bun["numeric"]) + list(bun["categorical"])])[:, 1]
        assert np.max(np.abs(live - want)) <= 1e-6, m
