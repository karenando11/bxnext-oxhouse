"""Raw field definitions for the due-diligence workbook (one tuple per field).

Tuple: (section no, section, field, primary source, secondary source, where from, phase, note).
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

A="API"; D="DERIVED"; LD="LLM-DOC"; LS="LLM-SEARCH"; G="GAP"; H="HUMAN"
# (section no, section, field, primary, secondary, source/endpoint, phase, notes)
R=[]
def s(n,name,rows):
    for r in rows: R.append((n,name)+r)

s(1,"Company news and events",[
("8-K list: item codes, filed date, accepted time, exhibits",A,"","EDGAR submissions API","A","Extends existing SecFiling index"),
("Press releases",A,LD,"8-K Ex. 99.1; company IR RSS feed","A",""),
("News headlines, dates, URLs",A,"","GDELT DOC API (free); Google News RSS","A",""),
("Summary and tag of each event",LD,"","Fetched 8-K / PR text","B","Cited summary, no grading"),
("News volume: 7-day and 30-day article counts",A,D,"GDELT, counted in code","A","Also feeds section 19"),
])
s(2,"Earnings and disclosure behavior",[
("Earnings release: revenue, EPS, cash, R&D",LD,"","8-K Item 2.02 + Ex. 99.1","B",""),
("Guidance changes",LD,"","Compare consecutive releases","B",""),
("Beat or miss, and its size",G,LS,"Needs consensus; fallback: consensus quoted in news, or unofficial yfinance","C","Needs paid estimates for reliability"),
("Earnings call transcript",G,LS,"IR page webcast/transcript","C","Many small caps post audio only"),
("Tone shifts on the call",LD,"","Transcript (where one exists)","C","Depends on transcript"),
("Pre-announcements",D,"","8-Ks with Item 2.02 / 7.01 outside normal earnings window","A",""),
("Delayed reports",A,D,"EDGAR NT 10-K / NT 10-Q forms; filing date vs deadline","A",""),
("Friday 4:01pm 8-Ks",A,D,"EDGAR acceptanceDateTime, flagged in code","A",""),
("Longer quiet periods",D,"","Gaps between PRs and 8-Ks","A",""),
])
s(3,"Company-published materials",[
("Investor decks",LD,A,"IR page fetch; 8-K Ex. 99 / Item 7.01","B",""),
("Investor-relations and events page contents",LD,"","IR page fetch","B",""),
("Presentation dates",LD,A,"Events page; 8-K Item 7.01","B",""),
("Pipeline page",LD,"","Company website","B",""),
])
s(4,"Pipeline and milestones",[
("Pipeline by asset, indication, phase",LD,A,"10-K Business, deck, pipeline page; cross-check CT.gov","B","Core table that other fields derive from"),
("Indication breadth (count)",D,"","Count from pipeline table","B",""),
("Upcoming catalysts and readout timing, as company states",LD,"","Latest PR, 10-Q, deck","B",""),
("Milestone proximity",D,"","Next stated milestone date vs today","B",""),
("Milestone clarity (FDA meetings and feedback)",LD,"","10-K, PRs","B",""),
("Binary event risk: readout inside runway window",D,"","Readout date vs existing runway","B",""),
("Binary event risk: futility gate, going-concern",LD,"","10-K / 10-Q / PRs","B",""),
])
s(5,"Clinical trials (extends collector)",[
("Enrollment: target, actual, type",A,"","ClinicalTrials.gov v2 API","A",""),
("Start date",A,"","ClinicalTrials.gov v2 API","A",""),
("Primary and secondary endpoints",A,"","ClinicalTrials.gov v2 API","A",""),
("Design: randomized, masking, arms",A,"","ClinicalTrials.gov v2 API","A","Feeds study design quality"),
("Trial sites by country",A,"","ClinicalTrials.gov v2 API (locations)","A",""),
("Results posted, and date",A,"","ClinicalTrials.gov v2 API","A",""),
("Terminated / withdrawn / suspended, with reason",A,"","ClinicalTrials.gov v2 API","A",""),
("History of changes: status, dates, enrollment, site count",A,"","CT.gov history + stored CtStudyVersion snapshots","A","Snapshots already stored"),
("Readout slippage",D,"","From version history","A",""),
("Enrollment speed (patients per month)",D,"","Start date + enrollment history","A",""),
("Finished below enrollment target",D,"","Target vs actual","A",""),
("Delay between completion and results posting",D,"","Completion date vs results date","A",""),
])
s(6,"Science and data quality",[
("Mechanism of action",LD,"","10-K, deck","B",""),
("Mechanistic differentiation",LS,"","Cited web research","C","Cited summary, not a grade"),
("Known failure risk of the mechanism",LS,"A","Web research; CT.gov terminated trials on same target","C",""),
("Preclinical data",LD,"","10-K, deck, PRs","B",""),
("Translational evidence (human, animal, biomarker)",LD,"","10-K, deck, PRs","B",""),
("Headline efficacy and safety data",LD,"","PRs, abstracts","B",""),
("Study design quality (RCT vs single-arm, phase)",D,"","CT.gov design fields","A",""),
("Response magnitude and interim flag",LD,"","PRs, abstracts","B",""),
("Reproducibility (number of consistent studies)",A,LD,"PubMed for study list; LLM for consistency","C",""),
("Peer-reviewed publications",A,"","PubMed E-utilities; Europe PMC","A",""),
("Conference presentations and posters",LS,"","Abstract sites, company PRs (ASCO, ASH, AACR, AAO, ARVO)","C",""),
("Conference momentum (investor demand)",G,LS,"No clean source","C","Best effort only"),
])
s(7,"FDA and regulatory",[
("PDUFA action dates",LD,LS,"PRs, 8-Ks, 10-K (no official feed)","B",""),
("AdCom dates",A,"","Federal Register API; FDA AdCom calendar","A",""),
("Complete Response Letters",A,LD,"FDA published CRL data (openFDA, verify); 8-K","B","Verify openFDA CRL availability"),
("Designation: Orphan",A,"","FDA Orphan Drug Designations database","A",""),
("Designation: Breakthrough, Fast Track, RMAT",LD,"","10-K, PRs (no public per-drug list)","B",""),
("Priority Review",LD,A,"PRs; Drugs@FDA for approved drugs","B",""),
("Accelerated Approval",LD,A,"PRs; Drugs@FDA for approved drugs","B",""),
("Regulatory strategy",LD,"","10-K, PRs","B",""),
("Registrational clarity and pathway (Type B, BLA path)",LD,"","10-K, PRs","B",""),
("Regulatory history: holds, FDA tone",LD,"","8-Ks, 10-K","B",""),
("FDA inspection and warning-letter history",A,"","FDA Warning Letters and inspection datasets (data.fda.gov)","A","Match to sponsor and contract manufacturers"),
])
s(8,"IP and litigation",[
("Patent counts, families, expiry dates",A,"","USPTO PatentSearch API (free key)","A",""),
("Patent breadth narrative",LD,"","10-K IP section","B",""),
("Freedom to operate, blocking IP",LD,LS,"10-K risk factors","B",""),
("Exclusivity window (years after approval)",A,LD,"Orange Book / Purple Book; else 10-K","B","Years after approval is derived"),
("IP challenge risk: IPR proceedings",A,"","USPTO PTAB API","A",""),
("Active litigation",A,LD,"CourtListener; 10-K legal proceedings","B",""),
])
s(9,"Financials and SEC filings (beyond existing)",[
("Going-concern warning",LD,"","10-K / 10-Q text","B",""),
("Debt covenants",LD,"","Debt notes","B",""),
("Burn trajectory (declining, stable, increasing, accelerating)",D,"","Successive quarterly burn","A","Burn already computed"),
("Warrants and convertibles outstanding",A,LD,"XBRL tags (partial); notes","B",""),
("S-3 shelf: existence, date",A,"","EDGAR form index","A",""),
("S-3 shelf size",LD,"","Shelf cover page","B",""),
])
s(10,"Financings and dilution",[
("Financings after last balance sheet (ATM, PIPE, 424B)",A,"","EDGAR 8-K Items 1.01 / 3.02, 424B, S-1","A",""),
("Amount, price, premium/discount, instrument, warrants",LD,"","Prospectus and PR (prospectus states last sale price)","B",""),
("ATM draws",LD,"","10-Q text","B",""),
("Lead investor",LD,"","PR; type via team-maintained list","B",""),
("Runway contribution (months added)",D,"","Proceeds / monthly burn","A",""),
("Float and dilution overhang",D,"","XBRL dei shares, Finviz float, warrants/converts","A",""),
])
s(11,"Management and board",[
("Key hires, departures, employment amendments",A,LD,"8-K Item 5.02","A",""),
("Proxy: board, officers, bios, committees",LD,"","DEF 14A","B",""),
("Prior drug approvals",LS,A,"Bios; cross-check Drugs@FDA","C",""),
("Milestone execution history",D,LD,"Past guided dates vs actual","B",""),
("Team stability (turnover counts)",D,"","5.02 filings","A",""),
("Board domain expertise",LD,"","Proxy bios","B",""),
("Governance facts (independence, chair/CEO split, classified board)",LD,"","Proxy","B",""),
("Director equity alignment",LD,A,"Proxy ownership table; add post-transaction holdings to Form 4 parse","B",""),
])
s(12,"Partnerships and licensing",[
("Partnership announcements",A,"","8-K Item 1.01, PRs","A",""),
("Partner, upfront, milestones, royalties",LD,"","PR, Ex. 10 contract","B",""),
("M&A signal (option to acquire)",LD,"","Contract terms","B",""),
])
s(13,"Strategy, M&A and competition",[
("Competitors by indication/mechanism and their phase",A,LD,"CT.gov, Drugs@FDA, DailyMed","B",""),
("Pipeline proximity (ahead or behind)",D,"","Competitor phase","B",""),
("M&A precedents",LS,H,"Web research into team-reviewed comps table","C",""),
("Buyers facing patent cliffs",A,LS,"Orange Book expiries of big-pharma products","C",""),
("Fit with large pharma pipelines",LS,"","Web research","C",""),
("Competitive differentiation",LS,"","Web research","C",""),
("Pull-through data",LS,"","Web research","C",""),
])
s(14,"Commercial operations",[
("Launch plans",LD,"","10-K, PRs","B",""),
("Sales team buildout",LD,LS,"10-K, careers page","B",""),
("Go-to-market timeline",LD,"","10-K, PRs","B",""),
])
s(15,"Health economics and payers",[
("Cost-effectiveness studies",A,LD,"PubMed","C",""),
("Number needed to screen",LS,"","Literature","C",""),
("NICU cost avoidance",LS,"","Literature","C",""),
("Payer coverage decisions",A,LS,"CMS Coverage Database; commercial payers by web","C",""),
("CPT code status",A,LS,"CMS fee-schedule files; AMA PLA status by web","C",""),
("Medicaid reimbursement",LS,"","State fee schedules","C",""),
("Commercial insurance reimbursement",LS,"","Payer policies","C",""),
("ICER assessments",LS,"","ICER website","C",""),
("Disease burden statistics",A,LS,"CDC WONDER, SEER, IHME GBD","C",""),
])
s(16,"Market size",[
("Disease prevalence and incidence",A,LS,"SEER, CDC, GBD, Orphanet","C",""),
("Treatable patient population",LS,D,"Web research; math in code","C",""),
("Net annual price per patient",A,LS,"Medicare Part B ASP and Part D spending files for comparables","C",""),
("Peak penetration, peak sales, TAM",D,"","Calculated from inputs; labeled as calculation","C",""),
("Company TAM and pricing guidance",LD,"","10-K, decks","B",""),
("Analyst peak-sales estimates",G,LS,"Mostly paywalled; public mentions only","C",""),
("Sales of comparable approved drugs",LD,A,"Competitor 10-Ks; Medicare spending","C",""),
])
s(17,"Expert and advisory network",[
("SAB members",LD,"","IR page","B",""),
("SAB and investigator publications",A,"","OpenAlex (free), PubMed","C",""),
("Trial investigators and engagement",A,"","CT.gov officials and locations","C",""),
("Investigator enthusiasm (site demand)",D,"","Site count, enrollment speed","A",""),
("Advisory credibility and indication coverage",D,LD,"Publication and trial data","C",""),
("KOL quality and views",H,"","Team calls; tool stores notes","D","Not machine-sourced"),
("Proprietary signal",H,"","Team input","D","Not machine-sourced"),
])
s(18,"Ownership, insiders, short positions",[
("13F holders and position changes by quarter",A,"","EDGAR 13F bulk data sets","A","Needs CUSIP to ticker map"),
("Smart-money classification",D,H,"Team-maintained list of biotech specialist funds","A",""),
("Insider buy size vs compensation",A,LD,"Proxy pay data (XBRL), else proxy text","B",""),
("Insider catalyst proximity",D,"","Form 4 dates vs catalyst dates","A",""),
("Bimonthly short interest and short trend",A,"","FINRA short interest","A","Same account as daily volume feed"),
("Borrow cost",G,"","Partial proxy: IBKR shortable-stock file (verify); else paid","C",""),
("Activist short reports",LS,"","News search","C",""),
("13F short disclosures",G,"","13F has no shorts; SEC Form SHO data is new (verify)","C",""),
("Squeeze and unwind mechanics",D,"","Short interest, float, days to cover","A",""),
("Convertible-note arbitrage",LD,D,"Convert terms; conversion price vs price","B",""),
])
s(19,"Trading, options, analysts, sentiment",[
("Five-day exit test, position capacity",D,"","Finviz volume and position size input","A","Needs target position size as a setting"),
("Price momentum vs XBI",A,"","Free daily price history (Stooq or similar)","A",""),
("Options depth, flow, put/call, open interest, IV",G,"","Cboe delayed-quotes JSON or yfinance (fragile); paid for reliability","C","Many small caps have no options"),
("Options max pain",D,"","From chain open interest","C",""),
("Analyst initiations, ratings, targets, consensus, coverage",G,LS,"FMP free tier, yfinance, or news/PR search","C",""),
("Tier-1 US analyst presence",D,"","Analyst list vs curated broker list","C",""),
("Bull and bear theses",LS,"","Web research","C",""),
("Earnings call Q&A sentiment",LD,"","Transcript (where one exists)","C",""),
("Social and forum discussion",A,LD,"StockTwits public stream, Reddit API","C",""),
("News flow tone",A,"","GDELT tone","A",""),
])



def fix(r):
    n,sec,field,p,sd,src,ph,note=r
    if field.startswith("Treatable patient"): return (n,sec,field,LS,"","Cited web research","C","Cited estimate")
    if field.startswith("M&A precedents"): return (n,sec,field,LS,"","Cited web research","C","")
    if field.startswith("Lead investor"): return (n,sec,field,p,sd,"PR text; investor type from the filing",ph,"")
    if field.startswith("Smart-money"): return (n,sec,field,LS,"","Top 13F holders classified as biotech specialist, generalist or other",ph,"")
    if field.startswith("Director equity"): return (n,sec,field,p,sd,"Proxy ownership table; Form 4 holdings",ph,"")
    return r
def cat(n,field):
    if n in (5,6,7,17): return "Science"
    if n in (18,19): return "Market"
    if n==1 and ("News volume" in field): return "Market"
    if n==13:
        if any(k in field for k in ("Competitors","Pipeline proximity","differentiation","Pull-through")): return "Science"
        return "Fundamental"
    return "Fundamental"
R=[fix(r) for r in R if not r[2].startswith('Peak penetration')]
