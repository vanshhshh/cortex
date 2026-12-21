"""Guarded policy checks over an owner's explicit import facts."""
from dataclasses import dataclass
from typing import Callable

from context_dsr import Context, Snapshot
from reasoning import Rule


@dataclass(frozen=True)
class Decision:
    allowed: bool | None
    context: Context


def check_rule(snapshot: Snapshot, owner: str, rule: Rule, cap: int,
               count: Callable[[str], int], *, fetch=None) -> Decision:
    """Missing evidence never proves absence, even for the forbidden module."""
    edges = [(owner, rule.required), (owner, rule.forbidden)]
    context = snapshot.compile(edges, cap, count, fetch=fetch)
    if context.route != "reuse":
        return Decision(None, context)
    return Decision(context.decisions == ("present", "absent"), context)


def interpret(snapshot, edges, cap, count, reader, *, fetch=None):
    """Request fresh interpretation of complete evidence. Return raw adapter result
    (including its usage) separately. Never promote a reader output to a fact.
    """
    context = snapshot.compile(edges, cap, count, fresh=True, fetch=fetch)
    if context.route != "reader":
        return context, None
    return context, reader(context.payload)
