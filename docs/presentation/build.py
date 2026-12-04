from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment
wb=Workbook(); ws=wb.active; ws.title="ROI"
F="Arial"; blue=Font(name=F,color="0000FF"); blk=Font(name=F); bold=Font(name=F,bold=True)
yel=PatternFill("solid",fgColor="FFFF00"); head=PatternFill("solid",fgColor="0B3C5D"); sub=PatternFill("solid",fgColor="EEF3F6")
thin=Side(style="thin",color="D5DEE5"); box=Border(top=thin,bottom=thin,left=thin,right=thin)
def H(r,t):
    ws.cell(r,1,t).font=Font(name=F,bold=True,color="FFFFFF")
    for c in range(1,6): ws.cell(r,c).fill=head
ws["A1"]="Late payment prediction: ROI estimate (whole book)"; ws["A1"].font=Font(name=F,bold=True,size=14)
ws["A2"]="Enter your 3 yearly figures in the yellow cells. Everything else is pre-filled and calculates automatically. Keep this file inside your company; do not share client figures outside approved systems."
ws["A2"].font=Font(name=F,italic=True,color="5C7A94"); ws["A2"].alignment=Alignment(wrap_text=True); ws.merge_cells("A2:E2"); ws.row_dimensions[2].height=30
H(4,"1. Your inputs (yearly, whole book)")
ins=[("Notices of cancellation sent (count)",10000,'#,##0'),("Total premium on those notices ($)",50000000,'$#,##0'),("Accounts with at least one late payment (count)",8000,'#,##0')]
for i,(l,v,fmt) in enumerate(ins):
    r=5+i; ws.cell(r,1,l).font=blk; c=ws.cell(r,2,v); c.font=blue; c.fill=yel; c.number_format=fmt; c.border=box
    ws.cell(r,3,"Example value: replace with your figure").font=Font(name=F,italic=True,color="888780")
H(9,"2. Assumptions (pre-filled; change only if you know better)")
for c,t in zip(range(1,6),["Assumption","Low","Middle","High","Source / note"]):
    x=ws.cell(10,c,t); x.font=Font(name=F,bold=True,color="FFFFFF") if False else bold; x.fill=sub
A=[("Share of late payments flagged early (recall)",.40,.60,.70,'0%',"Middle = prototype test on public B2B invoices; low and high are sensitivity cases, not measured"),
("Share of flags that are really late (precision)",.30,.46,.55,'0%',"Middle = prototype test; low and high are sensitivity cases"),
("Share of flagged cases where early contact prevents the notice",.10,.20,.30,'0%',"Assumption: measure in the pilot"),
("Handling cost per notice ($)",20,30,40,'$#,##0',"Assumption: printing, mailing, staff time; replace with billing operations figure"),
("Share of notices that end in a reinstatement",.40,.50,.60,'0%',"Assumption"),
("Cost per reinstatement ($)",50,75,100,'$#,##0',"Assumption: underwriting and processing time"),
("Days earlier the cash arrives when a notice is avoided",7,14,21,'0',"Assumption: about one biweekly payment run in the middle case"),
("Cost of capital (yearly)",.08,.08,.08,'0.0%',"Assumption: typical corporate rate"),
("Share of notice premium eventually written off",.02,.03,.05,'0.0%',"Assumption: replace with the client's bad-debt rate"),
("Agency fee on written-off premium",.25,.25,.25,'0%',"Assumption: typical third-party collection fee"),
("Extra collector hours per flagged account",.5,.25,.15,'0.00',"Assumption: low case = more effort"),
("Loaded collector cost per hour ($)",45,45,45,'$#,##0',"Assumption"),
("Yearly cost to run the solution ($)",150000,100000,75000,'$#,##0',"Assumption: pilot or production running cost; replace when known")]
for i,(l,lo,mi,hi,fmt,n) in enumerate(A):
    r=11+i; ws.cell(r,1,l).font=blk
    for c,v in zip((2,3,4),(lo,mi,hi)):
        x=ws.cell(r,c,v); x.font=blue; x.number_format=fmt; x.border=box
    ws.cell(r,5,n).font=Font(name=F,size=9,color="5C7A94"); ws.cell(r,5).alignment=Alignment(wrap_text=True)
# rows: r=11 recall,12 prec,13 s,14 c1,15 R,16 c2,17 d,18 k,19 w,20 f,21 h,22 c3,23 C
H(25,"3. Results")
for c,t in zip(range(1,5),["Result","Low","Middle","High"]):
    x=ws.cell(26,c,t); x.font=bold; x.fill=sub
outs=[("Notices avoided per year","=$B$5*{c}11*{c}13",'#,##0'),
("Admin savings ($)","={c}27*({c}14+{c}15*{c}16)",'$#,##0'),
("Value of collecting cash earlier ($)","=$B$6*{c}11*{c}13*{c}17/365*{c}18",'$#,##0'),
("Bad debt and agency fees avoided ($)","=$B$6*{c}11*{c}13*{c}19*(1+{c}20)",'$#,##0'),
("Total yearly benefit ($)","=SUM({c}28:{c}30)",'$#,##0'),
("Extra follow-up effort from flags ($)","=$B$7*{c}11/{c}12*{c}21*{c}22",'$#,##0'),
("Yearly running cost ($)","={c}23",'$#,##0'),
("Net yearly benefit ($)","={c}31-{c}32-{c}33",'$#,##0;($#,##0);-'),
("ROI (net benefit / running cost)",'=IF({c}33=0,"",{c}34/{c}33)','0%;(0%);-'),
("Break-even: early-contact success needed",'=IFERROR(({c}23+{c}32)/($B$5*{c}11*({c}14+{c}15*{c}16)+$B$6*{c}11*({c}17/365*{c}18+{c}19*(1+{c}20))),"")','0.0%')]
for i,(l,f,fmt) in enumerate(outs):
    r=27+i; ws.cell(r,1,l).font=bold if r in (31,34,35,36) else blk
    for c in "BCD":
        x=ws[f"{c}{r}"]; x.value=f.format(c=c); x.number_format=fmt; x.border=box; x.font=Font(name=F,bold=r in (34,35,36))
ws["A38"]="How to read it: ROI above 0% means the solution pays for itself. If the break-even rate is well below the assumed success rate, the case is robust even with cautious assumptions."
ws["A38"].font=Font(name=F,italic=True,color="5C7A94"); ws.merge_cells("A38:E38"); ws["A38"].alignment=Alignment(wrap_text=True); ws.row_dimensions[38].height=30
ws["A39"]="Accuracy figures come from a test on public business invoices, not insurance data; they are a planning assumption and will be re-measured on the client's own data before go-live."
ws["A39"].font=Font(name=F,italic=True,color="5C7A94"); ws.merge_cells("A39:E39"); ws["A39"].alignment=Alignment(wrap_text=True); ws.row_dimensions[39].height=30
ws.column_dimensions["A"].width=60; 
for c in "BCD": ws.column_dimensions[c].width=16
ws.column_dimensions["E"].width=60
ws.freeze_panes="B5"
n=wb.create_sheet("Notes")
notes=["How to use","1. On the ROI sheet, type your three yearly figures into the yellow cells (whole book, same year).","2. Read the results for the low, middle and high cases. Change a blue assumption only if you have a better figure.","",
"Formulas in words","Notices avoided = notices x recall x early-contact success","Admin savings = notices avoided x (cost per notice + reinstatement share x cost per reinstatement)","Cash value = premium x recall x success x days earlier / 365 x cost of capital","Bad debt avoided = premium x recall x success x write-off share x (1 + agency fee)","Extra effort = late-payment accounts x recall / precision x hours per flagged account x hourly cost","ROI = (total benefit - extra effort - running cost) / running cost","Break-even success = (running cost + extra effort) / (benefit per unit of success)","",
"Caveats","Recall 60% and precision 46% are from the prototype's test on public business-to-business invoices; low and high are sensitivity cases.","If collectors already chase customers who were late before, part of this benefit already exists; the model's measured edge over that rule was about 31% more late invoices reached with the same effort.","Blue cells are assumptions to replace with client figures in the pilot.","Confidential: client figures stay inside approved company systems."]
for i,t in enumerate(notes):
    c=n.cell(i+1,1,t); c.font=Font(name=F,bold=t in ("How to use","Formulas in words","Caveats"))
n.column_dimensions["A"].width=120
wb.save("ROI_estimate_late_payment.xlsx")
