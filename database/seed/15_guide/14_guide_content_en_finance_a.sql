-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Admin "Finance" screens, part A
--         (Overview, Years & Scopes, Funds, Annual Budget, Approval Rules, Annual Audit, Sinking Fund Dues)
-- File: 14_guide_content_en_finance_a.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read from frontend/admin.html (tabs finOverview, finStructure, finFunds, finBudget,
-- finRules, finAudit, finSinking and the Finance year bar), frontend/assets/js/finance.js, finance-funds.js, finance-budget.js,
-- finance-audit.js, finance-rules.js, finance-sinking.js, finance-closing.js, nss-config.js, and api/routers/finance*.py and
-- api/services/finance*.py on 2026-12-05.
-- Permission column: the Finance permissions (FINANCE_VIEW and others) are not in 00_bootstrap/01_permission_master.sql, which the
-- shape test reads, so every topic here names no permission (NULL = shown to every admin). Each summary says who really sees the
-- screen. See the writer's report: this should be changed to FINANCE_VIEW once the permission is known to the guide.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('ADMIN_FIN_OVERVIEW_TOUR', 'ADMIN', 'Finance', 'Finance Overview section by section',
     $t$What the Finance Overview page shows. Only an administrator who holds a Finance permission sees the Finance menu.$t$,
     'FINANCE_VIEW', 'en', 900),
    ('ADMIN_FIN_YEARBAR', 'ADMIN', 'Finance', 'The financial year bar at the top of every Finance section',
     $t$What the bar says about the year being worked and what each year status means.$t$,
     'FINANCE_VIEW', 'en', 901),

    ('ADMIN_FIN_YEARS_TOUR', 'ADMIN', 'Finance', 'Finance Years & Scopes section by section',
     $t$Every card, column and button on Years & Scopes: financial years, closing the year Sangha by Sangha, financial scopes and the funds inside a scope.$t$,
     'FINANCE_VIEW', 'en', 910),
    ('ADMIN_FIN_YEARS_CREATE', 'ADMIN', 'Finance', 'Creating a financial year',
     $t$Add the next financial year. Only an NSS-wide administrator who may approve in Finance can do this.$t$,
     'FINANCE_VIEW', 'en', 911),
    ('ADMIN_FIN_YEARS_STATUS', 'ADMIN', 'Finance', 'Opening, starting to close and closing a financial year',
     $t$Move a year through Planned, Open, Closing and Closed.$t$,
     'FINANCE_VIEW', 'en', 912),
    ('ADMIN_FIN_YEARS_CLOSING', 'ADMIN', 'Finance', 'Closing the year Sakha by Sakha and for the Kendra',
     $t$Each Sakha and the Kendra closes its own books for the year before the year itself can close.$t$,
     'FINANCE_VIEW', 'en', 913),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 'ADMIN', 'Finance', 'Creating a financial scope',
     $t$A scope is a financial context of a Sangha, such as its regular finance or a festival. Only a finance administrator can create one.$t$,
     'FINANCE_VIEW', 'en', 914),
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 'ADMIN', 'Finance', 'Renaming, activating and closing a financial scope',
     $t$Open a scope and change its name or its status.$t$,
     'FINANCE_VIEW', 'en', 915),
    ('ADMIN_FIN_YEARS_FUND_NEW', 'ADMIN', 'Finance', 'Creating a fund from inside a scope',
     $t$Add a fund to the scope you have open. The same form is used on the Funds page.$t$,
     'FINANCE_VIEW', 'en', 916),

    ('ADMIN_FIN_FUNDS_TOUR', 'ADMIN', 'Finance', 'Finance Funds section by section',
     $t$Every filter, tile, column and button on the Funds page.$t$,
     'FINANCE_VIEW', 'en', 920),
    ('ADMIN_FIN_FUNDS_NEW', 'ADMIN', 'Finance', 'Creating a fund',
     $t$Add a fund to a scope. Only a finance administrator can do this.$t$,
     'FINANCE_VIEW', 'en', 921),
    ('ADMIN_FIN_FUNDS_EDIT', 'ADMIN', 'Finance', 'Changing a fund''s name or purpose',
     $t$Edit a fund that is not Inactive.$t$,
     'FINANCE_VIEW', 'en', 922),
    ('ADMIN_FIN_FUNDS_STATUS', 'ADMIN', 'Finance', 'Activating and deactivating a fund',
     $t$Move a fund between Draft, Active and Inactive.$t$,
     'FINANCE_VIEW', 'en', 923),
    ('ADMIN_FIN_FUNDS_FIND', 'ADMIN', 'Finance', 'Finding funds with the filters',
     $t$Narrow the list by Sangha, scope, type, status or restriction.$t$,
     'FINANCE_VIEW', 'en', 924),

    ('ADMIN_FIN_BUDGET_TOUR', 'ADMIN', 'Finance', 'Kendra Annual Budget section by section',
     $t$Every part of the Annual Budget page: the list, one budget, its steps, its lines and its totals.$t$,
     'FINANCE_VIEW', 'en', 930),
    ('ADMIN_FIN_BUDGET_START', 'ADMIN', 'Finance', 'Starting a budget',
     $t$Begin the budget of the Kendra or of a Sakha for a financial year.$t$,
     'FINANCE_VIEW', 'en', 931),
    ('ADMIN_FIN_BUDGET_LINES', 'ADMIN', 'Finance', 'Adding, changing and removing budget lines',
     $t$Plan an amount for each head. A line can be changed at any time.$t$,
     'FINANCE_VIEW', 'en', 932),
    ('ADMIN_FIN_BUDGET_REFER', 'ADMIN', 'Finance', 'Referring the Kendra budget to the Advisory Board',
     $t$Step 2 of the Kendra budget. The letter is filed in Correspondence by itself.$t$,
     'FINANCE_VIEW', 'en', 933),
    ('ADMIN_FIN_BUDGET_VIEWS', 'ADMIN', 'Finance', 'Recording the Advisory Board''s views',
     $t$Step 3 of the Kendra budget. The reply is filed in Correspondence by itself.$t$,
     'FINANCE_VIEW', 'en', 934),
    ('ADMIN_FIN_BUDGET_PASS', 'ADMIN', 'Finance', 'Recording that the Governing Body passed the budget',
     $t$Step 4 of the Kendra budget. After this the budget is final.$t$,
     'FINANCE_VIEW', 'en', 935),
    ('ADMIN_FIN_BUDGET_BACK', 'ADMIN', 'Finance', 'Sending a Kendra budget back to draft',
     $t$Take a referred budget back to Draft, with a reason, until it has passed.$t$,
     'FINANCE_VIEW', 'en', 936),
    ('ADMIN_FIN_BUDGET_CORRECT', 'ADMIN', 'Finance', 'Correcting what was recorded on a Kendra budget',
     $t$Fix a slip in the Advisory Board''s summary or in the resolution reference, with a reason.$t$,
     'FINANCE_VIEW', 'en', 937),
    ('ADMIN_FIN_BUDGET_SAKHA', 'ADMIN', 'Finance', 'A Sakha''s own budget plan',
     $t$How a Sakha''s budget differs from the Kendra''s.$t$,
     'FINANCE_VIEW', 'en', 938),

    ('ADMIN_FIN_RULES_TOUR', 'ADMIN', 'Finance', 'Finance Approval Rules section by section',
     $t$Who approves a Pranami entry or a transfer, and where the rule comes from.$t$,
     'FINANCE_VIEW', 'en', 940),
    ('ADMIN_FIN_RULES_PROPOSE', 'ADMIN', 'Finance', 'Proposing a change to an approval rule',
     $t$Change the order or the seats of the steps. The change applies after the President approves it.$t$,
     'FINANCE_VIEW', 'en', 941),
    ('ADMIN_FIN_RULES_DECIDE', 'ADMIN', 'Finance', 'Approving, rejecting or withdrawing a proposed change',
     $t$Decide a proposal that is waiting, or take back one you made.$t$,
     'FINANCE_VIEW', 'en', 942),

    ('ADMIN_FIN_AUDIT_TOUR', 'ADMIN', 'Finance', 'Kendra Annual Audit section by section',
     $t$Every part of the Annual Audit page. This page is only for people whose administration reaches the Kendra.$t$,
     'FINANCE_VIEW', 'en', 950),
    ('ADMIN_FIN_AUDIT_START', 'ADMIN', 'Finance', 'Recording the appointment of the Auditor',
     $t$Step 1 of the audit of a financial year.$t$,
     'FINANCE_VIEW', 'en', 951),
    ('ADMIN_FIN_AUDIT_REPORT', 'ADMIN', 'Finance', 'Recording the Audit Report',
     $t$Step 2 of the audit.$t$,
     'FINANCE_VIEW', 'en', 952),
    ('ADMIN_FIN_AUDIT_GB', 'ADMIN', 'Finance', 'Placing the report before the Governing Body',
     $t$Step 3 of the audit. A letter to the Advisory Board is filed by itself.$t$,
     'FINANCE_VIEW', 'en', 953),
    ('ADMIN_FIN_AUDIT_APPROVAL', 'ADMIN', 'Finance', 'Recording the approval of the combined meeting',
     $t$Step 4 of the audit.$t$,
     'FINANCE_VIEW', 'en', 954),
    ('ADMIN_FIN_AUDIT_GENERAL', 'ADMIN', 'Finance', 'Recording that the report was placed before the General Body',
     $t$Step 5, the last step of the audit.$t$,
     'FINANCE_VIEW', 'en', 955),
    ('ADMIN_FIN_AUDIT_CORRECT', 'ADMIN', 'Finance', 'Correcting what was recorded on an audit',
     $t$Fix recorded text, with a reason. Dates and the order of the steps cannot be changed.$t$,
     'FINANCE_VIEW', 'en', 956),

    ('ADMIN_FIN_SINKING_TOUR', 'ADMIN', 'Finance', 'Sinking Fund Dues section by section',
     $t$Every part of the Sinking Fund Dues page. This page is only for people whose administration reaches the Kendra.$t$,
     'FINANCE_VIEW', 'en', 960),
    ('ADMIN_FIN_SINKING_REGISTER', 'ADMIN', 'Finance', 'Registering a take-over expenditure as owed by a Sakha',
     $t$Record that a Sakha owes the Kendra for money spent from its Sinking Fund.$t$,
     'FINANCE_VIEW', 'en', 961),
    ('ADMIN_FIN_SINKING_PAY', 'ADMIN', 'Finance', 'Recording a reimbursement from the Sakha',
     $t$Record what the Sakha pays back, in full or in part.$t$,
     'FINANCE_VIEW', 'en', 962),
    ('ADMIN_FIN_SINKING_REMOVE', 'ADMIN', 'Finance', 'Removing a registration made by mistake',
     $t$Take back a registration, as long as nothing has been paid back against it.$t$,
     'FINANCE_VIEW', 'en', 963)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== Overview =====
    ('ADMIN_FIN_OVERVIEW_TOUR', 1, $s$In the left menu open the group Finance and press Overview. The page is titled "Finance Overview". Only an administrator who holds a Finance permission sees the Finance group. This page only shows figures: it has no button that changes anything.$s$, 'admin-screen-finOverview.png', 'The Finance Overview page'),
    ('ADMIN_FIN_OVERVIEW_TOUR', 2, $s$At the top of the page is the financial year bar. See "The financial year bar at the top of every Finance section".$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 3, $s$When you change something in Finance, a green message appears at the top and goes away by itself after a few seconds.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 4, $s$The card is headed "Finance overview". Once figures are loaded, small text at its right says "Financial year" and the year, for example 2026-27.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 5, $s$Financial year: a list of the years, each with its status in brackets, for example "2026-27 (Open)". When the page opens it shows the year that is Open; if none is Open, the latest year. Choose another year and the figures change at once.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 6, $s$Financial scope: choose "All my scopes", or one scope from the list, shown as its code, a dash and its name. Only Active scopes are listed.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 7, $s$You see the money of the Sanghas inside your own administration only. A Sakha administrator sees that Sakha; an NSS-wide administrator sees everything.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 8, $s$Four boxes: Income (posted), Expense (posted), Net (income less expense) and Waiting for approval. Under Waiting for approval a small line says, for example, "2 transaction(s), 1 transfer(s); 3 draft(s)". The big number there is the transactions and transfers waiting for approval; drafts are counted only in the small line.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 9, $s$Fund balances: a table with the columns Fund (code, a dash and the name, with a tag Restricted for a restricted fund), Scope (its code), Income, Expense, Transfers in, Transfers out and Balance. If there is no fund it says "No active funds yet."$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 10, $s$By category: a table with the columns Type, Finance head, Entries (how many) and Total. If nothing is posted it says "Nothing posted yet."$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 11, $s$A note under the tables says: "Only posted / settled transactions and executed / completed transfers are counted. Adjustments are recorded but excluded until their rules are decided." Entries that are still Draft, Pending approval or Approved are therefore not in the money figures.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 12, $s$While figures load, a small turning circle is shown. If they cannot be loaded, a red message says "Failed to load the summary." or the reason the server gives.$s$, NULL, NULL),

    ('ADMIN_FIN_YEARBAR', 1, $s$The same bar sits at the top of every Finance section. It starts with the words "Financial year", then the year in bold, for example 2026-27, then a coloured tag with its status, then its start and end dates, then a sentence saying what that status means.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 2, $s$The year shown is the current one: the latest year that is Open; if none is Open, the latest that is Closing; if none is Closing, the earliest that is Planned; if every year is Closed, the latest year.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 3, $s$Planned: "Created but not started: nothing can be recorded yet. It is opened when the year begins."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 4, $s$Open: "The working year: transactions and transfers can be recorded, approved and posted."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 5, $s$Closing: "Year-end: no new entries. Finish what is unfinished (drafts, pending approvals, transfers), then close it."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 6, $s$Closed: "Finished and final: available for reports and audit, nothing can be added."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 7, $s$After the current year the bar lists, with their tags, the other years that are not yet Closed, for example the next year while it is Planned. Closed years are not listed.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 8, $s$If there is no financial year at all, the bar says "No financial year exists yet. Create the first one under Years & Scopes." If the years cannot be loaded, a red message says "Failed to load financial years." or the reason given.$s$, NULL, NULL),

    -- ===== Years & Scopes: tour =====
    ('ADMIN_FIN_YEARS_TOUR', 1, $s$In the left menu open Finance and press Years & Scopes. The page is titled "Finance Years & Scopes". It has the cards Financial years, Closing (year), Sangha by Sangha, and Financial scopes. Pressing a scope opens it with its funds.$s$, 'admin-screen-finStructure.png', 'The Finance Years & Scopes page'),
    ('ADMIN_FIN_YEARS_TOUR', 2, $s$Card "Financial years": a table with the columns Year, From, To, Status (a coloured tag: Planned, Open, Closing or Closed), Transactions (how many entries the year holds) and a last column with buttons. If there is no year it says "No financial year yet."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 3, $s$The last column has one button for the next step of that year: "Open year" on a Planned year, "Start closing" on an Open year, "Close" on a Closing year. A Closed year has none. Only an administrator who may approve in Finance sees these buttons, and the change itself is allowed only to an NSS-wide administrator. See "Opening, starting to close and closing a financial year".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 4, $s$Top right of the card: "+ New year". It is shown only to an administrator who may approve in Finance, and only when a new year can be created. When it cannot, a line says "The next financial year can be created once 2026-27 (Open) is closed." with the latest year and its status. See "Creating a financial year".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 5, $s$Card "Closing 2026-27, Sangha by Sangha": shown only while the current year is Open or Closing. It lists each Sakha and the Kendra with its own closing status. See "Closing the year Sakha by Sakha and for the Kendra".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 6, $s$Card "Financial scopes". A scope is a financial context: the page says "A financial scope is a financial context — a Sakha's regular finance, a festival, a special purpose. One organization can have several." A tag at the top right says how many scopes there are ("12 total").$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 7, $s$"+ New scope" at the top right of the card is shown only to a finance administrator. See "Creating a financial scope".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 8, $s$Filters: Search (type part of a code or name, "Code or name…"; press Enter or Search), Type (All types, Organization, Event, Special Purpose, Restricted Fund) and Status (All statuses, Draft, Active, Closing, Closed). Press Search to apply and Reset to clear all three.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 9, $s$The table has the columns Code, Name, Type, Organization (the Sangha that owns the scope, or "NSS-wide only" when it has none), Funds (how many), and Status. If nothing matches it says "No financial scopes found." More than 20 scopes are split over pages: "Page 1 of 3" with Prev and Next.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 10, $s$Press a row to open the scope. The scope page shows its name, its code, a status tag and the buttons Rename, the status buttons (Activate, Start closing or Close) and Back to list. Below, six facts: Type, Organization, Financial year ("Spans years" when the scope belongs to no single year), Parent scope (a dash when none), Funds and Transactions.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 11, $s$Under the facts, the card "Funds in this scope" lists its funds with the columns Code, Name, Type, Balance, Status and a last column with Edit and status buttons. If there is none it says "No funds in this scope yet." A fund with a restriction shows a Restricted tag and its Purpose, and a Sinking Fund shows its Sakha. "+ New fund" is shown to a finance administrator while the scope is Draft or Active.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 12, $s$A red message appears when a list cannot be loaded, for example "Failed to load financial scopes." or "Failed to load funds."$s$, NULL, NULL),

    -- ===== Create a financial year =====
    ('ADMIN_FIN_YEARS_CREATE', 1, $s$Only an NSS-wide administrator who may approve in Finance can create a year. Another administrator is told "Only NSS-wide administrators can create a financial year."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CREATE', 2, $s$A new year can be created only when the latest year is Closed, and only the very next one. The first year ever created can be any year. A year always runs from 1 April to 31 March.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CREATE', 3, $s$On Years & Scopes press "+ New year" in the card Financial years. A box opens with the list "Starting year". It offers one choice only: the next year, for example "2027-28 (next)".$s$, 'admin-fin-year-new-1.png', 'The new financial year box'),
    ('ADMIN_FIN_YEARS_CREATE', 4, $s$The note under the list says: "A financial year always runs 1 April – 31 March, e.g. 2026-27. Only the next one can be created, and only once the last is closed."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CREATE', 5, $s$Press "Create year". While it saves, the button says "Saving…". A green message says "Financial year 2027-28 created (Planned). Open it to start recording." and the year appears in the table as Planned. Cancel closes the box without creating anything.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CREATE', 6, $s$If the year is refused, a red message appears in the box. Possible messages: "Enter a starting year between 2000 and 2100."; "Financial year 2027-28 already exists."; "The latest financial year 2026-27 is OPEN; a new financial year can be created only when the last one is CLOSED."; "The next financial year after 2026-27 is 2027-28; years are created one after another."$s$, NULL, NULL),

    -- ===== Year status =====
    ('ADMIN_FIN_YEARS_STATUS', 1, $s$A year moves only one step at a time, in this order: Planned, Open, Closing, Closed. Only an administrator who may approve in Finance sees the buttons, and only an NSS-wide administrator may change a year. Others are told "Only NSS-wide administrators can change a financial year."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 2, $s$On Years & Scopes press the button in the last column of the year: "Open year" (Planned), "Start closing" (Open) or "Close" (Closing). A window opens. Its heading is the name of the step, and under it a line such as "Year 2027-28 → Open".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 3, $s$In the window the box "Remarks" is marked "(optional)". Its hint is "Reason, resolution or order reference". Type a remark if you want one.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 4, $s$Press the button with the name of the step to confirm (it says "Saving…" while it works), or Cancel to leave things as they are. A green message says, for example, "Year 2027-28: Open." If anything stops it, a red message appears in the window.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 5, $s$When a year is opened, and when a year is closed while a later year is already Open, every Draft or Active scope that belongs to an earlier Closed year moves on by itself to the Open year, together with its funds. The green message then adds, for example, "3 scope(s) and their 5 fund(s) moved on to 2027-28." A scope that spans years, a scope that is Closing or Closed, and a scope of a year that is not yet closed stay where they are. A fund's balance carries over by itself.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 6, $s$"Start closing" means: no new entries in that year. People then finish what is unfinished (drafts, pending approvals, transfers), and each Sakha and the Kendra closes its own books. See "Closing the year Sakha by Sakha and for the Kendra".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 7, $s$"Close" is refused unless every Sakha and the Kendra with activity in the year has closed its books. The red message begins "Cannot close the financial year, every Sakha and the Kendra must close its own books first -" and then names each Sangha with unfinished work and the entries in its way, and also unfinished work on scopes that belong to no Sangha. A Sangha with nothing unfinished is closed along with the year.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 8, $s$A step out of order is refused with a message such as "Invalid year transition OPEN -> CLOSED. Allowed from OPEN: CLOSING."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 9, $s$After a year is Closed, nothing can be added to it. A new year can then be created.$s$, NULL, NULL),

    -- ===== Sangha by Sangha closing =====
    ('ADMIN_FIN_YEARS_CLOSING', 1, $s$The year is one record that the NSS-wide authority opens and closes. On top of that, each Sakha (and each Sakha Asana) and the Kendra closes its own books for the year, one by one.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 2, $s$On Years & Scopes find the card "Closing 2026-27, Sangha by Sangha". It is shown only while the current year is Open or Closing. Its note says: "Each Sakha and the Kendra closes its own books for the year. Start closing: no new entries, finish what is in progress (transactions, transfers, receipts, payments, online payments). Close: nothing may be left unfinished. The year itself closes once every Sangha with activity in it has closed."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 3, $s$If no Sakha or Kendra has recorded anything yet it says "No Sakha or Kendra has recorded anything in this year yet." Otherwise a table lists the Sanghas inside your administration (a Sakha administrator sees only that Sakha).$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 4, $s$Columns: Sangha (name and its type), Entries (for example "5 transaction(s), 1 transfer(s)"), Unfinished (what is not finished, for example "2 transaction(s), 1 draft receipt(s)", made from transactions, transfers, draft receipts, payments and online payments, or a dash when nothing is left), Status (Open, Closing or Closed, with the date under Closed) and a button.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 5, $s$The button shows only for a finance administrator of that Sangha (the seated Treasurer, President or Secretary of that Sakha, an admin who has been given a Finance role, or the NSS ERP Administrator) and only while the year is Open or Closing. On an Open Sangha it says "Start closing". On a Closing Sangha it says "Close books".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 6, $s$"Start closing": a window asks "Start closing the Sangha for 2026-27? It takes no new entries or transfers in that year; what is in progress can still be finished." (with the Sangha's name). Press "Start closing" to confirm. A green message says, for example, "Sakha name: closing for 2026-27."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 7, $s$"Close books": a window asks "Close the books of the Sangha for 2026-27? Nothing more can be recorded for it in that year." Press the red "Close books" button. A green message says, for example, "Sakha name: closed for 2026-27."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 8, $s$"Close books" is refused while anything is unfinished. The red message begins "<Sangha> cannot close its books for 2026-27 yet:" and then names the work with its numbers, for example "2 transaction(s) still DRAFT / PENDING_APPROVAL / APPROVED: FTX12 (DRAFT, EKM-ORG) ... and 3 more". The kinds counted are transactions, transfers (not COMPLETED, REJECTED or CANCELLED), receipts that are still a DRAFT, payments not COMPLETED or CANCELLED, and online payments still payable or paid but not yet booked.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 9, $s$A Sangha closes without waiting for another. The one thing two Sanghas share is a transfer between their scopes: it stops both from closing until it is finished, and is shown as "source scope -> destination scope".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 10, $s$A Sangha that is Closing takes no new entry or transfer for that year. A Sangha that is Closed takes nothing at all for that year.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 11, $s$When the year is already Closing and the last Sangha closes its books, the year closes by itself. The green message says "<Sangha> has closed its books. That was the last one, so financial year 2026-27 is now closed."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 12, $s$Someone who is not a finance administrator of that Sangha is told "Only a finance administrator can close this Sangha's financial year: the Treasurer, President or Secretary of the Sakha, or an admin who has been given a Finance role."$s$, NULL, NULL),

    -- ===== New scope =====
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 1, $s$Only a finance administrator can create a scope: the seated Treasurer, President or Secretary of a Sakha (for that Sakha), an admin who has been given a Finance role (within that role's reach), or the NSS ERP Administrator. Being an administrator is not enough. Anyone else does not see "+ New scope" and, if refused, is told "Only a finance administrator can create a financial scope: the Treasurer, President or Secretary of the Sakha, or an admin who has been given a Finance role."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 2, $s$On Years & Scopes press "+ New scope". The card "New financial scope" opens. Its note says "A financial scope is a financial context — a Sakha's regular finance, a festival, a special purpose. One organization can have several."$s$, 'admin-fin-scope-new-1.png', 'The New financial scope card'),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 3, $s$Scope code is greyed out and says "Made automatically: the Sakha's code + ORG" (the short code of the type you choose). You cannot type it.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 4, $s$Type the Scope name. It is required.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 5, $s$Choose the Type: Organization, Event, Special Purpose or Restricted Fund. It starts as Organization.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 6, $s$Financial year is greyed out and shows the current year, with the note "The current financial year, set for you." If there is no current year it says "None: there is no current financial year".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 7, $s$Organization: type part of the Sangha's name ("Search by organization name…") and press the one you want in the list that appears. It then says "Owned by" the Sangha, with a Clear button. The label reads "Organization (optional)" unless the Type is Organization, which must name its Sangha. If your administration is limited to one Sangha, it is chosen for you and the note says "Your administration is limited to this Sangha, so its scopes belong to it." Otherwise the note says "Who may see and manage this scope's money follows this organization. Without one, only NSS-wide administrators can."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 8, $s$Parent scope (optional): leave "None" or choose an Active scope, shown as its code, a dash and its name.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 9, $s$Press "Create scope" (it says "Saving…" while it works). A green message says "Scope EKM-ORG created and active." with the real code, and the new scope opens. A scope made on this page is Active at once. Cancel closes the card.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 10, $s$Red messages: "The scope name is required."; "An organization scope must name its organization."; "A new financial scope is made in the current financial year, 2026-27 (OPEN), and only there."; "The current financial year 2026-27 is CLOSED; a new financial scope needs a year that is not CLOSED."; "There is no financial year yet; create one first."$s$, NULL, NULL),

    -- ===== Scope edit =====
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 1, $s$On Years & Scopes press a scope's row to open it.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 2, $s$To rename it, press Rename (shown to an administrator who may record finance, while the scope is Draft or Active). A box "Scope name" opens with the present name. Change it and press Save, or Cancel. The code never changes. If the name is empty a red message says "The name cannot be blank." A Closing or Closed scope can no longer be edited: "A CLOSED financial scope can no longer be edited."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 3, $s$The status buttons beside Rename are shown only to an administrator who may approve in Finance: "Activate" (on a Draft scope), "Start closing" (on an Active scope) and "Close" (on a Closing scope). A window asks for optional Remarks; press the button with the step's name to confirm. A green message says, for example, "Scope EKM-ORG: Active."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 4, $s$"Close" is refused while the scope has unfinished work. The red message begins "Cannot close the financial scope:" and names the transactions, transfers, receipts, payments and online payments in the way.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 5, $s$A scope that is not Draft or Active cannot take new funds: "A CLOSING financial scope cannot take new funds."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 6, $s$Press "Back to list" to return to the list of scopes.$s$, NULL, NULL),

    -- ===== Fund from inside a scope =====
    ('ADMIN_FIN_YEARS_FUND_NEW', 1, $s$Only a finance administrator sees "+ New fund". It is shown on the scope's page while the scope is Draft or Active. See "Creating a fund" for who counts as a finance administrator.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_FUND_NEW', 2, $s$Open the scope and press "+ New fund" in the card "Funds in this scope". A form opens. The scope is the one you have open.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_FUND_NEW', 3, $s$Fund code is greyed out ("Made automatically: the Sakha's code + GEN", the short code of the type). Type the Fund name (required). Choose the Fund type (it starts as General).$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_FUND_NEW', 4, $s$Restriction: tick "Restricted — may be spent only for its stated purpose" if the money may be used only for one purpose. A box Purpose then appears ("What this money may be used for"). A restricted fund must state its purpose.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_FUND_NEW', 5, $s$If the Fund type is Sinking Fund, a box "Sakha (Sinking Fund)" appears: type the Sakha's name ("Search by Sakha name…") and press it in the list. Clear removes the choice. If your administration is limited to one Sakha, it is chosen for you.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_FUND_NEW', 6, $s$Press "Create fund" (it says "Saving…" while it works), or Cancel. A green message says "Fund EKM-GEN created and active." or, when the scope is not active, "Fund EKM-GEN created as a draft: its scope is not active yet." A fund is Active only inside an Active scope.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_FUND_NEW', 7, $s$Red messages: "The fund name is required."; "A restricted fund must state its purpose."; "A Sinking Fund must name its Sakha."; "Choose the financial scope this fund belongs to."; "A CLOSED financial scope cannot take new funds."; "A Sinking Fund must name the Sakha it belongs to (FIN-BR-023/024)."$s$, NULL, NULL),

    -- ===== Funds: tour =====
    ('ADMIN_FIN_FUNDS_TOUR', 1, $s$In the left menu open Finance and press Funds. The page is titled "Finance Funds"; the card is headed "Funds". Its note says "A fund is a labelled part of a scope's money, for example a Sinking Fund or a restricted donation. Every entry can name the fund it belongs to."$s$, 'admin-screen-finFunds.png', 'The Finance Funds page'),
    ('ADMIN_FIN_FUNDS_TOUR', 2, $s$Top right: "+ New fund", shown only to a finance administrator. See "Creating a fund".$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_TOUR', 3, $s$Sangha: if your administration is limited to one Sangha, a box "Sangha" shows its name and cannot be changed. Otherwise there is a search box "Sangha (optional: leave empty to see every Sangha in your scope)" ("Search by Sangha name…"). Press a Sangha in the list and it says "Showing <name> only." with a Show all button.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_TOUR', 4, $s$Four tiles: "Total funds" (it says "Funds found" when a filter is on), "Active", "Restricted" and "Balance" (in rupees). When there is more than one page, the last three say "(this page)" and count only the funds on the page you see.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_TOUR', 5, $s$Filters: Search ("Fund code or name", it applies as you type), Scope (All scopes), Type (All types), Status (All statuses, Draft, Active, Inactive) and Restriction (Any, Restricted, Not restricted). "Clear filters" appears when any filter is on.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_TOUR', 6, $s$The table has the columns Fund, Scope, Type, Balance, Status and a last column. Fund shows the name, the code in small type, a Restricted tag if it is restricted, "Purpose: ..." and, for a Sinking Fund, "Sakha: ...". Scope shows the scope's code and name. Balance counts only posted and settled entries and executed and completed transfers.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_TOUR', 7, $s$The last column has Edit (an administrator who may record finance, not on an Inactive fund) and the status buttons (an administrator who may approve in Finance): Activate on a Draft fund, Deactivate on an Active fund. See the tasks "Changing a fund's name or purpose" and "Activating and deactivating a fund".$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_TOUR', 8, $s$If there is no fund it says 'No funds yet. Use "+ New fund" to add one.' If filters match nothing it says "No fund matches these filters." Lists are 25 funds a page: "Page 1 of 2" with Prev and Next. A red message appears if the list cannot be loaded ("Failed to load funds.").$s$, NULL, NULL),

    -- ===== Funds: new =====
    ('ADMIN_FIN_FUNDS_NEW', 1, $s$Only a finance administrator can create a fund: the seated Treasurer, President or Secretary of the Sakha that owns the scope (for that Sakha), an admin who has been given a Finance role (within its reach), or the NSS ERP Administrator. Others do not see "+ New fund"; if refused they are told "Only a finance administrator can create a fund: the Treasurer, President or Secretary of the Sakha, or an admin who has been given a Finance role."$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 2, $s$On Funds press "+ New fund". A form headed "New fund" opens above the list.$s$, 'admin-fin-fund-new-1.png', 'The New fund form'),
    ('ADMIN_FIN_FUNDS_NEW', 3, $s$Financial scope: choose the scope the fund belongs to. The list begins "Select the scope this fund belongs to…" and shows Draft and Active scopes as code, a dash and name (a Draft one ends "(draft)"). The note says "A fund lives in exactly one scope. Only draft and active scopes can take new funds." The page already chooses a scope when it can: the one you are filtering on, else the first Active Organization scope, else the only open scope.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 4, $s$Fund code is greyed out: "Made automatically: the Sakha's code + GEN" (the short code of the type, numbered 2, 3 ... if the scope already has a fund of that type). You cannot type it.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 5, $s$Type the Fund name (required).$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 6, $s$Choose the Fund type: General, Sinking Fund, Publication, Specific Purpose, Membership Subscription, Pranami, Donation, Grant, Property Income or Miscellaneous. It starts as General.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 7, $s$Restriction: tick "Restricted — may be spent only for its stated purpose" for money that may be used for one purpose only. A box Purpose appears with the hint "What this money may be used for". It must be filled in. The restriction can be decided now but cannot be changed later from this page.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 8, $s$If the type is Sinking Fund, "Sakha (Sinking Fund)" appears. Type the Sakha's name ("Search by Sakha name…") and press it. The name is shown with a Clear button. A Sinking Fund must name a Sakha (a Sakha Sangha or a Sakha Asana). If your administration is limited to one Sakha, it is chosen for you and you cannot clear it.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 9, $s$Press "Create fund" ("Saving…" while it works) or Cancel. A green message says "Fund EKM-GEN created and active." or "Fund EKM-GEN created as a draft: its scope is not active yet." The list refreshes.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 10, $s$Red messages inside the form: "The fund name is required."; "A restricted fund must state its purpose."; "A Sinking Fund must name its Sakha."; "Choose the financial scope this fund belongs to."; "A CLOSED financial scope cannot take new funds."; "A Sinking Fund must name the Sakha it belongs to (FIN-BR-023/024)."$s$, NULL, NULL),

    -- ===== Funds: edit =====
    ('ADMIN_FIN_FUNDS_EDIT', 1, $s$Edit is shown to an administrator who may record finance, on any fund that is not Inactive.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_EDIT', 2, $s$Press Edit on the fund's row (on Funds, or in the card "Funds in this scope"). The name turns into a box. If the fund is restricted a second box "Purpose" appears.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_EDIT', 3, $s$Change the name or the purpose and press Save, or Cancel to leave it unchanged. If the name is empty a red message says "The name cannot be blank." If a restricted fund has no purpose it says "A restricted fund must state its purpose."$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_EDIT', 4, $s$Only the name and the purpose can be changed. The type, the scope and whether it is restricted cannot be changed here. An Inactive fund cannot be edited: "An INACTIVE fund can no longer be edited."$s$, NULL, NULL),

    -- ===== Funds: status =====
    ('ADMIN_FIN_FUNDS_STATUS', 1, $s$These buttons are shown only to an administrator who may approve in Finance. A fund goes from Draft to Active, and from Active to Inactive. There is no way back from Inactive.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_STATUS', 2, $s$Press "Activate" on a Draft fund, or "Deactivate" on an Active fund. A window opens with the step's name as heading and a line such as "Fund EKM-GEN → Active". Remarks are optional ("Reason, resolution or order reference").$s$, 'admin-fin-fund-status-1.png', 'The Activate fund window'),
    ('ADMIN_FIN_FUNDS_STATUS', 3, $s$Press the button with the step's name to confirm, or Cancel. A green message says, for example, "Fund EKM-GEN: Active."$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_STATUS', 4, $s$A fund can be activated only inside an Active scope. Otherwise a red message in the window says "A fund can only be activated inside an ACTIVE financial scope."$s$, NULL, NULL),

    -- ===== Funds: find =====
    ('ADMIN_FIN_FUNDS_FIND', 1, $s$On Funds, type part of a fund's code or name in Search. The list changes after a moment, without pressing anything.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_FIND', 2, $s$Use Scope, Type, Status and Restriction to narrow it more. Scope lists the scopes of the Sangha you chose (or every scope you may see).$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_FIND', 3, $s$To see one Sangha only, search it in the Sangha box and press it. Press "Show all" to go back. A Sakha administrator always sees that Sakha only.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_FIND', 4, $s$Press "Clear filters" to remove the filters. The tile "Funds found" goes back to "Total funds".$s$, NULL, NULL),

    -- ===== Budget: tour =====
    ('ADMIN_FIN_BUDGET_TOUR', 1, $s$In the left menu open Finance and press Annual Budget. The page is titled "Kendra Annual Budget" and the card "Annual budget". Its note says: "A Sakha keeps a plan of its year: a planned amount for each head, shown against what is actually booked. The Kendra's Governing Body passes an annual budget. The draft goes to the Advisory Board for its considered views first; the budget then shows how the year is going against it."$s$, 'admin-screen-finBudget.png', 'The Annual Budget page'),
    ('ADMIN_FIN_BUDGET_TOUR', 2, $s$Every administrator who has Finance sees this page, but only the budgets of the Sanghas inside their administration. The Kendra's finance people see the Kendra's budget; a Sakha's finance people see their Sakha's plan.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 3, $s$Top right: "+ Start a budget", shown to an administrator who may record finance, when a financial year can still take a budget. See "Starting a budget".$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 4, $s$The list has the columns Year (with the Sangha's name under it), Status (a tag for the Kendra's budget; the word "Plan" for a Sakha's), Referred (the date it went to the Advisory Board), Advisory Board (the number of its reply letter and the date), Resolution (the Governing Body's resolution and its date) and an Open button. If there is none it says 'No budget to show yet. Use "+ Start a budget" to begin one for a financial year.'$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 5, $s$Press Open to see one budget. It is headed "Budget 2026-27", with the status tag (Kendra's only) and the Sangha's name under it. The buttons are "Edit budget" (shown to an administrator who may record finance) and "Back to the list".$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 6, $s$For the Kendra a row of four steps shows where the budget stands: Draft, Referred to the Advisory Board, Advisory Board's views on file, Passed by the Governing Body. A finished step shows a tick. Under it, "Next:" says what to do: "Add the budget lines, then refer the draft to the Advisory Board." or "Refer the draft to the Advisory Board." or "Record the Advisory Board's considered views." or "Record the Governing Body's resolution passing the budget."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 7, $s$Once the budget is referred, rows record the facts: "Referred to the Advisory Board" (the date, "letter" and its number, and "Advisory Board's copy" with the number of its copy); "Advisory Board's reply" (the number, the date and "Kendra's copy"); "What it said"; and "Governing Body resolution" (the reference and the date).$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 8, $s$Five tiles: Planned income, Planned spending, Planned surplus, Income so far and Spent so far. "So far" counts only posted and settled entries of that year.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 9, $s$Card "Budget lines". Its note says: One planned amount for each head. "So far" counts only posted and settled entries of this year. A line is a guide: spending above it is flagged, never blocked. The table has the columns Head, Planned, So far, Left and a last column.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 10, $s$A Head cell shows the head's name, then the direction (Income or Expense) and its code, a red tag "Over budget" when the money booked is above the line, and any note. "So far" shows the amount and "N% of the line". "Left" turns red when it is below zero. If there is no line it says "No lines yet."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 11, $s$Under the table, "Booked on heads with no budget line" lists, for information, money booked on heads that have no line: "this money is real and counts in the totals above, but the budget has no line for it."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 12, $s$More cards appear below for a Kendra budget: "Correct what was recorded" and "Record the next step". See the tasks for each step.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 13, $s$A red message appears at the top when something cannot be loaded or done, for example "Failed to load the budgets." or "Failed to load the budget."$s$, NULL, NULL),

    -- ===== Budget: start =====
    ('ADMIN_FIN_BUDGET_START', 1, $s$Starting a budget is for an administrator who may record finance, inside the Sangha's administration: for the Kendra, its finance people; for a Sakha, its seated Treasurer, President or Secretary or an admin who has been given a Finance role. One Sangha has one budget a year.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_START', 2, $s$On Annual Budget press "+ Start a budget". A box opens.$s$, 'admin-fin-budget-start-1.png', 'The Start a budget box'),
    ('ADMIN_FIN_BUDGET_START', 3, $s$"For which Sangha": leave it empty for the Kendra's budget ("Left empty, the budget is the Kendra's."), or type a Sakha's name ("The Kendra - or search for a Sakha…") and press it. Clear removes the choice. If your administration is limited to one Sakha, it is chosen for you.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_START', 4, $s$"Financial year" is greyed out and shows the current year, with "The current financial year, set for you." If that year already has a budget for this Sangha it says "The current financial year already has its budget; open it from the list." If there is no current year it says "No current financial year".$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_START', 5, $s$When the next year exists and is not Closed, and has no budget yet, a list "Or prepare in advance for" appears with two choices: the current year ("... - current") and the next ("... - next year, in advance").$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_START', 6, $s$Press "Start the budget". The button stays grey until a year is chosen. Cancel closes the box. A green message says "Budget started. Add the budget lines, then refer the draft to the Advisory Board." and the new budget opens. (A Sakha's plan has no referral step, so its message says "Budget plan started. Add the budget lines.")$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_START', 7, $s$Red messages in the box: "There is no current financial year to start a budget for."; "That financial year is CLOSED; a budget cannot be started for it."; "This financial year already has a budget for this Sangha."; "Only the Kendra and a Sakha have an annual budget (no rule is invented for the other levels, FIN-BR-044)."$s$, NULL, NULL),

    -- ===== Budget: lines =====
    ('ADMIN_FIN_BUDGET_LINES', 1, $s$Open the budget and press "Edit budget". This is possible in every status. A form "Add a line" appears in the card "Budget lines".$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 2, $s$For a Kendra budget that has already gone to the Advisory Board, or has passed, a box "Reason for changing the budget" appears first. It is required. Its note says you may still change it and that each change is recorded with this reason and the old and new amounts. A Sakha's plan needs no reason.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 3, $s$Head: choose from the list "Select…". Each choice reads "Head name (Income)" or "(Expense)". Only the Sangha's Active heads that have no line yet are offered. When every head has a line, a note says "Every head already has a line; use Change on a line to alter its amount."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 4, $s$Planned amount: a positive amount with at most two decimals ("0.00"). Note (optional): a short remark about the line.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 5, $s$Press "Add the line". A green message says "Budget line saved." To change an amount, press Change on the row: the form is headed "Change this line", the head cannot be altered, and the button says "Save the change". Cancel leaves edit mode and drops what you typed.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 6, $s$To remove a line press Remove on its row. A window "Remove budget line" asks "Remove the budget line for <head>?" Press the red Remove. A green message says "Budget line removed."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 7, $s$Red messages: "Choose the head."; "Amount must be a positive amount with at most two decimals."; "Say why the line is changing (the reason box above the lines)."; "Say why the line is being removed (the reason box above the lines)."; and from the server, for example "The budget is REFERRED; say why the line is being changed (the reason is kept in the record)."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 8, $s$If the Sangha has no heads yet, a note says "The Kendra has no finance heads yet. Add them under Finance > Heads, then come back." (or, for someone who cannot set up finance, "... Someone who can configure finance must add them first (Finance > Heads)."). Heads are set up in the Heads & Accounts section of the Finance menu.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 9, $s$The budget is a guide. Spending above a line, or on a head with no line, is only flagged ("Over budget"); it is never stopped.$s$, NULL, NULL),

    -- ===== Budget: refer =====
    ('ADMIN_FIN_BUDGET_REFER', 1, $s$The Kendra's Governing Body passes the annual budget, but the draft first goes to the Advisory Board for its considered views. This task is for the Kendra budget only; a Sakha's plan has no steps. It is for an administrator who may record finance inside the Kendra's administration (the Kendra's Treasurer and Secretary hold this by their seats).$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_REFER', 2, $s$Open the Kendra budget while it is Draft. Add at least one budget line first. Otherwise the button stays grey and a note says "Add at least one budget line first."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_REFER', 3, $s$In the card "Record the next step" the note says "Referring files a numbered letter from the Kendra to the Advisory Board in Correspondence, and the Advisory Board receives its own copy, automatically."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_REFER', 4, $s$"Date sent (today if left empty)": leave it empty for today or pick the date it was sent. It cannot be in the future.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_REFER', 5, $s$Press "Refer to the Advisory Board and file the letter". A green message says "Referred to the Advisory Board. The letter is filed in Correspondence." The status becomes "Referred to Advisory Board" and the letter number is shown.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_REFER', 6, $s$Red messages: "Add at least one budget line before referring the draft to the Advisory Board."; "The referral date cannot be in the future; record it when it has happened."; "The budget is REFERRED; referring it to the Advisory Board is possible only while it is DRAFT."$s$, NULL, NULL),

    -- ===== Budget: views =====
    ('ADMIN_FIN_BUDGET_VIEWS', 1, $s$When the budget is "Referred to Advisory Board", the card "Record the next step" asks for the Advisory Board's reply. Its note says "Recording the reply files the Advisory Board's numbered letter to the Kendra in Correspondence (a reply to its copy of the referral). That number becomes the reference; nothing to type."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_VIEWS', 2, $s$"Date of its reply (today if left empty)": leave it empty for today or pick a date. It cannot be before the referral date or in the future.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_VIEWS', 3, $s$"What the Advisory Board said": type its views in your own words. This is required.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_VIEWS', 4, $s$Press "Record the reply and file it". A green message says "The Advisory Board's views are on file. Its reply is filed in Correspondence." The status becomes "Advisory views on file".$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_VIEWS', 5, $s$Red messages: "Enter what the Advisory Board said."; "The Advisory Board's views cannot be dated before the draft was referred to it."; "The date of the Advisory Board's views cannot be in the future; record it when it has happened."$s$, NULL, NULL),

    -- ===== Budget: pass =====
    ('ADMIN_FIN_BUDGET_PASS', 1, $s$The budget can pass only after the Advisory Board's views are on file. They are its considered views, not a veto: the Governing Body decides.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_PASS', 2, $s$When the status is "Advisory views on file", the card "Record the next step" shows two boxes: "Governing Body resolution" (hint "Resolution reference") and "Date of the resolution". The date cannot be before the Advisory Board's reply or in the future.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_PASS', 3, $s$Press "Record that the budget is passed". A green message says "The budget is passed." The status becomes Passed and it is final. Lines can still be changed, with a reason.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_PASS', 4, $s$Red messages: "Enter the Governing Body's resolution reference and its date."; "The Governing Body's resolution cannot be dated before the Advisory Board's views."; "The budget is DRAFT; passing it (the Advisory Board's views must be on file first) is possible only while it is VIEWS_RECEIVED."$s$, NULL, NULL),

    -- ===== Budget: back to draft =====
    ('ADMIN_FIN_BUDGET_BACK', 1, $s$Until the budget has passed, a changed draft can be taken back. Once it is "Referred to Advisory Board" or "Advisory views on file", the card "Record the next step" has a link "Send back to draft…". A Passed budget cannot be sent back.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_BACK', 2, $s$Press it. A box asks "Why does the draft go back?" Type the reason (required).$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_BACK', 3, $s$Press "Send back to draft" (or Cancel). A green message says "Sent back to draft. Refer it again once it is changed." The referral facts are cleared from the page; the record keeps them. The letters already filed stay in Correspondence, and referring again files a new letter.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_BACK', 4, $s$If the reason is empty a red message says "Say why the draft goes back."$s$, NULL, NULL),

    -- ===== Budget: correct =====
    ('ADMIN_FIN_BUDGET_CORRECT', 1, $s$The card "Correct what was recorded" appears on a Kendra budget once the Advisory Board's views are on file, and after it has passed. Its note says "A slip in the Advisory Board's summary or in the resolution reference can be put right, with a reason. The old text and the reason stay in the record; the Correspondence letters are not rewritten."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_CORRECT', 2, $s$Press "Correct…". Fields: "What the Advisory Board said" (the summary), "Governing Body resolution reference" (only when the budget has Passed) and "Why is it being corrected?" (required).$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_CORRECT', 3, $s$Change the text and press "Save the correction" (or Cancel). A green message says "Corrected. The reason and the old text are kept in the record." The status does not change.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_CORRECT', 4, $s$Red messages: "Say why it is being corrected."; "Change the summary or the resolution reference first." (nothing was changed).$s$, NULL, NULL),

    -- ===== Budget: Sakha =====
    ('ADMIN_FIN_BUDGET_SAKHA', 1, $s$A Sakha (and a Sakha Asana) has its own budget: a plan of the year. For each head there is a planned amount, shown against what is actually booked.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_SAKHA', 2, $s$It has no steps: no referral to the Advisory Board, no Governing Body resolution and no reason needed for a change. The list shows "Plan" instead of a status, and the page does not show the steps row, the "Record the next step" card or the "Correct what was recorded" card. Every change is still recorded with the old and new amount.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_SAKHA', 3, $s$Start it with "+ Start a budget" and add lines as in "Adding, changing and removing budget lines". A Sakha's administrator has the Sakha chosen for them.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_SAKHA', 4, $s$A Sakha's budget does not use up the Kendra's year: each Sangha has one budget a year. Only the Kendra and Sakhas have budgets here; other levels are refused with "Only the Kendra and a Sakha have an annual budget (no rule is invented for the other levels, FIN-BR-044)."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_SAKHA', 5, $s$If someone tries a Kendra step on a Sakha's plan the server says "A Sakha's budget is a plan with no steps to record; the Advisory Board referral and the Governing Body's resolution are the Kendra's (FIN-BR-041)."$s$, NULL, NULL),

    -- ===== Approval rules: tour =====
    ('ADMIN_FIN_RULES_TOUR', 1, $s$In the left menu open Finance and press Approval Rules. The page is titled "Finance Approval Rules"; the card "Approval rules". Its note says "Who approves an entry or a transfer. Every organization starts with the rule of its level. A change applies to that one organization only and takes effect when its President approves it."$s$, 'admin-screen-finRules.png', 'The Finance Approval Rules page'),
    ('ADMIN_FIN_RULES_TOUR', 2, $s$Only the NSS ERP Administrator sees the two buttons "One organization" and "Starting rule of a level". The first shows the rule of one organization; the second shows the starting rule that every organization of a level uses until it makes its own.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 3, $s$Organization: type a Sangha's name ("Search for a Sakha, the Kendra …") and press it. The note says "Choose the organization whose rule you want to see." Clear removes the choice. For a Sakha administrator the Sakha is chosen and cannot be changed. In the other mode, "Level" is a list that begins "Choose a level …".$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 4, $s$Two buttons choose which rule you look at: "Pranami in and out" ("Who approves Pranami received (a donation, for example) or paid out (an expense, for example).") and "Moving Pranami between accounts" ("Who approves moving Pranami from one of this Sangha's accounts to another of its accounts."). Until you choose someone it says "Choose an organization to see who approves its entries and transfers."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 5, $s$The rule card is headed "Entries" or "Transfers" with a tag: "Own rule of this organization" or "Starting rule of the level". Its note says "In order: each step must approve before the next one. The seat is read at the moment of approving."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 6, $s$The table has the columns Step (a number), Approves and Comes from. Approves shows the seat (for example Treasurer); "Now:" and the name of the person who sits in it, "(acting for ...)" when someone acts on behalf, or "vacant"; and "May approve alone inside the Treasurer's limit" where that applies.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 7, $s$Comes from shows where the step comes from: a tag "Bye-Law", "Reading of the Bye-Law" or "NSS rule"; a tag "Locked" when it is taken from the Bye-Law; and a reference text. A note says "A step marked Locked comes from the Bye-Law and cannot be changed by anyone."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 8, $s$"The person who approves a step is whoever Governance says sits in that seat, or has been named to act on its behalf. If nobody does, the step waits."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 9, $s$"Propose a change" appears top right of the rule card, only for someone who may propose and only when no change is waiting. When one is waiting a green box says "A change to this rule is waiting for approval (see the list below)."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 10, $s$Card "Proposed changes": "Click a row to read it. Every proposal and decision is kept." Columns: Proposal (its reference and the kind, with the reason under it), Status (Waiting for approval, Approved, Rejected or Withdrawn), Proposed by and Decided by. If none it says "No change has been proposed yet."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 11, $s$Pressing a proposal opens its card: the reference and status tag, the organization (or level) and "entries" or "transfers", the reason, the steps (Step, Approves), "Remarks: ..." if any, and a Close button. For the person who may decide or withdraw there is also a box "Remarks (required to reject)" and the buttons Approve, Reject and Withdraw.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 12, $s$A red message appears when something cannot be loaded ("Failed to load the rule.", "Failed to load the proposal.").$s$, NULL, NULL),

    -- ===== Rules: propose =====
    ('ADMIN_FIN_RULES_PROPOSE', 1, $s$Who may propose: for an organization's own rule, its President (by the seat he or she holds now) or its administrator who may configure finance inside that organization. For the starting rule of a level, only the NSS ERP Administrator. Others are told "Only the President of this organization or its administrator can propose a change to its approval rules." or "Only the NSS ERP Administrator can propose a change to the default rules of a level."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 2, $s$On Approval Rules choose the organization (or, for the NSS ERP Administrator, "Starting rule of a level" and the level), then choose "Pranami in and out" or "Moving Pranami between accounts".$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 3, $s$Press "Propose a change". A card "Propose a change" opens. Its note says "The first step is always the Treasurer. Seats and who sits in them come from Governance, so only the order of the steps is decided here. Nothing is saved until you press "Propose this change" at the bottom."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 4, $s$Each step reads "Step 1 is approved by" followed by a list ("Who approves this step", with the first choice "Choose a seat …"). The list shows each seat with the person in it, for example "President — Name" or "Treasurer — vacant". A seat already used in another step is not offered again. Step 1 is the Treasurer and cannot be changed. A step marked "Locked - from the Bye-Law" cannot be changed.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 5, $s$On step 1 tick or untick "Can approve alone when the amount is within the Treasurer's limit".$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 6, $s$"+ Add a step" adds a step at the end. A rule has at most 5 steps and each step needs a different seat, so the button is missing when every seat is used. "Remove this step" appears on the last step only (never on step 1 or a locked step).$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 7, $s$A note says "If a seat is empty, its step waits until Governance seats someone or names a person to act on the seat's behalf. Finance does not keep a list of stand-ins."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 8, $s$"Why is the rule being changed?" is required.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 9, $s$Press "Propose this change" (it says "Sending …" while it works), or Cancel. A green message says "Proposed. It takes effect when the approver gives approval." The approver is the President of the organization (for a level's starting rule, the Kendra's President). If you are that President, your proposal is your approval and the message says "Approved and in force from now (version 2)." The proposal opens in a card.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 10, $s$Red messages: "A rule needs at least one step."; "The first step is always the Treasurer's."; "Choose the seat for step 2."; "Each step must be approved by a different seat."; "Nothing has been changed."; "Say why the rule is being changed."; "A change to this rule is already waiting for approval: decide or withdraw it first."; "Step 2 (President) comes from the Bye-Law ..." when a locked step is touched.$s$, NULL, NULL),

    -- ===== Rules: decide =====
    ('ADMIN_FIN_RULES_DECIDE', 1, $s$Only the approver can approve or reject a proposal: the person now sitting in the President seat of the organization (for a level's starting rule, the Kendra's President). Only the person who proposed it can withdraw it.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_DECIDE', 2, $s$On Approval Rules press the proposal's row in "Proposed changes". Its card opens.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_DECIDE', 3, $s$Type Remarks if you wish. The hint says "Remarks (required to reject)".$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_DECIDE', 4, $s$Press Approve: a green message says "Approved and in force from now (version 2)." The new steps replace the old rule at once; the old rule is kept in history.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_DECIDE', 5, $s$Press Reject: a reason is required. A green message says "Rejected." If the box is empty it says "Give a reason when you reject a change."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_DECIDE', 6, $s$Press Withdraw (the proposer only) to take the proposal back.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_DECIDE', 7, $s$Close shuts the card. Messages you may see: "Only the President who must approve this change (the person now holding that seat) can decide it."; "Nobody sits in the approver's seat (the President) yet, so nobody can decide this change."; "Only the person who proposed this change can withdraw it."; "This change is APPROVED; only a proposal waiting for approval can be decided."$s$, NULL, NULL),

    -- ===== Audit: tour =====
    ('ADMIN_FIN_AUDIT_TOUR', 1, $s$In the left menu open Finance and press Annual Audit. The menu item and the page are shown only to someone whose administration reaches the Kendra. The page is titled "Kendra Annual Audit"; the card "Annual Audit of the Kendra's accounts".$s$, 'admin-screen-finAudit.png', 'The Annual Audit page'),
    ('ADMIN_FIN_AUDIT_TOUR', 2, $s$The note says "Bye-Law Section G: the accounts are audited every year by a qualified Auditor appointed by the Governing Body. The Audit Report is placed first before the Governing Body, then in the combined meeting of the Governing Body and the Advisory Board for approval, and only after that does the Secretary place it before the General Body."$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 3, $s$Top right: "+ Appoint the Auditor", shown to an administrator who may record finance. See "Recording the appointment of the Auditor".$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 4, $s$The list has the columns Year (and under it "Year open", "Year closing" and so on), Auditor (name and firm), Status (a tag, and "Step 2 of 5"), Next (what to do next, or "Complete") and an Open button. If there is none it says "No audit has been started yet. The Governing Body appoints the Auditor first."$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 5, $s$There are five steps, each recording a date and a reference, and none can be skipped: Auditor appointed by the Governing Body; Audit Report received; Placed before the Governing Body; Approved by the combined meeting; Placed before the General Body. The tags are "Auditor appointed", "Report received", "Before the Governing Body", "Approved" and "Placed before the General Body".$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 6, $s$Press Open to see one audit: heading "Audit 2026-27" with its tag; the buttons "Correct what was recorded" (administrators who may record finance) and "Back to the list"; the five steps with ticks; "Next:" and what to do; and a table of what is recorded: Auditor (with the firm), "Appointed by the Governing Body", "Audit Report" (with "open the report" if a link was given), "Placed before the Governing Body" (with the letter to the Advisory Board and its copy), "Approved by the combined meeting" and "Placed before the General Body".$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 7, $s$Only the form for the step that is due is shown. See the five step tasks.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 8, $s$A last note, "Not subject to audit.", says: "Bye-Law clause 17: the Parichalak's personal expenditure (the discretionary grant placed at his disposal) is not subject to any audit. It is shown here for information and is not part of the audit." When there are such payments in the year it adds how many and their total. They are only shown; they do not change the audit.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 9, $s$A red message appears at the top when something fails ("Failed to load the audits.", "Failed to load it.").$s$, NULL, NULL),

    -- ===== Audit: start =====
    ('ADMIN_FIN_AUDIT_START', 1, $s$This is for the Kendra only, and for an administrator who may record finance inside the Kendra's administration (the Kendra's Treasurer and Secretary hold this by their seats). Nothing is invented for other levels. The status of the financial year does not matter: any year, open, closing or closed, can be audited.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_START', 2, $s$On Annual Audit press "+ Appoint the Auditor". A box opens.$s$, 'admin-fin-audit-start-1.png', 'The Appoint the Auditor box'),
    ('ADMIN_FIN_AUDIT_START', 3, $s$Financial year: choose from "Choose the year to audit…". Years that already have an audit are not offered ("Any year can be audited, whether it is open, closing or closed. Each year has one audit."). If none is left it says "Every financial year already has its audit."$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_START', 4, $s$Type the Auditor's name (required) and, if you wish, the Firm (optional).$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_START', 5, $s$Date of the appointment: it starts as today. It cannot be in the future.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_START', 6, $s$Governing Body resolution appointing the Auditor: type the reference of the resolution (required). Notes (optional) may hold anything else.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_START', 7, $s$Press "Record the appointment" (or Cancel). A green message says "The audit has begun: the Governing Body's appointment of the Auditor is on record." and the audit opens.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_START', 8, $s$Red messages: "Choose the financial year."; "Enter the Auditor's name."; "Enter the date of the appointment."; "Enter the Governing Body's resolution reference."; "This financial year already has an audit for the Kendra."$s$, NULL, NULL),

    -- ===== Audit: report =====
    ('ADMIN_FIN_AUDIT_REPORT', 1, $s$Open the audit when its status is "Auditor appointed". The box "Record the Audit Report" is shown.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_REPORT', 2, $s$Report reference (required), Date of the report (required, not in the future) and "Link to the report (optional, https)". A link must start with https://; the app does not store files.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_REPORT', 3, $s$Press "Record the report". A green message says "The Audit Report is on record." The status becomes "Report received".$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_REPORT', 4, $s$Red messages: "Enter the Audit Report's reference."; "Enter the date of the report."; "The link must start with https://."; and dates are checked in order: "The date it was ... cannot be before the date it was ...".$s$, NULL, NULL),

    -- ===== Audit: governing body =====
    ('ADMIN_FIN_AUDIT_GB', 1, $s$When the status is "Report received", the box "Place the report before the Governing Body" is shown.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GB', 2, $s$Date (today when left empty) and "Governing Body resolution / minute reference" (required).$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GB', 3, $s$The note says "A numbered letter to the Advisory Board is filed in Correspondence automatically, so it has the report for the combined meeting."$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GB', 4, $s$Press "Record and send to the Advisory Board". A green message says "Placed before the Governing Body. A numbered letter to the Advisory Board has been filed in Correspondence for the combined meeting." The letter's number and its copy show in the record.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GB', 5, $s$If the reference is empty a red message says "Enter the Governing Body's resolution / minute reference." A step refused by the server files no letter.$s$, NULL, NULL),

    -- ===== Audit: approval =====
    ('ADMIN_FIN_AUDIT_APPROVAL', 1, $s$When the status is "Before the Governing Body", the box "The combined meeting of the Governing Body and the Advisory Board approves the report" is shown.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_APPROVAL', 2, $s$Date of the combined meeting and "Resolution / minute reference" are both required. The date cannot be in the future.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_APPROVAL', 3, $s$Press "Record the approval". A green message says "The combined meeting's approval is on record." The status becomes Approved.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_APPROVAL', 4, $s$Red messages: "Enter the date of the combined meeting."; "Enter the combined meeting's resolution / minute reference."$s$, NULL, NULL),

    -- ===== Audit: general body =====
    ('ADMIN_FIN_AUDIT_GENERAL', 1, $s$When the status is "Approved", the box "The Secretary places the approved report before the General Body" is shown. Only after the combined meeting's approval does the report go to the General Body.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GENERAL', 2, $s$Date of the General Body meeting and "Agenda / minute reference" are both required.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GENERAL', 3, $s$Press "Record it". A window "Place before the General Body" asks "Record that the Secretary placed the approved Audit Report before the General Body? This is the last step." Press Record.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GENERAL', 4, $s$A green message says "The audit is complete: the report has been placed before the General Body." The status becomes "Placed before the General Body" and "Next" says "Complete".$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GENERAL', 5, $s$Red messages: "Enter the date of the General Body meeting."; "Enter the General Body's agenda / minute reference."$s$, NULL, NULL),

    -- ===== Audit: correct =====
    ('ADMIN_FIN_AUDIT_CORRECT', 1, $s$Press "Correct what was recorded" on an open audit (administrators who may record finance). A box opens with the text already recorded.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_CORRECT', 2, $s$The note says "Only the text can be corrected; the dates and the order of the steps cannot. The old and new text are kept in the audit trail."$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_CORRECT', 3, $s$Fields: Auditor's name, Firm, Appointment resolution, and only for steps already recorded: Audit Report reference, Report link (https), Governing Body reference, Combined meeting reference, General Body reference. Then "Why is it being corrected?" (required).$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_CORRECT', 4, $s$Press "Save the correction" (or Cancel). A green message says "Corrected. The old and new text are kept in the audit trail." The status does not change.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_CORRECT', 5, $s$Red messages: "Say why it is being corrected."; "Nothing has been changed."; "Nothing to correct: send a value that differs from what is recorded."$s$, NULL, NULL),

    -- ===== Sinking: tour =====
    ('ADMIN_FIN_SINKING_TOUR', 1, $s$In the left menu open Finance and press Sinking Fund Dues. The menu item and the page are shown only to someone whose administration reaches the Kendra: a Sakha administrator or office bearer, including the Sakha that owes, sees nothing. The card is headed "Sinking Fund dues".$s$, 'admin-screen-finSinking.png', 'The Sinking Fund Dues page'),
    ('ADMIN_FIN_SINKING_TOUR', 2, $s$The note says "When the Kendra temporarily takes over a Sakha's seva and pujas, what it spends from that Sakha's Sinking Fund is reimbursed by the Sakha afterwards (Bye-Law C(i)(2)(xviii)). Register the spending here, then record what the Sakha pays back."$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 3, $s$Top right: "+ Register a take-over expenditure", shown to an administrator who may record finance. See "Registering a take-over expenditure as owed by a Sakha".$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 4, $s$"Sakha by Sakha": a table with the columns Sakha (and how many are registered), Registered as owed, Reimbursed, Still owed, and "Spent, not registered yet" (amount and how many, or a dash). Press a Sakha to see only its dues; press it again to see all.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 5, $s$"Spent from a Sinking Fund, not registered yet": posted spending by the Kendra from a Sakha's Sinking Fund that nobody has registered. Columns: Sakha, Expenditure (its reference and description), Date, Amount and a button "Register as owed".$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 6, $s$Filters: a list of Sakhas ("All Sakhas", shown when there is more than one), and a list of statuses: All, Owed, Part reimbursed, Reimbursed. Beside them "Still owed in this list:" gives the total.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 7, $s$The list has the columns Reference (its number and the expenditure's reference), Sakha (and its fund), Spent on, Owed, Reimbursed, Still owed and Status. If none it says "Nothing registered yet." Press a row to open it.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 8, $s$An open one is headed with its number and the Sakha, with "Spent from <fund> (<expenditure>, <date>)", a status tag and "Back to the list". The rows are: "Owed by the Sakha", "Reimbursed (posted)", "Recorded, not posted yet" (shown only when something is waiting), "Still owed", "Why the Kendra took over" and "Governing Body resolution" (if given). A line below says what to do next, for example "Record the Sakha's reimbursement when it pays (part payments are fine)."$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 9, $s$Card "Reimbursements": "Each one is an income entry in the same Sinking Fund. It counts as reimbursed once it is posted." Columns Entry, Date, Amount and Status. If none it says "Nothing has been paid back yet." "+ Record a reimbursement" is shown while something is still owed.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 10, $s$A red message appears when something cannot be loaded ("Failed to load the Sinking Fund dues.", "Failed to load it.").$s$, NULL, NULL),

    -- ===== Sinking: register =====
    ('ADMIN_FIN_SINKING_REGISTER', 1, $s$First the spending itself must be recorded as an ordinary expense in the Sakha's Sinking Fund under Transactions, and posted. Only a posted expense from a Sinking Fund, spent by someone other than the Sakha itself, can be registered.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REGISTER', 2, $s$On Sinking Fund Dues press "+ Register a take-over expenditure", or press "Register as owed" on a row of the waiting table. A box opens.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REGISTER', 3, $s$"The expenditure from the Sinking Fund": choose "Choose a posted expenditure…". Each choice reads the Sakha, a dot, the reference, a dot, the date, a dot and the amount. If none is waiting it says "There is no posted Sinking Fund expenditure waiting to be registered. Record the spending under Transactions (an expense against the Sakha's Sinking Fund) and post it first."$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REGISTER', 4, $s$"Why did the Kendra take over the Sakha's seva / pujas?" is required. "Governing Body resolution (if any)" is optional.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REGISTER', 5, $s$Press "Register as owed by the Sakha" (or Cancel). A green message says "Registered. The Sakha now owes this amount to its Sinking Fund." The amount owed is the amount of the expenditure and cannot be changed.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REGISTER', 6, $s$Red messages: "Choose the expenditure."; "Say why the Kendra took over the Sakha's seva / pujas."; "This expenditure is already registered as a take-over expenditure."; "The Sakha spent this itself; only what the Kendra spends on its behalf is reimbursed."; "The expenditure is DRAFT; register it once it has been POSTED (the money has really been spent)."$s$, NULL, NULL),

    -- ===== Sinking: pay =====
    ('ADMIN_FIN_SINKING_PAY', 1, $s$Open the registration (press its row). Press "+ Record a reimbursement". It is shown while some amount is still owed.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_PAY', 2, $s$Amount: it starts as the most that can still be recorded. The note says "At most 500.00 can still be recorded." Part payments are fine.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_PAY', 3, $s$"Date paid (today if left empty)" and Note (optional).$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_PAY', 4, $s$Press "Record the reimbursement" (or Cancel). A green message says "Reimbursement recorded as a draft entry in the Sinking Fund. Post it under Transactions; it counts as reimbursed once posted." It appears under Reimbursements with its status.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_PAY', 5, $s$The entry counts as reimbursed only once it is Posted or Settled. What is recorded but not yet posted shows as "Recorded, not posted yet" and is kept back so that no more than is owed can be recorded.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_PAY', 6, $s$Red messages: "Amount must be a positive amount with at most two decimals."; "The Sakha owes at most 500.00 more."; "Everything owed is already recorded as reimbursed (or on its way); nothing more can be recorded."; "There is no financial year yet; create one first."; "The Sinking Fund reimbursement head is switched off for this Sangha; switch it on under Finance > Heads first." The reimbursement is made in the current financial year.$s$, NULL, NULL),

    -- ===== Sinking: remove =====
    ('ADMIN_FIN_SINKING_REMOVE', 1, $s$Open the registration. If nothing has been paid back, a link "Registered by mistake? Remove it…" is shown. Once a reimbursement is recorded it is not shown and a removal is refused: "A reimbursement has already been recorded against this; it can no longer be removed."$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REMOVE', 2, $s$Press the link. A box asks "Why is it being removed?" Type the reason (required).$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REMOVE', 3, $s$Press "Remove the registration" (or Cancel). A green message says "Removed. The expenditure can be registered again." You return to the list. The removal is recorded; nothing is destroyed.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REMOVE', 4, $s$If the reason is empty a red message says "Say why it is being removed."$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_FIN_NEW_YEAR', 'ADMIN', 'FINANCE_VIEW',
     $q$Why can I not create a new financial year, or open or close one?$q$,
     $a$A year can be created, opened, started to close or closed only by an NSS-wide administrator who may approve in Finance. A new year can be created only when the latest year is Closed, and only the very next one; a year always runs 1 April to 31 March. If the latest year is not Closed, the page says "The next financial year can be created once 2026-27 (Open) is closed."$a$, 'en', 900),
    ('ADMIN_FAQ_FIN_NEW_SCOPE_FUND', 'ADMIN', 'FINANCE_VIEW',
     $q$Why do I not see "+ New scope" or "+ New fund"?$q$,
     $a$Only a finance administrator can create scopes and funds: the seated Treasurer, President or Secretary of that Sakha (for that Sakha), an admin who has been given a Finance role (within that role's reach), or the NSS ERP Administrator. Being a Sakha, Kendra or other administrator does not make anyone one. Ask for a Finance role to be assigned to you.$a$, 'en', 901),
    ('ADMIN_FAQ_FIN_CLOSE_YEAR', 'ADMIN', 'FINANCE_VIEW',
     $q$Why will the financial year or a Sangha's books not close?$q$,
     $a$Something is still unfinished. Closing is refused until every transaction, transfer, draft receipt, payment and online payment of that Sangha is finished or cancelled, and the red message names them. The year itself closes only when every Sakha and the Kendra with activity in it has closed its own books (the Sangha-by-Sangha card on Years & Scopes). A transfer between two Sanghas stops both until it is finished.$a$, 'en', 902),
    ('ADMIN_FAQ_FIN_KENDRA_TABS', 'ADMIN', 'FINANCE_VIEW',
     $q$Why do I not see Annual Audit or Sinking Fund Dues in the Finance menu?$q$,
     $a$These two pages are the Kendra's own procedures. They are shown only to someone whose administration reaches the Kendra. A Sakha administrator or office bearer does not see them, even for the Sakha that owes the Sinking Fund.$a$, 'en', 903),
    ('ADMIN_FAQ_FIN_BUDGET_REASON', 'ADMIN', 'FINANCE_VIEW',
     $q$Why does the Kendra budget ask for a reason when I change a line, and what does "Over budget" mean?$q$,
     $a$Once the Kendra's draft has gone to the Advisory Board, or has passed, a line may still be changed, but a reason is required and is kept with the old and new amounts. A Sakha's plan needs no reason. "Over budget" only flags that the money booked on a head is above its line; the budget guides and never stops spending.$a$, 'en', 904),
    ('ADMIN_FAQ_FIN_RULE_CHANGE', 'ADMIN', 'FINANCE_VIEW',
     $q$I proposed a change to an approval rule. Why is it not in force yet?$q$,
     $a$A proposal takes effect only when the approver approves it: the President of that organization (for a level's starting rule, the Kendra's President). Until then the old rule applies and the list shows the proposal as "Waiting for approval". If the President himself or herself proposed it, it is approved at once. A step marked Locked comes from the Bye-Law and cannot be changed by anyone.$a$, 'en', 905)
ON CONFLICT (faq_code, language_code) DO NOTHING;
