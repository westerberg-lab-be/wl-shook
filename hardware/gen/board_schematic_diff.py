"""Compare what the board says a designator is against what the schematic says.

Deliberately dumb: it takes two {ref: (value, footprint)} maps and reports
differences. Reading those maps out of the real files is the caller's job, so this
logic can be unit-tested without a board on disk.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Disagreement:
    ref: str
    field: str          # "value" | "footprint" | "missing-from-board" | "missing-from-schematic"
    board: str | None
    schematic: str | None


def compare(board: dict, schematic: dict) -> list[Disagreement]:
    out: list[Disagreement] = []
    for ref in sorted(set(board) | set(schematic)):
        if ref not in board:
            out.append(Disagreement(ref, "missing-from-board", None, schematic[ref][0]))
            continue
        if ref not in schematic:
            out.append(Disagreement(ref, "missing-from-schematic", board[ref][0], None))
            continue
        bv, bf = board[ref]
        sv, sf = schematic[ref]
        if bv != sv:
            out.append(Disagreement(ref, "value", bv, sv))
        if bf != sf:
            out.append(Disagreement(ref, "footprint", bf, sf))
    return out
