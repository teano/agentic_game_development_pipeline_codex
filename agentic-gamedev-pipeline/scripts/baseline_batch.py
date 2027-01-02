"""Reduce already extracted, exact baseline observations. No files or write authority."""

import hashlib
import json
import re


def _digest(value):
    raw = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()
    return hashlib.sha256(raw).hexdigest()


def _label(value):
    if type(value) is not str or not value.isprintable() or not value or value.strip() != value or len(value) > 160:
        raise ValueError("Expected a short nonempty label")
    return value


def _sha(value):
    if type(value) is not str or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("Expected SHA-256")
    return value


def _fact(value):
    if type(value) not in (str, bool, int) or (type(value) is str and not value.strip()):
        raise ValueError("Expected a nonempty string, bool or int")
    # Keep serialization failures inside the case boundary.
    if type(value) is str:
        value.encode("utf-8")
    elif type(value) is int:
        str(value)
    return value


def _criteria(original, expected):
    _sha(original)
    if type(expected) is not dict or not expected:
        raise ValueError("Expected all case IDs and exact values")
    # A lazy reader may hold the caller’s dictionary. Freeze its scalar criteria first.
    expected = expected.copy()
    for case, value in expected.items():
        _label(case)
        _fact(value)
    return expected


def summarize_cases(original, expected, read_case):
    """Read each assigned case independently. The adapter rejects duplicate records."""
    expected = _criteria(original, expected)
    errors = {}

    def valid_rows():
        for case in expected:
            try:
                version, observed, value, source = read_case(case)
                if _sha(version) != original or _label(observed) != case:
                    raise ValueError("Wrong original or case")
                _fact(value)
                _sha(source)
            except (OSError, ValueError, TypeError, KeyError) as error:
                errors[case] = str(error) or type(error).__name__
                continue
            yield version, observed, value, source

    return summarize(original, expected, valid_rows()), errors


def summarize(original, expected, observations):
    """Check one whole declared set. Return a compact comparison, never a QA verdict.

    original binds the approved scope, source, environment and method. expected
    maps every unique case ID to its independent oracle. Each observation is
    (original, case ID, actual, source SHA-256). Keep raw evidence by digest.
    """
    expected = _criteria(original, expected)
    actual = {}
    for version, case, value, source in observations:
        if _sha(version) != original:
            raise ValueError("Mixed originals")
        if _label(case) not in expected or case in actual:
            raise ValueError(f"Unknown or duplicate observation: {case}")
        actual[case] = [_fact(value), _sha(source)]
    missing = [key for key in expected if key not in actual]
    different = [
        key for key in expected if key in actual and (
            type(expected[key]) is not type(actual[key][0]) or expected[key] != actual[key][0]
        )
    ]
    return {
        "original": original,
        "comparison": _digest([original, expected, actual]),
        "required": len(expected),
        "observed": len(actual),
        "missing": len(missing),
        "different": len(different),
        "first_missing": min(missing, default=None),
        "first_difference": min(different, default=None),
    }
