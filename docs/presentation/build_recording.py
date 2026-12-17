"""Assemble recording.js (the recording deck) from full.js: main story first, mapped to the 7 jury criteria; all other slides moved to the appendix."""
import re, json, pathlib
src = pathlib.Path(__file__).with_name("full.js").read_text().split("\n")
L = lambda a, b: "\n".join(src[a-1:b])
header = L(1, 65)
blk = dict(title=L(66, 81), problem=L(85, 98), solution=L(99, 110), stake=L(111, 126), divB=L(127, 129),
           overview=L(130, 140), dash=L(141, 150), invdet=L(151, 158), twostage=L(159, 173), predact=L(174, 181),
           demo=L(182, 188), actions=L(189, 196), techall=L(197, 296), divD=L(297, 299), cur=L(300, 315), client=L(316, 331),
           integ=L(332, 348), deploy=L(349, 365), sec=L(366, 377), mlops=L(378, 392), roi=L(393, 404), road=L(405, 415),
           risks=L(416, 422), close=L(423, 430), appx=L(431, 450))
tail = "\n".join(src[450:])
assert "writeFile" in tail, tail[:200]

def rep(k, a, b, n=1):
    assert blk[k].count(a) == n, (k, a, blk[k].count(a)); blk[k] = blk[k].replace(a, b)
def notes(k, text):
    new, c = re.subn(r's\.addNotes\(".*?"\);', lambda m: "s.addNotes(" + json.dumps(text) + ");", blk[k], count=1, flags=re.S)
    assert c == 1, k; blk[k] = new
def sect(k, a, b):
    blk[k] = blk[k].replace('"' + a + '"', '"' + b + '"')

N = json.load(open(pathlib.Path(__file__).with_name("recording_notes.json")))

# ---- main-story edits
rep("title", 'pres.addSection({ title: "Opening" });\n', "")
sect("title", "Opening", "Main story")
rep("title", "Business problem · The application · Technical build · Enterprise implementation", "Problem · What is new · Live demo · Business case · Reuse")
rep("title", "Working prototype on public and synthetic data · November 2026", "Working prototype on public and synthetic data · December 2026")
notes("title", N["title"])
sect("problem", "A Business", "Main story"); notes("problem", N["problem"])
sect("solution", "A Business", "Main story"); notes("solution", N["solution"])
rep("solution", "A ranked worklist, a suggested action and a reminder draft that a person approves", "A ranked worklist, a suggested action, and an AI-written reminder or call brief that a person approves")
sect("twostage", "B Application", "Main story"); notes("twostage", N["twostage"])
sect("stake", "A Business", "Main story"); notes("stake", N["stake"])
rep("stake", "Who benefits, and what is measured so far", "Results: what is measured so far")
sect("roi", "D Enterprise", "Main story"); notes("roi", N["roi"])
rep("close", 'pres.addSection({ title: "Close" });\n', "")
sect("close", "Close", "Main story"); notes("close", N["close"])
rep("close", "Working app: two checks, reasons, bands, exposure, drafts with human approval, evidence pages", "Working app: two checks, reasons, bands, AI reminder and call brief with human approval")

demo = '''  // Demo (recording)
  s = content("Live demo: one invoice, end to end", "Main story");
  const demo = [["Lock the 10-day check (IBM set), run today's batch", "Built"], ["Invoices: the worklist, riskiest first", "Built"], ["Open invoice 8401420623", "Built"], ["Invoice day 48%, 10 days before due 83%", "Built"], ["Why: a note says the customer was billed twice", "Built"], ["Reminder held back: open dispute", "Built"], ["AI call brief from masked facts, checked by code", "Built: AI"], ["Invoice 3922850581: AI reminder draft", "Built: AI"], ["A person approves, sends (simulated)", "Built: simulated"], ["Actions: worklist, outbox, action log", "Built"]];
  T(s, [{ text: "App: ", options: { bold: true, color: NAVY } }, { text: "late-payment-risk-app.streamlit.app", options: { bold: true, hyperlink: { url: "https://late-payment-risk-app.streamlit.app/" } } }, { text: "  ·  Password: demo2026", options: { bold: true, color: NAVY } }], { x: 0.5, y: 4.88, w: 9, h: 0.3, fontSize: 12 });
  demo.forEach(([t, st], i) => { const col = i < 5 ? 0 : 1, row = i % 5, x = 0.5 + col * 4.6, y = 1.1 + row * 0.75; card(s, x, y, 4.4, 0.62, MIST); s.addShape(pres.shapes.OVAL, { x: x + 0.12, y: y + 0.13, w: 0.36, h: 0.36, fill: { color: TEAL }, line: { type: "none" } }); T(s, String(i + 1), { x: x + 0.12, y: y + 0.13, w: 0.36, h: 0.36, fontSize: 12, bold: true, color: WHITE, align: "center", valign: "middle" }); T(s, t, { x: x + 0.6, y, w: 2.6, h: 0.62, fontSize: 11.5, valign: "middle" }); T(s, st, { x: x + 3.2, y, w: 1.1, h: 0.62, fontSize: 10, bold: true, color: st === "Built" ? GRN : AMB, valign: "middle", align: "right" }); });
  crit(s, "Criteria 1 and 6");
  s.addNotes(__DEMO__);
'''.replace("__DEMO__", json.dumps(N["demo"]))

new = pathlib.Path(__file__).with_name("recording_new_slides.js").read_text()
newparts = dict(re.findall(r"// @@(\w+)\n(.*?)(?=// @@|\Z)", new, flags=re.S))
for k in newparts:
    newparts[k] = newparts[k].replace("__NOTES__", json.dumps(N[k]))

crit_tags = {"problem": "Criterion 4 · Industry constraint", "solution": "Criterion 1 · Innovativeness", "twostage": "Criterion 1 · Innovativeness",
             "stake": "Criterion 6 · Benefit to the customer", "roi": "Criterion 5 · Business opportunity"}
def tagged(k):
    b = blk[k]
    i = b.rfind("s.addNotes(")
    return b[:i] + 'crit(s, "%s");\n  ' % crit_tags[k] + b[i:]

# ---- appendix edits (v3.2 app)
rep("techall", '["Reminder draft", "template, no AI call"]', '["Drafts and call brief", "template, or Claude API (masked)"]')
rep("techall", "No API layer and no database in the prototype: the app reads pre-computed files.", "No database in the prototype: the app reads pre-computed files. Its only outside call is the optional Claude API, with masked fields.")
rep("techall", "show logistic-regression reasons and fill a reminder template.", "show logistic-regression reasons, and write reminder drafts and call briefs, from a template or through the Claude API using masked fields only.")
rep("predact", "Action (chase, review, monitor) and a reminder draft from a template", "Action (chase, review, monitor), a reminder draft or call brief, from a template or AI")
rep("appx", '"pytest: 281 tests"', '"Anthropic Claude API (Haiku) for drafts and call briefs, masked fields only", "pytest: 410 tests"')
blk["divB"] = '  divider("1", "Appendix 1: the application", "Pages, dashboard, invoice detail and the Actions page.", "B Application");'
blk["techall"] = blk["techall"].replace('divider("C", "Technical implementation"', 'divider("2", "Appendix 2: technical build"')
blk["divD"] = '  divider("3", "Appendix 3: enterprise rollout", "How a client could adopt it. Everything here is proposed unless marked as built.", "D Enterprise");'
blk["appx"] = blk["appx"].replace('pres.addSection({ title: "Appendix" });', 'divider("4", "Appendix 4: evidence and ROI", "Screens, sample ROI inputs and the technology actually used.", "Appendix");')
for a, b in [("Appendix A: evidence screens from the app", "Evidence screens from the app"), ("Appendix C: ROI calculator, illustrative sample inputs", "ROI calculator, illustrative sample inputs"), ("Appendix B: technology, files and open gaps", "Technology, files and open gaps")]:
    rep("appx", a, b)

crit_fn = '''  const crit = (s, text) => { const w = text.length * 0.062 + 0.3; s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.85 - w, y: 5.24, w, h: 0.26, rectRadius: 0.13, fill: { color: NAVY }, line: { type: "none" }, objectName: "criterion" }); T(s, text, { x: 8.85 - w, y: 5.24, w, h: 0.26, fontSize: 9, bold: true, color: WHITE, align: "center", valign: "middle" }); };
'''
body = [header, crit_fn, '  pres.addSection({ title: "Main story" });', blk["title"], tagged("problem"), tagged("solution"), newparts["whatsnew"], tagged("twostage"), demo,
        tagged("stake"), newparts["benefits"], newparts["trends"], newparts["compete"], newparts["market"], tagged("roi"), newparts["reuse"], blk["close"],
        blk["divB"], blk["overview"], blk["dash"], blk["invdet"], blk["predact"], blk["actions"], blk["techall"], blk["divD"], blk["cur"], blk["client"],
        blk["integ"], blk["deploy"], blk["sec"], blk["mlops"], blk["road"], blk["risks"], blk["appx"],
        tail.replace("/home/claude/deck/late_payment_full.pptx", "/home/claude/deck/late_payment_recording.pptx")]
pathlib.Path(__file__).with_name("recording.js").write_text("\n".join(body))
print("written")
