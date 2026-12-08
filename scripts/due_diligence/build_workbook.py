"""Builds data-fields-and-sources.xlsx from fields_data.py.

Usage: python build_workbook.py [output.xlsx]
The output has no cached formula values; recalculate it (LibreOffice) before reading it with tools that need them.
"""
import sys
from pathlib import Path
import fields_data as gen
from fields_data import A,D,LD,LS,G,H
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

LAB={"A":"API",A:"API",D:"Derived",LD:"LLM (document)",LS:"LLM (web search)",G:"Best effort"}
EXCL_GAP=("Beat or miss","Conference momentum","Analyst peak-sales","Borrow cost","13F short","Options depth","Analyst initiations","Options max pain","Tier-1 US analyst")
rows=[]
for (n,sec,field,p,sd,src,ph,note) in gen.R:
    if p==H or field.startswith("Five-day exit") or field.startswith(EXCL_GAP): continue
    c="Market" if field=="News flow tone" else gen.cat(n,field)
    sname={13:"Competition" if c=="Science" else "Strategy and M&A",17:"Advisory network (machine-sourced)",1:"News volume" if c=="Market" else sec,19:"Trading and sentiment"}.get(n,sec)
    rows.append((c,n,sname,field,LAB[p],LAB[sd] if sd else "",src,note,ph))
corder={"Science":0,"Fundamental":1,"Market":2}
rows.sort(key=lambda r:(corder[r[0]],r[1]))
assert len(rows)==129,len(rows)

F="Arial"; hfill=PatternFill("solid",fgColor="1F3864"); hfont=Font(name=F,bold=True,color="FFFFFF",size=10)
thin=Side(style="thin",color="BFBFBF"); border=Border(left=thin,right=thin,top=thin,bottom=thin)
srccol={"API":"C6EFCE","Derived":"DDEBF7","LLM (document)":"FFF2CC","LLM (web search)":"FCE4D6","Best effort":"E4DFEC"}
catcol={"Science":"E2EFDA","Fundamental":"DDEBF7","Market":"FFF2CC"}
def hdr(ws,r,n):
    for c in range(1,n+1):
        x=ws.cell(r,c); x.fill=hfill; x.font=hfont; x.alignment=Alignment(wrap_text=True,vertical="center"); x.border=border
def body(ws,r1,r2,n):
    for row in ws.iter_rows(min_row=r1,max_row=r2,max_col=n):
        for c in row:
            c.font=Font(name=F,size=10); c.border=border; c.alignment=Alignment(wrap_text=True,vertical="top")

wb=Workbook()
ws=wb.active; ws.title="README"
L=[("Due-diligence data points by category",Font(name=F,bold=True,size=14)),
("129 new data points in three categories: Science, Fundamental and Market (stock market only). Screener fields already stored are on the 'Existing (screener)' sheet. Nine fields with no free source and four dropped fields are on 'Not collected'. No scoring is involved.",None),
("",None),("Sheets",Font(name=F,bold=True)),
("Fields: the 129 new data points, one per row, with category, source and a Status column for tracking.",None),
("Existing (screener): what Finviz, SEC, FINRA and ClinicalTrials.gov collection already stores.",None),
("Not collected: fields not available on free sources, and fields dropped by decision.",None),
("Summary: live counts by category, source, phase and status.",None),
("",None),("Source types",Font(name=F,bold=True)),
("API: free structured API or bulk file. No LLM.",None),
("Derived: computed in code from data already held. No new fetch.",None),
("LLM (document): code fetches a known document; an LLM extracts the field into a fixed schema with quote and URL.",None),
("LLM (web search): an LLM searches the open web and returns a cited finding. Used only where no document or API exists.",None),
("Best effort: collected only when the company publishes it.",None),
("",None),("Phases",Font(name=F,bold=True)),
("A: free APIs and derived fields. B: document extraction with an LLM. C: web-research and judgment fields. ",None),
("",None),("Rules for every data point",Font(name=F,bold=True)),
("Stored with source, quote, retrieval time, method and confidence. 'Not found' is a valid value. Point-in-time and append-only; corrections are new versions.",None),
("Endpoints are from memory and not tested live. Least certain: openFDA CRL data, FINRA short interest access, SEC Form SHO.",None)]
for i,(t,f) in enumerate(L,1):
    c=ws.cell(i,1,t); c.font=f or Font(name=F,size=10); c.alignment=Alignment(wrap_text=True,vertical="top")
ws.column_dimensions["A"].width=120

wf=wb.create_sheet("Fields")
H1=["#","Category","Section #","Section","Data point","Primary source","Secondary source","Where from","Notes","Phase","Status"]
wf.append(H1)
for i,r in enumerate(rows,1):
    c,n,sec,field,p,sd,src,note,ph=r
    wf.append([i,c,n,sec,field,p,sd,src,note,ph,"Not started"])
last=len(rows)+1
hdr(wf,1,len(H1)); body(wf,2,last,len(H1))
for i,w in enumerate([5,13,9,30,52,17,17,56,36,7,13],1): wf.column_dimensions[get_column_letter(i)].width=w
for row in wf.iter_rows(min_row=2,max_row=last):
    row[1].fill=PatternFill("solid",fgColor=catcol[row[1].value])
    row[5].fill=PatternFill("solid",fgColor=srccol[row[5].value])
    if row[6].value in srccol: row[6].fill=PatternFill("solid",fgColor=srccol[row[6].value])
wf.freeze_panes="F2"; wf.auto_filter.ref=f"A1:K{last}"
dv=DataValidation(type="list",formula1='"Not started,In progress,Done,Blocked"',allow_blank=True)
wf.add_data_validation(dv); dv.add(f"K2:K{last}")

we=wb.create_sheet("Existing (screener)")
E=[("Science","Trial registrations","NCT ID, sponsor, phases, highest phase, status, study type, title, conditions, interventions","ClinicalTrials.gov"),
("Science","Trial dates","Primary completion date, completion date, last update posted","ClinicalTrials.gov"),
("Science","Version history","Each observed change to a study, stored by date","ClinicalTrials.gov snapshots"),
("Science","Catalyst signal","Next clinical event date and phase, overdue flag, active Phase 2 and Phase 3 counts, total studies, latest trial and status","Derived from the above"),
("Fundamental","Identity","Company name, sector, industry","Finviz"),
("Fundamental","Valuation","P/E, forward P/E, P/S, P/B, P/cash","Finviz"),
("Fundamental","Balance sheet and margins","Quick ratio, current ratio, long-term and total debt/equity, gross, operating and profit margin, ROA, ROE, cash per share","Finviz"),
("Fundamental","Earnings","EPS growth this and next year, next earnings date","Finviz"),
("Fundamental","Filings index","Accession, form, filed date, period end, amendment flag","SEC EDGAR"),
("Fundamental","Financial facts","Tag, value, unit, period, form, fiscal period, filed date (cash, operating cash flow, R&D and others)","SEC XBRL"),
("Fundamental","Runway","Cash, operating cash flow, operating, trial and total monthly burn, runway months, last financing date","Calculated from SEC data"),
("Market","Price and size","Price, market cap, shares outstanding, float, average volume, relative volume","Finviz"),
("Market","Performance","Week, month, quarter, half-year, year-to-date and year","Finviz"),
("Market","Volatility and technicals","Weekly and monthly volatility, beta, ATR, 20/50/200-day moving averages, 52-week high and low, RSI","Finviz"),
("Market","Ownership","Institutional ownership, institutional transactions, insider ownership, insider transactions","Finviz"),
("Market","Short interest","Short % of float, short ratio (days to cover)","Finviz"),
("Market","Daily short volume","Short volume, short-exempt volume, total volume, market, by date","FINRA"),
("Market","Insider transactions","Owner, officer or director role, date, transaction code, shares, price, dollars, acquired or disposed, 10b5-1 flag","SEC Form 4")]
we.append(["Category","Group","Fields","Source"])
for r in E: we.append(list(r))
hdr(we,1,4); body(we,2,len(E)+1,4)
for i,w in enumerate([14,28,100,28],1): we.column_dimensions[get_column_letter(i)].width=w
for row in we.iter_rows(min_row=2,max_row=len(E)+1): row[0].fill=PatternFill("solid",fgColor=catcol[row[0].value])
we.freeze_panes="A2"

wn=wb.create_sheet("Not collected")
wn.append(["Not available on free sources (9)"]); wn["A1"].font=Font(name=F,bold=True,size=12)
wn.append(["Data point","Category","Why","If the budget changes"])
NA=[("Beat or miss, and its size","Fundamental","Needs earnings consensus estimates","Paid estimates feed"),
("Analyst peak-sales estimates","Fundamental","Mostly paywalled","Paid research data"),
("Conference momentum (investor demand)","Science","No clean source","None identified"),
("Analyst initiations, rating changes, price targets, consensus, coverage count","Market","No reliable free source","Paid analyst feed"),
("Tier-1 US analyst presence","Market","Depends on the analyst data","Same paid feed"),
("Options depth, flow, put/call, open interest, implied volatility","Market","Free options sources are fragile","Paid options data"),
("Options max pain","Market","Depends on the options chain","Same paid feed"),
("Borrow cost","Market","No free source; IBKR shortable-stock file may give a partial proxy (to be verified)","Paid short-data vendor"),
("13F short disclosures","Market","13F filings do not report shorts; SEC Form SHO data is new (to be verified)","Check availability")]
for r in NA: wn.append(list(r))
hdr(wn,2,4); body(wn,3,2+len(NA),4)
r0=3+len(NA)+1
wn.cell(r0,1,"Dropped by decision (4)").font=Font(name=F,bold=True,size=12)
wn.cell(r0+1,1,"Data point"); wn.cell(r0+1,2,"Reason")
DR=[("KOL quality and views, proprietary signal","The tool is read-only and the team stores no notes"),
("Five-day exit test, position capacity","Needs fund size; only stock-side liquidity inputs are stored"),
("Peak penetration, peak sales, TAM","Inputs only; no estimate is calculated at this stage"),
("Scores, rankings, red flags","Out of scope; the later analysis layer reads this data")]
for i,r in enumerate(DR): wn.cell(r0+2+i,1,r[0]); wn.cell(r0+2+i,2,r[1])
hdr(wn,r0+1,2); body(wn,r0+2,r0+1+len(DR),2)
for i,w in enumerate([62,14,64,26],1): wn.column_dimensions[get_column_letter(i)].width=w
wn.cell(r0+2+len(DR)+1,1,"Note: the earnings call transcript is best effort (only where the company posts one); tone shifts and call Q&A sentiment depend on it.").font=Font(name=F,size=10,italic=True)

sm=wb.create_sheet("Summary")
sm["A1"]="Summary (live formulas over the Fields sheet)"; sm["A1"].font=Font(name=F,bold=True,size=14)
srcs=["API","Derived","LLM (document)","LLM (web search)","Best effort"]
sm.append([]); sm.append(["Category","Total"]+srcs)
for c in ["Science","Fundamental","Market"]:
    r=sm.max_row+1
    sm.append([c,f'=COUNTIF(Fields!$B$2:$B${last},A{r})']+[f'=COUNTIFS(Fields!$B$2:$B${last},$A{r},Fields!$F$2:$F${last},{get_column_letter(3+i)}$3)' for i in range(5)])
t=sm.max_row+1
sm.append(["Total"]+[f"=SUM({get_column_letter(c)}4:{get_column_letter(c)}{t-1})" for c in range(2,8)])
sm.append([]); sm.append(["Phase","Count"]); ph=sm.max_row
for p in "ABC":
    r=sm.max_row+1; sm.append([p,f'=COUNTIF(Fields!$J$2:$J${last},A{r})'])
sm.append([]); sm.append(["Status","Count"]); st=sm.max_row
for s_ in ["Not started","In progress","Done","Blocked"]:
    r=sm.max_row+1; sm.append([s_,f'=COUNTIF(Fields!$K$2:$K${last},A{r})'])
sm.append([]); sm.append(["Section #","Section","Data points"]); sc=sm.max_row
seen=[]
for r in rows:
    k=(r[1],r[2])
    if k not in seen: seen.append(k)
for n,name in seen:
    rr=sm.max_row+1
    sm.append([n,name,f'=COUNTIFS(Fields!$C$2:$C${last},A{rr},Fields!$D$2:$D${last},B{rr})'])
for row in sm.iter_rows(min_row=3,max_row=sm.max_row):
    for c in row:
        if c.value is not None: c.font=Font(name=F,size=10); c.border=border
for rr in (3,ph,st,sc):
    for c in sm[rr]:
        if c.value is not None: c.fill=hfill; c.font=hfont
for c in sm[t]: c.font=Font(name=F,size=10,bold=True)
sm.column_dimensions["A"].width=16; sm.column_dimensions["B"].width=34
for col in "CDEFG": sm.column_dimensions[col].width=17
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/"docs"/"due-diligence"/"data-fields-and-sources.xlsx"
wb.save(OUT)
print("rows",len(rows))
