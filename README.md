# bipartite-hall-audit

Find a maximum matching in a balanced, unweighted bipartite graph. If there is a perfect matching, the tool classifies **every edge**: it lists the edges that occur in at least one perfect matching and identifies the edges that occur in every perfect matching. Otherwise it returns a concrete Hall-deficient row set and that set's exact union of neighbors.

Python 3.9+; no runtime dependencies. It can run as a single file or be installed locally with `python -m pip install .`.

## JSON command line

Each item in `rows` gives the neighbors of one row; the number of rows is also the number of columns. Columns are zero-based integers. Distinct columns may appear in any order. The empty graph is valid.

```sh
echo '{"rows":[[0,1],[1]]}' | python bipartite_hall_audit.py
# {"allowed":[[0],[1]],"forced":[[0,0],[1,1]],"matching":[0,1],"status":"perfect"}

echo '{"rows":[[0],[0]]}' | python bipartite_hall_audit.py
# {"deficiency":1,"matching":[0,null],"neighbors":[0],"rows":[0,1],"status":"hall_deficient"}
```

Pass a JSON file path instead of piping, or use `bipartite-hall-audit` when installed. A valid graph exits with status 0 regardless of whether it has a perfect matching. Invalid input exits with status 2 and an error on stderr.

- `matching[u]` is the column assigned to row `u`, or `null` for an unmatched row.
- On success, `allowed[u]` lists the columns that can be assigned to row `u` in at least one perfect matching. Any input edge not listed is impossible in a perfect matching. `forced` lists the `[row,column]` pairs present in every perfect matching. Allowed edges need not all be usable together.
- On failure, `rows` is a Hall witness: `neighbors` contains every column adjacent to at least one of those rows. The difference `len(rows)-len(neighbors)` is positive and equals the number of unmatched rows in the returned maximum matching.

## Python API and tests

```python
from bipartite_hall_audit import analyze

result = analyze([[0, 1], [0, 1]])
assert result["allowed"] == [[0, 1], [0, 1]]
assert result["forced"] == []
```

`analyze` accepts lists or tuples for the outer graph and each adjacency row. Nonintegers, booleans, duplicate columns, and out-of-range columns raise `ValueError`. Results are deterministic, including when the input reorders edges.

Run `python -m unittest -v`. The tests use independent brute-force assignments to verify all 66,067 graphs through four rows and columns, plus 500 seeded random graphs through seven per side. They also check malformed input, both CLI inputs, and a 1,500-row alternating cycle.

## Method and limits

The matcher repeatedly finds an augmenting path by breadth-first search from unmatched rows. When no such path remains, the rows reachable from those roots give the Hall witness: all their neighboring columns are matched back into the reachable set, which also contains the unmatched roots.

For a perfect matching, contract each matched row-column pair to a vertex. Orient each unmatched edge from its row's vertex to its column's vertex. An unmatched edge can occur in a perfect matching exactly when it lies on an alternating cycle, which is equivalent to its endpoints being in the same strongly connected component. The reference matching's own edges are always allowed. A row with one allowed edge makes that edge forced. The implementation finds these components without recursion.

For `n` rows and `E` edges, search takes at most `O((n+1)(n+E))` time after adjacency lists are sorted. The component pass takes `O(n+E)` time, and working memory is `O(n+E)`. This is a certificate-oriented tool, not a weighted matching solver or a high-throughput solver for very large graphs.

MIT licensed.
