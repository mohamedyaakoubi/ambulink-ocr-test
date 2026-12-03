"""Scoring of predictions against the known answers.

Three ways of counting a field as correct, all reported:
- strict: the extracted text equals the answer exactly, after only `clean` (direction marks, digits,
  extra spaces). No rewriting of any kind.
- normalised (the main score): equal after `compare_key` (case, punctuation, Arabic spelling variants
  ignored; French accents kept), on the RAW extracted value, before the legal-form rewriting.
- with legal-form list: the same comparison on the final value, after the company name's legal form
  was rewritten from the list of official forms (decision record 0008). Shown apart, because that
  rewriting is domain knowledge added after reading errors, and a reader should see what it adds.
The matricule must equal the canonical answer exactly in every count. The character error rate (CER)
shows how far a wrong raw value is.

Review metrics, for the review screen of the real project:
- caught: of the wrong fields, the share flagged `needs_review` (higher is safer);
- review load: of all fields, the share flagged (lower means less work for a person);
- silent errors: wrong fields not flagged, the ones that would reach the database unseen.
"""

from __future__ import annotations

from collections import defaultdict

from ambulink_ocr.text_norm import cer, clean, compare_key

FIELDS = ("company_name", "matricule_fiscal", "address")


def field_correct(field: str, predicted: str | None, truth: str) -> bool:
    if predicted is None:
        return False
    if field == "matricule_fiscal":
        return predicted.strip().upper() == truth
    return compare_key(predicted) == compare_key(truth)


def strict_correct(field: str, predicted: str | None, truth: str) -> bool:
    if predicted is None:
        return False
    if field == "matricule_fiscal":
        return predicted.strip().upper() == truth
    return clean(predicted) == clean(truth)


def score_row(pred: dict, label: dict) -> dict:
    out = {}
    for f in FIELDS:
        final = pred["result"].get(f)
        d = pred["details"][f]
        raw = d.get("raw_value", final) if f != "matricule_fiscal" else final
        t = label["truth"][f]
        out[f] = {"correct": field_correct(f, raw, t), "strict": strict_correct(f, raw, t),
                  "with_forms": field_correct(f, final, t), "cer": round(cer(raw or "", t), 4),
                  "flagged": bool(d["needs_review"]), "source": d["source"]}
    return out


def summarise(rows: list[tuple[dict, dict, dict]], by: str | None = None) -> dict:
    """rows: (label, prediction, score_row). Returns totals, optionally grouped by a label key."""
    groups: dict[str, list] = defaultdict(list)
    for label, pred, sc in rows:
        key = "all" if by is None else str(_get(label, by))
        groups[key].append((label, pred, sc))
    return {k: _totals(v) for k, v in sorted(groups.items())}


def _get(label: dict, key: str):
    if key.startswith("decor."):
        return label["meta"]["decor"].get(key.split(".", 1)[1])
    if key in label:
        return label[key]
    return label["meta"].get(key)


def _totals(rows: list) -> dict:
    n = len(rows)
    res = {"images": n}
    wrong_total = flagged_total = caught = silent = 0
    for f in FIELDS:
        correct = sum(sc[f]["correct"] for _, _, sc in rows)
        res[f] = round(correct / n, 4) if n else None
        res[f + "_strict"] = round(sum(sc[f].get("strict", False) for _, _, sc in rows) / n, 4) if n else None
        res[f + "_with_forms"] = round(sum(sc[f].get("with_forms", False) for _, _, sc in rows) / n, 4) if n else None
        res[f + "_cer"] = round(sum(sc[f]["cer"] for _, _, sc in rows) / n, 4) if n else None
        for _, _, sc in rows:
            wrong = not sc[f]["correct"]
            wrong_total += wrong
            flagged_total += sc[f]["flagged"]
            caught += wrong and sc[f]["flagged"]
            silent += wrong and not sc[f]["flagged"]
    fields_n = n * len(FIELDS)
    res["all_fields"] = round(sum(res[f] for f in FIELDS) / len(FIELDS), 4) if n else None
    res["all_three_correct"] = round(sum(all(sc[f]["correct"] for f in FIELDS) for _, _, sc in rows) / n, 4) if n else None
    res["caught"] = round(caught / wrong_total, 4) if wrong_total else None
    res["review_load"] = round(flagged_total / fields_n, 4) if fields_n else None
    res["silent_errors"] = silent
    res["lang_detected_ok"] = round(sum(p.get("lang_detected") == l["lang"] for l, p, _ in rows) / n, 4) if n else None
    res["seconds_per_image"] = round(sum(p.get("seconds", 0) for _, p, _ in rows) / n, 2) if n else None
    return res
