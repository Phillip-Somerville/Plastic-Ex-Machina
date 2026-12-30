"""Evidence eligibility (I5 correction): one explicit, versioned, fail-closed policy for every faculty.

Literal conservation and admission into experiential evidence are distinct acts. Every passage is conserved exactly;
only a passage whose conservation route is declared and eligible under the policy contributes to experiential counts,
distributions, scores or candidate inventories. Unknown or undeclared provenance is never eligible.

The policy reads only conserved, immutable fields of the passage row (role, source, provenance JSON). It writes
nothing to the literal store. Counts of ineligible passages are kept in the derived table posting_derived.

REFERENCE_POLICY reproduces the Version 0.1 counting rule (every conserved passage counted). It exists only for
historical verification and isolated rollback testing; it is never an operational evidence policy.
"""
import json, hashlib

POLICY = 'pem-eligibility/e1'
REFERENCE_POLICY = 'v0.1-reference (historical verification only)'
EXPERIENTIAL, MACHINE, UNDECLARED = 'experiential', 'machine-derived', 'undeclared'
EDUCATION_ROLES = ('education-train', 'education-validation', 'education-test')
DERIVED_TABLE = 'posting_derived'
RULES = [   # (route, condition, status), first match wins; anything unmatched is undeclared
    ('education build', 'role in ' + ', '.join(EDUCATION_ROLES), EXPERIENTIAL),
    ('conserved machine turn', "role personal, source 'dialogue:machine'", MACHINE),
    ('conserved operator turn', "role personal, source 'dialogue:operator'", EXPERIENTIAL),
    ('undeclared dialogue', "role personal, any other source beginning 'dialogue:' or 'external'", UNDECLARED),
    ('live ingestion', "role personal, provenance kind 'passage', family 'personal'", EXPERIENTIAL),
    ('operator-supplied definition', "role personal, provenance kind 'definition' with defines and authorised_by", EXPERIENTIAL),
]
RULES_SHA256 = hashlib.sha256(json.dumps([POLICY, RULES]).encode()).hexdigest()

def route(role, source, provenance):
    """(status, route) of one passage row under POLICY."""
    try: p = json.loads(provenance) if isinstance(provenance, str) else (provenance or {})
    except Exception: return UNDECLARED, 'unparseable provenance'
    if not isinstance(p, dict): return UNDECLARED, 'unparseable provenance'
    source = source or ''
    if role in EDUCATION_ROLES: return EXPERIENTIAL, 'education build'
    if role != 'personal': return UNDECLARED, 'unknown role'
    if source == 'dialogue:machine': return MACHINE, 'conserved machine turn'
    if source == 'dialogue:operator': return EXPERIENTIAL, 'conserved operator turn'
    if source.startswith('dialogue:') or source.startswith('external'): return UNDECLARED, 'undeclared dialogue'
    if p.get('kind') == 'passage' and p.get('family') == 'personal': return EXPERIENTIAL, 'live ingestion'
    if p.get('kind') == 'definition' and p.get('defines') and p.get('authorised_by'): return EXPERIENTIAL, 'operator-supplied definition'
    return UNDECLARED, 'undeclared route'

def statuses(lit, policy=POLICY):
    """{passage id: (status, route)} for one literal connection."""
    if policy not in (POLICY, REFERENCE_POLICY): raise ValueError('unknown eligibility policy: %r' % (policy,))
    rows = lit.execute('SELECT id, role, source, provenance FROM passage').fetchall()
    if policy == REFERENCE_POLICY: return {pid: (EXPERIENTIAL, 'reference: counted') for pid, *_ in rows}
    return {pid: route(r, s, p) for pid, r, s, p in rows}

def eligible(lit, policy=POLICY):
    """The set of passage ids admitted into experiential evidence."""
    return {pid for pid, (st, _) in statuses(lit, policy).items() if st == EXPERIENTIAL}

def has_derived(asc):
    return asc.execute("SELECT 1 FROM sqlite_master WHERE name=?", (DERIVED_TABLE,)).fetchone() is not None

def ensure_derived(asc):
    """Created only in a writable personal estate, and only when first needed: sealed estates are never touched."""
    asc.execute(f'CREATE TABLE IF NOT EXISTS {DERIVED_TABLE}(kind INTEGER, ctx INTEGER, entries BLOB, total INTEGER, PRIMARY KEY(kind, ctx)) WITHOUT ROWID')

def declaration():
    return dict(policy=POLICY, rules_sha256=RULES_SHA256, rules=[dict(route=a, condition=b, status=c) for a, b, c in RULES],
                default=UNDECLARED, eligible=[EXPERIENTIAL])
