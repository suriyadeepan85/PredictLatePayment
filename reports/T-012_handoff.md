# T-012 Handoff: Reminder draft function (template version)

**Agent:** LLM Engineer · **Date:** 2026-11-28 · **Branch:** `stage1-build` (not committed; coordinator commits) · **Status:** PROPOSED, for review

## Files
- `app/outreach.py` (new)
- `app/prompts/outreach_template.txt` (new)
- `tests/test_outreach.py` (new)

No other file touched. No Bedrock call (Q-003). No prompt text in Python (spec 4.3).

## Signatures
```python
draft(invoice: dict, drafts_used: int = 0) -> dict | None
refusal_reason(invoice: dict, drafts_used: int = 0) -> str | None
log_draft(draft: dict, action: str, session_id: str, log_path=None) -> dict
banned_words_in(text: str) -> list[str]
```
Constants: `DRAFT_CAP = 5`, `SOURCE = "template"`, `ACTIONS = ("approve", "discard")`, `DRAFT_NOTICE`, `REASON_*`, `WARN_*`, `BANNED_WORDS`.

**`invoice` keys the App Engineer passes:** `invoice_id`, `customer` (masked label, must match `Customer \d{4}`, otherwise `ValueError`), `amount`, `currency` (`"USD"` for the invoice set; anything else prints "currency not stated", A-010), `due_date` (ISO string, `date`, `datetime` or pandas `Timestamp`), `band` (`"high"`) or `label` (`"Likely late"`), `action` (`"chase"`), optional `stage` (1 or 2) and `signals` (the `score("model_b", ...)` dict; keys matched loosely: `open_dispute` / `Open dispute` / `S1`, `escalation` / `S4`).

**`draft` returns** `{"text", "source": "template", "invoice_id", "customer", "warnings", "notice"}` or `None`. Refused (None) when: open-dispute signal is yes ("Open dispute: no reminder"), `drafts_used >= 5`, band not high, action starts with "review", action not "chase". `refusal_reason` returns the panel message.

**Warnings:** Stage 1 / no signals: "Dispute status not available for the invoice set; check before approving". Stage 2 with dispute "not available": the no-notes variant. Escalation yes: "Escalation requested in the notes; check before approving".

**`log_draft`** appends one line to `logs/outreach_drafts.jsonl` (override with `log_path` or `OUTREACH_LOG_PATH`): `time` (UTC), `session_id`, `invoice_id`, `customer` (masked), `source`, `action` (`approve` / `discard`). No draft text, names or note text.

## Points for the coordinator / owner
1. **Brief vs spec on refusals.** The brief says `draft` "returns a reason" when it refuses; `specs/app.md` section 5 and test A9 say `draft` returns `None` for an open dispute. I followed the spec (authoritative for code): `draft` returns `None` for every refusal and `refusal_reason(...)` gives the reason. Changing this needs the owner.
2. **Cap.** The signature takes an optional `drafts_used` (the session count kept in `app/state.py` by the App Engineer); the 6th draft (`drafts_used=5`) is refused. Positional `draft(invoice)` still works as in the spec.
3. **Stage 2 amounts** read "980.00 (currency not stated)" in the draft text, following A-010. Fine for a demo; a real message would need the currency.
4. Banned-word list (legal / threat language) lives in `outreach.py`; `draft` re-checks its own output and raises if the template ever contains one.

## Sample drafts

### 1. Stage 1, invoice set (USD)
Input: `Customer 0042`, invoice 1930475812, 12,345.60 USD, due 2026-12-15, high, chase. Warnings: "Dispute status not available for the invoice set; check before approving".
```
Subject: Friendly reminder: invoice 1930475812

Hello Customer 0042 team,

I hope you are well. This is a courtesy note about invoice 1930475812 for USD 12,345.60, with a due date of December 15, 2026.

If payment is already on its way, thank you, and please ignore this message. If anything on the invoice needs a second look, or you need a copy of it, just reply to this email and we will be glad to help.

Thank you for your business.

Kind regards,
Accounts Receivable team
```

### 2. Stage 2, IBM set, no dispute, no escalation
Input: `Customer 0007`, invoice 8812-4471, 980.00 (currency not stated), due 2013-05-20, signals open_dispute no, escalation no. Warnings: none.
```
Subject: Friendly reminder: invoice 8812-4471

Hello Customer 0007 team,

I hope you are well. This is a courtesy note about invoice 8812-4471 for 980.00 (currency not stated), with a due date of May 20, 2013.

If payment is already on its way, thank you, and please ignore this message. If anything on the invoice needs a second look, or you need a copy of it, just reply to this email and we will be glad to help.

Thank you for your business.

Kind regards,
Accounts Receivable team
```

### 3. Stage 2, escalation yes
Input: `Customer 0113`, invoice 6620-1093, 4,310.25 (currency not stated), due 2013-08-02, open_dispute no, escalation yes. Warnings: "Escalation requested in the notes; check before approving".
```
Subject: Friendly reminder: invoice 6620-1093

Hello Customer 0113 team,

I hope you are well. This is a courtesy note about invoice 6620-1093 for 4,310.25 (currency not stated), with a due date of August 2, 2013.

If payment is already on its way, thank you, and please ignore this message. If anything on the invoice needs a second look, or you need a copy of it, just reply to this email and we will be glad to help.

Thank you for your business.

Kind regards,
Accounts Receivable team
```

Refused example: same shape with `signals={"open_dispute": "yes"}` returns `None`, reason "Open dispute: no reminder".

## Test output
`python -m pytest tests/test_outreach.py -v` (run from the repo root, 2026-11-28):
```
18 passed in 0.03s
```
Covers A8 (invoice ID, amount, due date, masked label, all placeholders filled, no banned word, template guard, unmasked label refused) and the LLM part of A9 (6th draft refused, `None` on open dispute with three key spellings, non-high / review / non-chase refused, warnings, one log line per draft with no name or note text, bad action and unmasked label rejected). The "no button shows" part of A9 belongs to the App Engineer.
