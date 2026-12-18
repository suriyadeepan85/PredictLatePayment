// @@story
  s = content("Why we built this", "Main");
  bullets(s, ["For any billing business, getting paid on time is a top priority: it is the cash flow.", "Customers already get ample time to pay. Even so, some invoices end up late.", "Often there is a reason we could have seen earlier: a dispute, a billing question, a missing PO."], { x: 0.5, y: 1.2, w: 8.6, h: 2.3, fontSize: 17, paraSpaceAfter: 12 });
  T(s, "Our question: can we spot those invoices early and act before the due date, so the payment comes in on time?", { x: 0.5, y: 3.7, w: 8.8, h: 0.8, fontSize: 17, bold: true, color: TEAL });
  s.addNotes(__NOTES__);

// @@diff
  s = content("What's different", "Main");
  bullets(s, ["It checks each invoice twice: on the day it's created, and again 10 days before it's due.", "It reads the account notes, so a dispute or missing PO raises the risk before the payment is late.", "It explains every score in plain words, not just a number.", "Machine learning does the prediction. Generative AI only writes: a reminder email, or a call brief for the analyst.", "A person approves everything. Nothing is sent automatically."], { x: 0.5, y: 1.15, w: 8.8, h: 3.8, fontSize: 17, paraSpaceAfter: 12 });
  s.addNotes(__NOTES__);

// @@benefits
  s = content("What it means for the client, and for us", "Main");
  T(s, "For the client", { x: 0.5, y: 1.05, w: 4.3, h: 0.4, fontSize: 16, bold: true, color: TEAL });
  bullets(s, ["Cash comes in earlier, and fewer policies get a cancellation notice", "Analysts spend their time on the invoices that need it", "Disputes and missing POs are sorted before the due date", "A steadier, more predictable cash flow"], { x: 0.5, y: 1.5, w: 4.3, h: 2.9, fontSize: 15, paraSpaceAfter: 10 });
  T(s, "For Cognizant", { x: 5.2, y: 1.05, w: 4.3, h: 0.4, fontSize: 16, bold: true, color: NAVY });
  bullets(s, ["A new AI service we can offer in billing accounts we already support", "A reusable build, so the next team starts faster", "A working example of machine learning and generative AI used together, with controls"], { x: 5.2, y: 1.5, w: 4.3, h: 2.9, fontSize: 15, paraSpaceAfter: 10 });
  T(s, "The ranking is measured. The cash and cost effects need a pilot to measure.", { x: 0.5, y: 4.6, w: 9, h: 0.3, fontSize: 11, italic: true, color: SLATE });
  s.addNotes(__NOTES__);

// @@trends
  s = content("Where the industry is going", "Main");
  bullets(s, ["Finance teams are adopting AI assistants and agents. Gartner says 57% are implementing or planning agentic AI.", "Collections are moving from chasing late payments to predicting them.", "The expectation is controlled AI: it suggests, a person decides, and everything is logged."], { x: 0.5, y: 1.15, w: 8.8, h: 2.4, fontSize: 17, paraSpaceAfter: 14 });
  T(s, "This app follows all three, on a small scale.", { x: 0.5, y: 3.7, w: 9, h: 0.4, fontSize: 15, bold: true, color: TEAL });
  T(s, "Gartner figure as cited by Billtrust, 2026.", { x: 0.5, y: 4.8, w: 9, h: 0.25, fontSize: 9, color: SLATE });
  s.addNotes(__NOTES__);

// @@fits
  s = content("Where it fits", "Main");
  bullets(s, ["Large receivables platforms, such as HighRadius and Microsoft Dynamics 365, already predict late payments. They are full platforms, licensed and set up separately.", "This is a lighter layer beside the billing system the client already runs. It is built around insurance billing (insured or broker, cancellation notices) and uses the account notes.", "What's hard to copy is the domain knowledge and the access to the client's data, in accounts where Cognizant already supports billing."], { x: 0.5, y: 1.1, w: 9, h: 2.9, fontSize: 15, paraSpaceAfter: 10 });
  card(s, 0.5, 4.05, 9.0, 0.75, MIST);
  T(s, [{ text: "Market: ", options: { bold: true, color: NAVY } }, { text: "receivables automation is about a $5 billion market, growing around 13% a year (Grand View Research). Banking, financial services and insurance is its largest user group." }], { x: 0.7, y: 4.05, w: 8.6, h: 0.75, fontSize: 12.5, valign: "middle" });
  s.addNotes(__NOTES__);

// @@reuse
  s = content("Can other teams use it?", "Main");
  bullets(s, ["Yes. The app and the model are separate, and the settings (reason words, message templates, AI prompts, cut-offs) live in files.", "It already runs on two different public datasets.", "It works from invoice, payment and account-note data that any billing system has, so it is not tied to one system.", "For a new team: map their invoice fields, set their grace period, retrain on their history, and pilot with one group.", "It fits any team that bills by invoice: other insurers, utilities, telecom, distribution."], { x: 0.5, y: 1.15, w: 8.8, h: 3.6, fontSize: 17, paraSpaceAfter: 14 });
  s.addNotes(__NOTES__);
// @@value
  s = content("Value, and where it fits", "Main");
  [["For the client", ["Cash comes in earlier; fewer cancellation notices", "Analysts focus on the invoices that need it"], TEAL, 0.5, 1.05],
   ["For Cognizant", ["A new AI service in billing accounts we already support", "A reusable build for the next team"], NAVY, 5.1, 1.05],
   ["Where it fits", ["Big platforms (HighRadius, Microsoft Dynamics) already predict late payments", "Ours is a lighter layer beside the client's billing system, built for insurance, using the notes"], AMB, 0.5, 3.0],
   ["Reuse", ["Not tied to one billing system; already runs on two datasets", "Any team that bills by invoice"], GRN, 5.1, 3.0]].forEach(([h, items, col, x, y]) => {
    T(s, h, { x, y, w: 4.4, h: 0.35, fontSize: 15, bold: true, color: col });
    bullets(s, items, { x, y: y + 0.4, w: 4.3, h: 1.45, fontSize: 13, paraSpaceAfter: 6 });
  });
  T(s, "Receivables automation: about a $5 billion market, growing around 13% a year (Grand View Research).", { x: 0.5, y: 4.85, w: 9, h: 0.3, fontSize: 10.5, italic: true, color: SLATE });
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
  bullets(s, [{ text: "1.  Get access to a data science workspace inside the client's environment", options: {} }, { text: "2.  Build the dataset from the client's systems: invoices, payments and account notes", options: {} }, { text: "3.  Train on past invoices, then test on recent invoices the model has never seen", options: {} }, { text: "4.  Check it beats a simple rule, and that the notes really add value", options: {} }, { text: "5.  Run it with one collections team and measure cash and effort", options: {} }, { text: "6.  Re-run the ROI with the measured results, then decide", options: {} }], { x: 0.5, y: 1.1, w: 9, h: 3.3, fontSize: 16, paraSpaceAfter: 10 });
  T(s, "Each step is a go or no-go, so little is spent until the client's own data shows it works.", { x: 0.5, y: 4.5, w: 9, h: 0.4, fontSize: 14, bold: true, color: TEAL });
  s.addNotes(__NOTES__);
