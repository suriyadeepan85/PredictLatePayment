"""Recording deck v2: 12 plain main slides plus 5 backup slides, built from full.js blocks and recording_v2_new_slides.js."""
import re, json, pathlib
here = pathlib.Path(__file__).parent
src = (here / "full.js").read_text().split("\n")
L = lambda a, b: "\n".join(src[a-1:b])
header = L(1, 65)
blk = dict(title=L(66, 81), problem=L(85, 98), solution=L(99, 110), stake=L(111, 126), twostage=L(159, 173),
           arch=L(200, 211), explain=L(273, 284), client=L(316, 331), roi=L(393, 404), risks=L(416, 422), close=L(423, 430), overview=L(130, 140), dash=L(141, 150), invdet=L(151, 158), predact=L(174, 181), actions=L(189, 196),
           data=L(212, 223), target=L(224, 236), features=L(237, 246), modeldev=L(247, 256), classif=L(257, 272), evalu=L(285, 296),
           cur=L(300, 315), integ=L(332, 348), deploy=L(349, 365), sec=L(366, 377), mlops=L(378, 392), road=L(405, 415), appx=L(433, 449))
tail = "\n".join(src[450:]).replace("late_payment_full.pptx", "late_payment_5min.pptx")
N = json.load(open(here / "recording_5min_notes.json"))
def rep(k, a, b):
    assert blk[k].count(a) == 1, (k, a); blk[k] = blk[k].replace(a, b)
def notes(k, text):
    new, c = re.subn(r's\.addNotes\(".*?"\);', lambda m: "s.addNotes(" + json.dumps(text) + ");", blk[k], count=1, flags=re.S)
    assert c == 1, k; blk[k] = new
for k in blk:
    blk[k] = re.sub(r'pres\.addSection\(\{ title: "(Opening|Close)" \}\);\n', "", blk[k])
    sec = "Main" if k in ("title", "problem", "solution", "twostage", "stake", "close") else "Backup"
    blk[k] = re.sub(r'"(Opening|A Business|B Application|C Technical|D Enterprise|Close|Appendix)"', '"%s"' % sec, blk[k])
for k in ("title", "twostage", "stake", "close"):
    notes(k, N[k])
rep("title", 'T(s, "Business problem · The application · Technical build · Enterprise implementation", { x: 0.6, y: 3.7, w: 5.6, h: 0.4, fontSize: 12, color: "9FB6C8" });\n', "")
rep("title", "November 2026", "December 2026")
rep("solution", "A ranked worklist, a suggested action and a reminder draft that a person approves", "A ranked worklist, a suggested action, and a reminder or call brief that a person approves")
rep("problem", "Disputes and missing POs found late", "Disputes and billing issues found late")
rep("stake", "Clears disputes and missing POs sooner", "Clears disputes and billing issues sooner")
rep("predact", "Suggested: the action word and a reminder draft filled from a template; the prototype makes no AI call to write it, and it limits drafts to five per session.", "Suggested: the action word and a reminder draft or call brief, from a template or written by the Claude API from masked fields, with code checks and a session limit.")
rep("close", "Working app: two checks, reasons, bands, exposure, drafts with human approval, evidence pages", "Working app: two checks, reasons, bands, reminder and call brief with human approval")
rep("arch", '["Reminder draft", "template, no AI call"]', '["Drafts and call brief", "template, or Claude API (masked)"]')
rep("arch", "No API layer and no database in the prototype: the app reads pre-computed files.", "No database in the prototype: the app reads pre-computed files. Its only outside call is the optional Claude API, with masked fields.")
rep("predact", "Action (chase, review, monitor) and a reminder draft from a template", "Action (chase, review, monitor), a reminder draft or call brief, from a template or AI")
rep("appx", '"pytest: 281 tests"', '"Anthropic Claude API (Haiku) for drafts and call briefs, masked fields only", "pytest: 410 tests"')
rep("appx", '"Key files: src/model/predict.py', '"Built with the help of AI coding tools; I reviewed and approved each step. The model was tested on invoices it had never seen, and the app is checked automatically by more than 400 tests.", "Key files: src/model/predict.py')
rep("mlops", "281 automated tests incl. leakage rules", "410 automated tests incl. leakage rules")
for a, b in [("Appendix A: evidence screens from the app", "Evidence screens from the app"), ("Appendix C: ROI calculator, illustrative sample inputs", "ROI calculator, illustrative sample inputs"), ("Appendix B: technology, files and open gaps", "Technology, files and open gaps")]:
    rep("appx", a, b)
rep("arch", "show logistic-regression reasons and fill a reminder template.", "show logistic-regression reasons, and write reminder drafts and call briefs, from a template or through the Claude API using masked fields only.")
new = (here / "recording_v2_new_slides.js").read_text()
parts = {k: v.replace("__NOTES__", json.dumps(N.get(k, ""))) for k, v in re.findall(r"// @@(\w+)\n(.*?)(?=// @@|\Z)", new, flags=re.S)}
backup = '''  pres.addSection({ title: "Backup" });
  s = pres.addSlide({ masterName: "DIVIDER", sectionTitle: "Backup" });
  s.addText("Backup slides", { placeholder: "title" });
  s.addText("For questions: the app pages, the technical build, enterprise rollout, ROI, risks and evidence.", { placeholder: "body" });'''
for k in ("problem", "solution"):
    blk[k] = re.sub(r'"Main"', '"Backup"', blk[k])
    blk[k] = re.sub(r's\.addNotes\(".*?"\);', 's.addNotes("Backup slide.");', blk[k], count=1, flags=re.S)
for k in ("benefits", "trends", "fits", "reuse"):
    parts[k] = parts[k].replace('"Main"', '"Backup"').replace('s.addNotes("");', 's.addNotes("Backup slide.");')
backup = backup.replace("architecture, how the reasons work, what changes for a real client, ROI, and risks.", "the problem in detail, benefits, trends, competitors, reuse, the app pages, the technical build, enterprise rollout, ROI, risks and evidence.")
body = [header, '  pres.addSection({ title: "Main" });', blk["title"], parts["story"], parts["diff"], blk["twostage"], blk["stake"], parts["value"], blk["close"],
        backup, parts["model"].replace('"Main"', '"Backup"'), blk["problem"], blk["solution"], parts["benefits"], parts["trends"], parts["fits"], parts["reuse"],
        blk["overview"], blk["dash"], blk["invdet"], blk["predact"], blk["actions"],
        blk["arch"], blk["data"], parts["datasets"], blk["target"], blk["features"], blk["modeldev"], blk["classif"], blk["explain"], blk["evalu"],
        blk["cur"], blk["client"], blk["integ"], blk["deploy"], blk["sec"], blk["mlops"], blk["roi"], parts["roiexample"], blk["road"], blk["risks"], blk["appx"], tail]
(here / "recording_5min.js").write_text("\n".join(body))
print("written")
