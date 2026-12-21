"""Differential evaluation of closed-world import checks."""
from collections import defaultdict
from dataclasses import dataclass

from dsr import Event, require_name


@dataclass(frozen=True)
class Rule:
    required: str
    forbidden: str

    def __post_init__(self):
        require_name(self.required)
        require_name(self.forbidden)


def fresh(events, rules):
    winners = {}
    for event in events:
        if event.scope == "asserted":
            old = winners.get(event.source)
            if old is None or old.version < event.version:
                winners[event.source] = event
    present = {e.target for e in winners.values() if e.target is not None}
    return tuple(r.required in present and r.forbidden not in present for r in rules)


class Reasoner:
    """Consume committed events from one kernel. Results are pinned to revision."""

    def __init__(self, rules, kernel=None):
        self.rules = tuple(rules)
        self._kernel = kernel
        self.revision = 0
        self._watch = defaultdict(set)
        for i, rule in enumerate(self.rules):
            self._watch[rule.required].add(i)
            self._watch[rule.forbidden].add(i)
        self._heads = {}
        self._support = defaultdict(set)
        self._answers = [False] * len(self.rules)

    def sync(self):
        """One consistent log prefix, including updates by other writers."""
        rows = self._kernel.db.execute("""
            SELECT seq,identity,source,version,target,observed,scope,digest
            FROM events WHERE seq>? ORDER BY seq
        """, (self.revision,))
        batch = []
        for i, (seq, *fields, digest) in enumerate(rows, self.revision + 1):
            event = Event(*fields)
            if seq != i or digest != event.digest():
                raise ValueError("Invalid log")
            batch.append(event)
        answers, work = self._repair(batch)
        self.revision += len(batch)
        return self.revision, answers, work

    def _repair(self, batch):
        # Input is an accepted log slice. Preserve alternative evidence even
        # when a membership change leaves the Boolean conclusion unchanged.
        touched = {}
        for event in batch:
            if event.scope != "asserted":
                continue
            old = self._heads.get(event.source)
            if old and old.version >= event.version:
                continue
            self._heads[event.source] = event
            if old and old.target is not None:
                sources = self._support[old.target]
                touched.setdefault(old.target, bool(sources))
                sources.remove(event.source)
                if not sources:
                    del self._support[old.target]
            if event.target is not None:
                sources = self._support[event.target]
                touched.setdefault(event.target, bool(sources))
                sources.add(event.source)

        dirty = set()
        for target, before in touched.items():
            if before != (target in self._support):
                dirty.update(self._watch.get(target, ()))
        for i in dirty:
            rule = self.rules[i]
            self._answers[i] = (rule.required in self._support
                                and rule.forbidden not in self._support)
        return tuple(self._answers), len(dirty)
