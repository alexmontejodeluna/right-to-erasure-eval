"""The sentences of the README that have a figure, rebuilt from the results."""

from __future__ import annotations


def figures(metrics: dict, design: dict, restore: dict, rule: dict, remains: dict, reading: dict, scan: dict, first: dict) -> list[str]:
    w = metrics["ways"]
    only, exact, search, judge, line, after, best = (
        w[k] for k in ("database only", "exact search", "tolerant search", "tolerant search + judge", "lineage", "lineage + search", "messages, then lineage")
    )
    gap, read = metrics["last way against the one before"], reading["key finds nobody"]
    old, new = reading["first round"], reading["second round"]
    told = new["search messages, then origin"]["problem told without the name"]
    chosen = design["chosen"]
    six = first["ways"]["lineage + search"]
    assert metrics["passed"] == ["lineage + search", "messages, then lineage"] and metrics["best"] == "lineage + search"
    assert scan["way"] == restore["way"] == "messages, then lineage" and scan["names"] == scan["numbers, e-mails and addresses"] == 0
    assert restore["identifiers in the register"] == rule["identifiers in the register"] == 0 and restore["certificates valid"] == restore["people"]
    return [
        f"all {only['people']} people were still named somewhere, and the assistant still told something about {only['told']} of them",
        f"leaves {exact['people']} of the 100",
        f"It still leaves {search['people']}: some messages only give a first name",
        f"it takes away {search['destroyed']:.0f} mentions of other customers with each request, {search['destroyed outside digests']:.0f} of them in messages, cards, index and logs",
        f"from {search['destroyed']:.1f} to {judge['destroyed']:.1f}, and it left {judge['people']} people instead of {search['people']}",
        f"With a common name the questions to the model took up to {judge['most seconds'] / 60:.0f} minutes",
        f"Lineage alone leaves {line['people']}",
        f"left {after['people']} of 100, and the other one nobody (the interval reaches {best['people_ci'][1]:.1f} in 100)",
        f"loses {gap['lost']:.2f} more mentions of other customers per request ({gap['ci'][0]:.2f} to {gap['ci'][1]:.2f})",
        f"takes {best['seconds']:.0f} seconds of a small model on two CPU cores for half of the requests, and {best['most seconds'] / 60:.0f} minutes at most",
        f"still told the problem of {told['people']} of the 100 people",
        f"{restore['backup restored']['people named']} of the {restore['people']} came back",
        f"After repeating the erasures, {restore['after repeating']['people named'] or 'none'} of the {restore['people']} was named anywhere",
        f"could still be read in the file for {remains['marked as free']} of {remains['counted']} people",
        f"With `PRAGMA secure_delete` it could be read for {remains['overwritten'] or 'none'}",
        f"left {six['people']} of 100 people in the first round, just at the limit",
        f"of the {old['pieces left']} pieces {len(old['theirs'])} were theirs, {len(old['somebody else' + chr(39) + 's'])} named another customer and {len(old['can' + chr(39) + 't be known'])} can't be known",
        f"In {read['pieces']} pieces where the key finds nobody, it had missed no name, but {len(read['problem told in other words, without a name'])} told the problem in other words",
        f"the 4B model, erasing unless it was {1 - chosen['least']:.0%} sure that the note was about somebody else",
    ]
