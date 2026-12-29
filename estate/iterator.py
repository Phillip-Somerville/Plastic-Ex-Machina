"""Canonical iterator encoding of literals (Encoder A', exact integer lattice, seed 0.087801).

The conserved numerical representation of a literal unit is its packed reconstruction certificate:
    N (16 bits) | exit - A (39 bits) | jHang + 1 (2 bits) | |J| flags (N - 2 bits) | last | esc
exactly as in the Encrostic database (packCert/unpackCert), which reproduced all six published
certificate SHA-256 values of verify.py. Every unit is encoded from the canonical seed, so its record
is context-free ("a word is stored once"). The payload is the unit's UTF-8 bytes, most significant
bit first. Decoding must close on the canonical seed and re-encode to the same certificate.

The arithmetic is the frozen reference canonical/verify.py, imported unchanged (its SHA-256 is checked).
Integer identifiers in the estate are database addresses only; the certificate is the conserved form.
"""
import hashlib, os, importlib.util
_here = os.path.dirname(os.path.abspath(__file__))
VERIFY_SHA256 = 'see VERIFY_SHA256 file'
_p = os.path.join(_here, 'canonical', 'verify.py')
_spec = importlib.util.spec_from_file_location('verify_frozen', _p); V = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(V)
VERIFY_FILE_SHA256 = hashlib.sha256(open(_p, 'rb').read()).hexdigest()
A, B, SEED = V.A, V.B, V.SEED
N_BITS, EXIT_BITS = 16, 39

def payload_bits(text): return V.bits_of(text)

def kinds_of(N, flags):
    kind = {1: 'T'}; run = 0
    for m in range(2, N + 1):
        if run == V.R: kind[m] = 'O'; run = 0
        elif m < N and flags[m - 2] == 1: kind[m] = 'C'; run += 1
        else: kind[m] = 'T'; run = 0
    return kind

def pack(c):
    if c['N'] >= 1 << N_BITS: raise ValueError('N exceeds the 16-bit field: unit too long for the packed format')
    bits = []
    def put(v, n): bits.extend((v >> i) & 1 for i in range(n - 1, -1, -1))
    put(c['N'], N_BITS); put(c['exit'] - A, EXIT_BITS); put(c['jhang'] + 1, 2)
    bits += c['flags'] + c['last'] + c['esc']
    out = bytearray((len(bits) + 7) // 8)
    for i, b in enumerate(bits): out[i >> 3] |= b << (7 - (i & 7))
    return bytes(out)

def unpack(u):
    p = 0
    def get(n):
        nonlocal p; v = 0
        for _ in range(n): v = (v << 1) | ((u[p >> 3] >> (7 - (p & 7))) & 1); p += 1
        return v
    N = get(N_BITS); exit_ = get(EXIT_BITS) + A; jh = get(2) - 1
    flags = [get(1) for _ in range(2, N)]
    kind = kinds_of(N, flags)
    last = [get(1)] if N >= 2 and kind[N] == 'O' else []
    esc = [get(1) for m in range(2, N + 1) if kind[m] == 'O' and (flags[m - 2] if m < N else last[0])]
    return dict(exit=exit_, N=N, jhang=jh, flags=flags, last=last, esc=esc)

def encode_unit(text):
    """Packed certificate of a literal unit (non-empty string)."""
    c, _, _ = V.encode(SEED, payload_bits(text)); return pack(c), c

def decode_unit(packed):
    c = unpack(packed); seed, bits = V.decode(c)
    if seed != SEED: raise ValueError('certificate does not close on the canonical seed')
    if len(bits) % 8: raise ValueError('payload is not whole bytes')
    b = bytes(int(''.join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8))
    return b.decode('utf-8')

def verify_unit(text, packed):
    """Exact round trip: decodes to TEXT, closes on the seed, and re-encodes to the identical bytes."""
    return decode_unit(packed) == text and encode_unit(text)[0] == packed

def digest(c): return V.digest(c)
