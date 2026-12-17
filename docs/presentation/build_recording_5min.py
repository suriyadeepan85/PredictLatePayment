"""Recording deck v2: 12 plain main slides plus 5 backup slides, built from full.js blocks and recording_v2_new_slides.js."""
import re, json, pathlib
here = pathlib.Path(__file__).parent
src = (here / "full.js").read_text().split("\n")
L = lambda a, b: "\n".join(src[a-1:b])
header = L(1, 65)
blk = dict(title=L(66, 81), problem=L(85, 98), solution=L(99, 110), stake=L(111, 126), twostage=L(159, 173),
           arch=L(200, 211), explain=L(273, 284), client=L(316, 331), roi=L(393, 404), risks=L(416, 422), close=L(423, 430))
tail = "\n".join(src[450:]).replace("late_payment_full.pptx", "late_payment_5min.pptx")
N = json.load(open(here / "recording_5min_notes.json"))
def rep(k, a, b):
    assert blk[k].count(a) == 1, (k, a); blk[k] = blk[k].replace(a, b)
def notes(k, text):
    new, c = re.subn(r's\.addNotes\(".*?"\);', lambda m: "s.addNotes(" + json.dumps(text) + ");", blk[k], count=1, flags=re.S)
    assert c == 1, k; blk[k] = new
for k in blk:
    blk[k] = re.sub(r'pres\.addSection\(\{ title: "(Opening|Close)" \}\);\n', "", blk[k])
    sec = "Backup" if k in ("arch", "explain", "client", "roi", "risks") else "Main"
    blk[k] = re.sub(r'"(Opening|A Business|B Application|C Technical|D Enterprise|Close)"', '"%s"' % sec, blk[k])
for k in ("title", "twostage", "stake", "close"):
    notes(k, N[k])
rep("title", 'T(s, "Business problem · The application · Technical build · Enterprise implementation", { x: 0.6, y: 3.7, w: 5.6, h: 0.4, fontSize: 12, color: "9FB6C8" });\n', "")
rep("title", "November 2026", "December 2026")
rep("solution", "A ranked worklist, a suggested action and a reminder draft that a person approves", "A ranked worklist, a suggested action, and a reminder or call brief that a person approves")
rep("close", "Working app: two checks, reasons, bands, exposure, drafts with human approval, evidence pages", "Working app: two checks, reasons, bands, reminder and call brief with human approval")
rep("arch", '["Reminder draft", "template, no AI call"]', '["Drafts and call brief", "template, or Claude API (masked)"]')
rep("arch", "No API layer and no database in the prototype: the app reads pre-computed files.", "No database in the prototype: the app reads pre-computed files. Its only outside call is the optional Claude API, with masked fields.")
rep("arch", "show logistic-regression reasons and fill a reminder template.", "show logistic-regression reasons, and write reminder drafts and call briefs, from a template or through the Claude API using masked fields only.")
new = (here / "recording_v2_new_slides.js").read_text()
parts = {k: v.replace("__NOTES__", json.dumps(N.get(k, ""))) for k, v in re.findall(r"// @@(\w+)\n(.*?)(?=// @@|\Z)", new, flags=re.S)}
backup = '''  pres.addSection({ title: "Backup" });
  s = pres.addSlide({ masterName: "DIVIDER", sectionTitle: "Backup" });
  s.addText("Backup slides", { placeholder: "title" });
  s.addText("For questions: architecture, how the reasons work, what changes for a real client, ROI, and risks.", { placeholder: "body" });'''
for k in ("problem", "solution"):
    blk[k] = re.sub(r'"Main"', '"Backup"', blk[k])
    blk[k] = re.sub(r's\.addNotes\(".*?"\);', 's.addNotes("Backup slide.");', blk[k], count=1, flags=re.S)
for k in ("benefits", "trends", "fits", "reuse"):
    parts[k] = parts[k].replace('"Main"', '"Backup"').replace('s.addNotes("");', 's.addNotes("Backup slide.");')
backup = backup.replace("architecture, how the reasons work, what changes for a real client, ROI, and risks.", "the problem in detail, benefits, trends, competitors, reuse, architecture, ROI and risks.")
body = [header, '  pres.addSection({ title: "Main" });', blk["title"], parts["story"], parts["diff"], blk["twostage"], blk["stake"], parts["value"], blk["close"],
        backup, blk["problem"], blk["solution"], parts["benefits"], parts["trends"], parts["fits"], parts["reuse"],
        blk["arch"], blk["explain"], blk["client"], blk["roi"], blk["risks"], tail]
(here / "recording_5min.js").write_text("\n".join(body))
print("written")
