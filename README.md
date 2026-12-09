# Shortest Path Blitz — Fastest Solver

Single-file Python 3.13 (stdlib only) solver for make.fun
"Shortest Path Blitz: Fastest Solver Wins".

Reads one case from `/input/<id>.in`, writes exact integer answers to
`/output/<id>.out` — one line per query, `-1` when unreachable.

## How it is fast

1. **Zero-weight SCC contraction (Kosaraju).** Nodes that reach each
   other via `w = 0` edges only (one strongly connected component of
   the zero subgraph) become one supernode — a directed zero edge is
   one-way, so plain DSU would wrongly merge. Queries inside one
   component answer `0` with no search; zero edges between components
   are kept at weight 0.
2. **Dial buckets for small weights.** After contraction no zero edge
   remains; when `max_weight * n_components <= 2,000,000` a Dial bucket
   queue (O(1) amortised per relax) replaces the binary heap. Large
   weights fall back to `heapq`.
3. **Parallel-edge dedup + pair cache + early exit.** Only the minimum
   weight per `(u, v)` pair is kept in a flat CSR adjacency. Queries are
   grouped per source — one Dijkstra per source, stopping as soon as
   that source's targets are all settled — and repeated `(s, t)` pairs
   are answered from cache. `M = 0` needs no Dijkstra at all.

Exact integers throughout (no floats); `INF = 2**62`, above the maximum
possible path weight (~2.5e16).
