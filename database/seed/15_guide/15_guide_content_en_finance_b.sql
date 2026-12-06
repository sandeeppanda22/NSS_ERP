-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Finance, part B
--         (Admin: Finance Transactions, Finance Transfers, UPI Collections, Finance Heads; Member: Pranami, Finance approvals)
-- File: 15_guide_content_en_finance_b.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read on 2026-12-05 from frontend/admin.html (tabs finTransactions, finTransfers,
-- finCollections, finSetup and the shared status window and Bye-Law authority panel), frontend/dashboard.html (tabs pranami and
-- finApprovals), frontend/assets/js/finance.js, finance-setup.js, dashboard.js, nss-config.js and the routers and services
-- api/routers/finance.py, finance_setup.py, finance_upi.py, finance_approval.py and api/services/finance_approval.py,
-- finance_authority.py, finance_rules.py.
-- The Finance permissions (FINANCE_VIEW, FINANCE_MANAGE, FINANCE_APPROVE, FINANCE_CONFIGURE) are not in 01_permission_master.sql, so the
-- admin topics below carry NULL as their permission; each tour says in its first step who sees the screen.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    -- ===== Admin: Finance Transactions =====
    ('ADMIN_FIN_TXN_TOUR', 'ADMIN', 'Finance', 'Finance Transactions section by section',
     $t$Every part of the Transactions screen: the list, the filters, and the page of one transaction.$t$,
     'FINANCE_VIEW', 'en', 1000),
    ('ADMIN_FIN_TXN_RECORD', 'ADMIN', 'Finance', 'Recording a new transaction, or changing a draft',
     $t$Enter money that came in or went out, as a draft.$t$,
     'FINANCE_VIEW', 'en', 1001),
    ('ADMIN_FIN_TXN_MOVE', 'ADMIN', 'Finance', 'Moving a transaction, receipt or payment to its next status',
     $t$The buttons at the top of a record, and the window that asks for remarks.$t$,
     'FINANCE_VIEW', 'en', 1002),
    ('ADMIN_FIN_TXN_APPROVAL', 'ADMIN', 'Finance', 'How an entry is approved by the office-bearers',
     $t$Who must approve an entry, in which order, and what blocks it.$t$,
     'FINANCE_VIEW', 'en', 1003),
    ('ADMIN_FIN_TXN_BILLS', 'ADMIN', 'Finance', 'Adding and removing the bills of a spend',
     $t$Record the bills that support an expense.$t$,
     'FINANCE_VIEW', 'en', 1004),
    ('ADMIN_FIN_TXN_RECEIPT', 'ADMIN', 'Finance', 'Raising, issuing and downloading a receipt',
     $t$Evidence that money came in.$t$,
     'FINANCE_VIEW', 'en', 1005),
    ('ADMIN_FIN_TXN_PAYMENT', 'ADMIN', 'Finance', 'Recording a payment for an expense',
     $t$Evidence that money went out.$t$,
     'FINANCE_VIEW', 'en', 1006),
    ('ADMIN_FIN_BYELAW', 'ADMIN', 'Finance', 'Bye-Law authority for Kendra and Mahila Sangha money',
     $t$The extra controls on a payment or transfer of the Kendra or the central Mahila Sangha.$t$,
     'FINANCE_VIEW', 'en', 1007),

    -- ===== Admin: Finance Transfers =====
    ('ADMIN_FIN_TRANSFER_TOUR', 'ADMIN', 'Finance', 'Finance Transfers section by section',
     $t$Every part of the Transfers screen: the list, the filters, and the page of one transfer.$t$,
     'FINANCE_VIEW', 'en', 1010),
    ('ADMIN_FIN_TRANSFER_RECORD', 'ADMIN', 'Finance', 'Recording a transfer between two scopes',
     $t$Move money from one financial scope to another, as a draft.$t$,
     'FINANCE_VIEW', 'en', 1011),
    ('ADMIN_FIN_TRANSFER_MOVE', 'ADMIN', 'Finance', 'Approving, executing or cancelling a transfer',
     $t$The steps a transfer goes through, and who may take each.$t$,
     'FINANCE_VIEW', 'en', 1012),

    -- ===== Admin: UPI Collections =====
    ('ADMIN_FIN_UPI_TOUR', 'ADMIN', 'Finance', 'UPI Collections section by section',
     $t$Every part of the UPI Collections screen: the list of payment requests and the page of one request.$t$,
     'FINANCE_VIEW', 'en', 1020),
    ('ADMIN_FIN_UPI_ASK', 'ADMIN', 'Finance', 'Asking someone for a UPI payment',
     $t$Create a payment request for a member or for someone who is not a member.$t$,
     'FINANCE_VIEW', 'en', 1021),
    ('ADMIN_FIN_UPI_FOLLOW', 'ADMIN', 'Finance', 'Following a payment request, cancelling it, and booking a held payment',
     $t$Check what happened to a request, share its link, cancel it, or book a paid one that the system held back.$t$,
     'FINANCE_VIEW', 'en', 1022),
    ('ADMIN_FIN_UPI_TEST', 'ADMIN', 'Finance', 'Rehearsing a payment in test mode',
     $t$The TEST MODE box that plays the payer and the bank, with no real money.$t$,
     'FINANCE_VIEW', 'en', 1023),

    -- ===== Admin: Finance Heads (Heads & Accounts) =====
    ('ADMIN_FIN_HEADS_TOUR', 'ADMIN', 'Finance', 'Finance Heads section by section',
     $t$Every part of the Heads & Accounts screen: heads, receiving accounts, the Treasurer's limit and the Razorpay checklist.$t$,
     'FINANCE_VIEW', 'en', 1030),
    ('ADMIN_FIN_HEADS_CREATE', 'ADMIN', 'Finance', 'Creating a finance head',
     $t$Add a head: something members pay, or something the Sangha spends.$t$,
     'FINANCE_VIEW', 'en', 1031),
    ('ADMIN_FIN_HEADS_EDIT', 'ADMIN', 'Finance', 'Editing a finance head',
     $t$Change a head's name, amount, rules, books and receiving account.$t$,
     'FINANCE_VIEW', 'en', 1032),
    ('ADMIN_FIN_HEADS_PORTAL', 'ADMIN', 'Finance', 'Opening and closing a payment portal',
     $t$Decide when members can pay a head online.$t$,
     'FINANCE_VIEW', 'en', 1033),
    ('ADMIN_FIN_HEADS_OFF', 'ADMIN', 'Finance', 'Deleting, switching off and switching on a head',
     $t$What to do when a head is no longer needed.$t$,
     'FINANCE_VIEW', 'en', 1034),
    ('ADMIN_FIN_HEADS_COPY', 'ADMIN', 'Finance', 'Choosing the receiving account for a Kendra head',
     $t$A Sakha chooses which of its accounts collects a head that comes from the Kendra.$t$,
     'FINANCE_VIEW', 'en', 1035),
    ('ADMIN_FIN_HEADS_LIMIT', 'ADMIN', 'Finance', 'Setting the Treasurer''s approval limit',
     $t$The amount a Sakha's Treasurer may approve alone.$t$,
     'FINANCE_VIEW', 'en', 1036),
    ('ADMIN_FIN_ACCOUNT', 'ADMIN', 'Finance', 'Adding, changing and switching off a receiving account',
     $t$The bank or post office account that online payments go into.$t$,
     'FINANCE_VIEW', 'en', 1037),
    ('ADMIN_FIN_GATEWAY', 'ADMIN', 'Finance', 'Reading the "Go live with Razorpay" checklist',
     $t$What is ready and what is still to do before real online payments work.$t$,
     'FINANCE_VIEW', 'en', 1038),

    -- ===== Member: Pranami =====
    ('MEMBER_FIN_PRANAMI_TOUR', 'MEMBER', 'Finance', 'Pranami section by section',
     $t$Every part of your Pranami page: what you can pay, and your payment history.$t$,
     NULL, 'en', 1240),
    ('MEMBER_FIN_PAY_ONE', 'MEMBER', 'Finance', 'Paying one Pranami online',
     $t$Pay a contribution of your Sakha or the Kendra by UPI, card or net banking.$t$,
     NULL, 'en', 1241),
    ('MEMBER_FIN_PAY_SEVERAL', 'MEMBER', 'Finance', 'Paying several Pranami together',
     $t$Tick the Pranami of one Sangha and pay them in one payment.$t$,
     NULL, 'en', 1242),
    ('MEMBER_FIN_PAY_REQUEST', 'MEMBER', 'Finance', 'A payment someone asked you to make, and a payment you left half done',
     $t$Pay or decline a request, resume an unfinished payment, or cancel it.$t$,
     NULL, 'en', 1243),
    ('MEMBER_FIN_PAY_PAUSED', 'MEMBER', 'Finance', 'When online payment is paused',
     $t$What it means when "Pay online" is greyed out.$t$,
     NULL, 'en', 1244),
    ('MEMBER_FIN_HISTORY', 'MEMBER', 'Finance', 'Your payment history and receipts',
     $t$See what you have paid, filter it, and download a receipt as a PDF.$t$,
     NULL, 'en', 1245),

    -- ===== Member: Finance approvals =====
    ('MEMBER_FIN_APPROVALS_TOUR', 'MEMBER', 'Finance', 'Finance approvals section by section',
     $t$The page for office-bearers: entries, transfers and rule changes that wait for your decision.$t$,
     NULL, 'en', 1246),
    ('MEMBER_FIN_APPROVE', 'MEMBER', 'Finance', 'Approving or rejecting an entry, a transfer or a rule change',
     $t$Record your decision against your office.$t$,
     NULL, 'en', 1247)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- =====================================================
    -- ADMIN_FIN_TXN_TOUR
    -- =====================================================
    ('ADMIN_FIN_TXN_TOUR', 1, $s$Open Finance in the left menu and press Transactions. The page is titled "Finance Transactions". Only people who hold a Finance role (one that lets them view finance) see the Finance menu. A green message appears at the top for a few seconds after you save or move something. Every Finance page also shows the current financial year, its status and its dates at the top.$s$, 'admin-screen-finTransactions.png', 'The Finance Transactions screen'),
    ('ADMIN_FIN_TXN_TOUR', 2, $s$The "Transactions" card shows how many there are ("N total") and, for people who may record finance entries, the button "+ New transaction". Anyone else sees the list only.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 3, $s$Filters: "Search" (type part of a reference, a description or a donor name, then press Enter or Search), "Financial year" (the list opens on the current financial year; "All years (including closed)" shows every year), "Scope" ("All scopes"), "Type" ("All types"), "Status" ("All statuses"), "From" and "To" (dates). Choosing from a list or a date searches at once.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 4, $s$Press Search to apply the filters. Press Reset to clear them; Reset puts "Financial year" back on the current year.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 5, $s$The table has the columns Reference, Date, Scope, Finance head (with "Fund:" and the fund code under it when there is one), Amount and Status. An expense shows a red amount with a minus sign, an income a green amount with a plus sign, and an adjustment a plus-or-minus sign. Press a row to open that transaction.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 6, $s$If nothing matches, the page says "No transactions found." When there are more than 20, "Page 1 of N" and the buttons Prev and Next appear.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 7, $s$One transaction: the heading shows the type and the amount (for example "Expense — ₹1,000.00") and the reference. Beside it are the status badge, the button Edit (only while the status is Draft, and only for people who may record), the buttons for the next statuses, and "Back to list".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 8, $s$The details are Date, Finance head, Financial year, Scope, Organization ("NSS-wide only" when the scope has none), Fund, Member, Description, and either Receipted (for an income) or Paid (for an expense) with the money so far.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 9, $s$The card "Approval" appears only when the organization has an approval rule. It states the rule, lists each step already taken as "Step 1", "Step 2" with the office and name, and says who the entry is waiting for. See "How an entry is approved by the office-bearers".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 10, $s$The card "Bills" appears for an expense. It shows "₹ of ₹" (the bills so far against the amount of the spend), the button "+ Add bill" while the entry is a draft, and a table Issued by, Number, Date, Amount, Link and a Remove button. It says "No bills yet." when empty. See "Adding and removing the bills of a spend".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 11, $s$The card "Receipts" appears for an income. It has the button "+ New receipt" and a table Receipt no., Date, Amount, From, Via, Status, with "Download PDF" and the status buttons on each row. It says "No receipts yet." when empty. See "Raising, issuing and downloading a receipt".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 12, $s$The card "Payments" appears for an expense. It has the button "+ New payment" and a table Reference, Date, Amount, Paid to, Via, Status, with the status buttons and "Bye-Law authority" on each row. It says "No payments yet." when empty. See "Recording a payment for an expense" and "Bye-Law authority for Kendra and Mahila Sangha money".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 13, $s$An amber note above the receipts or payments says when new receipts and payments are paused, for example "Financial year 2026-27 is closing: new receipts and payments are paused. They resume in the next financial year." The two "+ New" buttons are then greyed out.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TXN_RECORD
    -- =====================================================
    ('ADMIN_FIN_TXN_RECORD', 1, $s$Only people who may record finance entries see "+ New transaction". Press it. The form "New transaction" replaces the list.$s$, 'admin-fin-transaction-new-1.png', 'The New transaction form'),
    ('ADMIN_FIN_TXN_RECORD', 2, $s$"Financial year" is greyed out and already filled with the current financial year, with the note "The current financial year, set for you." You cannot change it. If no year is open it says "No financial year is open. An administrator must open one first."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 3, $s$Choose the "Financial scope" first. The list shows each scope as its code and name. The funds and the finance heads offered below depend on it.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 4, $s$A field "Sakha (needed when the money comes from a Sinking Fund)" appears only for an Expense in a scope that has Sinking Funds. Its list starts with "No Sakha - not a Sinking Fund expense". A Sinking Fund belongs to one Sakha; what the Kendra spends from it for that Sakha is later reimbursed by the Sakha. Choosing a Sakha limits the funds to that Sakha's Sinking Fund; choosing a Sinking Fund fills the Sakha in. A star marks it as required once a Sinking Fund is chosen.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 5, $s$"Fund (optional)": choose a fund of the scope, or leave "No specific fund". A restricted fund is marked "(restricted)".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 6, $s$"Type": Income, Expense or Adjustment. Changing the type clears the finance head if it no longer fits.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 7, $s$"Finance head (what this money is for)": an Income takes an income head, an Expense an expense head, an Adjustment either. A restricted head is marked "(restricted)". If the list is empty, the page says "This scope's Sangha has no matching finance head. Add one under Finance → Heads & Accounts."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 8, $s$"Amount (₹)": a positive amount with at most two decimals. "Date": the date of the transaction; it must fall inside the financial year. "Description (optional)" is free text.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 9, $s$"Member (optional: start typing a name or Sangha Sevi ID)": type at least two letters, for example a name or SS12, and choose the person from the list that appears. "Searching…" shows while it looks. After you choose, the page says "Member selected." with the link Change. A Pranami linked to a member appears in that member's own Pranami page once it is posted. If you type something but do not choose from the list, saving is refused.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 10, $s$Press "Record transaction". The button says "Saving…" while it works. A green message says "Transaction FTX… recorded as a draft." and the new transaction opens. Press Cancel to leave without saving.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 11, $s$If something is missing a red message appears in the form: "Choose the financial year and scope.", "Choose the finance head (what this money is for).", "Choose the Sakha this expense is for (required for a Sinking Fund).", "Choose the Sinking Fund of that Sakha, or clear the Sakha.", "Amount must be a positive amount with at most two decimals.", "Choose the transaction date.", or "Choose the member from the list that appears as you type, or clear the member box."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 12, $s$The system can also refuse a save and says why. The messages that people meet most: the finance head must be active, must belong to the same organization as the scope, and must be an income or expense head to match the type; a restricted head must be recorded against a restricted fund; an expense from a restricted fund cannot be more than the fund holds; a new transaction is made in the current financial year only, and that year must be open; the scope must be active.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 13, $s$To change a draft, open it and press Edit. The same form opens as "Edit transaction". Press "Save changes". The green message says "Transaction FTX… updated." Only a draft can be edited; for any other status the system says "Only a DRAFT transaction can be edited".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 14, $s$A new transaction is only a draft. Nothing counts in the books until it is posted. See "Moving a transaction, receipt or payment to its next status".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TXN_MOVE
    -- =====================================================
    ('ADMIN_FIN_TXN_MOVE', 1, $s$Transactions, receipts, payments, transfers, receiving accounts and UPI requests all move from one status to the next in the same way: a button at the top of the record (or at the end of its row) with the name of the next step.$s$, 'admin-fin-txn-record-1.png', 'The record page of a draft transaction'),
    ('ADMIN_FIN_TXN_MOVE', 2, $s$You see only the buttons you are allowed to use. Recording-type steps need a role that lets you record finance entries; approving, posting and settling steps need a role that lets you approve; changing accounts and heads needs a role that lets you configure finance. A button you may not use is not shown.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 3, $s$A transaction goes: Draft, then "Submit for approval" (Pending approval), then Approve (Approved) or Reject (Rejected), then Post (Posted), then "Mark settled" (Settled). A draft, a pending or an approved entry can be cancelled with "Cancel". Rejected, Cancelled and Settled are final.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 4, $s$A receipt goes: Draft, then "Issue receipt" (Issued). An issued receipt can be cancelled. A payment goes: Draft, then Approve (Approved), then "Initiate payment" (Initiated), then "Mark completed" (Completed). A draft or approved payment can be cancelled by someone who records finance entries; an initiated one only by someone who approves.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 5, $s$Press the button. A window opens. Its heading is the name of the step. Under it you see the record and the new status, for example "FTX12 → Pending approval".$s$, 'admin-fin-move-window-1.png', 'The Submit for approval window'),
    ('ADMIN_FIN_TXN_MOVE', 6, $s$"Remarks" has the placeholder "Reason, resolution or order reference". It is optional for most steps. It is required (no "(optional)" next to the label) when you reject or cancel. If you leave it empty the window says "Please give a reason (remarks)."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 7, $s$Press the button with the step name to confirm (it says "Saving…" while it works), or Cancel to close the window without changing anything.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 8, $s$A green message says, for example, "FTX12: Pending approval." The list and the open record refresh. If the system refuses, the reason shows in red in the window and nothing changes.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 9, $s$The person who created a record may not approve it. The system says "You created this record, so someone else must approve it." Only the NSS ERP Administrator is excepted, and that approval is marked in the audit trail as self-approved.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 10, $s$For an organization that has an approval rule, the Approve button on a transaction is not shown, and for a transfer the system refuses it: those are approved by the office-bearers from their own Finance approvals page. See "How an entry is approved by the office-bearers".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 11, $s$If a step is not allowed in the present status the system says "Invalid transaction transition" and lists what is allowed from the present status.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 12, $s$When Post is pressed the books check again: the financial year must be open, the scope active, and a restricted expense can never be more than the fund holds. If one of these fails the entry stays where it was and the reason shows.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TXN_APPROVAL
    -- =====================================================
    ('ADMIN_FIN_TXN_APPROVAL', 1, $s$Some organizations have an approval rule. It names the office-bearers who must approve an entry and the order. As first set up: a Sakha (and a Sakha Asana) the Treasurer, then the President; the Kendra and the central Mahila Sangha the Treasurer, then the Secretary; Anchalika Sangha, Zilla Sangha, Patha Chakra and Sevak Sangha the Treasurer, then the President. The rules can be changed under Finance, Approval Rules. An organization with no rule is approved the ordinary way, by someone who holds the approving permission.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 2, $s$The person who can approve is whoever sits in that seat on the Governing Body right now, or the person Governance has named to act on behalf of that seat. It is never decided by a permission, and the NSS ERP Administrator cannot approve in their place.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 3, $s$You record the entry and press "Submit for approval". After that the entry waits for the office-bearer on their own page called Finance approvals. The "Approval" card on the entry says "Waiting for the Treasurer — on their Finance approvals page." and adds "(named in Governance to act on behalf)" when someone is acting.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 4, $s$The card states the rule that applies: "No approval needed: income on this head posts when it is submitted." or "The Treasurer approves this alone (it is within the limit of ₹…)." or "Above the Treasurer's limit of ₹…: approval is needed from the Treasurer, then the President, in that order." or "Approval is needed from the Treasurer, then the President, in that order."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 5, $s$An income on a head marked "Needs no approval" (for example Pranami) is posted as soon as it is submitted.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 6, $s$For a Sakha only: the Treasurer approves a spend alone when it is not more than the limit of its head, or, if the head has none, the Sakha's default limit. Above the limit, or with no limit at all, the second office-bearer must approve too. Every income that does need approval needs all the steps.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 7, $s$For a Sakha only, a spend cannot be submitted until its bills are in. The system says "Every spend needs at least one bill: add the bill details before submitting." or "The bills add up to … but the spend is …; they must be equal." A head that repays a member also needs the member named: "… repays a member: name the member who paid before submitting."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 8, $s$Each approval is shown on the card as "Step 1", "Step 2" with, for example, "Treasurer approved — name", followed by the reason when one was given. The last approval approves and posts the entry in one go. A rejection by the office-bearer rejects the entry.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 9, $s$If the seat is empty and nobody has been named to act for it, a red message on the card says "The Treasurer seat of this organization is vacant and nobody has been named to act on its behalf in Governance, so nobody can approve yet." The entry waits until Governance fills the seat or names someone.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 10, $s$A later step cannot be taken by the person who recorded the entry ("You recorded this entry, so another office-bearer must give this approval."), and the second approval must come from a different person than the first. The Treasurer may approve an entry that the Treasurer recorded. One person who holds both seats approves once for both.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 11, $s$A transfer is approved by the sending organization's office-bearers in the same way. See "Approving, executing or cancelling a transfer".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TXN_BILLS
    -- =====================================================
    ('ADMIN_FIN_TXN_BILLS', 1, $s$Bills are recorded for an expense only. The paper bill stays with the Treasurer; the app keeps the details and, if you have one, a link to a photo. The card says: "Record each bill or receipt: who issued it, its number and date, the amount and, if you have one, a link to the photo. The paper stays with the Treasurer. A Sakha spend can be submitted only when the bills add up to its amount."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_BILLS', 2, $s$Open the expense. It must still be a Draft. Bills can be added or removed only while it is a draft; otherwise the system says "The entry is …; bills can only change while it is a DRAFT." Press "+ Add bill".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_BILLS', 3, $s$A small form opens. "Issued by" (for example the electricity company, or the member) is required. "Bill number (optional)". "Bill date" starts as the date of the transaction. "Amount (₹)" is the amount of this bill. "Link to the bill (optional, https)" must start with https://.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_BILLS', 4, $s$Press "Add bill" (it says "Saving…" while it works). The green message says "Bill added." and the bill appears in the table. Press Cancel to close the form without adding.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_BILLS', 5, $s$If something is wrong a red message shows: "Who issued the bill?", "Bill amount must be a positive amount with at most two decimals.", "Choose the bill date." or "The link must start with https://".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_BILLS', 6, $s$The figure at the top right of the card, "₹ of ₹", shows the total of the bills against the amount of the spend. For a Sakha the two must be equal before the spend can be submitted.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_BILLS', 7, $s$In the table, "Open" in the Link column opens the photo in a new window. To take a bill off, press Remove on its row. The green message says "Bill removed."$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TXN_RECEIPT
    -- =====================================================
    ('ADMIN_FIN_TXN_RECEIPT', 1, $s$A receipt is the evidence that money came in. It belongs to an income. The card says "Receipts can be raised once the transaction is posted." while the transaction is a draft, pending or approved. A receipt needs a Posted or Settled income.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECEIPT', 2, $s$Open the income and press "+ New receipt" (shown only to people who record finance entries and only while some of the amount is not yet receipted). The button is greyed out, with a reason in an amber note, when the financial year is closing or closed or is no longer the active year.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECEIPT', 3, $s$The form has "Receipt date" (starts as the date of the transaction), "Amount (₹)" (starts with the part not yet receipted), "Received from (optional)", "Paid via" (starts on UPI; "Not recorded" is also a choice; the list is Cash, Cheque, Bank Transfer (NEFT/RTGS/IMPS), UPI, Demand Draft, Other, Card (credit / debit), Net Banking, Wallet) and "UPI transaction id / cheque no. / bank reference (optional)".$s$, 'admin-fin-receipt-form-1.png', 'The new receipt form'),
    ('ADMIN_FIN_TXN_RECEIPT', 4, $s$Press "Save receipt". The green message says "Receipt RCT… drafted. Issue it to make it official." The receipt appears in the table with the status Draft. Cancel closes the form.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECEIPT', 5, $s$A red message shows when needed: "Amount must be a positive amount with at most two decimals." or "Choose the receipt date." The system also refuses receipts that together would be more than the transaction amount.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECEIPT', 6, $s$To make it official, press "Issue receipt" on its row and confirm in the window. The status becomes Issued. Issued receipts together can never be more than the amount of the transaction.$s$, 'admin-fin-receipt-issue-1.png', 'The Issue receipt window'),
    ('ADMIN_FIN_TXN_RECEIPT', 7, $s$To cancel an issued receipt, press Cancel on its row. A reason is required. Only someone who approves finance entries sees this button. The reason then shows under the status.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECEIPT', 8, $s$"Download PDF" appears on an Issued or a Cancelled receipt. It saves a PDF with the NSS logo; a cancelled receipt is stamped as cancelled. If it cannot be made, a red message says why.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECEIPT', 9, $s$A payment made online by a member produces its receipt by itself. You do not raise one for it.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TXN_PAYMENT
    -- =====================================================
    ('ADMIN_FIN_TXN_PAYMENT', 1, $s$A payment is the evidence that money went out. It belongs to an expense. The card says "Payments can be raised once the expense is approved." while the expense is a draft or pending approval. A payment needs an Approved, Posted or Settled expense.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_PAYMENT', 2, $s$Open the expense and press "+ New payment" (shown only to people who record finance entries and only while some of the amount is not yet paid). It is greyed out, with an amber reason, when the financial year is closing or closed or is no longer the active year, or when the Sangha has started closing its own books.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_PAYMENT', 3, $s$The form has "Payment date" (starts as the date of the transaction), "Amount (₹)" (starts with what is still unpaid), "Paid to (optional)", "Paid via" (the same list as for a receipt) and "UPI transaction id / cheque no. / bank reference (optional)".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_PAYMENT', 4, $s$Press "Save payment". The green message says "Payment PAY… drafted. It needs approval before it is initiated." Cancel closes the form.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_PAYMENT', 5, $s$A red message shows when needed: "Amount must be a positive amount with at most two decimals." or "Choose the payment date." The system refuses payments that together would be more than the transaction amount.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_PAYMENT', 6, $s$On the row, the steps are Approve, "Initiate payment" and "Mark completed", with Cancel. The person who drafted the payment may not approve it. For a payment of the Kendra or the central Mahila Sangha the Bye-Law controls apply as well; press "Bye-Law authority" on the row. See "Bye-Law authority for Kendra and Mahila Sangha money".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_PAYMENT', 7, $s$A payment can only move forward while its expense is Approved, Posted or Settled; otherwise the system says "The transaction is …; its payments cannot move forward."$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_BYELAW
    -- =====================================================
    ('ADMIN_FIN_BYELAW', 1, $s$The Bye-Law sets special controls on money that leaves the Kendra or the central Mahila Sangha. They apply to a payment of an expense in their books and to a transfer out of their scopes. Other organizations are not bound by them; for those the panel says "No Bye-Law disbursement rule applies to this level (authorization matrix PENDING, FIN-BR-044)."$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 2, $s$To open the panel press "Bye-Law authority" on a payment's row, or on the page of a transfer. A card "Bye-Law authority — Payment PAY…" opens with the Bye-Law it follows: "Kendra Sangha funds (NSS Bye-Law F[b], F[c], Treasurer duty 7(b))" or "Mahila Sangha funds (Mahila Bye-Law 7(ii), 7(iii))". Press Close to hide it.$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 3, $s$A numbered list tells what the Bye-Law demands. For the Kendra: a Governing Body resolution approving the scheme (reference and date); a permitted purpose; the President's written order; disbursement by the Treasurer; countersignature by the Secretary. For the Mahila Sangha the President's order is replaced by consultation with the Parichalak.$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 4, $s$The fields are "Governing Body resolution — reference", "Resolution date", "Scheme approved by the Governing Body", "Permitted purpose" (only purposes allowed for that body are offered), "Parichalak consulted" (tick "Yes (required for Mahila money and Satsikshya Bistar)"), and, for the Kendra only, "President's written order — reference" and "Order date".$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 5, $s$Fill them in and press "Record authority". The green message says "Bye-Law authority recorded." The fields can be changed only while the payment or transfer is still before the disbursement and the Treasurer has not signed. If the form is incomplete the card says "Give the Governing Body resolution (reference, date), the scheme and the purpose."$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 6, $s$The system also checks: the resolution date and the order date cannot be in the future; the President's order cannot be dated before the resolution; for Mahila money, and for Satsikshya Bistar, the Parichalak must have been consulted; the President's seat must be filled.$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 7, $s$Step three is the disbursement. For a payment it is the step "Initiate payment"; for a transfer, "Execute". Only the person now seated as Treasurer can take it. The panel shows "Treasurer: Signed … or Not yet". Without the recorded authority the system says "Money of the Kendra Governing Body can leave only on a Governing Body resolution and the President's written order. Record the authority first (FIN-BR-040)."$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 8, $s$Step four is the countersignature. After the Treasurer has disbursed, the person seated as Secretary presses "Countersign as Secretary". The green message says "Countersigned. Funds are operated jointly by the Treasurer and the Secretary." The panel then shows "Secretary (countersign): Signed …". The Treasurer and the Secretary must be two different people.$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 9, $s$The last step, "Mark completed", is refused until both have signed: "Funds are operated jointly: both the Treasurer and the Secretary must have signed before this can be completed".$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 10, $s$The line "Next step" on the panel says what is still to be done, for example "Record the Governing Body resolution and the President's order", "The Treasurer disburses", "The Secretary countersigns", or "Complete".$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 11, $s$Nobody can sign for another person, and the NSS ERP Administrator cannot either. If a seat is empty the system says, for example, "The Treasurer seat of the Kendra Governing Body is vacant; the Bye-Law gives this power to that office, so it cannot proceed." Anyone else who tries is told "Only the Kendra Governing Body Treasurer may disburse these funds" or "Only the Kendra Governing Body Secretary may countersign".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TRANSFER_TOUR
    -- =====================================================
    ('ADMIN_FIN_TRANSFER_TOUR', 1, $s$Open Finance in the left menu and press Transfers. The page is titled "Finance Transfers". Only people who hold a Finance role see the Finance menu. A transfer moves money between two different financial scopes, for example from the Kendra to the Mahila Sangha.$s$, 'admin-screen-finTransfers.png', 'The Finance Transfers screen'),
    ('ADMIN_FIN_TRANSFER_TOUR', 2, $s$The "Transfers" card shows "N total" and, for people who may record finance entries, the button "+ New transfer".$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_TOUR', 3, $s$Filters: "Search" (placeholder "Reference or purpose…"), "Financial year" (opens on the current year; "All years (including closed)"), "Scope (either end)" ("All scopes"), "Status" ("All statuses"). Buttons Search and Reset; Reset puts the year back on the current one.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_TOUR', 4, $s$The table has the columns Reference, Date, From and To (the scope codes), Amount and Status. Press a row to open it. "No transfers found." shows when nothing matches. With more than 20 there are Prev and Next.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_TOUR', 5, $s$One transfer: the heading "Transfer — ₹…" and the reference, the status badge, the buttons for the next steps, "Bye-Law authority" and "Back to list".$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_TOUR', 6, $s$The details are Date, Financial year, Amount, From (the scope code and name, with the fund code in brackets), To (the same) and Purpose.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_TOUR', 7, $s$This page does not show the approval steps of a transfer. The office-bearers see it on their own Finance approvals page.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TRANSFER_RECORD
    -- =====================================================
    ('ADMIN_FIN_TRANSFER_RECORD', 1, $s$Press "+ New transfer". The card "New transfer" opens with the note "Moves money between two different financial scopes (for example Kendra → Mahila Sangha). It needs approval, then execution, and cannot take more than the source fund holds."$s$, 'admin-fin-transfer-new-1.png', 'The New transfer card'),
    ('ADMIN_FIN_TRANSFER_RECORD', 2, $s$"Financial year" is greyed out and holds the current year ("The current financial year, set for you."). If none is open it says "No financial year is open. An administrator must open one first."$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 3, $s$"Date" is the date of the transfer; it must fall inside the financial year.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 4, $s$"From scope" and "To scope": choose two different scopes; each is listed as its code and name. You must have authority over both. Both scopes must be active.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 5, $s$"From fund (optional)" lists the funds of the From scope with their balance, for example "code — balance ₹…". "To fund (optional)" lists the funds of the To scope. Both can stay "No specific fund".$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 6, $s$"Amount (₹)" is a positive amount with at most two decimals. "Purpose" is required: say what the money is for.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 7, $s$Press "Record transfer". The green message says "Transfer FTR… recorded as a draft." and the transfer opens. Cancel leaves without saving.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 8, $s$Red messages: "Choose the financial year.", "Choose the source and destination scopes.", "A transfer needs two different scopes.", "Amount must be a positive amount with at most two decimals.", "Choose the transfer date.", "State the purpose of the transfer."$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 9, $s$The system also refuses a transfer in the wrong year ("A new transfer is made in the current financial year … and only there."), a year that is not open, a scope or fund that is not active, a fund that belongs to another scope, and a Sangha that has started closing its books for the year.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TRANSFER_MOVE
    -- =====================================================
    ('ADMIN_FIN_TRANSFER_MOVE', 1, $s$A transfer goes: Draft, then "Submit for approval" (Pending approval), then Approve (Approved) or Reject (Rejected), then Execute (Executed), then "Mark completed" (Completed). A draft, pending or approved transfer can be cancelled; a reason is required for Reject and Cancel. Press the button at the top of the transfer and confirm in the window, as described in "Moving a transaction, receipt or payment to its next status".$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_MOVE', 2, $s$Approving, rejecting, executing and completing need a role that lets you approve finance entries. Submitting and cancelling a draft need a role that lets you record them.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_MOVE', 3, $s$For an organization that has a transfer approval rule, the transfer is approved by the sending organization's office-bearers, in turn, from their own Finance approvals page: for a Sakha the Treasurer, then the President (the Treasurer alone for an amount up to the Sakha's default limit); for the Kendra and the central Mahila Sangha the Treasurer, then the Secretary. The receiving organization takes no part. If you press Approve here the system says "This transfer is approved by the office-bearers of the sending organization, in turn, from their own Finance approvals page - not through this screen."$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_MOVE', 4, $s$A transfer can never take more out of a fund than it holds. Approving and executing both check it: "The source fund holds only …; the transfer of … exceeds it."$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_MOVE', 5, $s$Money counts as moved only once the transfer is Executed or Completed.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_MOVE', 6, $s$For a transfer out of the Kendra or the central Mahila Sangha the Bye-Law controls apply: record the authority with "Bye-Law authority", only the seated Treasurer can Execute, the seated Secretary must countersign, and only then can it be marked completed. See "Bye-Law authority for Kendra and Mahila Sangha money".$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_MOVE', 7, $s$The person who recorded a transfer may not approve it, with the same exceptions as for an entry.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_UPI_TOUR
    -- =====================================================
    ('ADMIN_FIN_UPI_TOUR', 1, $s$Open Finance in the left menu and press "UPI Collections". UPI means the payment methods of an Indian bank app. This is where you ask someone to pay online, follow the payment, and deal with a payment the system could not book. Only people who hold a Finance role see it.$s$, 'admin-screen-finCollections.png', 'The UPI Collections screen'),
    ('ADMIN_FIN_UPI_TOUR', 2, $s$The card "UPI payment requests" says "Payments you asked for, and member payments made through the Pranami tab. Open one to follow it." People who may record finance entries also see the button "+ Ask for a payment".$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 3, $s$Filters: "Search" (placeholder "Payer name, member ID or reference"), "Status" (All, Created, Awaiting payment, Paid, Failed, Expired, Cancelled), and the tick box "Only paid, waiting to be booked". "Clear filters" is greyed out until a filter is used.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 4, $s$The table has the columns Payer (the name or member ID, and the request reference), For (the head and the Sangha), Asked on, Amount and Status. A paid request that is not yet booked also carries the tag "Needs booking". Press a row to open the request. "No payment requests found." shows when nothing matches. With more than 20 there are Prev and Next.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 5, $s$One request: at the top "← Back to requests", the button "Check status" (while it is unpaid), a red Cancel button (while it is unpaid) and "Book this payment" (only for a paid request that needs booking, and only for people who approve finance entries).$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 6, $s$Under it: "Payment request", the amount, the head and the Sangha, the status badge and the reference. A strip shows three steps: "1 Asked", "2 Paid", "3 Booked and receipted".$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 7, $s$A red box "Held for review — …" with the reason appears when the payer has paid but the system could not book the money.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 8, $s$"Details" lists Payer, Member ID (when the payer was typed by name), Paid to, Receiving account (with its UPI id), "Booked into" (the scope code), Asked on, "Valid until" (while unpaid), Note, "Amount received", "Paid at", "Booked as" (the transaction and receipt numbers) and "Note from the gateway". "Gateway details" opens to show the payment provider and its order and payment numbers.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 9, $s$"Share with the payer" (while unpaid) has "Open payment page", "Open in a UPI app", "Copy payment link" and "Copy UPI link". It says "A member sees this request in their own Pranami tab. For someone who is not a member, send the link."$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 10, $s$A box marked "TEST MODE" with "Payer pays", "Payment fails" and "Link expires" shows only when the account uses the demo gateway. See "Rehearsing a payment in test mode".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_UPI_ASK
    -- =====================================================
    ('ADMIN_FIN_UPI_ASK', 1, $s$Press "+ Ask for a payment". The card "Ask for a UPI payment" opens: "The payer pays by UPI; when the bank confirms, the payment is posted and the receipt issued automatically." "← Back to list" or Cancel leaves without saving.$s$, 'admin-fin-payment-ask-1.png', 'The Ask for a UPI payment card'),
    ('ADMIN_FIN_UPI_ASK', 2, $s$Under "Who is paying?" start typing in "Member (start typing a name or Sangha Sevi ID)" and choose the person from the list. After you choose, the page says "Member selected: the request will appear in their Pranami tab." with the link Change. The member must be inside your admin scope.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_ASK', 3, $s$If the payer is not a member, leave the member empty and type the name in "Payer name (only if the payer is not a member; you share the payment link with them)". That box is hidden once a member is chosen.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_ASK', 4, $s$Under "What is it for?" choose the "Finance head". Only heads that can be collected online are listed, each with its Sangha. If there are none, the page says "No finance head can be collected by UPI yet. Open its payment portal under Finance heads." Choosing a head with a fixed amount fills in the amount.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_ASK', 5, $s$"Amount" is a positive amount with at most two decimals. "Note (optional; the member sees it)". One online payment may not be less than the minimum or more than the maximum the system allows; the system says "A UPI payment must be at least Rs. …" or "A single UPI payment is limited to …".$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_ASK', 6, $s$The "Request summary" on the right shows the amount, "Payer", "For", "Paid to" and "Into account" as you choose.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_ASK', 7, $s$Press "Create payment request" (it says "Creating…" while it works). The green message says "Payment request PRQ… created. Share the payment link / UPI link with the payer." and the request opens.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_ASK', 8, $s$Red messages in the card: "Choose the finance head this payment is for." and "Amount must be a positive amount with at most two decimals." The system can also refuse: "This finance head cannot be collected by UPI.", "This finance head has no collection scope or receiving account configured.", "The head's receiving account is not active for this organization." or a message that UPI collection is not available on this server.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_UPI_FOLLOW
    -- =====================================================
    ('ADMIN_FIN_UPI_FOLLOW', 1, $s$Open the request from the list. The three-step strip and the status badge show where it stands: Created, Awaiting payment, Paid, Failed, Expired or Cancelled.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 2, $s$The payment is marked paid only by the bank's own signed message, never by anyone on this page. If you are waiting, press "Check status": the message "Asked the gateway for the latest status." appears and the page refreshes.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 3, $s$When the bank confirms the right amount, the system books it by itself: a Posted income and an Issued receipt, shown as "Booked as FTX… / RCT…". The member sees it in their payment history.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 4, $s$To pass the request to someone who is not a member, use "Share with the payer": "Open payment page", "Open in a UPI app", "Copy payment link" (the button says "Copied" afterwards) or "Copy UPI link". If copying is not possible the page says "Copying is not available in this browser; select the text instead."$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 5, $s$To cancel a request that is not paid, press the red Cancel button, write the reason in the window (it is required) and confirm. The status becomes Cancelled. The payment link itself can stay usable until it expires; if someone still pays through it, the payment is recorded as Paid and held for review, never booked by itself.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 6, $s$A request that is Paid but not booked shows "Needs booking" in the list and a red "Held for review — …" box on the page. The reasons include: the request had been cancelled or had expired but was paid through the link; the gateway did not report the amount; the amount paid is different from the amount asked ("requested …, received …"); no open financial year covers the payment date; a payment for several contributions can only be booked for exactly the amount asked.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 7, $s$Fix the cause (for example open the year or reactivate the scope), then press "Book this payment". Only people who approve finance entries see it. The green message says "Payment booked." It books the amount that was actually received. If the books still refuse, a red message says "Cannot book it yet: …" with the reason, and the request stays as it was.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 8, $s$A payment made with a different amount from the one asked cannot be booked by hand either; the difference has to be settled with the payer outside the app.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 9, $s$To find the held ones quickly, tick "Only paid, waiting to be booked" above the list.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_UPI_TEST
    -- =====================================================
    ('ADMIN_FIN_UPI_TEST', 1, $s$The box "TEST MODE" appears only for a request made through the demo (MOCK) payment gateway and only for people who record finance entries, while the request is Created, Awaiting payment, Expired or Cancelled. It says "Play the payer and the gateway: the signed callback goes through exactly the same path as a real one. No money moves."$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TEST', 2, $s$"Payer pays" plays a successful payment. "Payment fails" plays a failed one. "Link expires" plays an expired link. After each, a message says "Simulated: paid." (or failed, or expired) and the page refreshes.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TEST', 3, $s$To rehearse a wrong amount, type it in "Other amount (optional)" and press "Payer pays". The system holds it for review, as a real wrong-amount payment would be. "Enter the simulated amount with at most two decimals." shows when the amount is not valid.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TEST', 4, $s$Real payment requests never show this box.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_TOUR
    -- =====================================================
    ('ADMIN_FIN_HEADS_TOUR', 1, $s$Open Finance in the left menu and press "Heads & Accounts". The page is titled "Finance Heads". A head says what money is for, for example Annual Pranami or Electricity. Only people who hold a Finance role see this page; the buttons that change things are shown only to those who may configure finance.$s$, 'admin-screen-finSetup.png', 'The Finance Heads screen'),
    ('ADMIN_FIN_HEADS_TOUR', 2, $s$The first card "Finance heads" says "What money is for. Create a head, then open its payment portal so members can pay it as Pranami." A Sakha administrator sees the name of their own Sangha (the box "Sangha"). Others can type in "Sangha (optional: leave empty to see every Sangha in your scope)" with the placeholder "Search by Sangha name…" and choose a Sangha. The page then says "Showing … only." with the link "Show all".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 3, $s$When you first choose a Sangha, the standard heads (membership subscription, Parichaya Patra, Anumati Patra, Annual and Special Pranami, donations, grant, expenses and so on) are copied into it, with their payment portals closed. A green message says "N standard finance head(s) added to this Sangha. Open a head's payment portal when members should pay it."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 4, $s$The card "All heads" has the button "+ Create head" and three figures: "Finance heads", "Payment portals open" and "Ready to open".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 5, $s$Filters: "Search" (placeholder "Search by head name or code"), "Type" ("Income and expense", "Money in (income)", "Money out (expense)") and "Payment portal" ("All", "Open", "Closed").$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 6, $s$The table has the columns Head (the name, "Money in" or "Money out", and its fixed code), Sangha (only when heads of several Sanghas are shown), Scope, Fund, "Members pay" and Portal. If there are none the page says "No finance heads here yet. Use "+ Create head" to add one." or "No head matches these filters."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 7, $s$"Scope" shows the name and code of the books the money goes into; for a Kendra head that goes to every Sakha it says "Each Sakha's own scope"; otherwise "None yet". "Fund" shows the fund code and name, "No specific fund", or a dash.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 8, $s$"Members pay" shows the fixed amount or "Any amount", under it "per financial year", "per month" or "one time", then "Due by" and a date, and "Part payments allowed" when that is on. For a money-out head it shows a dash.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 9, $s$"Portal" says Open or Closed for a money-in head that is active, "Not applicable" for a money-out head, and the status (for example Inactive) for a head that is switched off.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 10, $s$The buttons on each row, for people who may configure finance: Edit (active heads), Delete, "Switch off" (for an active head that has been used, or that comes from the Kendra), "Switch on" (for an inactive head), "Open payment portal" (an active head whose portal is closed) and "Close portal" (an open one, except a head that goes to every Sakha). See the tasks "Creating", "Editing", "Opening and closing a payment portal" and "Deleting, switching off and switching on".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 11, $s$Under the list a link "Receiving accounts and approval limit" opens the lower part of the page (it then says "Hide receiving accounts and approval limit"). That part holds the Treasurer's approval limit, the checklist "Go live with Razorpay" and the card "Receiving accounts". See "Setting the Treasurer's approval limit", "Reading the Go live with Razorpay checklist" and "Adding, changing and switching off a receiving account".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 12, $s$Under that link, the card "Receiving accounts" has the count "N total", the button "+ New account" and a table with the columns Account (with the tag "Default" and the account holder), Sangha, Bank (with the last four digits), "UPI id", "Payment gateway" (the provider, a tag "Ready" or "Not ready on this server", and the credential set name after "keys:"), Heads (how many heads collect into it) and Status. It says "No receiving accounts yet." when empty.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_CREATE
    -- =====================================================
    ('ADMIN_FIN_HEADS_CREATE', 1, $s$Press "+ Create head" (only people who may configure finance see it). The card "Create finance head" opens with the note "A head says what money is for. It starts with its payment portal closed: members see and pay it only after you open the portal from the list."$s$, 'admin-fin-head-create-1.png', 'The Create finance head card'),
    ('ADMIN_FIN_HEADS_CREATE', 2, $s$"Sangha": type the name and choose the Sangha from the list. If you chose a Sangha above the list it is already filled; a Sakha administrator's own Sakha is filled and cannot be changed.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 3, $s$"Type": "Money in (members pay it)" or "Money out (the Sangha spends it)".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 4, $s$"Who pays into it" appears only for the Kendra and for a money-in head: "Kendra members — money goes to the Kendra" or "Every Sakha — each Sakha gets its own copy, money goes to that Sakha". With the second choice the Kendra's head collects nothing itself, and every active Sakha gets its own copy that collects into that Sakha's own account.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 5, $s$"Name" (for example Annual Pranami) is required. For a money-in head, "Amount (leave empty for any amount)" sets a fixed amount for each member.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 6, $s$Once an amount is typed, two more fields appear: "How often" ("Every financial year", "Every month" or "One time (for example an event)") and the tick box "Members may pay in parts".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 7, $s$"Note (optional; members see it for a head they can pay)".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 8, $s$"Scope (optional)" and "Fund (optional)" do not appear for a head that goes to every Sakha. "Scope" starts as "Automatic — the Sangha's general scope", with the note "The books this money is recorded in. Leave it automatic unless this head belongs to an event or a special purpose." "Fund" stays greyed out until a scope is chosen ("Pick a scope first to choose one of its funds.").$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 9, $s$Press "Create head" (it says "Saving…" while it works). For a money-in head the green message says "Finance head created. Open its payment portal from the list when members should pay it." For a money-out head it says "Finance head created." Cancel closes the card.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 10, $s$Red messages: "Choose the Sangha that collects this Pranami.", "The finance head needs a name.", "Enter a positive amount with at most two decimals, or leave it empty for any amount.", "Choose how often the amount is due." If the system refuses, its message shows in red in the card.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 11, $s$A new head is not yet paid by members. Open its payment portal when they should. See "Opening and closing a payment portal".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_EDIT
    -- =====================================================
    ('ADMIN_FIN_HEADS_EDIT', 1, $s$Press Edit on the row of an active head. The form "Edit finance head" opens above the list.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 2, $s$What can be changed depends on the head. A Sakha's copy of a Kendra head shows the note "This Pranami comes from the Kendra: its name, amount and schedule are set there. You can only choose which of your receiving accounts collects it." A Kendra head for all Sakhas shows "This Pranami is for all Sakhas. Changes to the name, amount and schedule reach every Sakha's copy; each Sakha picks its own receiving account." Any other head can change everything below.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 3, $s$Fixed once the head exists: "Code (fixed)", "Money is (fixed)", the Sangha, and "Restriction (fixed)" with its tick box "Restricted — spendable only for its stated purpose". You can change "Name" and "Description (optional)". For a restricted head, "Purpose it is restricted to" can be changed.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 4, $s$Under "What members pay" (money-in heads): "Fixed amount (empty = any amount)"; "How often" (greyed out until there is an amount) with "Every financial year", "Every month" or "One time"; "Members may pay in parts"; and "Needs no approval (a Sakha posts income on this head as soon as it is submitted)". The last one is set by the Sakha's President or Secretary; for a Treasurer it is greyed out with the words "— set by the President or Secretary".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 5, $s$Under "Spending rules" (money-out heads): "Treasurer's limit (₹) (empty = the Sakha default)" and the tick box "Repays a member (the member who paid must be named)". The limit is set by the President or Secretary, not by the Treasurer.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 6, $s$Under "Members and UPI" (money-in heads): the tick box "Show this as Pranami (always payable online — UPI or card) in the member's own "Pranami" tab" and "Payable online (UPI or card)". A Pranami must be payable online; ticking Pranami also ticks "Payable online".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 7, $s$Under "Books into": "Scope" and "Fund (optional)". The note says "The books the money of this head is recorded in. Changing it affects new payments only; entries already made keep theirs."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 8, $s$Under "Where UPI collections go" (when online payment is on): "Money lands in account", choosing from the Sangha's active accounts. An account without a payment gateway is marked "(no payment gateway)".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 9, $s$Press "Save changes". The green message says "Finance head updated." Cancel closes the form. Red messages: "The head needs a name.", "A restricted head must state what it is restricted to.", "UPI collection needs a collection scope and a receiving account.", "The amount must be a number with at most two decimals.", "Choose how often the amount is due.", "The Treasurer's limit must be a positive amount with at most two decimals."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 10, $s$A head that is a Pranami cannot lose online payment: the system says "A Pranami must be payable online (UPI or card): turn on online collection and choose a scope and a receiving account." If the person is the seated Treasurer of the Sakha and tries to change the Treasurer's limit or "needs no approval", the system says "The Treasurer cannot change the approval rules of a head (its Treasurer limit / 'needs no approval'); the Sakha's President or Secretary sets it."$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_PORTAL
    -- =====================================================
    ('ADMIN_FIN_HEADS_PORTAL', 1, $s$A payment portal is what lets members pay a head online. While it is open, the members of the Sangha see the head on their own Pranami page. Only a money-in head has one, and only an active head: the system says "Only an income head can have a payment portal." and "The head is …; switch it on first."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 2, $s$To open it, press "Open payment portal" on the row of the head. The page "Open payment portal — name" opens with "Members of this Sangha will see it in their Pranami tab and can pay it by UPI into the Sangha's default receiving account." Press "← Back to heads" or Cancel to leave.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 3, $s$Under "How much?": "Amount each member pays (leave empty to let members pay any amount)" and, once an amount is typed, "Members may pay in parts (they always see what is still due)".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 4, $s$Under "When?": press "Every financial year", "Every month" or "One time" (these buttons appear once an amount is typed). Then "Due by (every Pranami has a due date)": choose the date. The page offers a date (31 March for yearly, the end of the month for monthly) that you can change. Members see the date on their card, and an Overdue mark once it has passed with nothing paid. For a yearly or monthly Pranami, set the next date when you reopen the portal.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 5, $s$For a Sakha's copy of a Kendra head the amount and date come from the Kendra: the page says "The amount and due date for this head are set by the Kendra. Opening the portal lets your members pay it into your Sangha's account."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 6, $s$On the right, "What members will see" previews the card: the name, a red "Due" tag, the amount, "Due by" and a "Pay by UPI" button.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 7, $s$Press "Open payment portal" (it says "Opening…" while it works). The green message says "Payment portal opened: members can now pay "name" from their Pranami tab." and adds the amount when there is one. The row now shows Open.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 8, $s$Red messages: "Enter a positive amount with at most two decimals, or leave it empty to let members pay any amount." and "Choose the date this Pranami is due by." The system can also say "Add a receiving account with a payment gateway for this Sangha first; the portal collects into it." or "Members could not pay yet: the … gateway of account '…' is not set up on this server" with what to add to the server settings; a person who runs the server must do that.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 9, $s$For a Kendra head that goes to every Sakha, opening the portal gives each Sakha its copy; each Sakha then picks its own account. See "Choosing the receiving account for a Kendra head".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 10, $s$To close it, press "Close portal" on the row. The green message says "Payment portal closed for "name"; members no longer see it." Nothing already paid changes. A head that goes to every Sakha cannot be closed this way: switch the head off. See "Deleting, switching off and switching on a head".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_OFF
    -- =====================================================
    ('ADMIN_FIN_HEADS_OFF', 1, $s$Money history is never erased. A head that nothing has used can be deleted. A head that has been used can only be switched off.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_OFF', 2, $s$Press Delete on the row. This button is always shown. If the head is unused a box "Delete finance head" asks: Delete "name"? It has no payments or entries, so it is simply removed. (For a Kendra head that goes to every Sakha it adds: The copies the Sakhas received are removed with it.) A head that has been used can only be switched off. Press Delete in red. The green message says "Finance head "name" deleted."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_OFF', 3, $s$If the head has entries, or comes from the Kendra, the box "Switch the head off?" appears instead. It says why the head cannot be deleted (for example ""name" has 3 entries recorded on it, so it cannot be deleted: money history is never erased." or ""name" comes from the Kendra, so it cannot be deleted here.") and asks: Switch it off instead? Members stop seeing it and nothing new can be recorded on it; everything already recorded stays, and you can switch it on again. Press "Switch off".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_OFF', 4, $s$You can also press "Switch off" on the row yourself (shown for an active head that has been used, or that comes from the Kendra). The box asks the same question.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_OFF', 5, $s$The green message says ""name" switched off." The row now shows the status Inactive. For a Kendra head the Sakhas' copies are switched off too.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_OFF', 6, $s$To bring it back, press "Switch on" on the row of the inactive head. The green message says ""name" switched on."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_OFF', 7, $s$When a delete is refused the system says, for example, "Money has already been recorded or requested on this head, so it cannot be deleted. Switch it off instead; its history stays." or "This Pranami comes from the Kendra: it cannot be deleted here. Switch it off instead." The page then offers the switch-off box.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_COPY
    -- =====================================================
    ('ADMIN_FIN_HEADS_COPY', 1, $s$A head that the Kendra makes for every Sakha gives each Sakha its own copy. The copy's name, amount and schedule follow the Kendra. The Sakha only chooses which of its own accounts the money goes to.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_COPY', 2, $s$Press Edit on the row of the copy. The form shows the note "This Pranami comes from the Kendra: its name, amount and schedule are set there. You can only choose which of your receiving accounts collects it."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_COPY', 3, $s$Under "Where UPI collections go" choose the account in "Money lands in account". Press "Save changes". The green message says "Finance head updated."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_COPY', 4, $s$Until the Sakha has an account, members of that Sakha cannot pay it. The account list shows "(no payment gateway)" for an account that has none. A Sakha with no account at all must first add one. See "Adding, changing and switching off a receiving account".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_LIMIT
    -- =====================================================
    ('ADMIN_FIN_HEADS_LIMIT', 1, $s$This applies to a Sakha only. Choose the Sakha in "Sangha" at the top of the page, then press "Receiving accounts and approval limit" under the list.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_LIMIT', 2, $s$The card "Treasurer's approval limit" explains: "The Treasurer approves a spend alone up to this amount on any expense head that has no limit of its own. Above it (or with no limit at all) the President, or the Secretary when no President is seated, must approve as well. Every spend needs bills that add up to its amount."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_LIMIT', 3, $s$Type the amount in "Default limit (₹) (empty = none)" (for example 5000) and press "Save limit" (it says "Saving…" while it works). The green message says "The Treasurer may now approve up to ₹… alone on a head with no limit of its own."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_LIMIT', 4, $s$To remove the limit, empty the box and press "Save limit". The message says "The Treasurer no longer has a default limit: every spend needs the President too unless its head has its own limit."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_LIMIT', 5, $s$A limit must be a positive amount with at most two decimals; otherwise the card says "Enter a positive amount with at most two decimals, or leave it empty for no default."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_LIMIT', 6, $s$The Treasurer cannot change their own limit. For someone who holds only the Treasurer's finance role the box is greyed out, with no Save button, and the note "Set by the Sakha's President or Secretary: the Treasurer cannot change their own approval limit." The system also refuses a Treasurer who tries.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_LIMIT', 7, $s$A single head can have its own limit instead: see "Editing a finance head", "Spending rules".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_ACCOUNT
    -- =====================================================
    ('ADMIN_FIN_ACCOUNT', 1, $s$A receiving account is the bank or post office account that online payments go into. Only the last four digits of the number are kept; keys of the payment provider are never typed in the app.$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 2, $s$Press "Receiving accounts and approval limit" under the list of heads, then "+ New account" (only people who may configure finance see it). The card "New receiving account" opens with the note "Enter only the last four digits of the account number. Payment-gateway keys are never typed here: they are set on the server, and this form only names the credential set to use."$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 3, $s$Fill in "Sangha" (choose from the list; "Account of …" shows under it), "Label" (for example Savings — SBI; the same Sangha cannot use one label twice), "Type" (Bank or Post Office), "Account holder", "Bank (optional)", "Branch (optional)", "Last 4 digits of the account number" (exactly four digits), "IFSC (optional)" (like SBIN0001234) and "UPI id (optional)" (like sakha@oksbi).$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 4, $s$Under "Payment gateway (for collecting by UPI)": "Provider" (None, MOCK, or RAZORPAY; a provider the server does not use says "(not enabled on this server)"), "Credential set name" (the name of the keys kept on the server, for example SAKHA_A; never paste a key), "Provider merchant / account id (optional)", and the tick box "This is the Sangha's default account". Online payments go into the Sangha's default account.$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 5, $s$Press "Add account" (it says "Saving…" while it works). The green message says "Receiving account added." Cancel closes the card.$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 6, $s$Red messages: "The account needs a label and a holder name.", "Choose the Sangha this account belongs to.", "Enter the LAST FOUR digits only (the full account number is never stored).", "A payment gateway needs the name of its credential set."$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 7, $s$To change an account press Edit on its row (active accounts only). The card is "Edit receiving account"; the Sangha cannot be changed. Press "Save changes". The green message says "Receiving account updated." While heads collect online into the account, it must keep its payment gateway.$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 8, $s$To switch an account off press Deactivate on its row, write a reason (required) and confirm. The system refuses if active heads still collect into it: "N active UPI head(s) collect into this account; point them elsewhere or switch them off first." Press Activate on an inactive account to bring it back. An inactive account cannot be edited until it is activated.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_GATEWAY
    -- =====================================================
    ('ADMIN_FIN_GATEWAY', 1, $s$Press "Receiving accounts and approval limit" under the list of heads. The card "Go live with Razorpay" is a checklist. Each line has a tick, a cross, or an exclamation mark. Nothing in it can be changed on the page: the items it asks for are set on the server by the person who runs it.$s$, NULL, NULL),
    ('ADMIN_FIN_GATEWAY', 2, $s$"Razorpay is switched on for this server": if not, it says to set UPI_GATEWAY_ENABLED_PROVIDERS=RAZORPAY in the server settings and restart.$s$, NULL, NULL),
    ('ADMIN_FIN_GATEWAY', 3, $s$"Register this webhook address in the Razorpay dashboard": the address is shown with a button Copy (it says "Copied" afterwards), the events to tick, and a reminder to type a webhook secret of your choice and keep it. If the address cannot be reached from the internet the card says so and suggests the deployed address or a tunnel while testing.$s$, NULL, NULL),
    ('ADMIN_FIN_GATEWAY', 4, $s$"API keys are on the server and a receiving account uses them": the three server settings that must exist, and a count "N receiving account(s) use Razorpay; N ready to take a payment." Never type a key in the app.$s$, NULL, NULL),
    ('ADMIN_FIN_GATEWAY', 5, $s$"Payment window is long enough": shows how many minutes a request stays payable and how many Razorpay needs at least.$s$, NULL, NULL),
    ('ADMIN_FIN_GATEWAY', 6, $s$On a test computer an extra line explains how to rehearse the whole Razorpay flow before an account exists.$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_PRANAMI_TOUR
    -- =====================================================
    ('MEMBER_FIN_PRANAMI_TOUR', 1, $s$In your dashboard press "Pranami" in the left menu. Every member sees it. It shows what your own Sakha and the Kendra ask you to pay, and what you have already paid.$s$, 'member-screen-pranami.png', 'The member Pranami page'),
    ('MEMBER_FIN_PRANAMI_TOUR', 2, $s$At the top two buttons switch the view: "Pay Pranami" (what to pay now) and "History" (what you have paid).$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 3, $s$"Pay Pranami": one block per Sangha (your Sakha first, then the Kendra). Under its name it says "Money paid here goes straight to this Sangha's account. Tick several to pay them in one UPI payment." When at least two can be paid, the link "Select all to pay together" appears.$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 4, $s$Each Pranami is a card. It shows the name and a tag: "Paid" (green), "Part paid" (amber), "Due" (red) or "Any amount" (grey). It may show "Event:" and the event name, a note, the amount ("₹500.00 per financial year", "per month" or ", one time"), "Due by" and a date, "Paid ₹ … · Due ₹ …" with the period in brackets, or "Paid so far ₹ …" for a Pranami with any amount.$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 5, $s$When the due date has passed with nothing paid, the card says "Overdue — was due by" and the date, in red.$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 6, $s$A card can also show: "₹ is waiting for the bank to confirm."; a box "₹ payment in progress — It is waiting for the bank to confirm. Finish it, or cancel it to start again." with "Resume payment" and "Cancel payment"; the tick box "Pay together with others"; an amount box with the label "Amount (₹) — balance due ₹…" (or just "Amount (₹)") for a Pranami that takes part payments or any amount; and the button "Pay online" or "Pay ₹…". A greyed-out "Pay online" with an amber note means payment is paused.$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 7, $s$A small grey sentence under a card says why it cannot be paid, for example "Online payment is not set up for this Pranami yet." or "Online payment is temporarily unavailable."$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 8, $s$When you tick two or more Pranami of one Sangha a bar appears: "N Pranami selected", "Total ₹…", with "Pay all together" and "Clear".$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 9, $s$A card "Payment requests for you" appears above the cards when your Sakha or the Kendra has asked you to pay something. See "A payment someone asked you to make, and a payment you left half done".$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 10, $s$If nothing is due, the page says "There is nothing for you to pay right now. Your past payments and their receipts are in History."$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 11, $s$"History" is described in "Your payment history and receipts". The payment page that opens after you press Pay is described in "Paying one Pranami online".$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_PAY_ONE
    -- =====================================================
    ('MEMBER_FIN_PAY_ONE', 1, $s$Open Pranami and the view "Pay Pranami". Find the card of the Pranami you want to pay. You can pay the Pranami of your own Sakha and of the Kendra.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 2, $s$If the card has an amount box, check the amount. It starts with what is still due. A Pranami with a fixed amount that does not take parts is paid in full and has no box; its button says "Pay ₹…".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 3, $s$Press "Pay online" (or "Pay ₹…"). The button says "Starting…". If the amount is not valid the page says "Enter a positive amount with at most two decimals."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 4, $s$The payment page opens. At the top are "← Back to my Pranami" and "Secure UPI payment". Three steps are shown: Review, Pay, Receipt.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 5, $s$On the left: "Amount to pay", "Paying to", "Towards", "Paid by", "Payment reference" and "Valid for" with a countdown such as 14:32. When it reaches zero it says "Expired".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 6, $s$On the right is the heading "Pay with UPI, a card or net banking". It says "Use a UPI app (Google Pay, PhonePe, Paytm, BHIM ...) or open the payment page to pay by card or net banking. This page updates by itself once the bank confirms."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 7, $s$Press "Pay with UPI app" to open your UPI app, or "Open payment page" to pay by card or net banking in a new window. Pay there.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 8, $s$Wait on this page. It shows "Waiting for confirmation from your bank…" and checks by itself every few seconds. Do not press the buttons again.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 9, $s$When the bank confirms, a tick and "Payment received. Thank you!" appear. If a receipt was made it says "Your receipt number is … . It is also kept under History." Press "Download receipt (PDF)" to save it, then "Done".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 10, $s$If it did not work, the page says "Payment did not go through" (or "This payment request expired") and "You have not been charged for it here. Start a new payment if you still wish to pay." Press "Try again".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 11, $s$To stop a payment you started, press "Cancel payment". A box says "Cancel this payment? Nothing has been charged by this page; you can start a new payment afterwards." Press "Cancel payment" in the box.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 12, $s$The system can refuse a payment and says why, in red on the card. Examples: "<Pranami name>: This Pranami must be paid in full: 500.00." (for a Pranami with a fixed amount that takes no parts), "<Pranami name>: The amount is more than what is due (…)." , "<Pranami name>: This Pranami is already fully paid.", "You already have an unpaid request for <Pranami name>. Pay it or wait for it to expire.", "Your pending payments already cover what is due for <Pranami name>. Wait for the bank to confirm them.", "This payment is not available for UPI.", "A UPI payment must be at least Rs. …", "A single UPI payment is limited to …" and "You already have several unpaid UPI requests. Pay or wait for them to expire first."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 13, $s$Only members of a Sakha can pay Pranami. Others are told "Only members of a Sakha can pay Pranami."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 14, $s$A box "TEST MODE" with "Simulate successful payment" and "Simulate failed payment" can appear on a practice system that uses the demo gateway. It says "This is the demo payment gateway: no real money moves." On the real system you do not see it.$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_PAY_SEVERAL
    -- =====================================================
    ('MEMBER_FIN_PAY_SEVERAL', 1, $s$You can pay several Pranami in one payment, but only Pranami of the same Sangha: a payment goes into one account, so your Sakha's Pranami and the Kendra's are paid separately.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 2, $s$On each card you want, tick "Pay together with others". Or press "Select all to pay together" at the top of the Sangha's block to tick every Pranami that can be paid. Once you tick one, the cards of another Sangha cannot be ticked.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 3, $s$Check the amount on each card. With two or more ticked, a bar appears: "N Pranami selected" and "Total ₹…".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 4, $s$Press "Pay all together" (it says "Starting…"). To start again press "Clear". If fewer than two are ticked the page says "Tick at least two Pranami of the same Sangha to pay them together." If an amount is wrong it says "<Pranami name>: enter a positive amount with at most two decimals."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 5, $s$The same payment page opens as for one Pranami, with one line for each Pranami: its name, its amount and, once paid, its receipt number with "Download PDF".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 6, $s$Each Pranami gets its own receipt with its own number. After payment, "Download payment summary (PDF)" gives one page that lists them all; it is a printout and has no receipt number of its own.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 7, $s$All of it is booked, or none of it. Payments for several Pranami are booked only for exactly the total asked; a different amount is held back for review and the Sakha or Kendra settles it with you.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 8, $s$The system may say "Each Pranami can be paid once in a single payment." or "These Pranami are collected into different accounts (different Sangha): pay each Sangha's Pranami separately." The total of one payment has the same minimum and maximum as a single payment.$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_PAY_REQUEST
    -- =====================================================
    ('MEMBER_FIN_PAY_REQUEST', 1, $s$Your Sakha or the Kendra can ask you to pay something. It then shows by itself in a card "Payment requests for you": "Your Sakha or the Kendra has asked you to pay these. Pay now, or decline one you do not want to pay."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_REQUEST', 2, $s$Each request shows its title (the head, or "Several Pranami"), the Sangha and "requested by" the name, a note if there is one, and the amount.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_REQUEST', 3, $s$Press "Pay now". The payment page opens as described in "Paying one Pranami online".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_REQUEST', 4, $s$Press Decline if you do not want to pay it. The box asks "Cancel this payment? Nothing has been charged by this page; you can start a new payment afterwards." Press "Cancel payment".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_REQUEST', 5, $s$If you started a payment and left the page, the card of that Pranami shows "₹ payment in progress". Press "Resume payment" to go back to the payment page, or "Cancel payment" to stop it so you can start again. If it cannot be opened the page says "Could not open that payment."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_REQUEST', 6, $s$A payment you started can wait only for a short time; its page shows how long it is valid. After that it expires and you may start a new one.$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_PAY_PAUSED
    -- =====================================================
    ('MEMBER_FIN_PAY_PAUSED', 1, $s$When a financial year is closing or closed, or your Sangha has started closing its books for the year, online payment is switched off. On each affected card the button "Pay online" is greyed out and an amber note says why.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_PAUSED', 2, $s$The note says one of: "Online payment is paused: there is no financial year yet.", "Online payment is paused: financial year 2026-27 is closing. It resumes when the next financial year opens." (or "closed", or "not open yet"), or "Online payment is paused: <Sangha name> has started closing its books for financial year 2026-27. It resumes when the next financial year opens." (or "has closed its books").$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_PAUSED', 3, $s$You cannot pay that Pranami until the next financial year opens. Nothing is lost. A payment already on its way when the pause begins is held for review rather than booked, and your Sakha or the Kendra sorts it out.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_PAUSED', 4, $s$Your earlier payments and receipts stay available under "History".$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_HISTORY
    -- =====================================================
    ('MEMBER_FIN_HISTORY', 1, $s$Press "History" at the top of the Pranami page. The card "Payment history" says "Your Pranami paid, once your Sakha or the Kendra has recorded it. Download a receipt for any payment."$s$, NULL, NULL),
    ('MEMBER_FIN_HISTORY', 2, $s$Two figures: "Total Pranami paid" (the total of the payments shown after filtering) and "Last Pranami paid" (the date, or a dash).$s$, NULL, NULL),
    ('MEMBER_FIN_HISTORY', 3, $s$Filters: "Financial year" ("All years"), "Towards" ("All Pranami"), "Paid to" ("All Sangha"), "Payment method" ("All methods"), "From" and "To". Each list shows only what you have paid. "Clear filters" is greyed out until a filter is used.$s$, NULL, NULL),
    ('MEMBER_FIN_HISTORY', 4, $s$The table has Date, Towards (with "Financial year" under it), "Paid to", Method, Amount, Status and Receipt. Newest first.$s$, NULL, NULL),
    ('MEMBER_FIN_HISTORY', 5, $s$In the Receipt column press "Download PDF" to save the receipt, with the date it was issued beside it. It says "No receipt yet" when there is none. If the file cannot be made, a red message says why. You can download your own receipts at any time.$s$, NULL, NULL),
    ('MEMBER_FIN_HISTORY', 6, $s$A payment appears here only after your Sakha or the Kendra has recorded it. If nothing matches the filters the page says "No payments match these filters. Change or clear them to see more." If you have paid nothing it says "No payment has been recorded against your membership yet."$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_APPROVALS_TOUR
    -- =====================================================
    ('MEMBER_FIN_APPROVALS_TOUR', 1, $s$"Finance approvals" is in the left menu only while something waits for you, and shows a number badge. It is for office-bearers (for example a Sakha's Treasurer or President) whose seat the next step of an approval needs. The server checks your seat at every decision; the page only shows and sends.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 2, $s$The top card says "Entries, transfers and changes to the approval rules that wait for you. Check the details, then approve or reject. Your decision is recorded against your office." A green message after a decision and a red message for a refusal appear here.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 3, $s$When nothing waits the page says "Nothing is waiting for your approval."$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 4, $s$An entry card shows the head name and a tag "Spend" or "Income", the reference and Sangha, and the amount. Under it: Date, "Recorded by", Member, Note.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 5, $s$For a spend the list "Bills — ₹ of ₹" shows each bill: who issued it, "#number", date, amount, and "open bill" (a link to the photo, when there is one).$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 6, $s$Earlier approvals show in green: "Step 1: Treasurer approved — name".$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 7, $s$A sentence tells your part: "You act as Treasurer." followed by one of: "Within the Treasurer's limit (₹…): your approval is the only one needed.", "Step 1 of 2: after you approve, the next office-bearer approves too.", or "Step 2 of 2: the earlier approval is done. Your approval posts the entry." If you were named in Governance to act on behalf of the office it adds "You were named in Governance to act on behalf of the …."$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 8, $s$Below are the box "Remarks (required to reject)" and the buttons Approve and Reject.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 9, $s$A transfer card is headed "Transfer" with the tag "Waiting for you", the reference and Sangha, and the amount. It shows Date, From, To, "Recorded by" and Purpose, the steps already taken and your part. For a transfer the last step says "Your approval approves the transfer."$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 10, $s$A rule card is headed "Change to the approval rules" with "Waiting for you", the reference, the organization and "entries" or "transfers". It shows "Proposed by", "Why", and "The rule as proposed" as "Step 1: …" lines. It says "Your approval puts it in force from now. It applies to this organization only."$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_APPROVE
    -- =====================================================
    ('MEMBER_FIN_APPROVE', 1, $s$Open "Finance approvals" and read the card of the entry, transfer or change. Check the amount, the head, the bills and the note.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVE', 2, $s$To approve, press Approve (it says "Saving…" while it works). A reason is not needed. A green message at the top says, for example, "FTX12: Approved by the Treasurer. It now waits for the President." or, for the last step, "FTX12: Approved by the President. The entry is approved and posted." For a transfer: "Approved by the Treasurer. The transfer is approved and can now be executed."$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVE', 3, $s$To reject, first type the reason in "Remarks (required to reject)", then press Reject. Without a reason the page says "Give a reason when you reject an entry." (or "a transfer", or "a change"). A green message says "Rejected by the Treasurer." The entry or transfer is rejected.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVE', 4, $s$After a decision the card disappears from your page and the number on the menu goes down. The next office-bearer sees it on their own page.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVE', 5, $s$A rule change that you approve comes into force from that moment. If you reject it, the proposer is not changed.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVE', 6, $s$The system can refuse, and says why in red: "Only the Treasurer of this organization (the person now holding that seat) can take this step." (or "…of the sending organization…" for a transfer); "You recorded this entry, so another office-bearer must give this approval." (a second step cannot be taken by the person who recorded it); "The second approval must come from a different person than the first."; "The entry is …; only an entry waiting for approval can be decided."; "A rejection needs a reason."; or, for a spend, the message about the bills that must add up to its amount.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVE', 7, $s$If the seat of an earlier or a later step is empty and nobody has been named to act for it, nobody can approve yet until Governance fills the seat or names someone.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    -- ===== Admin: Transactions and transfers =====
    ('ADMIN_FAQ_FIN_B_SAKHA_APPROVE', 'ADMIN', 'FINANCE_VIEW',
     $q$Why is there no Approve button on a Sakha entry?$q$,
     $a$In an organization that has an approval rule, an entry is approved by the office-bearers sitting in the seats the rule names (for a Sakha the Treasurer, then the President), from their own page called Finance approvals. No permission and no administrator can approve in their place, so the button is not shown on the entry. A transfer is the same; if the button is pressed, the system says the transfer is approved by the office-bearers of the sending organization from their own Finance approvals page.$a$, 'en', 1000),
    ('ADMIN_FAQ_FIN_B_CANNOT_SUBMIT', 'ADMIN', 'FINANCE_VIEW',
     $q$Why can I not submit a spend for approval?$q$,
     $a$For a Sakha every spend needs bills that add up to exactly its amount. The system says "Every spend needs at least one bill: add the bill details before submitting." or "The bills add up to … but the spend is …; they must be equal." Add or remove bills while the entry is still a Draft. A head that repays a member also needs the member named on the entry.$a$, 'en', 1001),
    ('ADMIN_FAQ_FIN_B_WAITING', 'ADMIN', 'FINANCE_VIEW',
     $q$An entry has been waiting for approval for a long time. Why?$q$,
     $a$Open the entry and read the card "Approval". It says who it is waiting for, or, in red, that the seat is vacant and nobody has been named in Governance to act on its behalf. Until the seat is filled or someone is named, nobody can approve. Nobody else, including the NSS ERP Administrator, can approve instead.$a$, 'en', 1002),
    ('ADMIN_FAQ_FIN_B_CREATED_BY_YOU', 'ADMIN', 'FINANCE_VIEW',
     $q$The system says "You created this record, so someone else must approve it." What does that mean?$q$,
     $a$The person who records an entry, a payment or a transfer cannot approve it. Another person who is allowed to approve must do it. Only the NSS ERP Administrator is excepted, and that is marked in the audit trail. Office-bearers approving through Finance approvals follow their own rule: the Treasurer may approve an entry that the Treasurer recorded, but a later step may not be taken by the person who recorded it.$a$, 'en', 1003),
    ('ADMIN_FAQ_FIN_B_PAUSED', 'ADMIN', 'FINANCE_VIEW',
     $q$Why are "+ New receipt" and "+ New payment" greyed out?$q$,
     $a$New receipts and payments are made only in the active financial year while it is open. When the year is closing or closed, is not yet open, or is no longer the active year, the buttons are greyed out and an amber note gives the reason. The same happens when the Sangha has started closing its own books for the year. They resume in the next financial year. Finishing what is already under way (approving, issuing, completing) is still possible.$a$, 'en', 1004),
    ('ADMIN_FAQ_FIN_B_NO_HEAD', 'ADMIN', 'FINANCE_VIEW',
     $q$I cannot find the finance head I need when recording a transaction.$q$,
     $a$The list shows only heads that are active, belong to the same Sangha as the scope, and match the type: an Income takes an income head and an Expense an expense head. If the list is empty the page says "This scope's Sangha has no matching finance head. Add one under Finance → Heads & Accounts." Create the head, or switch it on if it is inactive.$a$, 'en', 1005),
    ('ADMIN_FAQ_FIN_B_BYELAW', 'ADMIN', 'FINANCE_VIEW',
     $q$Why can nobody execute a payment or transfer of the Kendra?$q$,
     $a$Money of the Kendra and of the central Mahila Sangha can leave only on a Governing Body resolution (and, for the Kendra, the President's written order), disbursed by the seated Treasurer and countersigned by the seated Secretary, who must be a different person. Open "Bye-Law authority" and record the authority first. If the Treasurer or Secretary seat is empty the system says so and nothing can proceed until the seat is filled. The NSS ERP Administrator cannot sign for them.$a$, 'en', 1006),
    ('ADMIN_FAQ_FIN_B_TRANSFER_FUND', 'ADMIN', 'FINANCE_VIEW',
     $q$Why is my transfer refused with "The source fund holds only …"?$q$,
     $a$A transfer can never take more out of a fund than the fund holds. Choose a smaller amount, or a different source fund. Money counts as moved only when the transfer is executed.$a$, 'en', 1007),

    -- ===== Admin: UPI Collections =====
    ('ADMIN_FAQ_FIN_B_NEEDS_BOOKING', 'ADMIN', 'FINANCE_VIEW',
     $q$A payment shows "Needs booking". What do I do?$q$,
     $a$The payer paid, but the system could not book it. Open the request and read the red "Held for review" reason: for example a different amount was received, the request had been cancelled or had expired, or no open financial year covers the payment date. Fix the cause, then press "Book this payment" (only people who approve finance entries see it). A payment of a different amount cannot be booked by hand; the difference is settled with the payer outside the app.$a$, 'en', 1008),
    ('ADMIN_FAQ_FIN_B_NO_HEAD_UPI', 'ADMIN', 'FINANCE_VIEW',
     $q$Why does "Ask for a UPI payment" offer no finance head?$q$,
     $a$Only heads that can be collected online are offered: active money-in heads whose payment portal is open and that have a receiving account. The page says "No finance head can be collected by UPI yet. Open its payment portal under Finance heads." Open the portal of the head on Heads & Accounts.$a$, 'en', 1009),
    ('ADMIN_FAQ_FIN_B_PAID_BY_HAND', 'ADMIN', 'FINANCE_VIEW',
     $q$Can I mark a UPI request as paid myself?$q$,
     $a$No. A request becomes Paid only through the bank's own signed message. You can press "Check status" to ask for the latest. Only on a practice system with the demo gateway does a TEST MODE box let you play the payer.$a$, 'en', 1010),

    -- ===== Admin: Finance Heads =====
    ('ADMIN_FAQ_FIN_B_CANNOT_DELETE_HEAD', 'ADMIN', 'FINANCE_VIEW',
     $q$Why can I not delete a finance head?$q$,
     $a$A head that has had money recorded or requested on it, and a Sakha's copy of a Kendra head, cannot be deleted, because money history is never erased. The page offers "Switch off" instead: members stop seeing the head, nothing new can use it, and everything recorded stays. You can switch it on again later.$a$, 'en', 1011),
    ('ADMIN_FAQ_FIN_B_LIMIT_LOCKED', 'ADMIN', 'FINANCE_VIEW',
     $q$Why are the Treasurer's limit and "Needs no approval" greyed out for me?$q$,
     $a$They control how much the Treasurer may approve alone, so the Treasurer cannot change them. They are set by the Sakha's President or Secretary, or by an administrator who has been given a Finance role. The page says "Set by the Sakha's President or Secretary: the Treasurer cannot change their own approval limit."$a$, 'en', 1012),
    ('ADMIN_FAQ_FIN_B_MEMBERS_CANNOT_PAY', 'ADMIN', 'FINANCE_VIEW',
     $q$Members of my Sakha cannot pay a Pranami. What is missing?$q$,
     $a$Check three things. The head must be active and its payment portal Open on Heads & Accounts. The Sakha must have a receiving account that has a payment gateway, and for a head copied from the Kendra the Sakha must have chosen that account. And the payment gateway must be set up on the server; the checklist "Go live with Razorpay" shows what is ready. Online payment is also paused while the financial year, or the Sangha's books for it, are closing or closed.$a$, 'en', 1013),

    -- ===== Member: Pranami and Finance approvals =====
    ('MEMBER_FAQ_FIN_B_PAUSED', 'MEMBER', NULL,
     $q$Why is the "Pay online" button greyed out?$q$,
     $a$Online payment is paused while the financial year, or your Sangha's books for it, are closing or closed. An amber note on the card says which. It resumes when the next financial year opens. Your earlier receipts stay under History.$a$, 'en', 1240),
    ('MEMBER_FAQ_FIN_B_WAITING_BANK', 'MEMBER', NULL,
     $q$I paid, but the card still says the payment is waiting for the bank. What do I do?$q$,
     $a$Wait on the payment page; it checks by itself and shows "Payment received. Thank you!" when the bank confirms. If you left the page, press "Resume payment" on the card. If you want to stop it, press "Cancel payment" and start again. A payment is shown under History, with its receipt, once your Sakha or the Kendra has recorded it.$a$, 'en', 1241),
    ('MEMBER_FAQ_FIN_B_TOGETHER', 'MEMBER', NULL,
     $q$Why can I not tick Pranami of my Sakha and the Kendra together?$q$,
     $a$One payment goes into one account, so Pranami of the same Sangha can be paid together but your Sakha's and the Kendra's are paid separately. Once you tick one, the cards of the other Sangha cannot be ticked.$a$, 'en', 1242),
    ('MEMBER_FAQ_FIN_B_RECEIPT', 'MEMBER', NULL,
     $q$Where is my receipt?$q$,
     $a$Press "History" at the top of the Pranami page and, on the payment, press "Download PDF". A receipt is made by itself when an online payment is booked. If it says "No receipt yet", the payment has not been recorded as received. For a payment of several Pranami each one has its own receipt, and "Download payment summary (PDF)" gives one page listing them all.$a$, 'en', 1243),
    ('MEMBER_FAQ_FIN_B_APPROVALS_MENU', 'MEMBER', NULL,
     $q$Why do I not see "Finance approvals" in my menu?$q$,
     $a$It is shown only while an entry, a transfer or a change to the approval rules is waiting for you, as the office-bearer whose seat the next step needs. When nothing waits, the item is hidden.$a$, 'en', 1244)
ON CONFLICT (faq_code, language_code) DO NOTHING;
