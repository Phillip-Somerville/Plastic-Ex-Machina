# Plastic Ex Machina: local interface

The interface shows the machine working rather than a chat window. Every output names its kind: faithful, retrospective, prospective or abstained.

| Pane | What it shows |
| --- | --- |
| Feed | Ingestion as it happens: the conserved literal and its checksum, new units with their iterator certificates and round trips, the interlinear thread (type symbol, occurrence symbol marked retrospective, prospective surprise), counts, novel configurations, queue reasons, and questions about unfamiliar words |
| Converse | Native modes: Recall (conserved passages with provenance), Ask (what the machine holds about a word, taught or counted) and Repair (retrospective composition). Every turn is recorded, with feedback and designation |
| Teach | The machine's open questions, and teaching or correcting a word by definition, class or both. Definitions are conserved literals, linked to every occurrence; nothing is deleted |
| Associate | Neighbours by symbolic context and by literal context, the contexts behind them, and whether the word was taught or inferred |
| Reinterpret | Each reading of a passage over time, beside proof that its literal is unchanged |
| Library | Passages in both estates, units and certificates, capacity, verification and encrypted export |
| External | Off by default. Another system's answer, recorded as `external:<name>`, never ingested or counted |

## Running it

```
pip install flask
python3 app/server.py --education operational --personal ESTATES/personal --nltk NLTK_DATA --port 8080
```

The personal estate is created if it does not exist. No route changes a model weight.

The generator is the education generation's designated operational generator: `GENERATION.json` names it for a
successor generation such as `education-gen2` (Arm A, word-blind), and `education-gen1` resolves to its frozen inherited
SPR model. `--education operational` reads the current entry of the append-only designation record
(`ESTATES/OPERATIONAL.json`). The checkpoint is verified against its recorded SHA-256 at start-up. Rolling back is appending a designation of
the earlier generation (`generation.designate`) or starting the server on it by path; personal experience and recorded scores are kept, and each switch is recorded as an append-only
`bind` event in the personal estate.

## Acceptance tests

- `app/tests/ui_acceptance.py` drives every pane in headless Chrome at iPad width (820 × 1180). The result is in `app/tests/results_ui.json`.
- `estate/tests/teach_tests.py` checks the teaching mechanism. The result is in `estate/tests/results_teach.json`.
