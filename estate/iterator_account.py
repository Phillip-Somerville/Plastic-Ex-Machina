"""Storage account for the canonical iterator encoding of the education corpus's literal text.

Decomposition (the Encrostic convention, extended to the full literal): each literal passage is a sequence
of word occurrences separated by gaps (the exact characters between words). Distinct lower-cased word
forms, distinct gap strings, and any word form whose case cannot be restored by a 2-bit case code
(lower / Title / UPPER) are literal units; each unit is certified once from the canonical seed.
A passage is then its sequence of (gap, word, case) addresses; reconstruction is exact and is checked.

Usage: python3 iterator_account.py CORPUS_JSONL FIELD OUT_JSON   (FIELD = literal or text)
"""
import json, sys, re, math, time, collections, hashlib, statistics
import iterator as I

P, FIELD, OUT = sys.argv[1:4]
WORD = re.compile(r"[^\W_]+(?:['\u2019][^\W_]+)*")
def case_code(raw):
    low = raw.lower()
    if raw == low: return 0, low
    if raw == low.upper(): return 2, low
    if raw == low[:1].upper() + low[1:]: return 1, low
    return 3, raw                                     # irregular: the exact form is its own unit
def restore(code, low):
    return low if code in (0, 3) else (low.upper() if code == 2 else low[:1].upper() + low[1:])

rs = [json.loads(l) for l in open(P, encoding='utf-8')]
words, gaps = {}, {}; occ = 0; streams = []; lit_bytes = 0; cases = collections.Counter()
for r in rs:
    t = r[FIELD]; lit_bytes += len(t.encode()); s = []; at = 0
    for m in WORD.finditer(t):
        g = t[at:m.start()]; code, unit = case_code(m.group(0))
        if restore(code, unit) != m.group(0): code, unit = 3, m.group(0)
        cases[code] += 1; gi = gaps.setdefault(g, len(gaps)); wi = words.setdefault(unit, len(words)); s.append((gi, wi, code)); at = m.end(); occ += 1
    tail = gaps.setdefault(t[at:], len(gaps)); streams.append((s, tail))
# exact reconstruction from the address streams
W = list(words); G = list(gaps)
for r, (s, tail) in zip(rs, streams):
    out = ''.join(G[gi] + restore(c, W[wi]) for gi, wi, c in s) + G[tail]
    assert out == r[FIELD], r['id']
# certify every unit and verify each round trip (decode, seed closure, identical re-encoding)
t0 = time.time(); cert = {}; lens = []; ex = collections.defaultdict(list); over = 0
for kind, units in (('word', W), ('gap', [g for g in G if g])):
    for u in units:
        try: pk, c = I.encode_unit(u)
        except ValueError as e: cert[(kind, u)] = None; continue
        assert I.decode_unit(pk) == u and I.unpack(pk) == c
        cert[(kind, u)] = pk; ex[c['exit']].append(u); over += len(c['esc']) + len(c['last']); lens.append((len(u.encode()), len(pk)))
dt = time.time() - t0
too_long = [k for k, v in cert.items() if v is None]
def bytes_of(kind): return sum(1 + len(v) for (k, u), v in cert.items() if k == kind and v)
def strings_of(units): return sum(1 + len(u.encode()) for u in units)
bits = lambda n: max(1, math.ceil(math.log2(max(2, n))))
addr_bits = occ * (bits(len(W)) + bits(len(G)) + 2) + len(rs) * bits(len(G))
pay = sum(a for a, b in lens) * 8; flag_ratio = sum((b * 8 - 57) for a, b in lens) / pay if pay else 0
# whole-passage certificates: size from the measured flags-per-payload-bit ratio, and the 16-bit N field
pass_bytes = [len(r[FIELD].encode()) for r in rs]
N_limit_bytes = (2 ** 16 - 1) / 8 / 2.8
rep = dict(field=FIELD, passages=len(rs), literal_bytes=lit_bytes, word_occurrences=occ,
           word_units=len(W), gap_units=len(G), irregular_case_units=sum(1 for u in W if case_code(u)[0] == 3 and u != u.lower()),
           case_codes=dict(cases), unit_certificate_bytes=dict(word=bytes_of('word'), gap=bytes_of('gap')),
           unit_string_bytes=dict(word=strings_of(W), gap=strings_of([g for g in G if g])),
           address_stream_bytes=math.ceil(addr_bits / 8), address_bits_per_occurrence=bits(len(W)) + bits(len(G)) + 2,
           exit_collisions=[v for v in ex.values() if len(v) > 1][:10], n_exit_collision_groups=sum(1 for v in ex.values() if len(v) > 1),
           overrides=over, units_too_long_for_16bit_N=len(too_long), certify_and_verify_seconds=round(dt, 1),
           certificate_bits_per_payload_bit=round(1 + flag_ratio, 3),
           whole_passage_option=dict(median_passage_bytes=statistics.median(pass_bytes), max_passage_bytes=max(pass_bytes),
                                     passages_over_16bit_N_limit=sum(b > N_limit_bytes for b in pass_bytes), N_limit_bytes=round(N_limit_bytes),
                                     estimated_certificate_bytes=round(sum(b * 2.8 + 8 for b in pass_bytes))))
json.dump(rep, open(OUT, 'w'), indent=1, ensure_ascii=False)
print(json.dumps(rep, indent=1, ensure_ascii=False))
