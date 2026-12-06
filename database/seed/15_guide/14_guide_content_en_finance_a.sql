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
     $t$This page shows how much money came in and went out. You only look at it. Only an administrator with a Finance permission sees the Finance menu.$t$,
     'FINANCE_VIEW', 'en', 900),
    ('ADMIN_FIN_YEARBAR', 'ADMIN', 'Finance', 'The financial year bar at the top of every Finance section',
     $t$A bar at the top tells you which money year you are working in. It also tells you what the year status means.$t$,
     'FINANCE_VIEW', 'en', 901),

    ('ADMIN_FIN_YEARS_TOUR', 'ADMIN', 'Finance', 'Finance Years & Scopes section by section',
     $t$This page has the money years, the year-end closing of each branch, and the scopes. A scope is a pocket of money. It holds funds.$t$,
     'FINANCE_VIEW', 'en', 910),
    ('ADMIN_FIN_YEARS_CREATE', 'ADMIN', 'Finance', 'Creating a financial year',
     $t$Add the next money year. Only an NSS-wide administrator who may approve in Finance can do this.$t$,
     'FINANCE_VIEW', 'en', 911),
    ('ADMIN_FIN_YEARS_STATUS', 'ADMIN', 'Finance', 'Opening, starting to close and closing a financial year',
     $t$Move a year one step at a time: Planned, Open, Closing, Closed.$t$,
     'FINANCE_VIEW', 'en', 912),
    ('ADMIN_FIN_YEARS_CLOSING', 'ADMIN', 'Finance', 'Closing the year Sakha by Sakha and for the Kendra',
     $t$Each Sakha (a local branch) and the Kendra (the main centre) closes its own books first. Then the year can close.$t$,
     'FINANCE_VIEW', 'en', 913),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 'ADMIN', 'Finance', 'Creating a financial scope',
     $t$A scope is one pocket of money of a branch, such as its daily money or a festival. Only a finance administrator can make one.$t$,
     'FINANCE_VIEW', 'en', 914),
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 'ADMIN', 'Finance', 'Renaming, activating and closing a financial scope',
     $t$Open a scope. Then change its name or its status.$t$,
     'FINANCE_VIEW', 'en', 915),
    ('ADMIN_FIN_YEARS_FUND_NEW', 'ADMIN', 'Finance', 'Creating a fund from inside a scope',
     $t$Add a fund to the scope you have open. The Funds page uses the same form.$t$,
     'FINANCE_VIEW', 'en', 916),

    ('ADMIN_FIN_FUNDS_TOUR', 'ADMIN', 'Finance', 'Finance Funds section by section',
     $t$This page lists all funds. A fund is a named part of the money. Here is each filter, box, column and button.$t$,
     'FINANCE_VIEW', 'en', 920),
    ('ADMIN_FIN_FUNDS_NEW', 'ADMIN', 'Finance', 'Creating a fund',
     $t$Add a fund to a scope. Only a finance administrator can do this.$t$,
     'FINANCE_VIEW', 'en', 921),
    ('ADMIN_FIN_FUNDS_EDIT', 'ADMIN', 'Finance', 'Changing a fund''s name or purpose',
     $t$Change a fund that is not Inactive.$t$,
     'FINANCE_VIEW', 'en', 922),
    ('ADMIN_FIN_FUNDS_STATUS', 'ADMIN', 'Finance', 'Activating and deactivating a fund',
     $t$Move a fund between Draft, Active and Inactive.$t$,
     'FINANCE_VIEW', 'en', 923),
    ('ADMIN_FIN_FUNDS_FIND', 'ADMIN', 'Finance', 'Finding funds with the filters',
     $t$Make the list shorter. Pick a Sangha, scope, type, status or restriction.$t$,
     'FINANCE_VIEW', 'en', 924),

    ('ADMIN_FIN_BUDGET_TOUR', 'ADMIN', 'Finance', 'Kendra Annual Budget section by section',
     $t$This page has the list of budgets and one open budget. A budget is a plan of money for the year. Here is each part.$t$,
     'FINANCE_VIEW', 'en', 930),
    ('ADMIN_FIN_BUDGET_START', 'ADMIN', 'Finance', 'Starting a budget',
     $t$Begin the budget of the Kendra or of a Sakha for one money year.$t$,
     'FINANCE_VIEW', 'en', 931),
    ('ADMIN_FIN_BUDGET_LINES', 'ADMIN', 'Finance', 'Adding, changing and removing budget lines',
     $t$Plan an amount for each head. A head is a kind of money in or out. You can change a line at any time.$t$,
     'FINANCE_VIEW', 'en', 932),
    ('ADMIN_FIN_BUDGET_REFER', 'ADMIN', 'Finance', 'Referring the Kendra budget to the Advisory Board',
     $t$This is step 2 of the Kendra budget. The app files the letter in Correspondence by itself.$t$,
     'FINANCE_VIEW', 'en', 933),
    ('ADMIN_FIN_BUDGET_VIEWS', 'ADMIN', 'Finance', 'Recording the Advisory Board''s views',
     $t$This is step 3 of the Kendra budget. The app files the reply in Correspondence by itself.$t$,
     'FINANCE_VIEW', 'en', 934),
    ('ADMIN_FIN_BUDGET_PASS', 'ADMIN', 'Finance', 'Recording that the Governing Body passed the budget',
     $t$This is step 4 of the Kendra budget. After this the budget is final.$t$,
     'FINANCE_VIEW', 'en', 935),
    ('ADMIN_FIN_BUDGET_BACK', 'ADMIN', 'Finance', 'Sending a Kendra budget back to draft',
     $t$Take a sent budget back to Draft. Give a reason. You can do this until the budget has passed.$t$,
     'FINANCE_VIEW', 'en', 936),
    ('ADMIN_FIN_BUDGET_CORRECT', 'ADMIN', 'Finance', 'Correcting what was recorded on a Kendra budget',
     $t$Fix a small mistake in the Advisory Board''s summary or in the resolution reference. Give a reason.$t$,
     'FINANCE_VIEW', 'en', 937),
    ('ADMIN_FIN_BUDGET_SAKHA', 'ADMIN', 'Finance', 'A Sakha''s own budget plan',
     $t$A Sakha''s budget is simpler than the Kendra''s. Here is how it differs.$t$,
     'FINANCE_VIEW', 'en', 938),

    ('ADMIN_FIN_RULES_TOUR', 'ADMIN', 'Finance', 'Finance Approval Rules section by section',
     $t$This page shows who must say yes to a Pranami entry or a transfer. It also shows where each rule comes from.$t$,
     'FINANCE_VIEW', 'en', 940),
    ('ADMIN_FIN_RULES_PROPOSE', 'ADMIN', 'Finance', 'Proposing a change to an approval rule',
     $t$Ask to change the steps of a rule. The change starts after the President says yes.$t$,
     'FINANCE_VIEW', 'en', 941),
    ('ADMIN_FIN_RULES_DECIDE', 'ADMIN', 'Finance', 'Approving, rejecting or withdrawing a proposed change',
     $t$Answer a proposal that is waiting. Or take back a proposal you made.$t$,
     'FINANCE_VIEW', 'en', 942),

    ('ADMIN_FIN_AUDIT_TOUR', 'ADMIN', 'Finance', 'Kendra Annual Audit section by section',
     $t$This page follows the yearly check of the Kendra''s accounts. Only people whose work reaches the Kendra see it.$t$,
     'FINANCE_VIEW', 'en', 950),
    ('ADMIN_FIN_AUDIT_START', 'ADMIN', 'Finance', 'Recording the appointment of the Auditor',
     $t$This is step 1 of the audit of a money year.$t$,
     'FINANCE_VIEW', 'en', 951),
    ('ADMIN_FIN_AUDIT_REPORT', 'ADMIN', 'Finance', 'Recording the Audit Report',
     $t$This is step 2 of the audit.$t$,
     'FINANCE_VIEW', 'en', 952),
    ('ADMIN_FIN_AUDIT_GB', 'ADMIN', 'Finance', 'Placing the report before the Governing Body',
     $t$This is step 3 of the audit. The app files a letter to the Advisory Board by itself.$t$,
     'FINANCE_VIEW', 'en', 953),
    ('ADMIN_FIN_AUDIT_APPROVAL', 'ADMIN', 'Finance', 'Recording the approval of the combined meeting',
     $t$This is step 4 of the audit.$t$,
     'FINANCE_VIEW', 'en', 954),
    ('ADMIN_FIN_AUDIT_GENERAL', 'ADMIN', 'Finance', 'Recording that the report was placed before the General Body',
     $t$This is step 5. It is the last step of the audit.$t$,
     'FINANCE_VIEW', 'en', 955),
    ('ADMIN_FIN_AUDIT_CORRECT', 'ADMIN', 'Finance', 'Correcting what was recorded on an audit',
     $t$Fix the words that were recorded. Give a reason. Dates and the order of the steps cannot change.$t$,
     'FINANCE_VIEW', 'en', 956),

    ('ADMIN_FIN_SINKING_TOUR', 'ADMIN', 'Finance', 'Sinking Fund Dues section by section',
     $t$This page shows money that a Sakha owes the Kendra. Only people whose work reaches the Kendra see it.$t$,
     'FINANCE_VIEW', 'en', 960),
    ('ADMIN_FIN_SINKING_REGISTER', 'ADMIN', 'Finance', 'Registering a take-over expenditure as owed by a Sakha',
     $t$Write down that a Sakha owes the Kendra for money spent from its Sinking Fund.$t$,
     'FINANCE_VIEW', 'en', 961),
    ('ADMIN_FIN_SINKING_PAY', 'ADMIN', 'Finance', 'Recording a reimbursement from the Sakha',
     $t$Write down what the Sakha pays back. It can pay all at once or a part at a time.$t$,
     'FINANCE_VIEW', 'en', 962),
    ('ADMIN_FIN_SINKING_REMOVE', 'ADMIN', 'Finance', 'Removing a registration made by mistake',
     $t$Take back a registration. You can do this only while nothing has been paid back against it.$t$,
     'FINANCE_VIEW', 'en', 963)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== Overview =====
    ('ADMIN_FIN_OVERVIEW_TOUR', 1, $s$Look at the left menu. Open the group Finance. Press Overview. A page opens. It is titled "Finance Overview". Only an administrator with a Finance permission sees the Finance group. This page only shows numbers. It has no button that changes anything.$s$, 'admin-screen-finOverview.png', 'The Finance Overview page'),
    ('ADMIN_FIN_OVERVIEW_TOUR', 2, $s$At the top is the financial year bar. Read "The financial year bar at the top of every Finance section" to learn about it.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 3, $s$When you change something in Finance, a green message shows at the top. It goes away by itself after a few seconds.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 4, $s$The card is headed "Finance overview". When the numbers have loaded, small words at its right say "Financial year" and the year. An example is 2026-27.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 5, $s$Financial year is a list of the years. Each year shows its status in brackets. An example is "2026-27 (Open)". The page first shows the year that is Open. If no year is Open, it shows the latest year. Pick another year. The numbers change at once.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 6, $s$Financial scope lets you pick what to look at. Pick "All my scopes" or one scope. A scope shows as its code, a dash and its name. Only Active scopes are in the list.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 7, $s$You see only the money that is inside your own work area. A Sakha administrator sees that Sakha. A Sakha is a local branch. An NSS-wide administrator sees everything.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 8, $s$You see four boxes. They are Income (posted), Expense (posted), Net and Waiting for approval. Net is income minus expense. Under Waiting for approval a small line shows words like "2 transaction(s), 1 transfer(s); 3 draft(s)". The big number counts transactions and transfers that wait for approval. Drafts are counted only in the small line.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 9, $s$Fund balances is a table. Its columns are Fund, Scope, Income, Expense, Transfers in, Transfers out and Balance. Fund shows the code, a dash and the name. A restricted fund also has a tag Restricted. Scope shows the scope code. If there is no fund, you see "No active funds yet."$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 10, $s$By category is a table. Its columns are Type, Finance head, Entries and Total. Entries is how many. If nothing is posted, you see "Nothing posted yet."$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 11, $s$A note under the tables says: "Only posted / settled transactions and executed / completed transfers are counted. Adjustments are recorded but excluded until their rules are decided." So an entry that is still Draft, Pending approval or Approved is not in the money numbers.$s$, NULL, NULL),
    ('ADMIN_FIN_OVERVIEW_TOUR', 12, $s$While the numbers load, a small circle turns. If they cannot load, a red message shows "Failed to load the summary." or the reason the server gives.$s$, NULL, NULL),

    ('ADMIN_FIN_YEARBAR', 1, $s$The same bar is at the top of every Finance section. It starts with the words "Financial year". Next is the year in bold, such as 2026-27. Next is a coloured tag with its status. Then come its start and end dates. Last is one sentence that says what the status means.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 2, $s$The bar shows the current year. The current year is the latest year that is Open. If none is Open, it is the latest year that is Closing. If none is Closing, it is the earliest year that is Planned. If every year is Closed, it is the latest year.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 3, $s$Planned means: "Created but not started: nothing can be recorded yet. It is opened when the year begins."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 4, $s$Open means: "The working year: transactions and transfers can be recorded, approved and posted."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 5, $s$Closing means: "Year-end: no new entries. Finish what is unfinished (drafts, pending approvals, transfers), then close it."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 6, $s$Closed means: "Finished and final: available for reports and audit, nothing can be added."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 7, $s$After the current year, the bar lists the other years that are not Closed yet. Each has its tag. An example is the next year while it is Planned. Closed years are not listed.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARBAR', 8, $s$If there is no financial year at all, the bar says "No financial year exists yet. Create the first one under Years & Scopes." If the years cannot load, a red message says "Failed to load financial years." or the reason given.$s$, NULL, NULL),

    -- ===== Years & Scopes: tour =====
    ('ADMIN_FIN_YEARS_TOUR', 1, $s$Look at the left menu. Open Finance. Press Years & Scopes. A page opens. It is titled "Finance Years & Scopes". It has these cards: Financial years, Closing (year), Sangha by Sangha, and Financial scopes. Press a scope to open it with its funds.$s$, 'admin-screen-finStructure.png', 'The Finance Years & Scopes page'),
    ('ADMIN_FIN_YEARS_TOUR', 2, $s$The card "Financial years" has a table. Its columns are Year, From, To, Status, Transactions and a last column with buttons. Status is a coloured tag: Planned, Open, Closing or Closed. Transactions is how many entries the year holds. If there is no year, you see "No financial year yet."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 3, $s$The last column has one button for the next step of that year. A Planned year has "Open year". An Open year has "Start closing". A Closing year has "Close". A Closed year has no button. Only an administrator who may approve in Finance sees these buttons. Only an NSS-wide administrator may really make the change. Read "Opening, starting to close and closing a financial year".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 4, $s$At the top right of the card is "+ New year". Only an administrator who may approve in Finance sees it. It shows only when a new year can be made. When it cannot, a line says "The next financial year can be created once 2026-27 (Open) is closed." The line names the latest year and its status. Read "Creating a financial year".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 5, $s$The card "Closing 2026-27, Sangha by Sangha" shows only while the current year is Open or Closing. It lists each Sakha and the Kendra with its own closing status. The Kendra is the main centre. Read "Closing the year Sakha by Sakha and for the Kendra".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 6, $s$Next is the card "Financial scopes". A scope is one pocket of money. The page says "A financial scope is a financial context — a Sakha's regular finance, a festival, a special purpose. One organization can have several." A tag at the top right counts the scopes, such as "12 total".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 7, $s$"+ New scope" is at the top right of the card. Only a finance administrator sees it. Read "Creating a financial scope".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 8, $s$Filters help you find a scope. Search takes part of a code or name. Its hint is "Code or name…". Press Enter or Search. Type has these choices: All types, Organization, Event, Special Purpose, Restricted Fund. Status has these choices: All statuses, Draft, Active, Closing, Closed. Press Search to use the filters. Press Reset to clear all three.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 9, $s$The table has these columns: Code, Name, Type, Organization, Funds and Status. Organization is the Sangha that owns the scope. It says "NSS-wide only" when the scope has none. Funds is how many funds. If nothing matches, you see "No financial scopes found." Over 20 scopes are split into pages. You see "Page 1 of 3" with Prev and Next.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 10, $s$Press a row to open the scope. The scope page shows its name, its code and a status tag. It has the buttons Rename, the status buttons (Activate, Start closing or Close) and Back to list. Below are six facts: Type, Organization, Financial year, Parent scope, Funds and Transactions. Financial year says "Spans years" when the scope belongs to no single year. Parent scope shows a dash when there is none.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 11, $s$Under the facts is the card "Funds in this scope". It lists the funds. The columns are Code, Name, Type, Balance, Status and a last column with Edit and status buttons. If there is none, you see "No funds in this scope yet." A restricted fund shows a Restricted tag and its Purpose. A Sinking Fund shows its Sakha. "+ New fund" shows to a finance administrator while the scope is Draft or Active.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_TOUR', 12, $s$A red message shows when a list cannot load. Examples are "Failed to load financial scopes." and "Failed to load funds."$s$, NULL, NULL),

    -- ===== Create a financial year =====
    ('ADMIN_FIN_YEARS_CREATE', 1, $s$Only an NSS-wide administrator who may approve in Finance can make a year. Any other administrator sees this message: "Only NSS-wide administrators can create a financial year."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CREATE', 2, $s$You can make a new year only when the latest year is Closed. You can make only the very next year. The first year ever made can be any year. A year always runs from 1 April to 31 March.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CREATE', 3, $s$Open Years & Scopes. In the card Financial years press "+ New year". A box opens. It has a list called "Starting year". The list has one choice only. It is the next year, such as "2027-28 (next)".$s$, 'admin-fin-year-new-1.png', 'The new financial year box'),
    ('ADMIN_FIN_YEARS_CREATE', 4, $s$A note under the list says: "A financial year always runs 1 April – 31 March, e.g. 2026-27. Only the next one can be created, and only once the last is closed."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CREATE', 5, $s$Press "Create year". While it saves, the button says "Saving…". A green message says "Financial year 2027-28 created (Planned). Open it to start recording." The new year shows in the table as Planned. Press Cancel to close the box and make nothing.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CREATE', 6, $s$If the year is refused, a red message shows in the box. You may see one of these: "Enter a starting year between 2000 and 2100."; "Financial year 2027-28 already exists."; "The latest financial year 2026-27 is OPEN; a new financial year can be created only when the last one is CLOSED."; "The next financial year after 2026-27 is 2027-28; years are created one after another."$s$, NULL, NULL),

    -- ===== Year status =====
    ('ADMIN_FIN_YEARS_STATUS', 1, $s$A year moves one step at a time. The order is Planned, Open, Closing, Closed. Only an administrator who may approve in Finance sees the buttons. Only an NSS-wide administrator may change a year. Others see this message: "Only NSS-wide administrators can change a financial year."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 2, $s$Open Years & Scopes. In the last column of the year, press the button. It says "Open year" for a Planned year. It says "Start closing" for an Open year. It says "Close" for a Closing year. A window opens. Its heading is the name of the step. Under it is a line such as "Year 2027-28 → Open".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 3, $s$The window has a box "Remarks". It is marked "(optional)". Its hint is "Reason, resolution or order reference". Type a remark if you want one.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 4, $s$Press the button with the name of the step. This confirms it. It says "Saving…" while it works. Or press Cancel to change nothing. A green message says, for example, "Year 2027-28: Open." If something stops it, a red message shows in the window.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 5, $s$Some scopes move on by themselves. This happens when a year is opened. It also happens when a year is closed while a later year is already Open. Every Draft or Active scope of an earlier Closed year moves to the Open year, with its funds. The green message then adds words such as "3 scope(s) and their 5 fund(s) moved on to 2027-28." Some scopes stay where they are. These are a scope that spans years, a scope that is Closing or Closed, and a scope of a year that is not closed yet. A fund's balance carries over by itself.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 6, $s$"Start closing" means no new entries in that year. People finish what is unfinished: drafts, pending approvals and transfers. Each Sakha and the Kendra closes its own books. Read "Closing the year Sakha by Sakha and for the Kendra".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 7, $s$"Close" is refused until every Sakha and the Kendra with activity in the year has closed its books. The red message starts with "Cannot close the financial year, every Sakha and the Kendra must close its own books first -". Then it names each Sangha with unfinished work and the entries in its way. It also names unfinished work on scopes that belong to no Sangha. A Sangha with nothing unfinished closes along with the year.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 8, $s$A step out of order is refused. The message looks like this: "Invalid year transition OPEN -> CLOSED. Allowed from OPEN: CLOSING."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_STATUS', 9, $s$Once a year is Closed, nothing can be added to it. After that, a new year can be made.$s$, NULL, NULL),

    -- ===== Sangha by Sangha closing =====
    ('ADMIN_FIN_YEARS_CLOSING', 1, $s$The year is one record. The NSS-wide authority opens it and closes it. On top of that, each Sakha closes its own books for the year. Each Sakha Asana does too. So does the Kendra. They close one by one.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 2, $s$Open Years & Scopes. Find the card "Closing 2026-27, Sangha by Sangha". It shows only while the current year is Open or Closing. Its note says: "Each Sakha and the Kendra closes its own books for the year. Start closing: no new entries, finish what is in progress (transactions, transfers, receipts, payments, online payments). Close: nothing may be left unfinished. The year itself closes once every Sangha with activity in it has closed."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 3, $s$If no Sakha or Kendra has recorded anything yet, you see "No Sakha or Kendra has recorded anything in this year yet." If they have, a table lists the Sanghas inside your work area. A Sakha administrator sees only that Sakha.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 4, $s$The columns are Sangha, Entries, Unfinished, Status and a button. Sangha shows the name and its type. Entries is a count such as "5 transaction(s), 1 transfer(s)". Unfinished shows what is not done, such as "2 transaction(s), 1 draft receipt(s)". It can count transactions, transfers, draft receipts, payments and online payments. It shows a dash when nothing is left. Status is Open, Closing or Closed. Closed shows the date under it.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 5, $s$The button shows only for a finance administrator of that Sangha. That means the seated Treasurer, President or Secretary of that Sakha, or an admin who was given a Finance role, or the NSS ERP Administrator. It shows only while the year is Open or Closing. On an Open Sangha it says "Start closing". On a Closing Sangha it says "Close books".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 6, $s$Press "Start closing". A window asks "Start closing the Sangha for 2026-27? It takes no new entries or transfers in that year; what is in progress can still be finished." The window shows the Sangha's name. Press "Start closing" to say yes. A green message says, for example, "Sakha name: closing for 2026-27."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 7, $s$Press "Close books". A window asks "Close the books of the Sangha for 2026-27? Nothing more can be recorded for it in that year." Press the red "Close books" button. A green message says, for example, "Sakha name: closed for 2026-27."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 8, $s$"Close books" is refused while anything is unfinished. The red message starts with "<Sangha> cannot close its books for 2026-27 yet:". Then it names the work with its numbers. An example is "2 transaction(s) still DRAFT / PENDING_APPROVAL / APPROVED: FTX12 (DRAFT, EKM-ORG) ... and 3 more". These kinds of work count: transactions, transfers not COMPLETED, REJECTED or CANCELLED, receipts that are still a DRAFT, payments not COMPLETED or CANCELLED, and online payments that can still be paid or are paid but not booked.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 9, $s$A Sangha closes without waiting for another Sangha. One thing is shared. It is a transfer between their scopes. Such a transfer stops both Sanghas from closing until it is finished. It shows as "source scope -> destination scope".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 10, $s$A Sangha that is Closing takes no new entry or transfer for that year. A Sangha that is Closed takes nothing at all for that year.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 11, $s$Sometimes the year is already Closing. Then the last Sangha closes its books. The year then closes by itself. The green message says "<Sangha> has closed its books. That was the last one, so financial year 2026-27 is now closed."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_CLOSING', 12, $s$Someone who is not a finance administrator of that Sangha sees this message: "Only a finance administrator can close this Sangha's financial year: the Treasurer, President or Secretary of the Sakha, or an admin who has been given a Finance role."$s$, NULL, NULL),

    -- ===== New scope =====
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 1, $s$Only a finance administrator can make a scope. That is the seated Treasurer, President or Secretary of a Sakha, for that Sakha. It is also an admin who was given a Finance role, within that role's reach. It is also the NSS ERP Administrator. Being an administrator is not enough. Anyone else does not see "+ New scope". If they try anyway, they see "Only a finance administrator can create a financial scope: the Treasurer, President or Secretary of the Sakha, or an admin who has been given a Finance role."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 2, $s$Open Years & Scopes. Press "+ New scope". The card "New financial scope" opens. Its note says "A financial scope is a financial context — a Sakha's regular finance, a festival, a special purpose. One organization can have several."$s$, 'admin-fin-scope-new-1.png', 'The New financial scope card'),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 3, $s$Scope code is grey. It says "Made automatically: the Sakha's code + ORG". ORG is the short code of the type you choose. You cannot type in this box.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 4, $s$Type the Scope name. You must fill it in.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 5, $s$Choose the Type. The choices are Organization, Event, Special Purpose and Restricted Fund. It starts as Organization.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 6, $s$Financial year is grey. It shows the current year. A note says "The current financial year, set for you." If there is no current year, it says "None: there is no current financial year".$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 7, $s$Next is Organization. Type part of the Sangha's name in the box with the hint "Search by organization name…". A list appears. Press the Sangha you want. The box then says "Owned by" and the Sangha, with a Clear button. The label says "Organization (optional)" unless the Type is Organization. An Organization scope must name its Sangha. Your work may be limited to one Sangha. Then it is chosen for you, and the note says "Your administration is limited to this Sangha, so its scopes belong to it." If not, the note says "Who may see and manage this scope's money follows this organization. Without one, only NSS-wide administrators can."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 8, $s$Parent scope is optional. Leave "None", or choose an Active scope. It shows as its code, a dash and its name.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 9, $s$Press "Create scope". It says "Saving…" while it works. A green message says "Scope EKM-ORG created and active." It shows the real code. The new scope opens. A scope made on this page is Active at once. Press Cancel to close the card.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_NEW', 10, $s$You may see these red messages: "The scope name is required."; "An organization scope must name its organization."; "A new financial scope is made in the current financial year, 2026-27 (OPEN), and only there."; "The current financial year 2026-27 is CLOSED; a new financial scope needs a year that is not CLOSED."; "There is no financial year yet; create one first."$s$, NULL, NULL),

    -- ===== Scope edit =====
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 1, $s$Open Years & Scopes. Press the row of a scope. The scope opens.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 2, $s$To rename it, press Rename. An administrator who may record finance sees it, while the scope is Draft or Active. A box "Scope name" opens with the present name. Change the name. Press Save, or press Cancel. The code never changes. If the name is empty, a red message says "The name cannot be blank." A Closing or Closed scope cannot be edited. You see "A CLOSED financial scope can no longer be edited."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 3, $s$The status buttons are beside Rename. Only an administrator who may approve in Finance sees them. A Draft scope has "Activate". An Active scope has "Start closing". A Closing scope has "Close". A window asks for Remarks. Remarks are optional. Press the button with the step's name to say yes. A green message says, for example, "Scope EKM-ORG: Active."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 4, $s$"Close" is refused while the scope has unfinished work. The red message starts with "Cannot close the financial scope:". Then it names the transactions, transfers, receipts, payments and online payments in the way.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 5, $s$A scope that is not Draft or Active cannot take new funds. You see a message such as "A CLOSING financial scope cannot take new funds."$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_SCOPE_EDIT', 6, $s$Press "Back to list" to go back to the list of scopes.$s$, NULL, NULL),

    -- ===== Fund from inside a scope =====
    ('ADMIN_FIN_YEARS_FUND_NEW', 1, $s$Only a finance administrator sees "+ New fund". It shows on the scope's page while the scope is Draft or Active. Read "Creating a fund" to learn who is a finance administrator.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_FUND_NEW', 2, $s$Open the scope. In the card "Funds in this scope" press "+ New fund". A form opens. The scope is the one you have open.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_FUND_NEW', 3, $s$Fund code is grey. It says "Made automatically: the Sakha's code + GEN". GEN is the short code of the type. Type the Fund name. You must fill it in. Choose the Fund type. It starts as General.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_FUND_NEW', 4, $s$Look at Restriction. Tick "Restricted — may be spent only for its stated purpose" if the money may be used for one purpose only. A box Purpose then appears. It says "What this money may be used for". A restricted fund must say its purpose.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_FUND_NEW', 5, $s$Choose the Fund type Sinking Fund. A box "Sakha (Sinking Fund)" appears. Type the Sakha's name in the box with the hint "Search by Sakha name…". Press the Sakha in the list. Clear removes your choice. Your work may be limited to one Sakha. Then it is chosen for you.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_FUND_NEW', 6, $s$Press "Create fund". It says "Saving…" while it works. Or press Cancel. A green message says "Fund EKM-GEN created and active." If the scope is not active, it says "Fund EKM-GEN created as a draft: its scope is not active yet." A fund is Active only inside an Active scope.$s$, NULL, NULL),
    ('ADMIN_FIN_YEARS_FUND_NEW', 7, $s$You may see these red messages: "The fund name is required."; "A restricted fund must state its purpose."; "A Sinking Fund must name its Sakha."; "Choose the financial scope this fund belongs to."; "A CLOSED financial scope cannot take new funds."; "A Sinking Fund must name the Sakha it belongs to (FIN-BR-023/024)."$s$, NULL, NULL),

    -- ===== Funds: tour =====
    ('ADMIN_FIN_FUNDS_TOUR', 1, $s$Look at the left menu. Open Finance. Press Funds. A page opens. It is titled "Finance Funds". The card is headed "Funds". Its note says "A fund is a labelled part of a scope's money, for example a Sinking Fund or a restricted donation. Every entry can name the fund it belongs to."$s$, 'admin-screen-finFunds.png', 'The Finance Funds page'),
    ('ADMIN_FIN_FUNDS_TOUR', 2, $s$At the top right is "+ New fund". Only a finance administrator sees it. Read "Creating a fund".$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_TOUR', 3, $s$Look at Sangha. Your work may be limited to one Sangha. Then a box "Sangha" shows its name. You cannot change it. If not, you see a search box "Sangha (optional: leave empty to see every Sangha in your scope)". Its hint is "Search by Sangha name…". Press a Sangha in the list. The page then says "Showing <name> only." It has a Show all button.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_TOUR', 4, $s$You see four tiles. They are "Total funds", "Active", "Restricted" and "Balance". Balance is in rupees. When a filter is on, the first tile says "Funds found". When there is more than one page, the last three tiles say "(this page)". They count only the funds on the page you see.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_TOUR', 5, $s$These filters are there. Search says "Fund code or name". It works as you type. Scope says All scopes. Type says All types. Status has these choices: All statuses, Draft, Active, Inactive. Restriction has these choices: Any, Restricted, Not restricted. "Clear filters" shows when any filter is on.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_TOUR', 6, $s$The table has these columns: Fund, Scope, Type, Balance, Status and a last column. Fund shows the name and the code in small letters. It shows a Restricted tag if the fund is restricted. It shows "Purpose: ...". For a Sinking Fund it also shows "Sakha: ...". Scope shows the scope's code and name. Balance counts only posted and settled entries. It also counts executed and completed transfers.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_TOUR', 7, $s$The last column has Edit. An administrator who may record finance sees it. It is not on an Inactive fund. The last column also has status buttons. An administrator who may approve in Finance sees them. A Draft fund has Activate. An Active fund has Deactivate. Read the tasks "Changing a fund's name or purpose" and "Activating and deactivating a fund".$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_TOUR', 8, $s$If there is no fund, you see 'No funds yet. Use "+ New fund" to add one.' If the filters match nothing, you see "No fund matches these filters." A page holds 25 funds. You see "Page 1 of 2" with Prev and Next. A red message shows if the list cannot load. It says "Failed to load funds."$s$, NULL, NULL),

    -- ===== Funds: new =====
    ('ADMIN_FIN_FUNDS_NEW', 1, $s$Only a finance administrator can make a fund. That is the seated Treasurer, President or Secretary of the Sakha that owns the scope, for that Sakha. It is also an admin who was given a Finance role, within its reach. It is also the NSS ERP Administrator. Others do not see "+ New fund". If they try anyway, they see "Only a finance administrator can create a fund: the Treasurer, President or Secretary of the Sakha, or an admin who has been given a Finance role."$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 2, $s$Open Funds. Press "+ New fund". A form headed "New fund" opens above the list.$s$, 'admin-fin-fund-new-1.png', 'The New fund form'),
    ('ADMIN_FIN_FUNDS_NEW', 3, $s$Choose the Financial scope. This is the scope the fund belongs to. The list starts with "Select the scope this fund belongs to…". It shows Draft and Active scopes as code, a dash and name. A Draft one ends with "(draft)". The note says "A fund lives in exactly one scope. Only draft and active scopes can take new funds." The page picks a scope for you when it can. It picks the scope you are filtering on. If none, it picks the first Active Organization scope. If none, it picks the only open scope.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 4, $s$Fund code is grey. It says "Made automatically: the Sakha's code + GEN". GEN is the short code of the type. A number 2, 3 and so on is added if the scope already has a fund of that type. You cannot type in this box.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 5, $s$Type the Fund name. You must fill it in.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 6, $s$Choose the Fund type. The choices are General, Sinking Fund, Publication, Specific Purpose, Membership Subscription, Pranami, Donation, Grant, Property Income and Miscellaneous. It starts as General.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 7, $s$Look at Restriction. Tick "Restricted — may be spent only for its stated purpose" for money that is for one purpose only. A box Purpose appears. Its hint is "What this money may be used for". You must fill it in. You can decide the restriction now. You cannot change it later on this page.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 8, $s$Choose the type Sinking Fund. A box "Sakha (Sinking Fund)" appears. Type the Sakha's name in the box with the hint "Search by Sakha name…". Press the Sakha. Its name shows with a Clear button. A Sinking Fund must name a Sakha. It can be a Sakha Sangha or a Sakha Asana. Your work may be limited to one Sakha. Then it is chosen for you. You cannot clear it.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 9, $s$Press "Create fund". It says "Saving…" while it works. Or press Cancel. A green message says "Fund EKM-GEN created and active." Or it says "Fund EKM-GEN created as a draft: its scope is not active yet." The list updates.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_NEW', 10, $s$You may see these red messages inside the form: "The fund name is required."; "A restricted fund must state its purpose."; "A Sinking Fund must name its Sakha."; "Choose the financial scope this fund belongs to."; "A CLOSED financial scope cannot take new funds."; "A Sinking Fund must name the Sakha it belongs to (FIN-BR-023/024)."$s$, NULL, NULL),

    -- ===== Funds: edit =====
    ('ADMIN_FIN_FUNDS_EDIT', 1, $s$Edit shows to an administrator who may record finance. It shows on every fund that is not Inactive.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_EDIT', 2, $s$Press Edit on the fund's row. You can do this on Funds, or in the card "Funds in this scope". The name turns into a box. If the fund is restricted, a second box "Purpose" appears.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_EDIT', 3, $s$Change the name or the purpose. Press Save. Or press Cancel to change nothing. If the name is empty, a red message says "The name cannot be blank." If a restricted fund has no purpose, you see "A restricted fund must state its purpose."$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_EDIT', 4, $s$You can change only the name and the purpose. You cannot change the type, the scope, or whether it is restricted. An Inactive fund cannot be edited. You see "An INACTIVE fund can no longer be edited."$s$, NULL, NULL),

    -- ===== Funds: status =====
    ('ADMIN_FIN_FUNDS_STATUS', 1, $s$Only an administrator who may approve in Finance sees these buttons. A fund goes from Draft to Active. Then it goes from Active to Inactive. There is no way back from Inactive.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_STATUS', 2, $s$Press "Activate" on a Draft fund. Or press "Deactivate" on an Active fund. A window opens. The step's name is its heading. Under it is a line such as "Fund EKM-GEN → Active". Remarks are optional. The hint is "Reason, resolution or order reference".$s$, 'admin-fin-fund-status-1.png', 'The Activate fund window'),
    ('ADMIN_FIN_FUNDS_STATUS', 3, $s$Press the button with the step's name to say yes. Or press Cancel. A green message says, for example, "Fund EKM-GEN: Active."$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_STATUS', 4, $s$A fund can be made Active only inside an Active scope. If not, a red message shows in the window. It says "A fund can only be activated inside an ACTIVE financial scope."$s$, NULL, NULL),

    -- ===== Funds: find =====
    ('ADMIN_FIN_FUNDS_FIND', 1, $s$Open Funds. In Search type part of a fund's code or name. The list changes after a moment. You press nothing.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_FIND', 2, $s$Use Scope, Type, Status and Restriction to make the list shorter. Scope lists the scopes of the Sangha you chose. If you chose none, it lists every scope you may see.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_FIND', 3, $s$To see one Sangha only, search for it in the Sangha box. Press it. Press "Show all" to go back. A Sakha administrator always sees only that Sakha.$s$, NULL, NULL),
    ('ADMIN_FIN_FUNDS_FIND', 4, $s$Press "Clear filters" to take the filters off. The tile "Funds found" goes back to "Total funds".$s$, NULL, NULL),

    -- ===== Budget: tour =====
    ('ADMIN_FIN_BUDGET_TOUR', 1, $s$Look at the left menu. Open Finance. Press Annual Budget. A page opens. It is titled "Kendra Annual Budget". The card is called "Annual budget". Its note says: "A Sakha keeps a plan of its year: a planned amount for each head, shown against what is actually booked. The Kendra's Governing Body passes an annual budget. The draft goes to the Advisory Board for its considered views first; the budget then shows how the year is going against it."$s$, 'admin-screen-finBudget.png', 'The Annual Budget page'),
    ('ADMIN_FIN_BUDGET_TOUR', 2, $s$Every administrator who has Finance sees this page. You see only the budgets of the Sanghas inside your work area. The Kendra's finance people see the Kendra's budget. A Sakha's finance people see their own Sakha's plan.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 3, $s$At the top right is "+ Start a budget". An administrator who may record finance sees it. It shows when a money year can still take a budget. Read "Starting a budget".$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 4, $s$The list has these columns: Year, Status, Referred, Advisory Board, Resolution and an Open button. Year shows the Sangha's name under it. Status is a tag for the Kendra's budget. For a Sakha's budget it is the word "Plan". Referred is the date it went to the Advisory Board. Advisory Board is the number of its reply letter and the date. Resolution is the Governing Body's resolution and its date. If there is none, you see 'No budget to show yet. Use "+ Start a budget" to begin one for a financial year.'$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 5, $s$Press Open to see one budget. It is headed "Budget 2026-27". The status tag is only for the Kendra. The Sangha's name is under it. The buttons are "Edit budget" and "Back to the list". An administrator who may record finance sees "Edit budget".$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 6, $s$A Kendra budget shows a row of four steps. They show where the budget stands. The steps are Draft, Referred to the Advisory Board, Advisory Board's views on file, Passed by the Governing Body. A finished step has a tick. Under the row, "Next:" tells you what to do. It says "Add the budget lines, then refer the draft to the Advisory Board." or "Refer the draft to the Advisory Board." or "Record the Advisory Board's considered views." or "Record the Governing Body's resolution passing the budget."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 7, $s$After the budget is sent, rows show the facts. "Referred to the Advisory Board" shows the date, "letter" and its number, and "Advisory Board's copy" with the number of its copy. "Advisory Board's reply" shows the number, the date and "Kendra's copy". "What it said" shows its words. "Governing Body resolution" shows the reference and the date.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 8, $s$You see five tiles. They are Planned income, Planned spending, Planned surplus, Income so far and Spent so far. "So far" counts only posted and settled entries of that year.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 9, $s$Next is the card "Budget lines". Its note says: One planned amount for each head. "So far" counts only posted and settled entries of this year. A line is a guide: spending above it is flagged, never blocked. The table has these columns: Head, Planned, So far, Left and a last column.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 10, $s$A Head cell shows the head's name. Next it shows the direction, Income or Expense, and its code. If the money booked is above the line, a red tag "Over budget" shows. Any note shows too. "So far" shows the amount and "N% of the line". "Left" turns red when it is below zero. If there is no line, you see "No lines yet."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 11, $s$Under the table, "Booked on heads with no budget line" lists money booked on heads that have no line. This is for your information: "this money is real and counts in the totals above, but the budget has no line for it."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 12, $s$A Kendra budget shows more cards below. They are "Correct what was recorded" and "Record the next step". Each has its own task in this guide.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_TOUR', 13, $s$A red message shows at the top when something cannot load or cannot be done. Examples are "Failed to load the budgets." and "Failed to load the budget."$s$, NULL, NULL),

    -- ===== Budget: start =====
    ('ADMIN_FIN_BUDGET_START', 1, $s$An administrator who may record finance can start a budget. They must work inside that Sangha. For the Kendra, its finance people do it. For a Sakha, its seated Treasurer, President or Secretary does it. An admin who was given a Finance role can also do it. One Sangha has one budget a year.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_START', 2, $s$Open Annual Budget. Press "+ Start a budget". A box opens.$s$, 'admin-fin-budget-start-1.png', 'The Start a budget box'),
    ('ADMIN_FIN_BUDGET_START', 3, $s$Look at "For which Sangha". Leave it empty for the Kendra's budget. The page says "Left empty, the budget is the Kendra's." Or type a Sakha's name in the box with the hint "The Kendra - or search for a Sakha…". Press the Sakha. Clear removes your choice. Your work may be limited to one Sakha. Then it is chosen for you.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_START', 4, $s$"Financial year" is grey. It shows the current year. A note says "The current financial year, set for you." If that year already has a budget for this Sangha, it says "The current financial year already has its budget; open it from the list." If there is no current year, it says "No current financial year".$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_START', 5, $s$Sometimes the next year exists, is not Closed, and has no budget yet. Then a list "Or prepare in advance for" appears. It has two choices. One is the current year, shown as "... - current". The other is the next year, shown as "... - next year, in advance".$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_START', 6, $s$Press "Start the budget". The button stays grey until a year is chosen. Press Cancel to close the box. A green message says "Budget started. Add the budget lines, then refer the draft to the Advisory Board." The new budget opens. A Sakha's plan has no sending step. Its message says "Budget plan started. Add the budget lines."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_START', 7, $s$You may see these red messages in the box: "There is no current financial year to start a budget for."; "That financial year is CLOSED; a budget cannot be started for it."; "This financial year already has a budget for this Sangha."; "Only the Kendra and a Sakha have an annual budget (no rule is invented for the other levels, FIN-BR-044)."$s$, NULL, NULL),

    -- ===== Budget: lines =====
    ('ADMIN_FIN_BUDGET_LINES', 1, $s$Open the budget. Press "Edit budget". You can do this in every status. A form "Add a line" appears in the card "Budget lines".$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 2, $s$A Kendra budget may have gone to the Advisory Board already. Or it may have passed. Then a box "Reason for changing the budget" appears first. You must fill it in. Its note says you may still change the budget. It says each change is kept with this reason and the old and new amounts. A Sakha's plan needs no reason.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 3, $s$Choose a Head from the list "Select…". Each choice reads "Head name (Income)" or "(Expense)". The list offers only the Sangha's Active heads that have no line yet. When every head has a line, a note says "Every head already has a line; use Change on a line to alter its amount."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 4, $s$Type the Planned amount. It must be above zero. It can have two decimals at most, such as "0.00". Note is optional. Write a short remark about the line.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 5, $s$Press "Add the line". A green message says "Budget line saved." To change an amount, press Change on the row. The form is headed "Change this line". You cannot change the head. The button says "Save the change". Press Cancel to stop editing. What you typed is dropped.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 6, $s$To remove a line, press Remove on its row. A window "Remove budget line" asks "Remove the budget line for <head>?" Press the red Remove. A green message says "Budget line removed."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 7, $s$You may see these red messages: "Choose the head."; "Amount must be a positive amount with at most two decimals."; "Say why the line is changing (the reason box above the lines)."; "Say why the line is being removed (the reason box above the lines)."; and messages from the server, such as "The budget is REFERRED; say why the line is being changed (the reason is kept in the record)."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 8, $s$The Sangha may have no heads yet. Then a note says "The Kendra has no finance heads yet. Add them under Finance > Heads, then come back." Someone who cannot set up finance sees "... Someone who can configure finance must add them first (Finance > Heads)." Heads are set up in the Heads & Accounts section of the Finance menu.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_LINES', 9, $s$The budget is a guide. Spending above a line is flagged. So is spending on a head with no line. The flag says "Over budget". Nothing is ever stopped.$s$, NULL, NULL),

    -- ===== Budget: refer =====
    ('ADMIN_FIN_BUDGET_REFER', 1, $s$The Kendra's Governing Body passes the annual budget. But first the draft goes to the Advisory Board for its considered views. This task is for the Kendra budget only. A Sakha's plan has no steps. An administrator who may record finance inside the Kendra's work area can do this. The Kendra's Treasurer and Secretary hold this by their seats.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_REFER', 2, $s$Open the Kendra budget while it is Draft. First add at least one budget line. If you do not, the button stays grey. A note says "Add at least one budget line first."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_REFER', 3, $s$Look at the card "Record the next step". Its note says "Referring files a numbered letter from the Kendra to the Advisory Board in Correspondence, and the Advisory Board receives its own copy, automatically."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_REFER', 4, $s$Look at "Date sent (today if left empty)". Leave it empty to use today. Or pick the date it was sent. The date cannot be in the future.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_REFER', 5, $s$Press "Refer to the Advisory Board and file the letter". A green message says "Referred to the Advisory Board. The letter is filed in Correspondence." The status changes to "Referred to Advisory Board". The letter number shows.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_REFER', 6, $s$You may see these red messages: "Add at least one budget line before referring the draft to the Advisory Board."; "The referral date cannot be in the future; record it when it has happened."; "The budget is REFERRED; referring it to the Advisory Board is possible only while it is DRAFT."$s$, NULL, NULL),

    -- ===== Budget: views =====
    ('ADMIN_FIN_BUDGET_VIEWS', 1, $s$The budget status is "Referred to Advisory Board". The card "Record the next step" then asks for the Advisory Board's reply. Its note says "Recording the reply files the Advisory Board's numbered letter to the Kendra in Correspondence (a reply to its copy of the referral). That number becomes the reference; nothing to type."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_VIEWS', 2, $s$Look at "Date of its reply (today if left empty)". Leave it empty to use today. Or pick a date. The date cannot be before the referral date. It cannot be in the future.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_VIEWS', 3, $s$In "What the Advisory Board said" write its views in your own words. You must fill it in.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_VIEWS', 4, $s$Press "Record the reply and file it". A green message says "The Advisory Board's views are on file. Its reply is filed in Correspondence." The status changes to "Advisory views on file".$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_VIEWS', 5, $s$You may see these red messages: "Enter what the Advisory Board said."; "The Advisory Board's views cannot be dated before the draft was referred to it."; "The date of the Advisory Board's views cannot be in the future; record it when it has happened."$s$, NULL, NULL),

    -- ===== Budget: pass =====
    ('ADMIN_FIN_BUDGET_PASS', 1, $s$The budget can pass only after the Advisory Board's views are on file. These are its considered views. They are not a veto. The Governing Body decides.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_PASS', 2, $s$The status is "Advisory views on file". The card "Record the next step" then shows two boxes. One is "Governing Body resolution". Its hint is "Resolution reference". The other is "Date of the resolution". The date cannot be before the Advisory Board's reply. It cannot be in the future.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_PASS', 3, $s$Press "Record that the budget is passed". A green message says "The budget is passed." The status changes to Passed. The budget is final. You can still change lines, with a reason.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_PASS', 4, $s$You may see these red messages: "Enter the Governing Body's resolution reference and its date."; "The Governing Body's resolution cannot be dated before the Advisory Board's views."; "The budget is DRAFT; passing it (the Advisory Board's views must be on file first) is possible only while it is VIEWS_RECEIVED."$s$, NULL, NULL),

    -- ===== Budget: back to draft =====
    ('ADMIN_FIN_BUDGET_BACK', 1, $s$You can take a changed draft back until the budget has passed. The status must be "Referred to Advisory Board" or "Advisory views on file". Then the card "Record the next step" has a link "Send back to draft…". A Passed budget cannot be sent back.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_BACK', 2, $s$Press the link. A box asks "Why does the draft go back?" Type the reason. You must fill it in.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_BACK', 3, $s$Press "Send back to draft". Or press Cancel. A green message says "Sent back to draft. Refer it again once it is changed." The page no longer shows the referral facts. The record keeps them. The letters already filed stay in Correspondence. When you refer again, a new letter is filed.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_BACK', 4, $s$If the reason is empty, a red message says "Say why the draft goes back."$s$, NULL, NULL),

    -- ===== Budget: correct =====
    ('ADMIN_FIN_BUDGET_CORRECT', 1, $s$The card "Correct what was recorded" shows on a Kendra budget. It shows once the Advisory Board's views are on file. It also shows after the budget has passed. Its note says "A slip in the Advisory Board's summary or in the resolution reference can be put right, with a reason. The old text and the reason stay in the record; the Correspondence letters are not rewritten."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_CORRECT', 2, $s$Press "Correct…". You see these boxes: "What the Advisory Board said" (the summary), "Governing Body resolution reference" and "Why is it being corrected?". The resolution box shows only when the budget has Passed. You must fill in the reason.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_CORRECT', 3, $s$Change the text. Press "Save the correction". Or press Cancel. A green message says "Corrected. The reason and the old text are kept in the record." The status does not change.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_CORRECT', 4, $s$You may see these red messages: "Say why it is being corrected."; "Change the summary or the resolution reference first." The second one means nothing was changed.$s$, NULL, NULL),

    -- ===== Budget: Sakha =====
    ('ADMIN_FIN_BUDGET_SAKHA', 1, $s$A Sakha has its own budget. A Sakha is a local branch. A Sakha Asana has one too. It is a plan of the year. Each head has a planned amount. The page shows it next to what is really booked.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_SAKHA', 2, $s$It has no steps. There is no sending to the Advisory Board. There is no Governing Body resolution. A change needs no reason. The list shows "Plan" instead of a status. The page does not show the steps row. It does not show the "Record the next step" card. It does not show the "Correct what was recorded" card. Every change is still kept with the old and new amount.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_SAKHA', 3, $s$Start it with "+ Start a budget". Add lines as shown in "Adding, changing and removing budget lines". For a Sakha's administrator, the Sakha is already chosen.$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_SAKHA', 4, $s$A Sakha's budget does not use up the Kendra's year. Each Sangha has one budget a year. Only the Kendra and Sakhas have budgets here. Other levels are refused. The message is "Only the Kendra and a Sakha have an annual budget (no rule is invented for the other levels, FIN-BR-044)."$s$, NULL, NULL),
    ('ADMIN_FIN_BUDGET_SAKHA', 5, $s$Someone may try a Kendra step on a Sakha's plan. The server then says "A Sakha's budget is a plan with no steps to record; the Advisory Board referral and the Governing Body's resolution are the Kendra's (FIN-BR-041)."$s$, NULL, NULL),

    -- ===== Approval rules: tour =====
    ('ADMIN_FIN_RULES_TOUR', 1, $s$Look at the left menu. Open Finance. Press Approval Rules. A page opens. It is titled "Finance Approval Rules". The card is called "Approval rules". Its note says "Who approves an entry or a transfer. Every organization starts with the rule of its level. A change applies to that one organization only and takes effect when its President approves it."$s$, 'admin-screen-finRules.png', 'The Finance Approval Rules page'),
    ('ADMIN_FIN_RULES_TOUR', 2, $s$Only the NSS ERP Administrator sees two buttons. They are "One organization" and "Starting rule of a level". The first shows the rule of one organization. The second shows the starting rule. Every organization of a level uses it until it makes its own.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 3, $s$Look at Organization. Type a Sangha's name in the box with the hint "Search for a Sakha, the Kendra …". Press the Sangha. The note says "Choose the organization whose rule you want to see." Clear removes your choice. For a Sakha administrator, the Sakha is chosen. It cannot be changed. In the other mode, "Level" is a list. It starts with "Choose a level …".$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 4, $s$Two buttons choose which rule you look at. "Pranami in and out" says "Who approves Pranami received (a donation, for example) or paid out (an expense, for example)." "Moving Pranami between accounts" says "Who approves moving Pranami from one of this Sangha's accounts to another of its accounts." Until you choose someone, you see "Choose an organization to see who approves its entries and transfers."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 5, $s$The rule card is headed "Entries" or "Transfers". It has a tag. The tag says "Own rule of this organization" or "Starting rule of the level". Its note says "In order: each step must approve before the next one. The seat is read at the moment of approving."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 6, $s$The table has three columns: Step, Approves and Comes from. Step is a number. Approves shows the seat, such as Treasurer. It shows "Now:" and the name of the person in the seat. It says "(acting for ...)" when someone acts for another. It says "vacant" when the seat is empty. Where it applies, it also says "May approve alone inside the Treasurer's limit".$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 7, $s$Comes from shows where the step comes from. It has a tag: "Bye-Law", "Reading of the Bye-Law" or "NSS rule". A tag "Locked" shows when the step is taken from the Bye-Law. There is also a reference text. A note says "A step marked Locked comes from the Bye-Law and cannot be changed by anyone."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 8, $s$Read this line: "The person who approves a step is whoever Governance says sits in that seat, or has been named to act on its behalf. If nobody does, the step waits."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 9, $s$"Propose a change" is at the top right of the rule card. Only someone who may propose sees it. It shows only when no change is waiting. When a change is waiting, a green box says "A change to this rule is waiting for approval (see the list below)."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 10, $s$The card "Proposed changes" says "Click a row to read it. Every proposal and decision is kept." The columns are Proposal, Status, Proposed by and Decided by. Proposal shows its reference and kind, with the reason under it. Status is Waiting for approval, Approved, Rejected or Withdrawn. If there is none, you see "No change has been proposed yet."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 11, $s$Press a proposal. Its card opens. It shows the reference and a status tag. It shows the organization or level, and "entries" or "transfers". It shows the reason. It shows the steps with Step and Approves. It shows "Remarks: ..." if there are any. It has a Close button. The person who may decide or withdraw also sees a box "Remarks (required to reject)" and the buttons Approve, Reject and Withdraw.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_TOUR', 12, $s$A red message shows when something cannot load. Examples are "Failed to load the rule." and "Failed to load the proposal."$s$, NULL, NULL),

    -- ===== Rules: propose =====
    ('ADMIN_FIN_RULES_PROPOSE', 1, $s$Some people may propose a change. For an organization's own rule, it is its President, by the seat he or she holds now. It can also be its administrator who may configure finance inside that organization. For the starting rule of a level, only the NSS ERP Administrator may propose. Others see "Only the President of this organization or its administrator can propose a change to its approval rules." or "Only the NSS ERP Administrator can propose a change to the default rules of a level."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 2, $s$Open Approval Rules. Choose the organization. The NSS ERP Administrator instead chooses "Starting rule of a level" and the level. Then choose "Pranami in and out" or "Moving Pranami between accounts".$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 3, $s$Press "Propose a change". A card "Propose a change" opens. Its note says "The first step is always the Treasurer. Seats and who sits in them come from Governance, so only the order of the steps is decided here. Nothing is saved until you press "Propose this change" at the bottom."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 4, $s$Each step reads "Step 1 is approved by". A list follows. It is called "Who approves this step". Its first choice is "Choose a seat …". The list shows each seat with the person in it. Examples are "President — Name" and "Treasurer — vacant". A seat already used in another step is not offered again. Step 1 is the Treasurer. You cannot change it. A step marked "Locked - from the Bye-Law" cannot be changed.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 5, $s$On step 1, tick or untick "Can approve alone when the amount is within the Treasurer's limit".$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 6, $s$"+ Add a step" adds a step at the end. A rule has 5 steps at most. Each step needs a different seat. So the button is missing when every seat is used. "Remove this step" shows on the last step only. It never shows on step 1 or on a locked step.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 7, $s$A note says "If a seat is empty, its step waits until Governance seats someone or names a person to act on the seat's behalf. Finance does not keep a list of stand-ins."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 8, $s$Answer "Why is the rule being changed?" You must fill it in.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 9, $s$Press "Propose this change". It says "Sending …" while it works. Or press Cancel. A green message says "Proposed. It takes effect when the approver gives approval." The approver is the President of the organization. For a level's starting rule, the approver is the Kendra's President. If you are that President, your proposal is your approval. The message then says "Approved and in force from now (version 2)." The proposal opens in a card.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_PROPOSE', 10, $s$You may see these red messages: "A rule needs at least one step."; "The first step is always the Treasurer's."; "Choose the seat for step 2."; "Each step must be approved by a different seat."; "Nothing has been changed."; "Say why the rule is being changed."; "A change to this rule is already waiting for approval: decide or withdraw it first."; "Step 2 (President) comes from the Bye-Law ..." when you touch a locked step.$s$, NULL, NULL),

    -- ===== Rules: decide =====
    ('ADMIN_FIN_RULES_DECIDE', 1, $s$Only the approver can approve or reject a proposal. The approver is the person who now sits in the President seat of the organization. For a level's starting rule, the approver is the Kendra's President. Only the person who proposed it can withdraw it.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_DECIDE', 2, $s$Open Approval Rules. In "Proposed changes" press the proposal's row. Its card opens.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_DECIDE', 3, $s$Type Remarks if you want to. The hint says "Remarks (required to reject)".$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_DECIDE', 4, $s$Press Approve. A green message says "Approved and in force from now (version 2)." The new steps replace the old rule at once. The old rule is kept in history.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_DECIDE', 5, $s$Press Reject. You must give a reason. A green message says "Rejected." If the box is empty, you see "Give a reason when you reject a change."$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_DECIDE', 6, $s$Press Withdraw to take the proposal back. Only the person who proposed it sees this.$s$, NULL, NULL),
    ('ADMIN_FIN_RULES_DECIDE', 7, $s$Close shuts the card. You may see these messages: "Only the President who must approve this change (the person now holding that seat) can decide it."; "Nobody sits in the approver's seat (the President) yet, so nobody can decide this change."; "Only the person who proposed this change can withdraw it."; "This change is APPROVED; only a proposal waiting for approval can be decided."$s$, NULL, NULL),

    -- ===== Audit: tour =====
    ('ADMIN_FIN_AUDIT_TOUR', 1, $s$Look at the left menu. Open Finance. Press Annual Audit. Only someone whose work reaches the Kendra sees this menu item and page. The Kendra is the main centre. The page is titled "Kendra Annual Audit". The card is called "Annual Audit of the Kendra's accounts".$s$, 'admin-screen-finAudit.png', 'The Annual Audit page'),
    ('ADMIN_FIN_AUDIT_TOUR', 2, $s$The note says "Bye-Law Section G: the accounts are audited every year by a qualified Auditor appointed by the Governing Body. The Audit Report is placed first before the Governing Body, then in the combined meeting of the Governing Body and the Advisory Board for approval, and only after that does the Secretary place it before the General Body."$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 3, $s$At the top right is "+ Appoint the Auditor". An administrator who may record finance sees it. Read "Recording the appointment of the Auditor".$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 4, $s$The list has these columns: Year, Auditor, Status, Next and an Open button. Under Year you may see "Year open" or "Year closing". Auditor shows the name and firm. Status is a tag, with "Step 2 of 5". Next says what to do next, or "Complete". If there is none, you see "No audit has been started yet. The Governing Body appoints the Auditor first."$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 5, $s$There are five steps. Each records a date and a reference. You cannot skip one. The steps are: Auditor appointed by the Governing Body; Audit Report received; Placed before the Governing Body; Approved by the combined meeting; Placed before the General Body. The tags are "Auditor appointed", "Report received", "Before the Governing Body", "Approved" and "Placed before the General Body".$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 6, $s$Press Open to see one audit. The heading is "Audit 2026-27" with its tag. There are two buttons: "Correct what was recorded" and "Back to the list". An administrator who may record finance sees the first one. Below are the five steps with ticks. "Next:" says what to do. A table shows what is recorded. Its rows are: Auditor with the firm; "Appointed by the Governing Body"; "Audit Report" with "open the report" if a link was given; "Placed before the Governing Body" with the letter to the Advisory Board and its copy; "Approved by the combined meeting"; "Placed before the General Body".$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 7, $s$The page shows only the form for the step that is due. Read the five step tasks.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 8, $s$A last note is headed "Not subject to audit." It says: "Bye-Law clause 17: the Parichalak's personal expenditure (the discretionary grant placed at his disposal) is not subject to any audit. It is shown here for information and is not part of the audit." If there are such payments in the year, it adds how many and their total. They are only shown. They do not change the audit.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_TOUR', 9, $s$A red message shows at the top when something fails. Examples are "Failed to load the audits." and "Failed to load it."$s$, NULL, NULL),

    -- ===== Audit: start =====
    ('ADMIN_FIN_AUDIT_START', 1, $s$This is for the Kendra only. An administrator who may record finance inside the Kendra's work area can do it. The Kendra's Treasurer and Secretary hold this by their seats. Nothing is made up for other levels. The year status does not matter. Any year can be audited, whether it is open, closing or closed.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_START', 2, $s$Open Annual Audit. Press "+ Appoint the Auditor". A box opens.$s$, 'admin-fin-audit-start-1.png', 'The Appoint the Auditor box'),
    ('ADMIN_FIN_AUDIT_START', 3, $s$Choose the Financial year from "Choose the year to audit…". A year that already has an audit is not offered. The page says "Any year can be audited, whether it is open, closing or closed. Each year has one audit." If no year is left, you see "Every financial year already has its audit."$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_START', 4, $s$Type the Auditor's name. You must fill it in. If you want, type the Firm too. The Firm is optional.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_START', 5, $s$Look at Date of the appointment. It starts as today. It cannot be in the future.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_START', 6, $s$In "Governing Body resolution appointing the Auditor" type the reference of the resolution. You must fill it in. Notes are optional. They can hold anything else.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_START', 7, $s$Press "Record the appointment". Or press Cancel. A green message says "The audit has begun: the Governing Body's appointment of the Auditor is on record." The audit opens.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_START', 8, $s$You may see these red messages: "Choose the financial year."; "Enter the Auditor's name."; "Enter the date of the appointment."; "Enter the Governing Body's resolution reference."; "This financial year already has an audit for the Kendra."$s$, NULL, NULL),

    -- ===== Audit: report =====
    ('ADMIN_FIN_AUDIT_REPORT', 1, $s$Open the audit when its status is "Auditor appointed". The box "Record the Audit Report" shows.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_REPORT', 2, $s$Fill in these boxes. Report reference is required. Date of the report is required. It cannot be in the future. "Link to the report (optional, https)" is optional. A link must start with https://. The app does not keep files.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_REPORT', 3, $s$Press "Record the report". A green message says "The Audit Report is on record." The status changes to "Report received".$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_REPORT', 4, $s$You may see these red messages: "Enter the Audit Report's reference."; "Enter the date of the report."; "The link must start with https://."; and date checks such as "The date it was ... cannot be before the date it was ...".$s$, NULL, NULL),

    -- ===== Audit: governing body =====
    ('ADMIN_FIN_AUDIT_GB', 1, $s$The status is "Report received". The box "Place the report before the Governing Body" then shows.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GB', 2, $s$Fill in Date. If you leave it empty, today is used. Fill in "Governing Body resolution / minute reference". You must fill it in.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GB', 3, $s$The note says "A numbered letter to the Advisory Board is filed in Correspondence automatically, so it has the report for the combined meeting."$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GB', 4, $s$Press "Record and send to the Advisory Board". A green message says "Placed before the Governing Body. A numbered letter to the Advisory Board has been filed in Correspondence for the combined meeting." The letter's number and its copy show in the record.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GB', 5, $s$If the reference is empty, a red message says "Enter the Governing Body's resolution / minute reference." If the server refuses a step, no letter is filed.$s$, NULL, NULL),

    -- ===== Audit: approval =====
    ('ADMIN_FIN_AUDIT_APPROVAL', 1, $s$The status is "Before the Governing Body". The box "The combined meeting of the Governing Body and the Advisory Board approves the report" then shows.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_APPROVAL', 2, $s$Fill in Date of the combined meeting. Fill in "Resolution / minute reference". You must fill in both. The date cannot be in the future.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_APPROVAL', 3, $s$Press "Record the approval". A green message says "The combined meeting's approval is on record." The status changes to Approved.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_APPROVAL', 4, $s$You may see these red messages: "Enter the date of the combined meeting."; "Enter the combined meeting's resolution / minute reference."$s$, NULL, NULL),

    -- ===== Audit: general body =====
    ('ADMIN_FIN_AUDIT_GENERAL', 1, $s$The status is "Approved". The box "The Secretary places the approved report before the General Body" then shows. The report goes to the General Body only after the combined meeting approves it.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GENERAL', 2, $s$Fill in Date of the General Body meeting. Fill in "Agenda / minute reference". You must fill in both.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GENERAL', 3, $s$Press "Record it". A window "Place before the General Body" opens. It asks "Record that the Secretary placed the approved Audit Report before the General Body? This is the last step." Press Record.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GENERAL', 4, $s$A green message says "The audit is complete: the report has been placed before the General Body." The status changes to "Placed before the General Body". "Next" says "Complete".$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_GENERAL', 5, $s$You may see these red messages: "Enter the date of the General Body meeting."; "Enter the General Body's agenda / minute reference."$s$, NULL, NULL),

    -- ===== Audit: correct =====
    ('ADMIN_FIN_AUDIT_CORRECT', 1, $s$Open an audit. Press "Correct what was recorded". An administrator who may record finance sees this button. A box opens. It holds the text that was already recorded.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_CORRECT', 2, $s$The note says "Only the text can be corrected; the dates and the order of the steps cannot. The old and new text are kept in the audit trail."$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_CORRECT', 3, $s$You see these boxes: Auditor's name, Firm and Appointment resolution. You also see boxes for steps already recorded: Audit Report reference, Report link (https), Governing Body reference, Combined meeting reference, General Body reference. The last box is "Why is it being corrected?". You must fill it in.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_CORRECT', 4, $s$Press "Save the correction". Or press Cancel. A green message says "Corrected. The old and new text are kept in the audit trail." The status does not change.$s$, NULL, NULL),
    ('ADMIN_FIN_AUDIT_CORRECT', 5, $s$You may see these red messages: "Say why it is being corrected."; "Nothing has been changed."; "Nothing to correct: send a value that differs from what is recorded."$s$, NULL, NULL),

    -- ===== Sinking: tour =====
    ('ADMIN_FIN_SINKING_TOUR', 1, $s$Look at the left menu. Open Finance. Press Sinking Fund Dues. Only someone whose work reaches the Kendra sees this menu item and page. The Kendra is the main centre. A Sakha administrator does not see it. A Sakha office bearer does not see it. The Sakha that owes does not see it either. The card is headed "Sinking Fund dues".$s$, 'admin-screen-finSinking.png', 'The Sinking Fund Dues page'),
    ('ADMIN_FIN_SINKING_TOUR', 2, $s$The note says "When the Kendra temporarily takes over a Sakha's seva and pujas, what it spends from that Sakha's Sinking Fund is reimbursed by the Sakha afterwards (Bye-Law C(i)(2)(xviii)). Register the spending here, then record what the Sakha pays back."$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 3, $s$At the top right is "+ Register a take-over expenditure". An administrator who may record finance sees it. Read "Registering a take-over expenditure as owed by a Sakha".$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 4, $s$"Sakha by Sakha" is a table. The columns are Sakha, Registered as owed, Reimbursed, Still owed, and "Spent, not registered yet". Sakha also shows how many are registered. The last column shows the amount and how many, or a dash. Press a Sakha to see only its dues. Press it again to see all.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 5, $s$"Spent from a Sinking Fund, not registered yet" is another table. It lists posted spending by the Kendra from a Sakha's Sinking Fund that nobody has registered. The columns are Sakha, Expenditure, Date, Amount and a button "Register as owed". Expenditure shows its reference and description.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 6, $s$There are two filters. One is a list of Sakhas that says "All Sakhas". It shows when there is more than one Sakha. The other is a list of statuses: All, Owed, Part reimbursed, Reimbursed. Next to them, "Still owed in this list:" gives the total.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 7, $s$The list has these columns: Reference, Sakha, Spent on, Owed, Reimbursed, Still owed and Status. Reference shows its number and the expenditure's reference. Sakha also shows its fund. If there is none, you see "Nothing registered yet." Press a row to open it.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 8, $s$An open one is headed with its number and the Sakha. It shows "Spent from <fund> (<expenditure>, <date>)", a status tag and "Back to the list". The rows are: "Owed by the Sakha", "Reimbursed (posted)", "Recorded, not posted yet", "Still owed", "Why the Kendra took over" and "Governing Body resolution". "Recorded, not posted yet" shows only when something is waiting. "Governing Body resolution" shows only if one was given. A line below says what to do next. An example is "Record the Sakha's reimbursement when it pays (part payments are fine)."$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 9, $s$The card "Reimbursements" says "Each one is an income entry in the same Sinking Fund. It counts as reimbursed once it is posted." The columns are Entry, Date, Amount and Status. If there is none, you see "Nothing has been paid back yet." "+ Record a reimbursement" shows while something is still owed.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_TOUR', 10, $s$A red message shows when something cannot load. Examples are "Failed to load the Sinking Fund dues." and "Failed to load it."$s$, NULL, NULL),

    -- ===== Sinking: register =====
    ('ADMIN_FIN_SINKING_REGISTER', 1, $s$First the spending must be recorded as an ordinary expense. Put it in the Sakha's Sinking Fund under Transactions. Then post it. You can register only a posted expense from a Sinking Fund. It must be spent by someone other than the Sakha itself.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REGISTER', 2, $s$Open Sinking Fund Dues. Press "+ Register a take-over expenditure". Or press "Register as owed" on a row of the waiting table. A box opens.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REGISTER', 3, $s$Look at "The expenditure from the Sinking Fund". Choose "Choose a posted expenditure…". Each choice shows the Sakha, a dot, the reference, a dot, the date, a dot and the amount. If none is waiting, you see "There is no posted Sinking Fund expenditure waiting to be registered. Record the spending under Transactions (an expense against the Sakha's Sinking Fund) and post it first."$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REGISTER', 4, $s$Answer "Why did the Kendra take over the Sakha's seva / pujas?" You must fill it in. "Governing Body resolution (if any)" is optional.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REGISTER', 5, $s$Press "Register as owed by the Sakha". Or press Cancel. A green message says "Registered. The Sakha now owes this amount to its Sinking Fund." The amount owed is the amount of the expenditure. You cannot change it.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REGISTER', 6, $s$You may see these red messages: "Choose the expenditure."; "Say why the Kendra took over the Sakha's seva / pujas."; "This expenditure is already registered as a take-over expenditure."; "The Sakha spent this itself; only what the Kendra spends on its behalf is reimbursed."; "The expenditure is DRAFT; register it once it has been POSTED (the money has really been spent)."$s$, NULL, NULL),

    -- ===== Sinking: pay =====
    ('ADMIN_FIN_SINKING_PAY', 1, $s$Open the registration. Press its row. Press "+ Record a reimbursement". It shows while some amount is still owed.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_PAY', 2, $s$Look at Amount. It starts as the most that can still be recorded. The note says "At most 500.00 can still be recorded." Part payments are fine.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_PAY', 3, $s$Fill in "Date paid (today if left empty)". Note is optional.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_PAY', 4, $s$Press "Record the reimbursement". Or press Cancel. A green message says "Reimbursement recorded as a draft entry in the Sinking Fund. Post it under Transactions; it counts as reimbursed once posted." It shows under Reimbursements with its status.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_PAY', 5, $s$The entry counts as reimbursed only once it is Posted or Settled. What is recorded but not posted yet shows as "Recorded, not posted yet". It is kept back, so you cannot record more than is owed.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_PAY', 6, $s$You may see these red messages: "Amount must be a positive amount with at most two decimals."; "The Sakha owes at most 500.00 more."; "Everything owed is already recorded as reimbursed (or on its way); nothing more can be recorded."; "There is no financial year yet; create one first."; "The Sinking Fund reimbursement head is switched off for this Sangha; switch it on under Finance > Heads first." The reimbursement is made in the current financial year.$s$, NULL, NULL),

    -- ===== Sinking: remove =====
    ('ADMIN_FIN_SINKING_REMOVE', 1, $s$Open the registration. If nothing has been paid back, you see a link "Registered by mistake? Remove it…". Once a reimbursement is recorded, the link is not shown. A removal is then refused. You see "A reimbursement has already been recorded against this; it can no longer be removed."$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REMOVE', 2, $s$Press the link. A box asks "Why is it being removed?" Type the reason. You must fill it in.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REMOVE', 3, $s$Press "Remove the registration". Or press Cancel. A green message says "Removed. The expenditure can be registered again." You go back to the list. The removal is recorded. Nothing is destroyed.$s$, NULL, NULL),
    ('ADMIN_FIN_SINKING_REMOVE', 4, $s$If the reason is empty, a red message says "Say why it is being removed."$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_FIN_NEW_YEAR', 'ADMIN', 'FINANCE_VIEW',
     $q$Why can I not create a new financial year, or open or close one?$q$,
     $a$Only an NSS-wide administrator who may approve in Finance can make, open, start to close or close a year. You can make a new year only when the latest year is Closed. You can make only the very next year. A year always runs 1 April to 31 March. If the latest year is not Closed, the page says "The next financial year can be created once 2026-27 (Open) is closed."$a$, 'en', 900),
    ('ADMIN_FAQ_FIN_NEW_SCOPE_FUND', 'ADMIN', 'FINANCE_VIEW',
     $q$Why do I not see "+ New scope" or "+ New fund"?$q$,
     $a$Only a finance administrator can make scopes and funds. That is the seated Treasurer, President or Secretary of that Sakha, for that Sakha. It is also an admin who was given a Finance role, within that role's reach. It is also the NSS ERP Administrator. Being a Sakha, Kendra or other administrator does not make you one. Ask for a Finance role to be given to you.$a$, 'en', 901),
    ('ADMIN_FAQ_FIN_CLOSE_YEAR', 'ADMIN', 'FINANCE_VIEW',
     $q$Why will the financial year or a Sangha's books not close?$q$,
     $a$Something is not finished yet. Closing is refused until every transaction, transfer, draft receipt, payment and online payment of that Sangha is finished or cancelled. The red message names them. The year closes only when every Sakha and the Kendra with activity in it has closed its own books. Look at the Sangha-by-Sangha card on Years & Scopes. A transfer between two Sanghas stops both until it is finished.$a$, 'en', 902),
    ('ADMIN_FAQ_FIN_KENDRA_TABS', 'ADMIN', 'FINANCE_VIEW',
     $q$Why do I not see Annual Audit or Sinking Fund Dues in the Finance menu?$q$,
     $a$These two pages belong to the Kendra, the main centre. Only someone whose work reaches the Kendra sees them. A Sakha administrator or office bearer does not see them. This is true even for the Sakha that owes the Sinking Fund.$a$, 'en', 903),
    ('ADMIN_FAQ_FIN_BUDGET_REASON', 'ADMIN', 'FINANCE_VIEW',
     $q$Why does the Kendra budget ask for a reason when I change a line, and what does "Over budget" mean?$q$,
     $a$The Kendra's draft may have gone to the Advisory Board, or may have passed. You can still change a line. But you must give a reason. The reason is kept with the old and new amounts. A Sakha's plan needs no reason. "Over budget" is only a flag. It means the money booked on a head is above its line. The budget guides. It never stops spending.$a$, 'en', 904),
    ('ADMIN_FAQ_FIN_RULE_CHANGE', 'ADMIN', 'FINANCE_VIEW',
     $q$I proposed a change to an approval rule. Why is it not in force yet?$q$,
     $a$A proposal starts only when the approver says yes. The approver is the President of that organization. For a level's starting rule, it is the Kendra's President. Until then the old rule stays. The list shows the proposal as "Waiting for approval". If the President made the proposal, it is approved at once. A step marked Locked comes from the Bye-Law. Nobody can change it.$a$, 'en', 905)
ON CONFLICT (faq_code, language_code) DO NOTHING;
