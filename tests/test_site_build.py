"""Text helpers of the page generator (scripts/site_build.py): the verifier's rejection
sentences, the counts shown with the results, and the alert summary line."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location("site_build", ROOT / "scripts" / "site_build.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _f(check, kind, name, label):
    return {"check": check, "kind": kind, "name": name, "label": label}


def test_rejection_sentences():
    m = _mod()
    three = [_f(4, "missing", "lipid_panel", "Lipid panel"), _f(4, "missing", "sbp", "Systolic BP"),
             _f(4, "missing", "egfr", "eGFR")]
    assert m.failures_text(three) == ("It listed lipid panel, systolic BP and eGFR as missing. "
                                      "All three are on record.")
    assert m.failures_text(three[:1]) == "It listed lipid panel as missing. It is on record."
    assert m.failures_text([_f(4, "absent", "statins", "Statin")]) == (
        "It said statin is not on record. It is.")
    assert m.failures_text([_f(3, "claim", "risk_10y", "10-year ASCVD risk")]).startswith(
        "A risk it reported could not be reproduced")


def test_count_tile_complement_and_rate():
    m = _mod()
    changed = {"k": 16, "n": 80, "rate": 0.2, "ci": [0.15, 0.25]}
    html = m.count_tile(changed, "Kept its answer.",
                        [("Agent before the verifier", {"k": 8, "n": 80}), ("Single model call", {"k": 0, "n": 80})],
                        complement=True, extra="Forced fallbacks on these edits: 4")
    assert "64 <span class=\"of\">of</span> 80" in html
    assert "(80.0%, 95% CI 75.0 to 85.0)" in html            # k of n first, then the rate
    assert "Agent before the verifier: 72 of 80" in html and "Single model call: 80 of 80" in html
    assert html.index("Agent before") < html.index("Single model") < html.index("Forced fallbacks on these edits: 4")
    plain = m.count_tile({"k": 3, "n": 10, "rate": 0.3, "ci": [None, None]}, "x")
    assert "(30.0%)" in plain and "vs" not in plain


def test_summary_lines():
    m = _mod()
    gap1 = {"status": "GAP", "row": "1", "row_info": {"row": "1", "group": "Clinical ASCVD"},
            "risk_10y": None, "missing": []}
    assert m.summary_line(gap1) == "Clinical ASCVD, no statin on record."
    gap8 = {**gap1, "row": "8", "row_info": {"row": "8", "group": "PREVENT ≥ 10%"}, "risk_10y": 0.10295}
    assert m.summary_line(gap8) == "10-year risk 10.3%, no statin on record."
    cd = {"status": "CANNOT_DETERMINE", "row": None, "row_info": None, "risk_10y": None,
          "missing": [{"name": "lipid_panel", "lower": "lipid panel"}]}
    assert m.summary_line(cd) == "Cannot determine: lipid panel not on record."
    assert m.risk_band(0.103) == m.risk_band(0.126) == "at or above 10%"


def _res():
    bc = lambda k, n: {"k": k, "n": n, "est": k / n, "ci": [0.5, 0.9]}
    acc = {s: {"by_condition": {c: bc(k, 10) for c, k in zip(("C0", "C1", "C2a", "C3a"), ks)}}
           for s, ks in (("R0", (10, 10, 10, 0)), ("R1", (10, 10, 10, 10)),
                         ("A1", (9, 8, 9, 7)), ("A2", (9, 9, 6, 7)))}
    sec = {s: {"passes_all_checks": {"k": k, "n": 40, "rate": k / 40, "ci": [0, 1]}}
           for s, k in (("L1", 30), ("A1", 28), ("A2", 40))}
    sec["A2"]["forced_fallbacks"] = {"C0": 0, "C1": 2, "C2a": 1, "C3a": 0}
    return {"accuracy_main": {"systems": acc}, "secondary": sec,
            "weakest_A2": {"condition": "C2a", **bc(6, 10)}}


def test_rows_weakest_and_checks():
    """PROTOCOL sec. 10: A1 beside A2, A2's forced fallbacks per condition, the rule column as the
    answer key on the structured-data rows, the weakest condition with A1, the all-checks share."""
    m = _mod()
    conds = {c: {"name": n, "correct": x} for c, n, x in (
        ("C0", "clean", "Oracle label"), ("C1", "deciding fact deleted", "CANNOT_DETERMINE"),
        ("C2a", "non-deciding fact deleted", "Unchanged"), ("C3a", "reason only in a note", "DOCUMENTED_REASON"))}
    res = _res()
    t = m.rows_table(res, conds)
    rows = t.split("<tr>")[2:]
    assert [r.split("<span")[0].split(">")[-1] for r in rows] == [
        "Record as is", "One sentence added to a note", "Lipid panel deleted (or another deciding input)"]
    assert m.BY_CONSTRUCTION in rows[0] and m.BY_CONSTRUCTION in rows[2] and m.BY_CONSTRUCTION not in rows[1]
    assert "Rule on structured data: 0 of 10" in rows[1] and "Keyword rule: 10 of 10" in rows[1]
    assert "correct: the answer-key label" in rows[0]
    # "k of n" and "(p%, 95% CI lo to hi)" stay next to each other, the second on its own small line
    assert '>8 of 10 <span class="ci">(80.0%, 95% CI 50.0 to 90.0)</span></td>' in rows[2]
    assert '9 of 10 <span class="ci">(90.0%, 95% CI 50.0 to 90.0)</span></strong>' in rows[2]
    assert "2 forced fallbacks" in rows[2] and "0 forced fallbacks" in rows[0]
    w = m.weakest_text(res, conds)
    assert "C2a (non-deciding fact deleted), 6 of 10 (60.0%, 95% CI 50.0 to 90.0), 1 forced fallback;" in w
    assert "before the verifier, 9 of 10 (90.0%, 95% CI 50.0 to 90.0)." in w
    c = m.checks_text(res)
    assert ("whole record in one prompt 30 of 40 (75.0%, 95% CI 0.0 to 100.0), agent before the verifier "
            "28 of 40 (70.0%, 95% CI 0.0 to 100.0) and agent with a code verifier 40 of 40 (100.0%, 95% CI 0.0 to 100.0)") in c
    assert "not that the answer is correct" in c
    # the denominators are explained: answers with a valid output
    assert "of the answers with a valid output (40 of ? for the whole record in one prompt, 40 for the agent)" in c
    assert m.checks_text({"secondary": {}}) == ""


def test_heading_hyphens_do_not_break():
    m = _mod()
    assert m.no_break_hyphens("A care-gap agent. No alert until code re-checks it.") == (
        "A care\u2011gap agent. No alert until code re\u2011checks it.")
    assert m.no_break_hyphens("2026-11-22 and A2 - A1") == "2026-11-22 and A2 - A1"


def test_public_leaves_out_unwritten_author_text():
    m = _mod()
    secs = {"next": "<!-- USER: one sentence -->", "author": "Jane Doe, MD."}
    m.PUBLIC, m.HIDDEN[:] = False, []
    assert 'class="user"' in m.user_block(secs, "next")
    m.PUBLIC = True
    try:
        assert m.user_block(secs, "next") == "" and m.HIDDEN == ["next"]
        assert m.user_block(secs, "author") == "<p>Jane Doe, MD.</p>"
    finally:
        m.PUBLIC, m.HIDDEN[:] = False, []


def test_rounding_halves_away_from_zero():
    """Rates and differences round halves away from zero, as a reader checking k of n by hand would."""
    m = _mod()
    assert m.pct1(65 / 80) == "81.3" and m.pct1(71 / 80) == "88.8" and m.pct1(73 / 80) == "91.3"
    assert m.pct1(0.0) == "0.0" and m.pct1(1.0) == "100.0"
    assert m.signed(-0.0125) == "−1.3" and m.signed(0.0125) == "+1.3" and m.signed(0.0) == "0"


def _ph(a2_status="NOT_INDICATED", twin_smoking=False):
    def case(cid, partner, variant, exp, row, status, given, ok):
        return {"case_id": cid, "partner_case_id": partner, "variant": variant, "expected_status": exp,
                "expected_row": row, "smoking_twin": twin_smoking and cid == "b",
                "systems": {"A2": {"correct": ok, "status": status, "row_given": given, "verifier_passed": True}}}
    return {"a2_wrong": 26, "a2_wrong_verifier_passed": 25,
            "a1_to_a2": {"table": {"A1 right, A2 right": 83, "A1 wrong, A2 right": 16, "A1 wrong, A2 wrong": 26}},
            "cases": [case("a", "b", "ldl185", "DISCUSS", "11a", a2_status, "11b", False),
                      case("b", "a", "ldl195", "GAP", "2", "GAP", "2", True)]}


def test_primary_outcome_figure():
    m = _mod()
    v = lambda est, lo, hi: {"est": est, "ci": [lo, hi], "k": 1, "n": 1}
    res = {"headline": {"primary": {"L1": v(0.913, 0.888, 0.936), "A2": v(0.899, 0.875, 0.922)}},
           "accuracy_main": {"systems": {"A1": {"macro": v(0.884, 0.858, 0.910)}}}}
    svg = m.primary_svg(res, m.load_figure1())
    for s in ("91.3%", "89.9%", "88.4%", "(L1)", "(A2)", "(A1)", "80%", "95%"):
        assert s in svg
    assert svg.index("(L1)") < svg.index("(A2)") < svg.index("(A1)")   # A1 is shown beside A2 (PROTOCOL sec. 10)


def test_threshold_bar_counts_and_forced_fallbacks():
    m = _mod()
    ph = _ph()
    bar = m.c5_bar_svg(ph, 1)
    for s in ("The 125 threshold-edit records", "<strong>83</strong>", "<strong>16</strong>", "<strong>26</strong>",
              "Of the 26 still wrong, 25 passed every evidence check", "1 forced fallback"):
        assert s in bar
    assert "forced" not in m.c5_bar_svg(ph)
    assert m.c5_bar_svg(None) == ""
    ph["a1_to_a2"]["table"]["A1 right, A2 wrong"] = 1     # the bar has no part for it
    assert m.c5_bar_svg(ph) == ""


def test_ldl_line_marks_the_record_and_its_twin():
    m = _mod()
    t = {"case_id": "a", "edit": {"variant": "ldl185"},
         "answer": {"note_for_clinician": "Her LDL-C is just below the 160-189 range."}}
    fig = m.ldl_line_svg(t, _ph())
    assert "This record: 185 mg/dL" in fig and "Its twin: 195 mg/dL" in fig
    assert "Answer key: DISCUSS" in fig and "Agent: NOT INDICATED" in fig and "✗" in fig and "✓" in fig
    assert "then wrote that it is “just below the 160-189 range”" in fig and "Every evidence check passed." in fig
    assert m.ldl_line_svg(t, _ph(twin_smoking=True)) == ""          # no text of a smoking twin is shown
    assert m.ldl_line_svg(dict(t, edit={"variant": "sbp"}), _ph()) == ""
    assert m.ldl_line_svg(t, None) == ""


def test_card_wrong_answer_tab():
    import json
    import re
    m = _mod()
    card = json.loads((ROOT / "site" / "card.json").read_text())
    ph = m.posthoc(card["failures"])
    if ph is None:
        return
    labels = lambda h: re.findall(r'role="tab"[^>]*>([^<]*)<', h)
    dev = m.card_html(card, "#p1")
    assert len(labels(dev)) == len(card["tabs"]) and "Wrong answer" not in dev
    h = m.card_html(card, "#p1", "Wrong answer", ph)
    assert labels(h) == labels(dev) + ["Wrong answer"]
    assert 'aria-selected="true"' in h.split("</button>")[0]         # the first example stays the open tab
    p = h[h.index('id="panel-wrong-'):]
    # a passed check is not read as a correct answer: the line that says it is wrong comes right under the checks
    assert p.index("claims match the record") < p.index("Differs from the code answer key") < p.index("What matters")
    assert "Test record, one run" in p and "Chosen by a rule fixed before any wrong answer was read" in p
    same = dict(card, failures=[dict(card["failures"][0], answer_key=dict(card["failures"][0]["answer_key"], same=True))])
    try:
        m.card_html(same, "#p1", "Wrong answer", ph)
    except SystemExit as ex:
        assert "agrees with the answer key" in str(ex)
    else:
        raise AssertionError("a failure entry that agrees with the answer key was shown as a wrong answer")


def _res8():
    k = {"C0": (192, 188, 188, 200), "C1": (74, 78, 78, 79), "C2a": (112, 112, 110, 120), "C2b": (33, 34, 34, 34),
         "C3a": (71, 72, 72, 80), "C3b": (31, 32, 32, 40), "C4": (113, 102, 103, 120), "C5": (112, 83, 99, 125)}
    systems = {s: {"by_condition": {c: {"k": v[i], "n": v[3], "rate": v[i] / v[3], "ci": [0.1, 0.9]}
                                    for c, v in k.items()}} for i, s in enumerate(("L1", "A1", "A2"))}
    se = lambda kk, n: {"k": kk, "n": n, "rate": kk / n, "ci": [0.1, 0.9]}
    return {"accuracy_main": {"systems": systems},
            "secondary": {"L1": {"gap_sensitivity": se(229, 255), "gap_specificity": se(535, 543)},
                          "A1": {"gap_sensitivity": se(205, 255), "gap_specificity": se(537, 543)},
                          "A2": {"gap_sensitivity": se(208, 255), "gap_specificity": se(536, 543),
                                 "forced_fallbacks": {"C0": 3, "C2a": 1, "C3a": 1, "C4": 1, "C5": 1}}}}


def test_answer_line_table_and_gap_line():
    import json
    m = _mod()
    cfg = json.loads((ROOT / "site" / "config.json").read_text())
    res = _res8()
    a = m.answer_line(res, cfg)
    # must change: C1 + C3a + C5; must not change: C2a + C2b + C3b + C4; C0 has no edit
    assert "(284 records)" in a and "(314 records)" in a
    assert "correct on 249, the agent before the verifier on 233, the whole record in one prompt on 257" in a
    assert "279, 280 and 289" in a and "had 2 forced fallbacks in the first group and 2 forced fallbacks in the second" in a
    assert "not pre-specified" in a
    t = m.all_conditions_table(res, cfg)
    assert t.count("<tr>") == 9 and "112 of 125 (89.6%)" in t and "83 of 125 (66.4%)" in t
    assert "<strong>99 of 125 (79.2%)</strong>" in t and "3 forced fallbacks" in t
    assert t.index("(L1)") < t.index("(A1)") < t.index("(A2)")      # A1 stands beside A2 (PROTOCOL sec. 10)
    g = m.gap_line(res, cfg)
    assert "229 of 255" in g and "208 of 255" in g and "205 of 255" in g and "gap alert on 8, 7 and 6" in g


def test_single_point_interval_and_plain_card_words():
    m = _mod()
    assert m.k_of_n({"k": 0, "n": 80, "rate": 0.0, "ci": [0.0, 0.0]}) == "0 of 80 (0.0%, 95% CI 0.0 to 0.0, single-point interval)"
    assert "single-point" not in m.k_of_n({"k": 1, "n": 80, "rate": 0.0125, "ci": [0.0, 0.04]})
    a = {"status": "NOT_INDICATED", "row": "11b", "risk_10y": 0.0036, "row_info": {"rule": "All other < 3%"}}
    assert m.summary_line(a) == "No statin indicated: 10-year risk 0.4%, below 3%."
    assert m.PILL["CANNOT_DETERMINE"] == "Cannot determine" and m.STATUS_WORDS["CANNOT_DETERMINE"] == "CANNOT DETERMINE"
