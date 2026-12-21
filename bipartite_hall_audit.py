"""Maximum matchings, Hall certificates, and allowed edges in balanced bipartite graphs."""

import argparse
import json
import sys
from collections import deque
from typing import Optional, Sequence

__all__ = ["analyze"]


def _validate(rows: object) -> list[tuple[int, ...]]:
    if not isinstance(rows, (list, tuple)):
        raise ValueError("rows must be a list or tuple of adjacency rows")
    n = len(rows)
    clean = []
    for u, row in enumerate(rows):
        if not isinstance(row, (list, tuple)):
            raise ValueError(f"row {u} must be a list or tuple of column indices")
        seen: set[int] = set()
        for v in row:
            if type(v) is not int or not 0 <= v < n:
                raise ValueError(f"row {u}: column indices must be integers in [0, {n})")
            if v in seen:
                raise ValueError(f"row {u}: duplicate column {v}")
            seen.add(v)
        clean.append(tuple(sorted(seen)))
    return clean


def _maximum(
    rows: list[tuple[int, ...]]
) -> tuple[list[int], list[int], list[int]]:
    """Return row matches, column matches, and final alternating-reachable rows."""
    n = len(rows)
    left = [-1] * n
    right = [-1] * n
    while True:
        roots = [u for u, v in enumerate(left) if v < 0]
        if not roots:
            return left, right, []
        queue = deque(roots)
        seen_row = [False] * n
        for u in roots:
            seen_row[u] = True
        parent = [-1] * n
        sink = -1
        while queue and sink < 0:
            u = queue.popleft()
            for v in rows[u]:
                if left[u] == v or parent[v] >= 0:
                    continue
                parent[v] = u
                w = right[v]
                if w < 0:
                    sink = v
                    break
                if not seen_row[w]:
                    seen_row[w] = True
                    queue.append(w)
        if sink < 0:
            return left, right, [u for u in range(n) if seen_row[u]]
        v = sink
        while v >= 0:
            u = parent[v]
            previous = left[u]
            left[u], right[v] = v, u
            v = previous


def _components(arcs: list[tuple[int, ...]]) -> list[int]:
    """Iterative Kosaraju SCC on the row graph."""
    n = len(arcs)
    rev: list[list[int]] = [[] for _ in arcs]
    for u, edges in enumerate(arcs):
        for v in edges:
            rev[v].append(u)

    seen = [False] * n
    finished: list[int] = []
    for u in range(n):
        if seen[u]:
            continue
        seen[u] = True
        stack = [(u, 0)]
        while stack:
            v, pos = stack[-1]
            if pos == len(arcs[v]):
                finished.append(v)
                stack.pop()
            else:
                stack[-1] = (v, pos + 1)
                w = arcs[v][pos]
                if not seen[w]:
                    seen[w] = True
                    stack.append((w, 0))

    comp = [-1] * n
    for u in reversed(finished):
        if comp[u] >= 0:
            continue
        comp[u] = u
        pending = [u]
        while pending:
            v = pending.pop()
            for w in rev[v]:
                if comp[w] < 0:
                    comp[w] = u
                    pending.append(w)
    return comp


def analyze(rows: object) -> dict:
    """Return a JSON-compatible result for an n-by-n adjacency list.

    Each of the n rows is a list or tuple of distinct integer columns 0..n-1.
    Malformed graphs raise ValueError. An empty graph has the empty perfect
    matching. The result is deterministic, independent of input edge order.
    """
    graph = _validate(rows)
    left, right, reachable = _maximum(graph)
    if reachable:
        neighbors = sorted({v for u in reachable for v in graph[u]})
        return {
            "status": "hall_deficient",
            "matching": [None if v < 0 else v for v in left],
            "rows": reachable,
            "neighbors": neighbors,
            "deficiency": len(reachable) - len(neighbors),
        }

    arcs = [tuple(right[v] for v in row) for row in graph]
    comp = _components(arcs)
    allowed = [
        [v for v in row if comp[u] == comp[right[v]]]
        for u, row in enumerate(graph)
    ]
    return {
        "status": "perfect",
        "matching": left,
        "allowed": allowed,
        "forced": [[u, row[0]] for u, row in enumerate(allowed) if len(row) == 1],
    }


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    obj: dict = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit matchings in a balanced bipartite graph."
    )
    parser.add_argument("input", nargs="?", default="-", help="JSON file (default: stdin)")
    args = parser.parse_args(argv)
    try:
        if args.input == "-":
            payload = json.load(sys.stdin, object_pairs_hook=_unique_object)
        else:
            with open(args.input, encoding="utf-8") as source:
                payload = json.load(source, object_pairs_hook=_unique_object)
        if not isinstance(payload, dict) or set(payload) != {"rows"}:
            raise ValueError("input must be a JSON object with exactly one key: rows")
        result = analyze(payload["rows"])
    except (ValueError, OSError, RecursionError) as err:
        print(f"bipartite-hall-audit: {err}", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
