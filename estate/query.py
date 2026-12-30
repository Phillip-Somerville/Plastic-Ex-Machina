"""Stage B: interrogation and resolution over the education and personal estates together.

Counts from the two estates are combined by lexeme and symbol strings (each estate numbers its own).
Every resolution here is RETROSPECTIVE: it uses known neighbouring symbols, so its accuracy is not that of
generation from predicted symbols.
"""
import os, sys, collections, hashlib, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store, classifier as C, iterator as I, eligibility as EL
from store import KIND, ctx_key, unpack_ints

class Query:
    def __init__(self, machine):
        self.m = machine; self.E = [machine.edu, machine.per]
        self._lexrev = [None, None]
    def lexrev(self, k):
        E = self.E[k]
        if self._lexrev[k] is None or len(self._lexrev[k]) != len(E._lex): self._lexrev[k] = {i: f for f, i in E._lex.items()}
        return self._lexrev[k]
    def posting(self, kind, syms, mode='type'):
        """Combined {form: count} for a context given as symbol tuples (None = paragraph edge)."""
        out = collections.Counter(); off = 0 if mode == 'type' else 10
        for k, E in enumerate(self.E):
            if any(z is not None and z not in E._sym for z in syms): continue
            ids = [E._sym[z] if z is not None else (-1 if kind in ('L', 'L3') and j == 0 or kind == 'L3' and j == 1 else 4094) for j, z in enumerate(syms)]
            rev = self.lexrev(k)
            for w, n in E.get_posting(KIND[kind] + off, ctx_key(kind, ids)).items(): out[rev[w]] += n
        return out

    # ---------- interrogation
    def lookup(self, word, include_machine_derived=False):
        """Counted occurrences are experiential evidence only. On explicit request, the occurrences held by conserved
        passages that are not evidence (machine-derived or undeclared) are given separately, never added in."""
        form = word.lower(); out = dict(word=word, lexeme=form)
        tt = self.m.ttag.get(form)
        out['type_tag'] = tt; out['type_symbol'] = self.m.clf.symbol(form, tt) if tt else None
        for k, name in enumerate(('education', 'personal')):
            E = self.E[k]; u = E.lit.execute("SELECT id, certificate FROM unit WHERE kind='word' AND form=?", (form,)).fetchone()
            occ = 0; syms = collections.Counter()
            if form in E._lex:
                lid = E._lex[form]; symrev = {i: z for z, i in E._sym.items()}
                for z, i in E._sym.items():
                    n = E.get_posting(KIND['S'], ctx_key('S', [i])).get(lid, 0)
                    if n: syms[z] += n; occ += n
            out[name] = dict(counted_occurrences=occ, symbols={'%s/%s' % z: n for z, n in syms.most_common()},
                             unit=None if not u else dict(id=u[0], certificate=bytes(u[1]).hex(), certificate_bytes=len(u[1]), round_trip=I.verify_unit(form, bytes(u[1]))))
        if include_machine_derived:
            E = self.E[1]; d = collections.Counter()
            if form in E._lex:
                lid = E._lex[form]
                for z, i in E._sym.items():
                    n = E.get_posting(KIND['S'], ctx_key('S', [i]), EL.DERIVED_TABLE).get(lid, 0)
                    if n: d[z] += n
            out['not_evidence'] = dict(label='conserved, not experiential evidence (machine-derived or undeclared); never counted above', policy=EL.POLICY,
                                       occurrences=sum(d.values()), symbols={'%s/%s' % z: n for z, n in d.most_common()})
        return out
    def passages_with(self, word, limit=10, include_machine_derived=False):
        """Passages whose literal thread contains the word (scan of address threads): experiential evidence only;
        conserved passages that are not evidence are listed only on explicit request, separately labelled."""
        form = word.lower(); hits = []; other = []
        for k, name in enumerate(('education', 'personal')):
            E = self.E[k]; u = E.lit.execute("SELECT id FROM unit WHERE kind='word' AND form=?", (form,)).fetchone()
            if not u: continue
            ev = E.evidence()
            for pid, th, src in E.lit.execute('SELECT id, thread, source FROM passage'):
                xs = unpack_ints(th); n = sum(1 for i in range(1, len(xs) - 1, 3) if xs[i] == u[0])
                if not n: continue
                st, route = ev[pid]
                if st == EL.EXPERIENTIAL: hits.append(dict(estate=name, passage=pid, source=src, occurrences=n))
                elif include_machine_derived: other.append(dict(estate=name, passage=pid, source=src, occurrences=n, evidence=dict(status=st, route=route, policy=EL.POLICY)))
        out = sorted(hits, key=lambda h: -h['occurrences'])[:limit]
        if include_machine_derived: return dict(evidence=out, not_evidence=sorted(other, key=lambda h: -h['occurrences'])[:limit])
        return out
    def passage(self, pid):
        """A passage with its literal thread: per literal word occurrence, the literal form and both symbols."""
        for k, name in enumerate(('education', 'personal')):
            E = self.E[k]; r = E.lit.execute('SELECT source, item, role, provenance FROM passage WHERE id=?', (pid,)).fetchone()
            if not r: continue
            literal = E.literal(pid); t = E.asc.execute('SELECT lex, occ_symbols, type_symbols, align FROM thread WHERE passage=?', (pid,)).fetchone()
            lex, so, st, al = (unpack_ints(x) for x in t); symrev = {i: z for z, i in E._sym.items()}; rev = self.lexrev(k)
            occ = [m.group(0) for m in store.WORD.finditer(literal)]; per = collections.defaultdict(list)
            for ti, o in enumerate(al):
                if o: per[o - 1].append(dict(lexeme=rev[lex[ti]], occurrence_symbol='%s/%s' % symrev[so[ti]], type_symbol='%s/%s' % symrev[st[ti]]))
            thread = [dict(literal=w, symbols=per.get(i, [])) for i, w in enumerate(occ)]
            out = dict(estate=name, passage=pid, source=r[0], item=r[1], role=r[2], literal=literal, thread=thread,
                       aligned_share=sum(1 for x in thread if x['symbols']) / max(1, len(thread)))
            st, route = E.evidence()[pid]
            if st != EL.EXPERIENTIAL: out['evidence'] = dict(status=st, route=route, policy=EL.POLICY, note='conserved exactly; not experiential evidence')
            return out
        return None
    def members(self, sem, syn, mode='type', top=20):
        return self.posting('S', [(sem, syn)], mode).most_common(top)

    # ---------- retrospective resolution (the benchmark mechanisms, over combined counts)
    def resolve(self, left, z, right, mechanism='composed', mode='type', D=0.75, top=10):
        """Candidate words for symbol Z between neighbouring symbols LEFT (list, nearest last) and RIGHT (nearest first)."""
        S = self.posting('S', [z], mode); T = sum(S.values())
        if not T: return dict(mechanism=mechanism, retrospective=True, candidates=[], abstain='symbol never counted')
        base = {w: n / T for w, n in S.items()}
        def lift(kind, syms, back):
            c = self.posting(kind, syms, mode); tot = sum(c.values())
            if not tot: return back, 0
            lam = D * len(c) / tot; out = {w: lam * p for w, p in back.items()}
            for w, n in c.items(): out[w] = out.get(w, 0) + max(n - D, 0) / tot
            return out, tot
        l1 = left[-1] if left else None; l2 = left[-2] if len(left) > 1 else None
        r1 = right[0] if right else None; r2 = right[1] if len(right) > 1 else None
        support = {}
        if mechanism == 'singleton': P = base
        elif mechanism == 'left': P, support['L'] = lift('L', [l1, z], base)
        elif mechanism == 'right': P, support['R'] = lift('R', [z, r1], base)
        else:
            PL, support['L'] = lift('L', [l1, z], base); PR, support['R'] = lift('R', [z, r1], base)
            if mechanism == 'composed triples':
                PL, support['L3'] = lift('L3', [l2, l1, z], PL); PR, support['R3'] = lift('R3', [z, r1, r2], PR)
            a = 0.75 if mechanism == 'composed triples' else 1.0
            P = {w: base[w] * (PL.get(w, 1e-12) / base[w]) ** a * (PR.get(w, 1e-12) / base[w]) ** a for w in base}
            Zs = sum(P.values()); P = {w: p / Zs for w, p in P.items()}
        best = sorted(P.items(), key=lambda x: -x[1])[:top]
        H = -sum(p * math.log2(p) for p in P.values() if p > 0)
        return dict(mechanism=mechanism, mode=mode, retrospective=True, symbol='%s/%s' % z, support=support, entropy_bits=round(H, 3),
                    candidates=[dict(word=w, p=round(p, 4)) for w, p in best])

    def repair(self, text, mask='___', mode='type', top=10):
        """Retrospective repair of one masked word: candidate symbols from neighbouring symbol pairs, then words."""
        lit = text.replace(mask, ' MASKTOKEN ')
        paras = self.m.tokens(lit); flat, so, st, _ = self.m.classify(paras)
        zs = st if mode == 'type' else so
        i = next(i for i, w in enumerate(flat) if w == 'MASKTOKEN')
        seg_l = []; j = i - 1
        while j >= 0 and flat[j] != '</p>' and len(seg_l) < 2: seg_l.insert(0, zs[j]); j -= 1
        seg_r = []; j = i + 1
        while j < len(flat) and flat[j] != '</p>' and len(seg_r) < 2: seg_r.append(zs[j]); j += 1
        l1 = seg_l[-1] if seg_l else None; r1 = seg_r[0] if seg_r else None
        scores = {}
        for z in self.m.edu._sym:
            if z[0] in ('punct',) or z[1] == 'PH': continue
            a = sum(self.posting('L', [l1, z], mode).values()); b = sum(self.posting('R', [z, r1], mode).values()); s = sum(self.posting('S', [z], mode).values())
            if a and b and s: scores[z] = a * b / s
        if not scores: return dict(retrospective=True, abstain='no symbol is attested between these neighbours')
        Zs = sum(scores.values()); cands = sorted(scores.items(), key=lambda x: -x[1])[:5]
        words = collections.Counter()
        for z, sc in cands:
            r = self.resolve(seg_l, z, seg_r, 'composed triples', mode, top=top)
            for c in r['candidates']: words[c['word']] += sc / Zs * c['p']
        return dict(retrospective=True, symbols=[dict(symbol='%s/%s' % z, p=round(s / Zs, 4)) for z, s in cands],
                    candidates=[dict(word=w, p=round(p, 4)) for w, p in words.most_common(top)])

    # ---------- capacity
    def capacity(self, budgets=dict(education=50e6, personal=50e6)):
        out = {}
        for k, name in enumerate(('education', 'personal')):
            E = self.E[k]; d = {}
            for layer, conn in (('literal', E.lit), ('associative', E.asc)):
                conn.commit()
                d[layer] = {n: s for n, s in conn.execute('SELECT name, SUM(pgsize) FROM dbstat GROUP BY name') if s > 4096}
            tot = sum(sum(v.values()) for v in d.values())
            el = E.eligible(); words = sum(n for p, n in E.lit.execute('SELECT id, n_occ FROM passage') if p in el)
            not_ev = sum(n for p, n in E.lit.execute('SELECT id, n_occ FROM passage') if p not in el)
            neural = sum(os.path.getsize(os.path.join(E.root, 'neural', f)) for f in os.listdir(os.path.join(E.root, 'neural'))) if os.path.isdir(os.path.join(E.root, 'neural')) else 0
            ing = [json.loads(x) for (x,) in E.lit.execute("SELECT details FROM event WHERE kind='ingest'")]
            out[name] = dict(bytes=tot, budget=budgets.get(name), within_budget=tot <= budgets.get(name, float('inf')), layers=d, neural_bytes=neural,
                             passages=E.lit.execute('SELECT COUNT(*) FROM passage').fetchone()[0], units=len(E._units), word_occurrences=words,
                             bytes_per_word=round(tot / words, 2) if words else None,
                             ingestion=dict(passages=len(ing), words=sum(i.get('words', 0) for i in ing), seconds=round(sum(i.get('seconds', 0) for i in ing), 2)),
                             queue=E.asc.execute('SELECT COUNT(*) FROM queue').fetchone()[0])
            if not_ev: out[name]['word_occurrences_not_evidence'] = not_ev
        return out
