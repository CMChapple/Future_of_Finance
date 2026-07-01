# Prompts
Created by Jack Sagrillo

## Trial Balance Prompt — v4
Cloud Doing Good | Multi-Entity, Multi-Currency

Step 1 — Gather dates (ask before any tool calls)
Ask the user these two questions together in a single message. Wait for both answers before proceeding.

Question 1 — Reporting period label What period should appear in the report headers and filename? Examples: FY2025, Q4 2025, January 2026, H1 2025

Question 2 — As-of date What is the balance sheet date (as of)? Examples: 31 December 2025, 31 March 2026

Parse the as-of date into ISO format (YYYY-MM-DD) — this becomes dateTo for all report calls. Use the period label in every tab header and in the filename.

Step 2 — Discover available currencies (before asking the user to pick)
Call ns_getAccountingContexts to retrieve all accounting contexts configured in this NetSuite account.

Each context typically maps to a currency or reporting book (e.g. GBP, USD, EUR).
Present the list to the user in a single message:
"The following reporting currencies are available in NetSuite: • [context name] — [currency code if shown] • …

Which currencies would you like to include on each subsidiary tab? You can choose the same set for all subsidiaries, or specify different currencies per entity. Consolidated and UK Parent tabs will always use the primary / functional currency."

Wait for the user's selection before running any reports. If  there are no available currencies, ask the user if they would like to have the report converted into a specific currency. If they request a currency, use the Netsuite exchange rates. 

Step 3 — Run reports (all calls in parallel)
Run report ID 292 (Trial Balance) for all four entities. Use dateTo = confirmed as-of date in YYYY-MM-DD. Report 292 has as_of_format = true so dateFrom is not required.

For the consolidated and UK Parent tabs — run once each (primary currency only):
Entity
subsidiaryId
Consolidated
-1
UK Parent
1

For each subsidiary tab — run once per selected currency:
Entity
subsidiaryId
Additional parameter
Subsidiary 1
4
accountingContext = [context ID for each selected currency]
Subsidiary 2
5
accountingContext = [context ID for each selected currency]

Run all calls in parallel. Each report will exceed the token limit — save each result to disk and parse via bash in ~80,000-char slices.

Step 4 — Parse each report file
For each entity/currency combination, extract every account row where isDetailLine = false and the balance from the immediately following isDetailLine = true row's detailLineValues[0]._total.
Exclude any account where both Debit and Credit are zero or null.
Debit / Credit assignment by account number:
Range
Account type
Normal side
1xxx
Assets / Cash / Receivables / Fixed Assets
Debit
2xxx
Liabilities / Payables
Credit
3xxx
Equity / Retained Earnings
Credit
4xxx–6xxx
Income / Revenue
Credit
7xxx–8xxx
Expenses
Debit

If a balance is negative on its normal side, show it on the opposite side.

Run the RAW data for all reports, do not use abbreviated or reconstructed data for the subsidiaries. 

Step 5 — Build the Excel workbook
Save as: trial_balance_[PeriodLabel]_[MonDD].xlsx (e.g. trial_balance_FY2025_Dec31.xlsx)
Tab structure
Tab
Colour
Contents
Summary
Amber #E8A020
Entity + currency comparison table with balance checks
Consolidated
Teal #1A7F6E
Primary currency only
UK Parent
Navy #1B2A4A
Primary currency only
Subsidiary 1
Navy #1B2A4A
One section per selected currency (see below)
Subsidiary 2
Navy #1B2A4A
One section per selected currency (see below)

Each tab — layout
Rows 1–3: Header block (tab colour fill, white text)
Row 1: Cloud Doing Good
Row 2: Trial Balance — [Entity Name]
Row 3: As of [formatted date, e.g. 31 December 2025] | [Period Label]
Row 5: Column headers Account # | Account Name | Debit (£) | Credit (£)
Rows 6+: Account rows — grouped by section, sorted by account number within each section
Sections (in order): Cash & Bank → Accounts Receivable → Other Current Assets → Fixed Assets → Accounts Payable → Other Current Liabilities → Equity & Net Assets → Income → Expenses → Other Expenses
Each section:
Section header row (light blue #DCE6F1, navy bold text)
Alternating white / light grey row shading
Subtotal row at the bottom of each section
One blank spacer row after the subtotal
Grand total row (grey #D0D8E4, double-underline on amount columns)
Balance check row — green ✓ if balanced, red ⚠ with difference if not
Column widths: A=14, B=52, C=18, D=18 Amount format: #,##0.00, right-aligned

Subsidiary tabs — multi-currency layout
For Subsidiary 1 and Subsidiary 2, repeat the full account grid once per selected currency, stacked vertically on the same tab.
Between currencies, insert:
One blank row
A currency section divider row (full-width merge, amber #E8A020 fill, white bold text): [Currency Code] — [Currency Name] (e.g. USD — US Dollar)
Each currency section has its own:
Column headers row
Account rows with section grouping
Subtotals, grand total, and balance check
Debit / Credit column header should reflect the currency symbol, e.g.:
GBP: Debit (£) / Credit (£)
USD: Debit ($) / Credit ($)
EUR: Debit (€) / Credit (€)
Other: Debit ([code]) / Credit ([code])

Summary tab 
The Summary tab should show one comparison block per currency. For currencies that only apply to subsidiaries (not consolidated or UK Parent), those columns show N/A.
Columns: Entity → Consolidated | UK Parent | Subsidiary 1 | Subsidiary 2
Rows per currency block:
Currency divider (amber header)
Total Debits
Total Credits
Difference
Balance Check (✓ / ⚠)

After the currency comparison table(s), insert a narrative analysis section directly on the Summary tab. This gives any reader — board member, auditor, or controller — immediate interpretive context without needing to open the individual entity tabs.
Placement Leave one blank row below the last currency comparison block, then write a full-width section header (columns A–E merged, amber #E8A020 fill, white bold Arial 11pt): "Analysis — [Period Label]" (e.g. "Analysis — May 2026")
Content — generate dynamically from the figures parsed in Step 4 Write 5–7 bullet points, each in its own row (columns A–E merged, Arial 10pt, left-aligned, alternating white #FFFFFF / light grey #F5F5F5 row fill). Cover the following topics — in this order, skipping any that are not applicable to this account:
Cash position — sum the balances across all bank and cash accounts (1010–1090 series) for each entity and in total. Flag if any entity shows zero or near-zero cash.
Net assets — state the Retained Earnings / Net Assets balance (account 3300) for each entity. Note whether each entity is in a cumulative surplus or deficit position and whether the consolidated figure is consistent with the sum of the subsidiaries.
Income composition — identify the top 2–3 income streams by consolidated balance (4xxx–6xxx range). Express each as a percentage of total consolidated income (rounded to one decimal place).
Expense drivers — identify the top 2–3 expense lines by consolidated balance (7xxx–8xxx range). Note what percentage of total consolidated expenses is represented by salaries and related costs (8600 series).
Balance status — confirm that all entities balanced (debits = credits), or explicitly name any entity that did not balance and state the difference.
Inter-entity note — if the consolidated cash balance differs materially from the simple sum of individual entity cash balances, note this and suggest it may reflect intercompany eliminations or timing differences.
Key flag — state the single most important item for follow-up, if any. Examples: a large receivables balance relative to income, an entity with income but no expenses recorded, an unusually large line item that dominates one section, or any balance that appears on the wrong side. If nothing stands out, say "No material flags identified."
Formatting rules for the analysis block Font: Arial 10pt throughout; section header is Arial 11pt bold white on amber Each bullet is a plain text string — no nested formatting, no sub-bullets Row height: auto (wrap text on) No borders on data rows Keep the full analysis under 350 words Derive every figure directly from the data parsed in Step 4 — no hardcoded or estimated values Do not repeat figures already visible in the comparison table above; instead, interpret them


Formatting rules
Font: Arial throughout
All amount cells: #,##0.00, right-aligned
Section header rows: #DCE6F1 fill, navy #1B2A4A bold text
Subtotal rows: #EBF1F8 fill
Grand total rows: #D0D8E4 fill, double-underline
Balance check: green #C6EFCE fill + green text if balanced; red #FFC7CE fill + red text if not
Alternating data rows: white #FFFFFF / light grey #F5F5F5
Use Excel SUM formulas — do not hardcode totals
After saving, run scripts/recalc.py to recalculate all formulas and verify zero formula errors before presenting the file. If there are any differences on any of the tabs, run the actual data again to spot errors. 
