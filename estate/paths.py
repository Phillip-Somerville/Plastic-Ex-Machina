"""Where the estates live. No workspace path is built in.

Resolution, first match wins:
  PEM_ESTATES            the directory holding OPERATIONAL.json and the education generations;
  <release>/ESTATES      the release layout: ESTATES beside the code directory (plastic-ex-machina/).
Explicit overrides are kept: PEM_DESIGNATION (the designation record) and PEM_ANTICIPATE_MAPS (the Arm A symbol and
vocabulary maps) take precedence over anything derived here.
"""
import os
CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # .../plastic-ex-machina
def estates():
    e = os.environ.get('PEM_ESTATES')
    if e: return os.path.abspath(e)
    sib = os.path.join(os.path.dirname(CODE), 'ESTATES')
    return sib if os.path.isdir(sib) else None
def _need(what):
    raise FileNotFoundError(f'{what}: no estates directory found. Set PEM_ESTATES to the directory holding OPERATIONAL.json, '
                            f'or place the code beside an ESTATES directory (release layout).')
def designation():
    p = os.environ.get('PEM_DESIGNATION')
    if p: return p
    e = estates()
    return os.path.join(e, 'OPERATIONAL.json') if e else None
def anticipate_maps():
    p = os.environ.get('PEM_ANTICIPATE_MAPS')
    if p: return p
    e = estates()
    if not e: _need('anticipation maps')
    return os.path.join(e, 'education-gen2', 'neural', 'sym_type_s0_n3000.maps.json')
