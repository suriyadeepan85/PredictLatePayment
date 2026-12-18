// @@story
  s = content("Why we built this", "Main");
  bullets(s, ["For any billing business, getting paid on time is a top priority: it is the cash flow.", "Customers already get ample time to pay. Even so, some invoices end up late.", "Often there is a reason we could have seen earlier: a dispute, a billing question, or a concern that was never logged."], { x: 0.5, y: 1.2, w: 8.6, h: 2.3, fontSize: 17, paraSpaceAfter: 12 });
  T(s, "Our question: can we spot those invoices early and act before the due date, so the payment comes in on time?", { x: 0.5, y: 3.7, w: 8.8, h: 0.8, fontSize: 17, bold: true, color: TEAL });
  s.addNotes(__NOTES__);

// @@diff
  s = content("What's different", "Main");
  bullets(s, ["It checks each invoice twice: on the day it's created, and again 10 days before it's due.", "Where they exist, it also reads customer interaction notes, so a dispute or an untracked concern raises the risk before the payment is late.", "It explains every score in plain words, not just a number.", "Machine learning does the prediction. Generative AI only writes: a reminder email, or a call brief for the receivables team.", "A person approves everything. Nothing is sent automatically."], { x: 0.5, y: 1.15, w: 8.8, h: 3.8, fontSize: 17, paraSpaceAfter: 12 });
  s.addNotes(__NOTES__);

// @@benefits
  s = content("What it means for the client, and for us", "Main");
  T(s, "For the client", { x: 0.5, y: 1.05, w: 4.3, h: 0.4, fontSize: 16, bold: true, color: TEAL });
  bullets(s, ["Cash comes in earlier, and fewer policies get a cancellation notice", "The receivables team works the invoices that need it first", "Disputes and billing issues are sorted before the due date", "A steadier, more predictable cash flow"], { x: 0.5, y: 1.5, w: 4.3, h: 2.9, fontSize: 15, paraSpaceAfter: 10 });
  T(s, "For Cognizant", { x: 5.2, y: 1.05, w: 4.3, h: 0.4, fontSize: 16, bold: true, color: NAVY });
  bullets(s, ["A new AI service we can offer in billing accounts we already support", "A method and playbook, so the next team starts faster", "A working example of machine learning and generative AI used together, with controls"], { x: 5.2, y: 1.5, w: 4.3, h: 2.9, fontSize: 15, paraSpaceAfter: 10 });
  T(s, "The ranking is measured. The cash and cost effects need a pilot to measure.", { x: 0.5, y: 4.6, w: 9, h: 0.3, fontSize: 11, italic: true, color: SLATE });
  s.addNotes(__NOTES__);

// @@trends
  s = content("Where the industry is going", "Main");
  bullets(s, ["Finance teams are adopting AI assistants and agents. Gartner says 57% are implementing or planning agentic AI.", "Collections are moving from chasing late payments to predicting them.", "The expectation is controlled AI: it suggests, a person decides, and everything is logged."], { x: 0.5, y: 1.15, w: 8.8, h: 2.4, fontSize: 17, paraSpaceAfter: 14 });
  T(s, "This app follows all three, in a working prototype on public data.", { x: 0.5, y: 3.7, w: 9, h: 0.4, fontSize: 15, bold: true, color: TEAL });
  T(s, "Gartner figure as cited by Billtrust, 2026.", { x: 0.5, y: 4.8, w: 9, h: 0.25, fontSize: 9, color: SLATE });
  s.addNotes(__NOTES__);

// @@fits
  s = content("Where it fits", "Main");
  bullets(s, ["Large receivables platforms, such as HighRadius and Microsoft Dynamics 365, already predict late payments. They are full platforms, licensed and set up separately.", "This is a lighter layer beside the billing system the client already runs. It is built around insurance billing (insured or broker, cancellation notices) and uses customer interaction notes, where the client records them.", "What's hard to copy is the domain knowledge and the access to the client's data, in accounts where Cognizant already supports billing."], { x: 0.5, y: 1.1, w: 9, h: 2.9, fontSize: 15, paraSpaceAfter: 10 });
  card(s, 0.5, 4.05, 9.0, 0.75, MIST);
  T(s, [{ text: "Market: ", options: { bold: true, color: NAVY } }, { text: "we address one part of receivables automation: predicting and prioritizing collections. The overall market is about $5 billion, growing around 13% a year (Grand View Research)." }], { x: 0.7, y: 4.05, w: 8.6, h: 0.75, fontSize: 12.5, valign: "middle" });
  s.addNotes(__NOTES__);

// @@reuse
  s = content("Can other teams use it?", "Main");
  bullets(s, ["Yes, as a method: a playbook covering the data checklist, the two checks, testing on unseen invoices, safe use of AI, and the pilot steps.", "It needs invoice and payment data that any billing system has; notes are optional. So it is not tied to one system.", "The prototype is a working reference. Each team builds in its own tools and platform.", "It fits any team that bills by invoice: other insurers, utilities, telecom, distribution."], { x: 0.5, y: 1.15, w: 8.8, h: 3.6, fontSize: 17, paraSpaceAfter: 14 });
  s.addNotes(__NOTES__);

// @@value
  s = content("Value, and where it fits", "Main");
  [["For the client", ["Cash comes in earlier; fewer cancellation notices", "The receivables team focuses on the invoices that need it"], TEAL, 0.5, 1.05],
   ["For Cognizant", ["A new AI service in billing accounts we already support", "A method and playbook for the next team"], NAVY, 5.1, 1.05],
   ["Where it fits", ["Big platforms (HighRadius, Microsoft Dynamics) already predict late payments", "Ours is a lighter layer beside the client's billing system, built for insurance; notes optional"], AMB, 0.5, 3.0],
   ["Reuse", ["A method other teams can follow; not tied to one billing system", "Any team that bills by invoice"], GRN, 5.1, 3.0]].forEach(([h, items, col, x, y]) => {
    T(s, h, { x, y, w: 4.4, h: 0.35, fontSize: 15, bold: true, color: col });
    bullets(s, items, { x, y: y + 0.4, w: 4.3, h: 1.45, fontSize: 13, paraSpaceAfter: 6 });
  });
  T(s, "We address one part of receivables automation, a market of about $5 billion, growing around 13% a year (Grand View Research).", { x: 0.5, y: 4.85, w: 9, h: 0.3, fontSize: 10.5, italic: true, color: SLATE });
  s.addNotes(__NOTES__);
// @@model
  s = content("How the model works, in plain terms", "Main");
  T(s, "Learned once, ahead of time", { x: 0.5, y: 1.05, w: 4.3, h: 0.3, fontSize: 12, bold: true, color: SLATE, align: "center" });
  T(s, "Run every day", { x: 5.2, y: 1.05, w: 4.3, h: 0.3, fontSize: 12, bold: true, color: SLATE, align: "center" });
  box(s, 0.5, 1.45, 1.95, 1.15, "Past invoices", "Already paid, so we know which were late", "int");
  arr(s, 2.47, 2.025, 2.83, 2.025);
  box(s, 2.85, 1.45, 1.95, 1.15, "The model learns", "Which patterns usually come before a late payment", "key");
  arr(s, 4.82, 2.025, 5.18, 2.025);
  box(s, 5.2, 1.45, 1.95, 1.15, "Today's open invoices", "Not paid yet, outcome unknown", "int");
  arr(s, 7.17, 2.025, 7.53, 2.025);
  box(s, 7.55, 1.45, 1.95, 1.15, "For each invoice", "Chance of late payment, with the reasons", "navy");
  bullets(s, ["Patterns are things like how often this customer paid late before, their payment terms, and what the notes say.", "The model is not changed when it scores today's invoices; it only applies what it learned.", "We checked it on later invoices it had never seen. That is where the results come from."], { x: 0.5, y: 2.95, w: 9, h: 1.9, fontSize: 14, paraSpaceAfter: 9 });
  s.addNotes(__NOTES__);

// @@pilot
  s = content("Before investing: prove it in a pilot", "Main");
  bullets(s, [{"text": "Confirm the team's current workflow, and where invoices, payments and notes live", "options": {"bullet": {"type": "number"}}}, {"text": "Get access to a data science workspace inside the client's environment", "options": {"bullet": {"type": "number"}}}, {"text": "Build the dataset from the client's systems; extra analysis for their data fields", "options": {"bullet": {"type": "number"}}}, {"text": "Train on past invoices, then test on recent invoices the model has never seen", "options": {"bullet": {"type": "number"}}}, {"text": "Check it beats the team's current method, and whether the notes add value", "options": {"bullet": {"type": "number"}}}, {"text": "Run it with one team, measure cash and effort, re-run the ROI, then decide", "options": {"bullet": {"type": "number"}}}], { x: 0.5, y: 1.1, w: 9, h: 3.0, fontSize: 16, paraSpaceAfter: 10 });
  T(s, "Client data stays inside the client's environment and is not given to outside AI tools.", { x: 0.5, y: 4.1, w: 9, h: 0.35, fontSize: 14, color: INK });
  T(s, "Each step is a go or no-go, so little is spent until the client's own data shows it works.", { x: 0.5, y: 4.6, w: 9, h: 0.4, fontSize: 14, bold: true, color: TEAL });
  s.addNotes(__NOTES__);

// @@datasets
  s = content("The two datasets we used", "Backup");
  s.addTable([[{ text: "", options: { fill: { color: HEX.navy } } }, { text: "Invoice set", options: { bold: true, color: WHITE, fill: { color: HEX.navy } } }, { text: "IBM set", options: { bold: true, color: WHITE, fill: { color: HEX.teal } } }],
    [{ text: "Source", options: { bold: true } }, "Kaggle, public: payment date prediction for invoices", "IBM, public sample: accounts receivable payment histories"],
    [{ text: "Size", options: { bold: true } }, "50,000 business invoices", "2,466 invoices, 100 customers"],
    [{ text: "Used for", options: { bold: true } }, "Invoice-day check (payment history only); open invoices for the demo", "10-day check (history plus notes); the demo invoice"],
    [{ text: "Train and test", options: { bold: true } }, "Split by date at Oct 1, 2019; 12,526 test invoices", "Split by date at Jul 1, 2013; 320 test invoices"],
    [{ text: "Real or synthetic", options: { bold: true } }, "All real public data; no notes", "Invoices real; 2,319 notes synthetic, built around real dispute flags"],
    [{ text: "Main limit", options: { bold: true } }, "Not insurance data", "Small; the notes gain is an upper bound and not yet statistically reliable on the riskiest-20% measure"]],
    { x: 0.5, y: 1.05, w: 9.0, colW: [1.7, 3.65, 3.65], fontSize: 11, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.5, fontFace: "Calibri", valign: "middle" });
  T(s, "The 64% result comes from the invoice set, using payment history only.", { x: 0.5, y: 4.75, w: 9, h: 0.3, fontSize: 11, italic: true, color: SLATE });
  s.addNotes(__NOTES__);

// @@roiexample
  s = content("ROI calculation: worked example (sample inputs)", "Backup");
  T(s, "Sample inputs (replace with your figures): 10,000 notices a year · $50M premium on those notices · 8,000 accounts with a late payment", { x: 0.5, y: 1.0, w: 9, h: 0.4, fontSize: 11, bold: true, color: AMB });
  const rr = (l, a, b, c, bold) => [bold ? { text: l, options: { bold: true } } : l, ...[a, b, c].map(v => ({ text: v, options: { align: "right", bold: !!bold } }))];
  s.addTable([[{ text: "Result per year", options: { bold: true, color: WHITE, fill: { color: HEX.navy } } }, ...["Low", "Middle", "High"].map(h => ({ text: h, options: { bold: true, color: WHITE, fill: { color: HEX.navy }, align: "right" } }))],
    rr("Notices avoided", "400", "1,200", "2,100"), rr("Total benefit", "$69K", "$324K", "$915K"), rr("Extra follow-up effort", "$240K", "$117K", "$69K"),
    rr("Running cost", "$150K", "$100K", "$75K"), rr("Net benefit", "-$321K", "$107K", "$771K", true), rr("ROI", "-214%", "107%", "1,028%", true),
    rr("Break-even: early-contact success needed", "56%", "13%", "5%")],
    { x: 0.5, y: 1.5, w: 9.0, colW: [4.2, 1.6, 1.6, 1.6], fontSize: 12, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.38, fontFace: "Calibri", valign: "middle" });
  T(s, "Estimate only. Low and high are sensitivity cases; the real ROI comes from the pilot.", { x: 0.5, y: 4.75, w: 9, h: 0.3, fontSize: 11, italic: true, color: SLATE });
  s.addNotes(__NOTES__);
