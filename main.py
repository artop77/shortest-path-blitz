import os
from heapq import heappush, heappop

INF = 1 << 62


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    names = [f for f in os.listdir(in_dir) if f.endswith('.in')]
    name = names[0]
    with open(in_dir + '/' + name, 'rb') as fh:
        data = fh.read()
    nums = list(map(int, data.split()))
    n = nums[0]
    m = nums[1]
    q = nums[2]

    # ---- SCC contraction of the zero-weight subgraph ----
    # A directed zero edge u->v costs 0 one way only, so a plain DSU
    # over-merges; only mutually zero-reachable nodes (one SCC) collapse.
    zadj = [[] for _ in range(n)]
    zrev = [[] for _ in range(n)]
    eu = []
    ev = []
    ew = []
    idx = 3
    for _ in range(m):
        u = nums[idx]
        v = nums[idx + 1]
        w = nums[idx + 2]
        idx += 3
        eu.append(u)
        ev.append(v)
        ew.append(w)
        if w == 0:
            zadj[u].append(v)
            zrev[v].append(u)

    visited = bytearray(n)
    order = []
    for s in range(n):
        if visited[s] or not zadj[s]:
            continue
        visited[s] = 1
        st = [(s, iter(zadj[s]))]
        while st:
            u, it = st[-1]
            adv = False
            for v in it:
                if not visited[v]:
                    visited[v] = 1
                    st.append((v, iter(zadj[v])))
                    adv = True
                    break
            if not adv:
                order.append(u)
                st.pop()
    comp = [-1] * n
    nc = 0
    for s in reversed(order):
        if comp[s] != -1:
            continue
        comp[s] = nc
        st = [s]
        while st:
            u = st.pop()
            for v in zrev[u]:
                if comp[v] == -1:
                    comp[v] = nc
                    st.append(v)
        nc += 1
    for i in range(n):
        if comp[i] == -1:
            comp[i] = nc
            nc += 1

    # ---- queries: answers, pair dedup, group by source component ----
    ans = [0] * q
    uniq = {}
    for qi in range(q):
        s = nums[idx]
        t = nums[idx + 1]
        idx += 2
        sc = comp[s]
        tc = comp[t]
        if sc == tc:
            ans[qi] = 0
        else:
            key = sc * nc + tc
            lst = uniq.get(key)
            if lst is None:
                uniq[key] = [qi]
            else:
                lst.append(qi)

    if not uniq:
        with open(out_dir + '/' + name[:-3] + '.out', 'wb') as fh:
            fh.write('\n'.join(map(str, ans)).encode())
        return

    # ---- dedup parallel edges (keep minimum), build CSR ----
    best = {}
    maxw = 0
    for u, v, w in zip(eu, ev, ew):
        cu = comp[u]
        cv = comp[v]
        if cu == cv:
            continue
        if w > maxw:
            maxw = w
        k = cu * nc + cv
        prev = best.get(k)
        if prev is None or w < prev:
            best[k] = w

    if not best:
        for lst in uniq.values():
            for qi in lst:
                ans[qi] = -1
        with open(out_dir + '/' + name[:-3] + '.out', 'wb') as fh:
            fh.write('\n'.join(map(str, ans)).encode())
        return

    deg = [0] * nc
    for k in best:
        deg[k // nc] += 1
    head = [0] * (nc + 1)
    for i in range(nc):
        head[i + 1] = head[i] + deg[i]
    ne = len(best)
    to = [0] * ne
    wt = [0] * ne
    pos = head[:-1][:]
    for k, w in best.items():
        cu, cv = divmod(k, nc)
        p = pos[cu]
        pos[cu] = p + 1
        to[p] = cv
        wt[p] = w

    by_src = {}
    for key in uniq:
        sc, tc = divmod(key, nc)
        lst = by_src.get(sc)
        if lst is None:
            by_src[sc] = [tc]
        else:
            lst.append(tc)

    dist = [INF] * nc
    use_dial = 0 < maxw * nc <= 2000000
    if use_dial:
        buckets_n = maxw * nc + 1

    for src, tgts in by_src.items():
        rem = set(tgts)
        rem.discard(src)
        if not rem:
            continue
        touched = [src]
        dist[src] = 0
        if use_dial:
            buckets = [None] * buckets_n
            buckets[0] = [src]
            cur = 0
            while rem:
                if cur > maxw * nc:
                    break
                b = buckets[cur]
                if b is None:
                    cur += 1
                    continue
                while b:
                    u = b.pop()
                    if dist[u] != cur:
                        continue
                    if u in rem:
                        rem.discard(u)
                        if not rem:
                            break
                    h0 = head[u]
                    h1 = head[u + 1]
                    for ei in range(h0, h1):
                        v = to[ei]
                        nd = cur + wt[ei]
                        dv = dist[v]
                        if nd < dv:
                            if dv == INF:
                                touched.append(v)
                            dist[v] = nd
                            nb = buckets[nd]
                            if nb is None:
                                buckets[nd] = [v]
                            else:
                                nb.append(v)
                buckets[cur] = None
                cur += 1
        else:
            heap = [(0, src)]
            while heap and rem:
                d, u = heappop(heap)
                if d != dist[u]:
                    continue
                if u in rem:
                    rem.discard(u)
                    if not rem:
                        break
                h0 = head[u]
                h1 = head[u + 1]
                for ei in range(h0, h1):
                    v = to[ei]
                    nd = d + wt[ei]
                    dv = dist[v]
                    if nd < dv:
                        if dv == INF:
                            touched.append(v)
                        dist[v] = nd
                        heappush(heap, (nd, v))
        for tc in tgts:
            d = dist[tc]
            val = -1 if d == INF else d
            for qi in uniq[tc + src * nc]:
                ans[qi] = val
        for v in touched:
            dist[v] = INF

    with open(out_dir + '/' + name[:-3] + '.out', 'wb') as fh:
        fh.write('\n'.join(map(str, ans)).encode())


main()
