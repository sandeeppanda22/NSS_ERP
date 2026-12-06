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
     $t$A walk through the Transactions page: the list, the filters and the page of one transaction.$t$,
     'FINANCE_VIEW', 'en', 1000),
    ('ADMIN_FIN_TXN_RECORD', 'ADMIN', 'Finance', 'Recording a new transaction, or changing a draft',
     $t$Write down money that came in or went out. It is saved as a draft first.$t$,
     'FINANCE_VIEW', 'en', 1001),
    ('ADMIN_FIN_TXN_MOVE', 'ADMIN', 'Finance', 'Moving a transaction, receipt or payment to its next status',
     $t$Use the buttons at the top of a record. A window may ask you for remarks.$t$,
     'FINANCE_VIEW', 'en', 1002),
    ('ADMIN_FIN_TXN_APPROVAL', 'ADMIN', 'Finance', 'How an entry is approved by the office-bearers',
     $t$Who must say yes to an entry, in what order, and what can stop it.$t$,
     'FINANCE_VIEW', 'en', 1003),
    ('ADMIN_FIN_TXN_BILLS', 'ADMIN', 'Finance', 'Adding and removing the bills of a spend',
     $t$Write down the bills that show why money was spent.$t$,
     'FINANCE_VIEW', 'en', 1004),
    ('ADMIN_FIN_TXN_RECEIPT', 'ADMIN', 'Finance', 'Raising, issuing and downloading a receipt',
     $t$A receipt is the proof that money came in.$t$,
     'FINANCE_VIEW', 'en', 1005),
    ('ADMIN_FIN_TXN_PAYMENT', 'ADMIN', 'Finance', 'Recording a payment for an expense',
     $t$A payment is the proof that money went out.$t$,
     'FINANCE_VIEW', 'en', 1006),
    ('ADMIN_FIN_BYELAW', 'ADMIN', 'Finance', 'Bye-Law authority for Kendra and Mahila Sangha money',
     $t$Extra rules when money leaves the Kendra or the central Mahila Sangha. The Bye-Law is the rule book of the NSS.$t$,
     'FINANCE_VIEW', 'en', 1007),

    -- ===== Admin: Finance Transfers =====
    ('ADMIN_FIN_TRANSFER_TOUR', 'ADMIN', 'Finance', 'Finance Transfers section by section',
     $t$A walk through the Transfers page: the list, the filters and the page of one transfer.$t$,
     'FINANCE_VIEW', 'en', 1010),
    ('ADMIN_FIN_TRANSFER_RECORD', 'ADMIN', 'Finance', 'Recording a transfer between two scopes',
     $t$Move money from one set of books to another. It is saved as a draft first.$t$,
     'FINANCE_VIEW', 'en', 1011),
    ('ADMIN_FIN_TRANSFER_MOVE', 'ADMIN', 'Finance', 'Approving, executing or cancelling a transfer',
     $t$The steps of a transfer and who may take each one.$t$,
     'FINANCE_VIEW', 'en', 1012),

    -- ===== Admin: UPI Collections =====
    ('ADMIN_FIN_UPI_TOUR', 'ADMIN', 'Finance', 'UPI Collections section by section',
     $t$A walk through the UPI Collections page: the list of payment requests and the page of one request.$t$,
     'FINANCE_VIEW', 'en', 1020),
    ('ADMIN_FIN_UPI_ASK', 'ADMIN', 'Finance', 'Asking someone for a UPI payment',
     $t$Ask a member, or someone who is not a member, to pay online.$t$,
     'FINANCE_VIEW', 'en', 1021),
    ('ADMIN_FIN_UPI_FOLLOW', 'ADMIN', 'Finance', 'Following a payment request, cancelling it, and booking a held payment',
     $t$See what happened to a request. Share its link. Cancel it. Book a paid one that the system held back.$t$,
     'FINANCE_VIEW', 'en', 1022),
    ('ADMIN_FIN_UPI_TEST', 'ADMIN', 'Finance', 'Rehearsing a payment in test mode',
     $t$The TEST MODE box plays the payer and the bank. No real money moves.$t$,
     'FINANCE_VIEW', 'en', 1023),

    -- ===== Admin: Finance Heads (Heads & Accounts) =====
    ('ADMIN_FIN_HEADS_TOUR', 'ADMIN', 'Finance', 'Finance Heads section by section',
     $t$A walk through the Heads & Accounts page: heads, receiving accounts, the Treasurer's limit and the Razorpay checklist.$t$,
     'FINANCE_VIEW', 'en', 1030),
    ('ADMIN_FIN_HEADS_CREATE', 'ADMIN', 'Finance', 'Creating a finance head',
     $t$Add a head. A head says what money is for.$t$,
     'FINANCE_VIEW', 'en', 1031),
    ('ADMIN_FIN_HEADS_EDIT', 'ADMIN', 'Finance', 'Editing a finance head',
     $t$Change a head's name, amount, rules, books and receiving account.$t$,
     'FINANCE_VIEW', 'en', 1032),
    ('ADMIN_FIN_HEADS_PORTAL', 'ADMIN', 'Finance', 'Opening and closing a payment portal',
     $t$Choose when members can pay a head online.$t$,
     'FINANCE_VIEW', 'en', 1033),
    ('ADMIN_FIN_HEADS_OFF', 'ADMIN', 'Finance', 'Deleting, switching off and switching on a head',
     $t$What to do when a head is not needed any more.$t$,
     'FINANCE_VIEW', 'en', 1034),
    ('ADMIN_FIN_HEADS_COPY', 'ADMIN', 'Finance', 'Choosing the receiving account for a Kendra head',
     $t$A Sakha picks which of its accounts collects a head that comes from the Kendra.$t$,
     'FINANCE_VIEW', 'en', 1035),
    ('ADMIN_FIN_HEADS_LIMIT', 'ADMIN', 'Finance', 'Setting the Treasurer''s approval limit',
     $t$The amount a Sakha's Treasurer may approve alone.$t$,
     'FINANCE_VIEW', 'en', 1036),
    ('ADMIN_FIN_ACCOUNT', 'ADMIN', 'Finance', 'Adding, changing and switching off a receiving account',
     $t$The bank or post office account that online payments go into.$t$,
     'FINANCE_VIEW', 'en', 1037),
    ('ADMIN_FIN_GATEWAY', 'ADMIN', 'Finance', 'Reading the "Go live with Razorpay" checklist',
     $t$See what is ready and what is still to do before real online payments work.$t$,
     'FINANCE_VIEW', 'en', 1038),

    -- ===== Member: Pranami =====
    ('MEMBER_FIN_PRANAMI_TOUR', 'MEMBER', 'Finance', 'Pranami section by section',
     $t$A walk through your Pranami page: what you can pay and what you have paid.$t$,
     NULL, 'en', 1240),
    ('MEMBER_FIN_PAY_ONE', 'MEMBER', 'Finance', 'Paying one Pranami online',
     $t$Pay one gift of your Sakha or the Kendra by UPI, card or net banking.$t$,
     NULL, 'en', 1241),
    ('MEMBER_FIN_PAY_SEVERAL', 'MEMBER', 'Finance', 'Paying several Pranami together',
     $t$Tick the Pranami of one Sangha and pay them in one payment.$t$,
     NULL, 'en', 1242),
    ('MEMBER_FIN_PAY_REQUEST', 'MEMBER', 'Finance', 'A payment someone asked you to make, and a payment you left half done',
     $t$Pay a request or say no to it. Go back to an unfinished payment or stop it.$t$,
     NULL, 'en', 1243),
    ('MEMBER_FIN_PAY_PAUSED', 'MEMBER', 'Finance', 'When online payment is paused',
     $t$What it means when "Pay online" is greyed out.$t$,
     NULL, 'en', 1244),
    ('MEMBER_FIN_HISTORY', 'MEMBER', 'Finance', 'Your payment history and receipts',
     $t$See what you have paid, filter the list, and save a receipt as a PDF.$t$,
     NULL, 'en', 1245),

    -- ===== Member: Finance approvals =====
    ('MEMBER_FIN_APPROVALS_TOUR', 'MEMBER', 'Finance', 'Finance approvals section by section',
     $t$The page for office-bearers. It lists entries, transfers and rule changes that wait for your answer.$t$,
     NULL, 'en', 1246),
    ('MEMBER_FIN_APPROVE', 'MEMBER', 'Finance', 'Approving or rejecting an entry, a transfer or a rule change',
     $t$Say yes or no. Your answer is saved against your office.$t$,
     NULL, 'en', 1247)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- =====================================================
    -- ADMIN_FIN_TXN_TOUR
    -- =====================================================
    ('ADMIN_FIN_TXN_TOUR', 1, $s$Open Finance in the left menu. Press Transactions. The page is titled "Finance Transactions". Only people who hold a Finance role (one that lets them view finance) see the Finance menu. A green message shows at the top for a few seconds after you save or move something. Every Finance page also shows the current financial year, its status and its dates at the top.$s$, 'admin-screen-finTransactions.png', 'The Finance Transactions screen'),
    ('ADMIN_FIN_TXN_TOUR', 2, $s$The "Transactions" card shows how many there are ("N total"). People who may record finance entries also see the button "+ New transaction". Everyone else sees the list only.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 3, $s$There are filters above the list. "Search" takes part of a reference, a description or a donor name. Type it, then press Enter or Search. "Financial year" opens on the current financial year. "All years (including closed)" shows every year. The other filters are "Scope" ("All scopes"), "Type" ("All types"), "Status" ("All statuses"), "From" and "To" (dates). Choose from a list or a date and the page searches at once.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 4, $s$Press Search to use the filters. Press Reset to clear them. Reset puts "Financial year" back on the current year.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 5, $s$The table has six columns. They are Reference, Date, Scope, Finance head, Amount and Status. Under the head you see "Fund:" and the fund code, when there is one. An expense shows a red amount with a minus sign. An income shows a green amount with a plus sign. An adjustment shows a plus-or-minus sign. Press a row to open that transaction.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 6, $s$If nothing matches, the page says "No transactions found." When there are more than 20, "Page 1 of N" and the buttons Prev and Next appear.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 7, $s$Now look at one transaction. The heading shows the type and the amount (for example "Expense — ₹1,000.00") and the reference. Beside it you see the status badge. You also see the button Edit. Edit shows only while the status is Draft, and only for people who may record. Next come the buttons for the next statuses. The last button is "Back to list".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 8, $s$The details are Date, Finance head, Financial year, Scope, Organization, Fund, Member and Description. Organization says "NSS-wide only" when the scope has none. An income then shows Receipted. An expense shows Paid. Both show the money so far.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 9, $s$The card "Approval" shows only when the organization has an approval rule. It tells the rule. It lists each step already taken as "Step 1", "Step 2", with the office and the name. It also says who the entry is waiting for. See "How an entry is approved by the office-bearers".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 10, $s$The card "Bills" shows for an expense. It shows "₹ of ₹". That is the bills so far, against the amount of the spend. While the entry is a draft you also see the button "+ Add bill". A table lists Issued by, Number, Date, Amount, Link and a Remove button. It says "No bills yet." when it is empty. See "Adding and removing the bills of a spend".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 11, $s$The card "Receipts" shows for an income. It has the button "+ New receipt". Its table has Receipt no., Date, Amount, From, Via and Status. Each row has "Download PDF" and the status buttons. It says "No receipts yet." when it is empty. See "Raising, issuing and downloading a receipt".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 12, $s$The card "Payments" shows for an expense. It has the button "+ New payment". Its table has Reference, Date, Amount, Paid to, Via and Status. Each row has the status buttons and "Bye-Law authority". It says "No payments yet." when it is empty. See "Recording a payment for an expense" and "Bye-Law authority for Kendra and Mahila Sangha money".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_TOUR', 13, $s$An amber note shows above the receipts or payments when new ones are paused. For example: "Financial year 2026-27 is closing: new receipts and payments are paused. They resume in the next financial year." The two "+ New" buttons are then greyed out.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TXN_RECORD
    -- =====================================================
    ('ADMIN_FIN_TXN_RECORD', 1, $s$Only people who may record finance entries see "+ New transaction". Press it. The form "New transaction" replaces the list.$s$, 'admin-fin-transaction-new-1.png', 'The New transaction form'),
    ('ADMIN_FIN_TXN_RECORD', 2, $s$"Financial year" is greyed out. It is already filled with the current financial year. A note says "The current financial year, set for you." You cannot change it. If no year is open, it says "No financial year is open. An administrator must open one first."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 3, $s$Choose the "Financial scope" first. A scope is a set of books. Each scope shows as its code and its name. The funds and the finance heads below depend on it.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 4, $s$A field "Sakha (needed when the money comes from a Sinking Fund)" shows only for an Expense in a scope that has Sinking Funds. A Sinking Fund belongs to one Sakha. The Kendra may spend from it for that Sakha. The Sakha pays that money back later. A Sakha is a local branch. The list of this field starts with "No Sakha - not a Sinking Fund expense". Choose a Sakha and the funds shrink to that Sakha's Sinking Fund. Choose a Sinking Fund and the Sakha fills in by itself. A star marks the field as required once a Sinking Fund is chosen.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 5, $s$"Fund (optional)": choose a fund of the scope. Or leave "No specific fund". A restricted fund is marked "(restricted)".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 6, $s$"Type": choose Income, Expense or Adjustment. If you change the type, the finance head clears when it no longer fits.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 7, $s$"Finance head (what this money is for)": an Income takes an income head. An Expense takes an expense head. An Adjustment takes either. A restricted head is marked "(restricted)". If the list is empty, the page says "This scope's Sangha has no matching finance head. Add one under Finance → Heads & Accounts."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 8, $s$"Amount (₹)": type a positive amount with at most two decimals. "Date": type the date of the transaction. It must fall inside the financial year. "Description (optional)" is free text.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 9, $s$"Member (optional: start typing a name or Sangha Sevi ID)": type at least two letters, for example a name or SS12. A list appears. Choose the person from it. "Searching…" shows while the page looks. After you choose, the page says "Member selected." and shows the link Change. A Pranami linked to a member shows in that member's own Pranami page once it is posted. If you type but do not choose from the list, the save is refused.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 10, $s$Press "Record transaction". The button says "Saving…" while it works. A green message says "Transaction FTX… recorded as a draft." The new transaction opens. Press Cancel to leave without saving.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 11, $s$If something is missing, a red message shows in the form. The messages are "Choose the financial year and scope.", "Choose the finance head (what this money is for).", "Choose the Sakha this expense is for (required for a Sinking Fund).", "Choose the Sinking Fund of that Sakha, or clear the Sakha.", "Amount must be a positive amount with at most two decimals.", "Choose the transaction date.", and "Choose the member from the list that appears as you type, or clear the member box."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 12, $s$The system can also refuse a save. It tells you why. These are the rules people meet most. The finance head must be active. It must belong to the same organization as the scope. It must be an income or expense head to match the type. A restricted head must be recorded against a restricted fund. An expense from a restricted fund cannot be more than the fund holds. A new transaction is made in the current financial year only. That year must be open. The scope must be active.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 13, $s$To change a draft, open it. Press Edit. The same form opens as "Edit transaction". Press "Save changes". A green message says "Transaction FTX… updated." Only a draft can be edited. For any other status the system says "Only a DRAFT transaction can be edited".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECORD', 14, $s$A new transaction is only a draft. Nothing counts in the books until it is posted. See "Moving a transaction, receipt or payment to its next status".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TXN_MOVE
    -- =====================================================
    ('ADMIN_FIN_TXN_MOVE', 1, $s$Transactions, receipts, payments, transfers, receiving accounts and UPI requests all move the same way. Each has a button with the name of the next step. It sits at the top of the record, or at the end of its row.$s$, 'admin-fin-txn-record-1.png', 'The record page of a draft transaction'),
    ('ADMIN_FIN_TXN_MOVE', 2, $s$You see only the buttons you may use. Steps that record need a role that lets you record finance entries. Steps that approve, post or settle need a role that lets you approve. Changing accounts and heads needs a role that lets you configure finance. A button you may not use is not shown.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 3, $s$A transaction goes in this order. First it is a Draft. Press "Submit for approval" and it is Pending approval. Then press Approve and it is Approved. Or press Reject and it is Rejected. Then press Post and it is Posted. Then press "Mark settled" and it is Settled. You can press "Cancel" on a draft, a pending or an approved entry. Rejected, Cancelled and Settled are final.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 4, $s$A receipt starts as a Draft. Press "Issue receipt" and it is Issued. An issued receipt can be cancelled. A payment starts as a Draft. Press Approve and it is Approved. Press "Initiate payment" and it is Initiated. Press "Mark completed" and it is Completed. A draft or approved payment can be cancelled by someone who records finance entries. An initiated payment can be cancelled only by someone who approves.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 5, $s$Press the button. A window opens. Its heading is the name of the step. Under it you see the record and the new status, for example "FTX12 → Pending approval".$s$, 'admin-fin-move-window-1.png', 'The Submit for approval window'),
    ('ADMIN_FIN_TXN_MOVE', 6, $s$"Remarks" has the placeholder "Reason, resolution or order reference". It is optional for most steps. It is required when you reject or cancel. Then the label has no "(optional)" next to it. If you leave it empty, the window says "Please give a reason (remarks)."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 7, $s$Press the button with the step name to confirm. It says "Saving…" while it works. Or press Cancel to close the window. Nothing changes then.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 8, $s$A green message shows, for example "FTX12: Pending approval." The list and the open record refresh. If the system says no, the reason shows in red in the window. Nothing changes.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 9, $s$The person who created a record may not approve it. The system says "You created this record, so someone else must approve it." Only the NSS ERP Administrator is excepted. That approval is marked in the audit trail as self-approved.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 10, $s$Some organizations have an approval rule. For them the Approve button on a transaction is not shown. For a transfer the system refuses it. The office-bearers approve from their own Finance approvals page. See "How an entry is approved by the office-bearers".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 11, $s$If a step is not allowed in the present status, the system says "Invalid transaction transition". It then lists what is allowed from the present status.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_MOVE', 12, $s$When you press Post, the books check again. The financial year must be open. The scope must be active. A restricted expense can never be more than the fund holds. If one check fails, the entry stays where it was. The reason shows.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TXN_APPROVAL
    -- =====================================================
    ('ADMIN_FIN_TXN_APPROVAL', 1, $s$Some organizations have an approval rule. The rule names the office-bearers who must approve an entry, and the order. It starts like this. A Sakha (and a Sakha Asana): the Treasurer, then the President. The Kendra and the central Mahila Sangha: the Treasurer, then the Secretary. Anchalika Sangha, Zilla Sangha, Patha Chakra and Sevak Sangha: the Treasurer, then the President. The rules can be changed under Finance, Approval Rules. An organization with no rule is approved the ordinary way. Someone who holds the approving permission approves it.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 2, $s$The person who can approve is whoever sits in that seat on the Governing Body right now. It can also be the person Governance has named to act for that seat. A permission never decides it. The NSS ERP Administrator cannot approve in their place.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 3, $s$You record the entry. Press "Submit for approval". Then the entry waits for the office-bearer on their own page called Finance approvals. The "Approval" card on the entry says "Waiting for the Treasurer — on their Finance approvals page." It adds "(named in Governance to act on behalf)" when someone is acting.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 4, $s$The card tells the rule that applies. It is one of these. "No approval needed: income on this head posts when it is submitted." Or "The Treasurer approves this alone (it is within the limit of ₹…)." Or "Above the Treasurer's limit of ₹…: approval is needed from the Treasurer, then the President, in that order." Or "Approval is needed from the Treasurer, then the President, in that order."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 5, $s$An income on a head marked "Needs no approval" (for example Pranami) is posted as soon as it is submitted.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 6, $s$This part is for a Sakha only. The Treasurer approves a spend alone when it is not more than the limit of its head. If the head has no limit, the Sakha's default limit counts. Above the limit, or with no limit at all, the second office-bearer must approve too. Every income that does need approval needs all the steps.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 7, $s$This part is for a Sakha only. A spend cannot be submitted until its bills are in. The system says "Every spend needs at least one bill: add the bill details before submitting." Or it says "The bills add up to … but the spend is …; they must be equal." A head that repays a member also needs the member named. The system says "… repays a member: name the member who paid before submitting."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 8, $s$Each approval shows on the card as "Step 1", "Step 2". It reads, for example, "Treasurer approved — name". The reason follows when one was given. The last approval approves the entry and posts it in one go. If an office-bearer rejects, the entry is rejected.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 9, $s$Sometimes the seat is empty and nobody has been named to act for it. Then a red message shows on the card. It says "The Treasurer seat of this organization is vacant and nobody has been named to act on its behalf in Governance, so nobody can approve yet." The entry waits. It waits until Governance fills the seat or names someone.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 10, $s$A later step cannot be taken by the person who recorded the entry. The system says "You recorded this entry, so another office-bearer must give this approval." The second approval must come from a different person than the first. The Treasurer may approve an entry that the Treasurer recorded. One person who holds both seats approves once for both.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_APPROVAL', 11, $s$A transfer is approved the same way. The sending organization's office-bearers approve it. See "Approving, executing or cancelling a transfer".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TXN_BILLS
    -- =====================================================
    ('ADMIN_FIN_TXN_BILLS', 1, $s$Bills are recorded for an expense only. The paper bill stays with the Treasurer. The app keeps the details. If you have one, it also keeps a link to a photo. The card says: "Record each bill or receipt: who issued it, its number and date, the amount and, if you have one, a link to the photo. The paper stays with the Treasurer. A Sakha spend can be submitted only when the bills add up to its amount."$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_BILLS', 2, $s$Open the expense. It must still be a Draft. You can add or remove bills only while it is a draft. Otherwise the system says "The entry is …; bills can only change while it is a DRAFT." Press "+ Add bill".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_BILLS', 3, $s$A small form opens. "Issued by" is required. Write who gave the bill, for example the electricity company, or the member. "Bill number (optional)". "Bill date" starts as the date of the transaction. "Amount (₹)" is the amount of this bill. "Link to the bill (optional, https)" must start with https://.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_BILLS', 4, $s$Press "Add bill". It says "Saving…" while it works. A green message says "Bill added." The bill shows in the table. Press Cancel to close the form without adding.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_BILLS', 5, $s$If something is wrong, a red message shows. It is "Who issued the bill?", or "Bill amount must be a positive amount with at most two decimals.", or "Choose the bill date." or "The link must start with https://".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_BILLS', 6, $s$Look at the top right of the card. It shows "₹ of ₹". That is the total of the bills against the amount of the spend. For a Sakha the two must be equal before the spend can be submitted.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_BILLS', 7, $s$In the table, press "Open" in the Link column. The photo opens in a new window. To take a bill off, press Remove on its row. A green message says "Bill removed."$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TXN_RECEIPT
    -- =====================================================
    ('ADMIN_FIN_TXN_RECEIPT', 1, $s$A receipt is the proof that money came in. It belongs to an income. While the transaction is a draft, pending or approved, the card says "Receipts can be raised once the transaction is posted." A receipt needs a Posted or Settled income.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECEIPT', 2, $s$Open the income. Press "+ New receipt". Only people who record finance entries see it. It shows only while some of the amount has no receipt yet. The button is greyed out when the financial year is closing or closed. It is also greyed out when the year is no longer the active year. An amber note gives the reason.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECEIPT', 3, $s$The form has these fields. "Receipt date" starts as the date of the transaction. "Amount (₹)" starts with the part that has no receipt yet. "Received from (optional)". "Paid via" starts on UPI. "Not recorded" is also a choice. The list is Cash, Cheque, Bank Transfer (NEFT/RTGS/IMPS), UPI, Demand Draft, Other, Card (credit / debit), Net Banking, Wallet. The last field is "UPI transaction id / cheque no. / bank reference (optional)".$s$, 'admin-fin-receipt-form-1.png', 'The new receipt form'),
    ('ADMIN_FIN_TXN_RECEIPT', 4, $s$Press "Save receipt". A green message says "Receipt RCT… drafted. Issue it to make it official." The receipt shows in the table with the status Draft. Cancel closes the form.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECEIPT', 5, $s$A red message shows when needed. It is "Amount must be a positive amount with at most two decimals." or "Choose the receipt date." The system also refuses receipts that together would be more than the transaction amount.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECEIPT', 6, $s$To make the receipt official, press "Issue receipt" on its row. Confirm in the window. The status becomes Issued. Issued receipts together can never be more than the amount of the transaction.$s$, 'admin-fin-receipt-issue-1.png', 'The Issue receipt window'),
    ('ADMIN_FIN_TXN_RECEIPT', 7, $s$To cancel an issued receipt, press Cancel on its row. A reason is required. Only someone who approves finance entries sees this button. The reason then shows under the status.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECEIPT', 8, $s$"Download PDF" shows on an Issued or a Cancelled receipt. Press it to save a PDF with the NSS logo. A cancelled receipt is stamped as cancelled. If the PDF cannot be made, a red message says why.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_RECEIPT', 9, $s$A member can pay online. That payment makes its own receipt. You do not raise one for it.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TXN_PAYMENT
    -- =====================================================
    ('ADMIN_FIN_TXN_PAYMENT', 1, $s$A payment is the proof that money went out. It belongs to an expense. While the expense is a draft or pending approval, the card says "Payments can be raised once the expense is approved." A payment needs an Approved, Posted or Settled expense.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_PAYMENT', 2, $s$Open the expense. Press "+ New payment". Only people who record finance entries see it. It shows only while some of the amount is not yet paid. The button is greyed out in three cases. The financial year is closing or closed. Or the year is no longer the active year. Or the Sangha has started closing its own books. An amber note gives the reason.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_PAYMENT', 3, $s$The form has these fields. "Payment date" starts as the date of the transaction. "Amount (₹)" starts with what is still unpaid. "Paid to (optional)". "Paid via" has the same list as for a receipt. The last field is "UPI transaction id / cheque no. / bank reference (optional)".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_PAYMENT', 4, $s$Press "Save payment". A green message says "Payment PAY… drafted. It needs approval before it is initiated." Cancel closes the form.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_PAYMENT', 5, $s$A red message shows when needed. It is "Amount must be a positive amount with at most two decimals." or "Choose the payment date." The system refuses payments that together would be more than the transaction amount.$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_PAYMENT', 6, $s$On the row, the steps are Approve, "Initiate payment" and "Mark completed". There is also Cancel. The person who drafted the payment may not approve it. A payment of the Kendra or the central Mahila Sangha has extra Bye-Law controls. Press "Bye-Law authority" on the row. See "Bye-Law authority for Kendra and Mahila Sangha money".$s$, NULL, NULL),
    ('ADMIN_FIN_TXN_PAYMENT', 7, $s$A payment can only move forward while its expense is Approved, Posted or Settled. Otherwise the system says "The transaction is …; its payments cannot move forward."$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_BYELAW
    -- =====================================================
    ('ADMIN_FIN_BYELAW', 1, $s$The Bye-Law sets special controls on money that leaves the Kendra or the central Mahila Sangha. They apply to a payment of an expense in their books. They also apply to a transfer out of their scopes. Other organizations are not bound by them. For those the panel says "No Bye-Law disbursement rule applies to this level (authorization matrix PENDING, FIN-BR-044)."$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 2, $s$To open the panel, press "Bye-Law authority". It is on a payment's row, or on the page of a transfer. A card opens. It is called "Bye-Law authority — Payment PAY…". It names the Bye-Law it follows. That is "Kendra Sangha funds (NSS Bye-Law F[b], F[c], Treasurer duty 7(b))" or "Mahila Sangha funds (Mahila Bye-Law 7(ii), 7(iii))". Press Close to hide it.$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 3, $s$A numbered list tells what the Bye-Law asks. For the Kendra there are five things. A Governing Body resolution approving the scheme (reference and date). A permitted purpose. The President's written order. Payout by the Treasurer. A countersignature by the Secretary. For the Mahila Sangha, the President's order is replaced by talking to the Parichalak first.$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 4, $s$The fields are "Governing Body resolution — reference", "Resolution date" and "Scheme approved by the Governing Body". Then "Permitted purpose". Only purposes allowed for that body are offered. Then "Parichalak consulted". Tick "Yes (required for Mahila money and Satsikshya Bistar)". For the Kendra only, there are two more. They are "President's written order — reference" and "Order date".$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 5, $s$Fill in the fields. Press "Record authority". A green message says "Bye-Law authority recorded." You can change the fields only while the payment or transfer is still before the payout. The Treasurer must also not have signed yet. If the form is not complete, the card says "Give the Governing Body resolution (reference, date), the scheme and the purpose."$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 6, $s$The system also checks these things. The resolution date and the order date cannot be in the future. The President's order cannot be dated before the resolution. For Mahila money, and for Satsikshya Bistar, the Parichalak must have been consulted. The President's seat must be filled.$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 7, $s$Step three is the payout. For a payment it is the step "Initiate payment". For a transfer it is "Execute". Only the person now seated as Treasurer can take it. The panel shows "Treasurer: Signed … or Not yet". Without the recorded authority, the system says "Money of the Kendra Governing Body can leave only on a Governing Body resolution and the President's written order. Record the authority first (FIN-BR-040)."$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 8, $s$Step four is the countersignature. The Treasurer pays out first. Then the person seated as Secretary presses "Countersign as Secretary". A green message says "Countersigned. Funds are operated jointly by the Treasurer and the Secretary." The panel then shows "Secretary (countersign): Signed …". The Treasurer and the Secretary must be two different people.$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 9, $s$The last step is "Mark completed". It is refused until both have signed. The system says "Funds are operated jointly: both the Treasurer and the Secretary must have signed before this can be completed".$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 10, $s$The line "Next step" on the panel tells what is still to do. It can say "Record the Governing Body resolution and the President's order". It can say "The Treasurer disburses". It can say "The Secretary countersigns". It can say "Complete".$s$, NULL, NULL),
    ('ADMIN_FIN_BYELAW', 11, $s$Nobody can sign for another person. The NSS ERP Administrator cannot either. If a seat is empty, the system says, for example, "The Treasurer seat of the Kendra Governing Body is vacant; the Bye-Law gives this power to that office, so it cannot proceed." Anyone else who tries is told "Only the Kendra Governing Body Treasurer may disburse these funds" or "Only the Kendra Governing Body Secretary may countersign".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TRANSFER_TOUR
    -- =====================================================
    ('ADMIN_FIN_TRANSFER_TOUR', 1, $s$Open Finance in the left menu. Press Transfers. The page is titled "Finance Transfers". Only people who hold a Finance role see the Finance menu. A transfer moves money between two different financial scopes, for example from the Kendra to the Mahila Sangha.$s$, 'admin-screen-finTransfers.png', 'The Finance Transfers screen'),
    ('ADMIN_FIN_TRANSFER_TOUR', 2, $s$The "Transfers" card shows "N total". People who may record finance entries also see the button "+ New transfer".$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_TOUR', 3, $s$The filters are these. "Search" has the placeholder "Reference or purpose…". "Financial year" opens on the current year. "All years (including closed)" shows the rest. "Scope (either end)" has "All scopes". "Status" has "All statuses". Press Search to use them. Press Reset to clear them. Reset puts the year back on the current one.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_TOUR', 4, $s$The table has these columns. They are Reference, Date, From, To, Amount and Status. From and To show the scope codes. Press a row to open it. "No transfers found." shows when nothing matches. With more than 20, you see Prev and Next.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_TOUR', 5, $s$Now look at one transfer. The heading is "Transfer — ₹…" with the reference. Next you see the status badge and the buttons for the next steps. Then come "Bye-Law authority" and "Back to list".$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_TOUR', 6, $s$The details are Date, Financial year, Amount, From, To and Purpose. From shows the scope code and name, with the fund code in brackets. To shows the same.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_TOUR', 7, $s$This page does not show the approval steps of a transfer. The office-bearers see them on their own Finance approvals page.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TRANSFER_RECORD
    -- =====================================================
    ('ADMIN_FIN_TRANSFER_RECORD', 1, $s$Press "+ New transfer". The card "New transfer" opens. It has a note: "Moves money between two different financial scopes (for example Kendra → Mahila Sangha). It needs approval, then execution, and cannot take more than the source fund holds."$s$, 'admin-fin-transfer-new-1.png', 'The New transfer card'),
    ('ADMIN_FIN_TRANSFER_RECORD', 2, $s$"Financial year" is greyed out. It holds the current year. A note says "The current financial year, set for you." If no year is open, it says "No financial year is open. An administrator must open one first."$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 3, $s$"Date" is the date of the transfer. It must fall inside the financial year.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 4, $s$Choose "From scope" and "To scope". They must be two different scopes. Each shows as its code and name. You must have authority over both. Both scopes must be active.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 5, $s$"From fund (optional)" lists the funds of the From scope with their balance, for example "code — balance ₹…". "To fund (optional)" lists the funds of the To scope. You may leave both on "No specific fund".$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 6, $s$"Amount (₹)" is a positive amount with at most two decimals. "Purpose" is required. Write what the money is for.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 7, $s$Press "Record transfer". A green message says "Transfer FTR… recorded as a draft." The transfer opens. Press Cancel to leave without saving.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 8, $s$Red messages can show. They are "Choose the financial year.", "Choose the source and destination scopes.", "A transfer needs two different scopes.", "Amount must be a positive amount with at most two decimals.", "Choose the transfer date.", and "State the purpose of the transfer."$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_RECORD', 9, $s$The system can also refuse a transfer in these cases. The year is wrong ("A new transfer is made in the current financial year … and only there."). The year is not open. A scope or fund is not active. A fund belongs to another scope. A Sangha has started closing its books for the year.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_TRANSFER_MOVE
    -- =====================================================
    ('ADMIN_FIN_TRANSFER_MOVE', 1, $s$A transfer goes in this order. First it is a Draft. Press "Submit for approval" and it is Pending approval. Press Approve and it is Approved. Or press Reject and it is Rejected. Press Execute and it is Executed. Press "Mark completed" and it is Completed. You can cancel a draft, pending or approved transfer. A reason is required for Reject and Cancel. Press the button at the top of the transfer. Confirm in the window. It works as in "Moving a transaction, receipt or payment to its next status".$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_MOVE', 2, $s$Approving, rejecting, executing and completing need a role that lets you approve finance entries. Submitting a draft and cancelling a draft need a role that lets you record them.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_MOVE', 3, $s$Some organizations have a transfer approval rule. Then the sending organization's office-bearers approve the transfer, one after the other. They do it from their own Finance approvals page. For a Sakha it is the Treasurer, then the President. The Treasurer alone is enough for an amount up to the Sakha's default limit. For the Kendra and the central Mahila Sangha it is the Treasurer, then the Secretary. The receiving organization takes no part. If you press Approve here, the system says "This transfer is approved by the office-bearers of the sending organization, in turn, from their own Finance approvals page - not through this screen."$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_MOVE', 4, $s$A transfer can never take more out of a fund than the fund holds. Approving and executing both check it. The system says "The source fund holds only …; the transfer of … exceeds it."$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_MOVE', 5, $s$Money counts as moved only when the transfer is Executed or Completed.$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_MOVE', 6, $s$A transfer out of the Kendra or the central Mahila Sangha has the Bye-Law controls. First, record the authority with "Bye-Law authority". Only the seated Treasurer can Execute. The seated Secretary must countersign. Only then can you mark it completed. See "Bye-Law authority for Kendra and Mahila Sangha money".$s$, NULL, NULL),
    ('ADMIN_FIN_TRANSFER_MOVE', 7, $s$The person who recorded a transfer may not approve it. The same exceptions apply as for an entry.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_UPI_TOUR
    -- =====================================================
    ('ADMIN_FIN_UPI_TOUR', 1, $s$Open Finance in the left menu. Press "UPI Collections". UPI is the way an Indian bank app pays money. Here you ask someone to pay online. You follow the payment. You also deal with a payment the system could not book. Only people who hold a Finance role see this page.$s$, 'admin-screen-finCollections.png', 'The UPI Collections screen'),
    ('ADMIN_FIN_UPI_TOUR', 2, $s$The card "UPI payment requests" says "Payments you asked for, and member payments made through the Pranami tab. Open one to follow it." People who may record finance entries also see the button "+ Ask for a payment".$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 3, $s$The filters are these. "Search" has the placeholder "Payer name, member ID or reference". "Status" offers All, Created, Awaiting payment, Paid, Failed, Expired and Cancelled. There is a tick box "Only paid, waiting to be booked". "Clear filters" is greyed out until you use a filter.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 4, $s$The table has these columns. Payer shows the name or member ID, and the request reference. For shows the head and the Sangha. The other columns are Asked on, Amount and Status. A paid request that is not yet booked also has the tag "Needs booking". Press a row to open the request. "No payment requests found." shows when nothing matches. With more than 20, you see Prev and Next.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 5, $s$Now look at one request. At the top is "← Back to requests". While it is unpaid you see the button "Check status" and a red Cancel button. The button "Book this payment" shows only for a paid request that needs booking. Only people who approve finance entries see it.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 6, $s$Under it you see "Payment request". Then come the amount, the head and the Sangha, the status badge and the reference. A strip shows three steps: "1 Asked", "2 Paid", "3 Booked and receipted".$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 7, $s$A red box "Held for review — …" shows the reason. It appears when the payer has paid but the system could not book the money.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 8, $s$"Details" lists these things. Payer. Member ID, when the payer was typed by name. Paid to. Receiving account, with its UPI id. "Booked into", which is the scope code. Asked on. "Valid until", while it is unpaid. Note. "Amount received". "Paid at". "Booked as", which is the transaction and receipt numbers. "Note from the gateway". "Gateway details" opens to show the payment provider and its order and payment numbers.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 9, $s$"Share with the payer" shows while the request is unpaid. It has "Open payment page", "Open in a UPI app", "Copy payment link" and "Copy UPI link". It says "A member sees this request in their own Pranami tab. For someone who is not a member, send the link."$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TOUR', 10, $s$A box marked "TEST MODE" has "Payer pays", "Payment fails" and "Link expires". It shows only when the account uses the demo gateway. See "Rehearsing a payment in test mode".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_UPI_ASK
    -- =====================================================
    ('ADMIN_FIN_UPI_ASK', 1, $s$Press "+ Ask for a payment". The card "Ask for a UPI payment" opens. It says "The payer pays by UPI; when the bank confirms, the payment is posted and the receipt issued automatically." Press "← Back to list" or Cancel to leave without saving.$s$, 'admin-fin-payment-ask-1.png', 'The Ask for a UPI payment card'),
    ('ADMIN_FIN_UPI_ASK', 2, $s$Look under "Who is paying?". Start typing in "Member (start typing a name or Sangha Sevi ID)". Choose the person from the list. After you choose, the page says "Member selected: the request will appear in their Pranami tab." The link Change shows beside it. The member must be inside your admin scope.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_ASK', 3, $s$The payer may not be a member. Then leave the member empty. Type the name in "Payer name (only if the payer is not a member; you share the payment link with them)". That box is hidden once a member is chosen.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_ASK', 4, $s$Look under "What is it for?". Choose the "Finance head". Only heads that can be collected online are listed, each with its Sangha. If there are none, the page says "No finance head can be collected by UPI yet. Open its payment portal under Finance heads." Choose a head with a fixed amount and the amount fills in.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_ASK', 5, $s$"Amount" is a positive amount with at most two decimals. "Note (optional; the member sees it)". One online payment cannot be less than the minimum or more than the maximum the system allows. The system says "A UPI payment must be at least Rs. …" or "A single UPI payment is limited to …".$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_ASK', 6, $s$The "Request summary" is on the right. It shows the amount, "Payer", "For", "Paid to" and "Into account" as you choose.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_ASK', 7, $s$Press "Create payment request". It says "Creating…" while it works. A green message says "Payment request PRQ… created. Share the payment link / UPI link with the payer." The request opens.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_ASK', 8, $s$Red messages show in the card. They are "Choose the finance head this payment is for." and "Amount must be a positive amount with at most two decimals." The system can also say no. It can say "This finance head cannot be collected by UPI.", or "This finance head has no collection scope or receiving account configured.", or "The head's receiving account is not active for this organization." It can also say that UPI collection is not available on this server.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_UPI_FOLLOW
    -- =====================================================
    ('ADMIN_FIN_UPI_FOLLOW', 1, $s$Open the request from the list. The three-step strip and the status badge show where it stands. The status is Created, Awaiting payment, Paid, Failed, Expired or Cancelled.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 2, $s$Only the bank's own signed message can mark a payment as paid. Nobody on this page can. If you are waiting, press "Check status". The message "Asked the gateway for the latest status." shows. The page refreshes.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 3, $s$The bank confirms the right amount. Then the system books it by itself. It makes a Posted income and an Issued receipt. They show as "Booked as FTX… / RCT…". The member sees it in their payment history.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 4, $s$To pass the request to someone who is not a member, use "Share with the payer". Press "Open payment page", "Open in a UPI app", "Copy payment link" or "Copy UPI link". After you copy the payment link, the button says "Copied". If copying is not possible, the page says "Copying is not available in this browser; select the text instead."$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 5, $s$To cancel a request that is not paid, press the red Cancel button. Write the reason in the window. The reason is required. Confirm. The status becomes Cancelled. The payment link can stay usable until it expires. If someone still pays through it, the payment is recorded as Paid and held for review. It is never booked by itself.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 6, $s$A request that is Paid but not booked shows "Needs booking" in the list. It also shows a red "Held for review — …" box on the page. There are several reasons. The request had been cancelled or had expired, but was paid through the link. The gateway did not report the amount. The amount paid is different from the amount asked ("requested …, received …"). No open financial year covers the payment date. A payment for several contributions can only be booked for exactly the amount asked.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 7, $s$Fix the cause first. For example, open the year or reactivate the scope. Then press "Book this payment". Only people who approve finance entries see it. A green message says "Payment booked." It books the amount that was really received. If the books still say no, a red message says "Cannot book it yet: …" with the reason. The request stays as it was.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 8, $s$A payment of a different amount from the one asked cannot be booked by hand either. Settle the difference with the payer outside the app.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_FOLLOW', 9, $s$To find the held ones fast, tick "Only paid, waiting to be booked" above the list.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_UPI_TEST
    -- =====================================================
    ('ADMIN_FIN_UPI_TEST', 1, $s$The box "TEST MODE" shows only for a request made through the demo (MOCK) payment gateway. Only people who record finance entries see it. The request must be Created, Awaiting payment, Expired or Cancelled. The box says "Play the payer and the gateway: the signed callback goes through exactly the same path as a real one. No money moves."$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TEST', 2, $s$"Payer pays" plays a payment that works. "Payment fails" plays a payment that fails. "Link expires" plays a link that runs out. After each press, a message says "Simulated: paid." (or failed, or expired). The page refreshes.$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TEST', 3, $s$To rehearse a wrong amount, type it in "Other amount (optional)". Press "Payer pays". The system holds it for review, as it would a real wrong-amount payment. If the amount is not valid, the page says "Enter the simulated amount with at most two decimals."$s$, NULL, NULL),
    ('ADMIN_FIN_UPI_TEST', 4, $s$Real payment requests never show this box.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_TOUR
    -- =====================================================
    ('ADMIN_FIN_HEADS_TOUR', 1, $s$Open Finance in the left menu. Press "Heads & Accounts". The page is titled "Finance Heads". A head says what money is for, for example Annual Pranami or Electricity. Only people who hold a Finance role see this page. Only people who may configure finance see the buttons that change things.$s$, 'admin-screen-finSetup.png', 'The Finance Heads screen'),
    ('ADMIN_FIN_HEADS_TOUR', 2, $s$The first card is "Finance heads". It says "What money is for. Create a head, then open its payment portal so members can pay it as Pranami." A Sakha administrator sees the name of their own Sangha in the box "Sangha". Everyone else can type in "Sangha (optional: leave empty to see every Sangha in your scope)". The placeholder is "Search by Sangha name…". Choose a Sangha from the list. The page then says "Showing … only." It also shows the link "Show all".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 3, $s$You choose a Sangha for the first time. Then the standard heads are copied into it. They are membership subscription, Parichaya Patra, Anumati Patra, Annual and Special Pranami, donations, grant, expenses and more. Their payment portals start closed. A green message says "N standard finance head(s) added to this Sangha. Open a head's payment portal when members should pay it."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 4, $s$The card "All heads" has the button "+ Create head". It also has three figures. They are "Finance heads", "Payment portals open" and "Ready to open".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 5, $s$The filters are these. "Search" has the placeholder "Search by head name or code". "Type" offers "Income and expense", "Money in (income)" and "Money out (expense)". "Payment portal" offers "All", "Open" and "Closed".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 6, $s$The table has these columns. Head shows the name, "Money in" or "Money out", and its fixed code. Sangha shows only when heads of several Sanghas are listed. The others are Scope, Fund, "Members pay" and Portal. If there are none, the page says "No finance heads here yet. Use "+ Create head" to add one." or "No head matches these filters."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 7, $s$"Scope" shows the name and code of the books the money goes into. A Kendra head that goes to every Sakha says "Each Sakha's own scope". Otherwise it can say "None yet". "Fund" shows the fund code and name, or "No specific fund", or a dash.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 8, $s$"Members pay" shows the fixed amount, or "Any amount". Under it you see "per financial year", "per month" or "one time". Then you see "Due by" and a date. You also see "Part payments allowed" when that is on. A money-out head shows a dash.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 9, $s$"Portal" says Open or Closed for an active money-in head. It says "Not applicable" for a money-out head. For a head that is switched off, it shows the status, for example Inactive.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 10, $s$Each row has buttons for people who may configure finance. Edit is for active heads. Delete is always there. "Switch off" is for an active head that has been used, or that comes from the Kendra. "Switch on" is for an inactive head. "Open payment portal" is for an active head whose portal is closed. "Close portal" is for an open one, except a head that goes to every Sakha. See the tasks "Creating", "Editing", "Opening and closing a payment portal" and "Deleting, switching off and switching on".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 11, $s$Under the list is a link "Receiving accounts and approval limit". Press it to open the lower part of the page. The link then says "Hide receiving accounts and approval limit". The lower part holds the Treasurer's approval limit, the checklist "Go live with Razorpay" and the card "Receiving accounts". See "Setting the Treasurer's approval limit", "Reading the Go live with Razorpay checklist" and "Adding, changing and switching off a receiving account".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_TOUR', 12, $s$Under that link is the card "Receiving accounts". It shows the count "N total" and the button "+ New account". Its table has these columns. Account shows the tag "Default" and the account holder. Then Sangha. Then Bank, with the last four digits. Then "UPI id". Then "Payment gateway". It shows the provider, a tag "Ready" or "Not ready on this server", and the credential set name after "keys:". Then Heads, which is how many heads collect into it. The last column is Status. It says "No receiving accounts yet." when it is empty.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_CREATE
    -- =====================================================
    ('ADMIN_FIN_HEADS_CREATE', 1, $s$Press "+ Create head". Only people who may configure finance see it. The card "Create finance head" opens. It has a note: "A head says what money is for. It starts with its payment portal closed: members see and pay it only after you open the portal from the list."$s$, 'admin-fin-head-create-1.png', 'The Create finance head card'),
    ('ADMIN_FIN_HEADS_CREATE', 2, $s$"Sangha": type the name. Choose the Sangha from the list. You may have chosen a Sangha above the list. Then it is already filled. A Sakha administrator's own Sakha is filled and cannot be changed.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 3, $s$"Type": choose "Money in (members pay it)" or "Money out (the Sangha spends it)".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 4, $s$"Who pays into it" shows only for the Kendra and for a money-in head. Choose "Kendra members — money goes to the Kendra" or "Every Sakha — each Sakha gets its own copy, money goes to that Sakha". With the second choice, the Kendra's head collects nothing itself. Every active Sakha gets its own copy. Each copy collects into that Sakha's own account.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 5, $s$"Name" is required. For example, write Annual Pranami. For a money-in head, "Amount (leave empty for any amount)" sets a fixed amount for each member.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 6, $s$Type an amount. Two more fields then appear. One is "How often". Choose "Every financial year", "Every month" or "One time (for example an event)". The other is the tick box "Members may pay in parts".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 7, $s$"Note (optional; members see it for a head they can pay)".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 8, $s$"Scope (optional)" and "Fund (optional)" do not show for a head that goes to every Sakha. "Scope" starts as "Automatic — the Sangha's general scope". A note says "The books this money is recorded in. Leave it automatic unless this head belongs to an event or a special purpose." "Fund" stays greyed out until you choose a scope. It says "Pick a scope first to choose one of its funds."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 9, $s$Press "Create head". It says "Saving…" while it works. For a money-in head, a green message says "Finance head created. Open its payment portal from the list when members should pay it." For a money-out head, it says "Finance head created." Press Cancel to close the card.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 10, $s$Red messages can show. They are "Choose the Sangha that collects this Pranami.", "The finance head needs a name.", "Enter a positive amount with at most two decimals, or leave it empty for any amount.", and "Choose how often the amount is due." If the system says no, its message shows in red in the card.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_CREATE', 11, $s$A new head is not paid by members yet. Open its payment portal when they should pay. See "Opening and closing a payment portal".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_EDIT
    -- =====================================================
    ('ADMIN_FIN_HEADS_EDIT', 1, $s$Press Edit on the row of an active head. The form "Edit finance head" opens above the list.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 2, $s$What you can change depends on the head. A Sakha's copy of a Kendra head shows a note. It says "This Pranami comes from the Kendra: its name, amount and schedule are set there. You can only choose which of your receiving accounts collects it." A Kendra head for all Sakhas shows another note. It says "This Pranami is for all Sakhas. Changes to the name, amount and schedule reach every Sakha's copy; each Sakha picks its own receiving account." For any other head you can change everything below.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 3, $s$These are fixed once the head exists: "Code (fixed)", "Money is (fixed)", the Sangha, and "Restriction (fixed)". The last one has the tick box "Restricted — spendable only for its stated purpose". You can change "Name" and "Description (optional)". For a restricted head you can change "Purpose it is restricted to".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 4, $s$Look under "What members pay". It is for money-in heads. It has "Fixed amount (empty = any amount)". It has "How often", which is greyed out until there is an amount. The choices are "Every financial year", "Every month" or "One time". It has "Members may pay in parts". It has "Needs no approval (a Sakha posts income on this head as soon as it is submitted)". The Sakha's President or Secretary sets the last one. For a Treasurer it is greyed out with the words "— set by the President or Secretary".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 5, $s$Look under "Spending rules". It is for money-out heads. It has "Treasurer's limit (₹) (empty = the Sakha default)". It has the tick box "Repays a member (the member who paid must be named)". The President or Secretary sets the limit. The Treasurer does not.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 6, $s$Look under "Members and UPI". It is for money-in heads. It has the tick box "Show this as Pranami (always payable online — UPI or card) in the member's own "Pranami" tab". It has "Payable online (UPI or card)". A Pranami must be payable online. Tick Pranami and "Payable online" is ticked too.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 7, $s$Look under "Books into". It has "Scope" and "Fund (optional)". A note says "The books the money of this head is recorded in. Changing it affects new payments only; entries already made keep theirs."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 8, $s$Look under "Where UPI collections go". It shows when online payment is on. Use "Money lands in account". Choose from the Sangha's active accounts. An account without a payment gateway is marked "(no payment gateway)".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 9, $s$Press "Save changes". A green message says "Finance head updated." Press Cancel to close the form. Red messages can show. They are "The head needs a name.", "A restricted head must state what it is restricted to.", "UPI collection needs a collection scope and a receiving account.", "The amount must be a number with at most two decimals.", "Choose how often the amount is due.", and "The Treasurer's limit must be a positive amount with at most two decimals."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_EDIT', 10, $s$A Pranami head cannot lose online payment. The system says "A Pranami must be payable online (UPI or card): turn on online collection and choose a scope and a receiving account." The seated Treasurer of the Sakha may try to change the Treasurer's limit or "needs no approval". Then the system says "The Treasurer cannot change the approval rules of a head (its Treasurer limit / 'needs no approval'); the Sakha's President or Secretary sets it."$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_PORTAL
    -- =====================================================
    ('ADMIN_FIN_HEADS_PORTAL', 1, $s$A payment portal lets members pay a head online. While it is open, the members of the Sangha see the head on their own Pranami page. Only a money-in head has a portal. Only an active head can have one. The system says "Only an income head can have a payment portal." and "The head is …; switch it on first."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 2, $s$To open it, press "Open payment portal" on the row of the head. The page "Open payment portal — name" opens. It says "Members of this Sangha will see it in their Pranami tab and can pay it by UPI into the Sangha's default receiving account." Press "← Back to heads" or Cancel to leave.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 3, $s$Look under "How much?". Fill in "Amount each member pays (leave empty to let members pay any amount)". Type an amount and another choice appears. It is "Members may pay in parts (they always see what is still due)".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 4, $s$Look under "When?". Press "Every financial year", "Every month" or "One time". These buttons appear once you type an amount. Then fill in "Due by (every Pranami has a due date)". Choose the date. The page offers a date. It is 31 March for yearly and the end of the month for monthly. You can change it. Members see the date on their card. They see an Overdue mark once it has passed with nothing paid. A yearly or monthly Pranami needs a new date when you reopen the portal. Set the next date then.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 5, $s$A Sakha's copy of a Kendra head gets its amount and date from the Kendra. The page says "The amount and due date for this head are set by the Kendra. Opening the portal lets your members pay it into your Sangha's account."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 6, $s$On the right, "What members will see" shows a preview of the card. You see the name, a red "Due" tag, the amount, "Due by" and a "Pay by UPI" button.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 7, $s$Press "Open payment portal". It says "Opening…" while it works. A green message says "Payment portal opened: members can now pay "name" from their Pranami tab." It adds the amount when there is one. The row now shows Open.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 8, $s$Red messages can show. They are "Enter a positive amount with at most two decimals, or leave it empty to let members pay any amount." and "Choose the date this Pranami is due by." The system can also say "Add a receiving account with a payment gateway for this Sangha first; the portal collects into it." Or it says "Members could not pay yet: the … gateway of account '…' is not set up on this server". It then tells what to add to the server settings. The person who runs the server must do that.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 9, $s$A Kendra head can go to every Sakha. Open its portal and each Sakha gets its copy. Each Sakha then picks its own account. See "Choosing the receiving account for a Kendra head".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_PORTAL', 10, $s$To close it, press "Close portal" on the row. A green message says "Payment portal closed for "name"; members no longer see it." Nothing already paid changes. You cannot close a head that goes to every Sakha this way. Switch the head off instead. See "Deleting, switching off and switching on a head".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_OFF
    -- =====================================================
    ('ADMIN_FIN_HEADS_OFF', 1, $s$Money history is never erased. A head that nothing has used can be deleted. A head that has been used can only be switched off.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_OFF', 2, $s$Press Delete on the row. This button is always shown. Say the head is unused. A box "Delete finance head" asks: Delete "name"? It has no payments or entries, so it is simply removed. A Kendra head that goes to every Sakha adds: The copies the Sakhas received are removed with it. A head that has been used can only be switched off. Press Delete in red. A green message says "Finance head "name" deleted."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_OFF', 3, $s$The head may have entries, or may come from the Kendra. Then a different box opens. It is "Switch the head off?". It says why the head cannot be deleted. For example ""name" has 3 entries recorded on it, so it cannot be deleted: money history is never erased." or ""name" comes from the Kendra, so it cannot be deleted here." It asks: Switch it off instead? Members stop seeing it. Nothing new can be recorded on it. Everything already recorded stays. You can switch it on again. Press "Switch off".$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_OFF', 4, $s$You can also press "Switch off" on the row yourself. It shows for an active head that has been used, or that comes from the Kendra. The box asks the same question.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_OFF', 5, $s$A green message says ""name" switched off." The row now shows the status Inactive. For a Kendra head, the Sakhas' copies are switched off too.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_OFF', 6, $s$To bring it back, press "Switch on" on the row of the inactive head. A green message says ""name" switched on."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_OFF', 7, $s$A delete can be refused. The system says, for example, "Money has already been recorded or requested on this head, so it cannot be deleted. Switch it off instead; its history stays." Or it says "This Pranami comes from the Kendra: it cannot be deleted here. Switch it off instead." The page then offers the switch-off box.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_COPY
    -- =====================================================
    ('ADMIN_FIN_HEADS_COPY', 1, $s$The Kendra can make a head for every Sakha. Each Sakha then gets its own copy. The copy's name, amount and schedule follow the Kendra. The Sakha only chooses which of its own accounts the money goes to.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_COPY', 2, $s$Press Edit on the row of the copy. The form shows a note. It says "This Pranami comes from the Kendra: its name, amount and schedule are set there. You can only choose which of your receiving accounts collects it."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_COPY', 3, $s$Look under "Where UPI collections go". Choose the account in "Money lands in account". Press "Save changes". A green message says "Finance head updated."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_COPY', 4, $s$A Sakha may have no account yet. Then its members cannot pay it. The account list shows "(no payment gateway)" for an account that has none. A Sakha with no account at all must add one first. See "Adding, changing and switching off a receiving account".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_HEADS_LIMIT
    -- =====================================================
    ('ADMIN_FIN_HEADS_LIMIT', 1, $s$This is for a Sakha only. Choose the Sakha in "Sangha" at the top of the page. Then press "Receiving accounts and approval limit" under the list.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_LIMIT', 2, $s$The card "Treasurer's approval limit" explains: "The Treasurer approves a spend alone up to this amount on any expense head that has no limit of its own. Above it (or with no limit at all) the President, or the Secretary when no President is seated, must approve as well. Every spend needs bills that add up to its amount."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_LIMIT', 3, $s$Type the amount in "Default limit (₹) (empty = none)". For example, type 5000. Press "Save limit". It says "Saving…" while it works. A green message says "The Treasurer may now approve up to ₹… alone on a head with no limit of its own."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_LIMIT', 4, $s$To remove the limit, empty the box. Press "Save limit". The message says "The Treasurer no longer has a default limit: every spend needs the President too unless its head has its own limit."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_LIMIT', 5, $s$A limit must be a positive amount with at most two decimals. Otherwise the card says "Enter a positive amount with at most two decimals, or leave it empty for no default."$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_LIMIT', 6, $s$The Treasurer cannot change their own limit. Some people hold only the Treasurer's finance role. For them the box is greyed out and there is no Save button. A note says "Set by the Sakha's President or Secretary: the Treasurer cannot change their own approval limit." The system also refuses a Treasurer who tries.$s$, NULL, NULL),
    ('ADMIN_FIN_HEADS_LIMIT', 7, $s$A single head can have its own limit instead. See "Editing a finance head", "Spending rules".$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_ACCOUNT
    -- =====================================================
    ('ADMIN_FIN_ACCOUNT', 1, $s$A receiving account is the bank or post office account that online payments go into. The app keeps only the last four digits of the number. You never type the keys of the payment provider in the app.$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 2, $s$Press "Receiving accounts and approval limit" under the list of heads. Then press "+ New account". Only people who may configure finance see it. The card "New receiving account" opens. It has a note: "Enter only the last four digits of the account number. Payment-gateway keys are never typed here: they are set on the server, and this form only names the credential set to use."$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 3, $s$Fill in these fields. "Sangha": choose from the list. "Account of …" shows under it. "Label": for example Savings — SBI. The same Sangha cannot use one label twice. "Type": Bank or Post Office. "Account holder". "Bank (optional)". "Branch (optional)". "Last 4 digits of the account number": exactly four digits. "IFSC (optional)": like SBIN0001234. "UPI id (optional)": like sakha@oksbi.$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 4, $s$Look under "Payment gateway (for collecting by UPI)". "Provider" offers None, MOCK or RAZORPAY. A provider the server does not use says "(not enabled on this server)". "Credential set name" is the name of the keys kept on the server, for example SAKHA_A. Never paste a key. "Provider merchant / account id (optional)". Then comes the tick box "This is the Sangha's default account". Online payments go into the Sangha's default account.$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 5, $s$Press "Add account". It says "Saving…" while it works. A green message says "Receiving account added." Press Cancel to close the card.$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 6, $s$Red messages can show. They are "The account needs a label and a holder name.", "Choose the Sangha this account belongs to.", "Enter the LAST FOUR digits only (the full account number is never stored).", and "A payment gateway needs the name of its credential set."$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 7, $s$To change an account, press Edit on its row. Only active accounts have Edit. The card is "Edit receiving account". You cannot change the Sangha. Press "Save changes". A green message says "Receiving account updated." While heads collect online into the account, it must keep its payment gateway.$s$, NULL, NULL),
    ('ADMIN_FIN_ACCOUNT', 8, $s$To switch an account off, press Deactivate on its row. Write a reason. The reason is required. Confirm. The system says no if active heads still collect into it: "N active UPI head(s) collect into this account; point them elsewhere or switch them off first." Press Activate on an inactive account to bring it back. You cannot edit an inactive account until you activate it.$s$, NULL, NULL),

    -- =====================================================
    -- ADMIN_FIN_GATEWAY
    -- =====================================================
    ('ADMIN_FIN_GATEWAY', 1, $s$Press "Receiving accounts and approval limit" under the list of heads. The card "Go live with Razorpay" is a checklist. Each line has a tick, a cross or an exclamation mark. You cannot change anything in it on the page. The person who runs the server sets the items it asks for.$s$, NULL, NULL),
    ('ADMIN_FIN_GATEWAY', 2, $s$"Razorpay is switched on for this server": if it is not, the line says to set UPI_GATEWAY_ENABLED_PROVIDERS=RAZORPAY in the server settings and restart.$s$, NULL, NULL),
    ('ADMIN_FIN_GATEWAY', 3, $s$"Register this webhook address in the Razorpay dashboard": the address shows with a button Copy. The button says "Copied" afterwards. The line also lists the events to tick. It reminds you to type a webhook secret of your choice and keep it. The internet may not be able to reach the address. Then the card says so. While testing, it suggests the deployed address or a tunnel.$s$, NULL, NULL),
    ('ADMIN_FIN_GATEWAY', 4, $s$"API keys are on the server and a receiving account uses them": it lists the three server settings that must exist. It shows a count "N receiving account(s) use Razorpay; N ready to take a payment." Never type a key in the app.$s$, NULL, NULL),
    ('ADMIN_FIN_GATEWAY', 5, $s$"Payment window is long enough": it shows how many minutes a request stays payable. It shows how many minutes Razorpay needs at least.$s$, NULL, NULL),
    ('ADMIN_FIN_GATEWAY', 6, $s$On a test computer, an extra line explains how to rehearse the whole Razorpay flow before an account exists.$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_PRANAMI_TOUR
    -- =====================================================
    ('MEMBER_FIN_PRANAMI_TOUR', 1, $s$In your dashboard, press "Pranami" in the left menu. Every member sees it. It shows what your own Sakha and the Kendra ask you to pay. It also shows what you have already paid. A Sakha is your local branch.$s$, 'member-screen-pranami.png', 'The member Pranami page'),
    ('MEMBER_FIN_PRANAMI_TOUR', 2, $s$At the top are two buttons. They switch the view. "Pay Pranami" shows what to pay now. "History" shows what you have paid.$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 3, $s$"Pay Pranami" shows one block for each Sangha. Your Sakha comes first. The Kendra comes next. Under the name it says "Money paid here goes straight to this Sangha's account. Tick several to pay them in one UPI payment." When at least two can be paid, the link "Select all to pay together" appears.$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 4, $s$Each Pranami is a card. It shows the name and a tag. The tag is "Paid" (green), "Part paid" (amber), "Due" (red) or "Any amount" (grey). It may show "Event:" and the event name. It may show a note. It shows the amount ("₹500.00 per financial year", "per month" or ", one time"). It shows "Due by" and a date. It shows "Paid ₹ … · Due ₹ …" with the period in brackets. A Pranami with any amount shows "Paid so far ₹ …" instead.$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 5, $s$The due date may pass with nothing paid. Then the card says "Overdue — was due by" and the date, in red.$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 6, $s$A card can also show these things. It can say "₹ is waiting for the bank to confirm." It can show a box "₹ payment in progress — It is waiting for the bank to confirm. Finish it, or cancel it to start again." That box has "Resume payment" and "Cancel payment". It can show the tick box "Pay together with others". It can show an amount box. The label is "Amount (₹) — balance due ₹…" or just "Amount (₹)". It shows for a Pranami that takes part payments or any amount. It shows the button "Pay online" or "Pay ₹…". A greyed-out "Pay online" with an amber note means payment is paused.$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 7, $s$A small grey sentence under a card tells why it cannot be paid. For example "Online payment is not set up for this Pranami yet." or "Online payment is temporarily unavailable."$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 8, $s$Tick two or more Pranami of one Sangha. A bar appears. It says "N Pranami selected" and "Total ₹…". It has "Pay all together" and "Clear".$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 9, $s$Your Sakha or the Kendra may ask you to pay something. Then a card "Payment requests for you" appears above the cards. See "A payment someone asked you to make, and a payment you left half done".$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 10, $s$If nothing is due, the page says "There is nothing for you to pay right now. Your past payments and their receipts are in History."$s$, NULL, NULL),
    ('MEMBER_FIN_PRANAMI_TOUR', 11, $s$"History" is explained in "Your payment history and receipts". The payment page opens after you press Pay. It is explained in "Paying one Pranami online".$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_PAY_ONE
    -- =====================================================
    ('MEMBER_FIN_PAY_ONE', 1, $s$Open Pranami. Stay on the view "Pay Pranami". Find the card of the Pranami you want to pay. You can pay the Pranami of your own Sakha and of the Kendra.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 2, $s$The card may have an amount box. Check the amount. It starts with what is still due. Some Pranami have a fixed amount and take no parts. You pay that one in full. It has no box. Its button says "Pay ₹…".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 3, $s$Press "Pay online" (or "Pay ₹…"). The button says "Starting…". If the amount is not valid, the page says "Enter a positive amount with at most two decimals."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 4, $s$The payment page opens. At the top you see "← Back to my Pranami" and "Secure UPI payment". Three steps show: Review, Pay, Receipt.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 5, $s$The left side shows "Amount to pay", "Paying to", "Towards", "Paid by", "Payment reference" and "Valid for". "Valid for" has a countdown such as 14:32. When it reaches zero, it says "Expired".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 6, $s$The right side has the heading "Pay with UPI, a card or net banking". It says "Use a UPI app (Google Pay, PhonePe, Paytm, BHIM ...) or open the payment page to pay by card or net banking. This page updates by itself once the bank confirms."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 7, $s$Press "Pay with UPI app" to open your UPI app. Or press "Open payment page" to pay by card or net banking. It opens in a new window. Pay there.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 8, $s$Wait on this page. It shows "Waiting for confirmation from your bank…". It checks by itself every few seconds. Do not press the buttons again.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 9, $s$The bank confirms. A tick shows and "Payment received. Thank you!" appears. If a receipt was made, the page says "Your receipt number is … . It is also kept under History." Press "Download receipt (PDF)" to save it. Then press "Done".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 10, $s$The payment may not work. Then the page says "Payment did not go through" (or "This payment request expired"). It also says "You have not been charged for it here. Start a new payment if you still wish to pay." Press "Try again".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 11, $s$To stop a payment you started, press "Cancel payment". A box says "Cancel this payment? Nothing has been charged by this page; you can start a new payment afterwards." Press "Cancel payment" in the box.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 12, $s$The system can say no to a payment. It tells you why, in red on the card. Here are examples. "<Pranami name>: This Pranami must be paid in full: 500.00." (for a Pranami with a fixed amount that takes no parts). "<Pranami name>: The amount is more than what is due (…)." . "<Pranami name>: This Pranami is already fully paid." "You already have an unpaid request for <Pranami name>. Pay it or wait for it to expire." "Your pending payments already cover what is due for <Pranami name>. Wait for the bank to confirm them." "This payment is not available for UPI." "A UPI payment must be at least Rs. …" "A single UPI payment is limited to …" And "You already have several unpaid UPI requests. Pay or wait for them to expire first."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 13, $s$Only members of a Sakha can pay Pranami. Others are told "Only members of a Sakha can pay Pranami."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_ONE', 14, $s$A practice system can show a box "TEST MODE". It has "Simulate successful payment" and "Simulate failed payment". It uses the demo gateway. It says "This is the demo payment gateway: no real money moves." You do not see this box on the real system.$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_PAY_SEVERAL
    -- =====================================================
    ('MEMBER_FIN_PAY_SEVERAL', 1, $s$You can pay several Pranami in one payment. They must be Pranami of the same Sangha. A payment goes into one account. So your Sakha's Pranami and the Kendra's are paid separately.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 2, $s$On each card you want, tick "Pay together with others". Or press "Select all to pay together" at the top of the Sangha's block. That ticks every Pranami that can be paid. Once you tick one, you cannot tick the cards of another Sangha.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 3, $s$Check the amount on each card. Tick two or more. A bar appears. It says "N Pranami selected" and "Total ₹…".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 4, $s$Press "Pay all together". It says "Starting…". To start again, press "Clear". If fewer than two are ticked, the page says "Tick at least two Pranami of the same Sangha to pay them together." If an amount is wrong, it says "<Pranami name>: enter a positive amount with at most two decimals."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 5, $s$The same payment page opens as for one Pranami. It has one line for each Pranami. A line shows the name and the amount. After payment it also shows the receipt number with "Download PDF".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 6, $s$Each Pranami gets its own receipt with its own number. After payment, press "Download payment summary (PDF)". It gives one page that lists them all. It is a printout. It has no receipt number of its own.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 7, $s$All of it is booked, or none of it. Payments for several Pranami are booked only for exactly the total asked. A different amount is held back for review. The Sakha or Kendra settles it with you.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_SEVERAL', 8, $s$The system may say "Each Pranami can be paid once in a single payment." It may say "These Pranami are collected into different accounts (different Sangha): pay each Sangha's Pranami separately." The total of one payment has the same minimum and maximum as a single payment.$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_PAY_REQUEST
    -- =====================================================
    ('MEMBER_FIN_PAY_REQUEST', 1, $s$Your Sakha or the Kendra can ask you to pay something. It then shows by itself in a card "Payment requests for you". The card says "Your Sakha or the Kendra has asked you to pay these. Pay now, or decline one you do not want to pay."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_REQUEST', 2, $s$Each request shows its title. The title is the head, or "Several Pranami". It shows the Sangha and "requested by" the name. It shows a note if there is one. It shows the amount.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_REQUEST', 3, $s$Press "Pay now". The payment page opens. It is explained in "Paying one Pranami online".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_REQUEST', 4, $s$Press Decline if you do not want to pay it. A box asks "Cancel this payment? Nothing has been charged by this page; you can start a new payment afterwards." Press "Cancel payment".$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_REQUEST', 5, $s$You may start a payment and leave the page. Then the card of that Pranami shows "₹ payment in progress". Press "Resume payment" to go back to the payment page. Or press "Cancel payment" to stop it so you can start again. If it cannot be opened, the page says "Could not open that payment."$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_REQUEST', 6, $s$A payment you started can wait only a short time. Its page shows how long it is valid. After that it expires. You may then start a new one.$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_PAY_PAUSED
    -- =====================================================
    ('MEMBER_FIN_PAY_PAUSED', 1, $s$Sometimes a financial year is closing or closed. Or your Sangha has started closing its books for the year. Then online payment is switched off. On each card affected, the button "Pay online" is greyed out. An amber note says why.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_PAUSED', 2, $s$The note says one of these. "Online payment is paused: there is no financial year yet." Or "Online payment is paused: financial year 2026-27 is closing. It resumes when the next financial year opens." (It can say "closed" or "not open yet".) Or "Online payment is paused: <Sangha name> has started closing its books for financial year 2026-27. It resumes when the next financial year opens." (It can say "has closed its books".)$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_PAUSED', 3, $s$You cannot pay that Pranami until the next financial year opens. Nothing is lost. A payment may already be on its way when the pause begins. It is held for review and not booked. Your Sakha or the Kendra sorts it out.$s$, NULL, NULL),
    ('MEMBER_FIN_PAY_PAUSED', 4, $s$Your earlier payments and receipts stay under "History".$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_HISTORY
    -- =====================================================
    ('MEMBER_FIN_HISTORY', 1, $s$Press "History" at the top of the Pranami page. The card "Payment history" says "Your Pranami paid, once your Sakha or the Kendra has recorded it. Download a receipt for any payment."$s$, NULL, NULL),
    ('MEMBER_FIN_HISTORY', 2, $s$Two figures show. "Total Pranami paid" is the total of the payments shown after filtering. "Last Pranami paid" is the date, or a dash.$s$, NULL, NULL),
    ('MEMBER_FIN_HISTORY', 3, $s$The filters are "Financial year" ("All years"), "Towards" ("All Pranami"), "Paid to" ("All Sangha"), "Payment method" ("All methods"), "From" and "To". Each list shows only what you have paid. "Clear filters" is greyed out until you use a filter.$s$, NULL, NULL),
    ('MEMBER_FIN_HISTORY', 4, $s$The table has these columns. They are Date, Towards, "Paid to", Method, Amount, Status and Receipt. Towards shows "Financial year" under it. The newest payment is first.$s$, NULL, NULL),
    ('MEMBER_FIN_HISTORY', 5, $s$In the Receipt column, press "Download PDF" to save the receipt. The date it was issued is beside it. It says "No receipt yet" when there is none. If the file cannot be made, a red message says why. You can download your own receipts at any time.$s$, NULL, NULL),
    ('MEMBER_FIN_HISTORY', 6, $s$A payment shows here only after your Sakha or the Kendra has recorded it. If nothing matches the filters, the page says "No payments match these filters. Change or clear them to see more." If you have paid nothing, it says "No payment has been recorded against your membership yet."$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_APPROVALS_TOUR
    -- =====================================================
    ('MEMBER_FIN_APPROVALS_TOUR', 1, $s$"Finance approvals" is in the left menu only while something waits for you. It shows a number badge. It is for office-bearers, for example a Sakha's Treasurer or President. Their seat must be the one the next step of an approval needs. The server checks your seat at every decision. The page only shows and sends.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 2, $s$The top card says "Entries, transfers and changes to the approval rules that wait for you. Check the details, then approve or reject. Your decision is recorded against your office." A green message shows here after a decision. A red message shows here when the decision is refused.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 3, $s$When nothing waits, the page says "Nothing is waiting for your approval."$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 4, $s$An entry card shows the head name and a tag "Spend" or "Income". It shows the reference and Sangha. It shows the amount. Under it you see Date, "Recorded by", Member and Note.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 5, $s$For a spend, the list "Bills — ₹ of ₹" shows each bill. It shows who issued it, "#number", the date and the amount. It shows "open bill", a link to the photo, when there is one.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 6, $s$Earlier approvals show in green. For example: "Step 1: Treasurer approved — name".$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 7, $s$A sentence tells your part. It says "You act as Treasurer." Then it says one of these. "Within the Treasurer's limit (₹…): your approval is the only one needed." Or "Step 1 of 2: after you approve, the next office-bearer approves too." Or "Step 2 of 2: the earlier approval is done. Your approval posts the entry." You may have been named in Governance to act for the office. Then it adds "You were named in Governance to act on behalf of the …."$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 8, $s$Below are the box "Remarks (required to reject)" and the buttons Approve and Reject.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 9, $s$A transfer card has the heading "Transfer" and the tag "Waiting for you". It shows the reference and Sangha, and the amount. It shows Date, From, To, "Recorded by" and Purpose. It shows the steps already taken and your part. For a transfer the last step says "Your approval approves the transfer."$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVALS_TOUR', 10, $s$A rule card has the heading "Change to the approval rules" and "Waiting for you". It shows the reference, the organization, and "entries" or "transfers". It shows "Proposed by", "Why", and "The rule as proposed" as "Step 1: …" lines. It says "Your approval puts it in force from now. It applies to this organization only."$s$, NULL, NULL),

    -- =====================================================
    -- MEMBER_FIN_APPROVE
    -- =====================================================
    ('MEMBER_FIN_APPROVE', 1, $s$Open "Finance approvals". Read the card of the entry, transfer or change. Check the amount, the head, the bills and the note.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVE', 2, $s$To approve, press Approve. It says "Saving…" while it works. You do not need to give a reason. A green message shows at the top. For example "FTX12: Approved by the Treasurer. It now waits for the President." For the last step it says "FTX12: Approved by the President. The entry is approved and posted." For a transfer it says "Approved by the Treasurer. The transfer is approved and can now be executed."$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVE', 3, $s$To reject, first type the reason in "Remarks (required to reject)". Then press Reject. With no reason, the page says "Give a reason when you reject an entry." (or "a transfer", or "a change"). A green message says "Rejected by the Treasurer." The entry or transfer is rejected.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVE', 4, $s$After your decision the card goes away from your page. The number on the menu goes down. The next office-bearer sees it on their own page.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVE', 5, $s$You approve a rule change. It comes into force from that moment. If you reject it, the proposer is not changed.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVE', 6, $s$The system can say no. It says why, in red. "Only the Treasurer of this organization (the person now holding that seat) can take this step." (or "…of the sending organization…" for a transfer). "You recorded this entry, so another office-bearer must give this approval." (the person who recorded it cannot take a second step). "The second approval must come from a different person than the first." "The entry is …; only an entry waiting for approval can be decided." "A rejection needs a reason." For a spend, it can also give the message about the bills that must add up to its amount.$s$, NULL, NULL),
    ('MEMBER_FIN_APPROVE', 7, $s$The seat of an earlier or a later step may be empty. Nobody may have been named to act for it. Then nobody can approve yet. Governance must fill the seat or name someone.$s$, NULL, NULL)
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
     $a$Some organizations have an approval rule. There, the office-bearers in the seats the rule names approve an entry. For a Sakha that is the Treasurer, then the President. They approve from their own page called Finance approvals. No permission and no administrator can approve in their place. So the button is not shown on the entry. A transfer works the same way. If someone presses the button, the system says the transfer is approved by the office-bearers of the sending organization from their own Finance approvals page.$a$, 'en', 1000),
    ('ADMIN_FAQ_FIN_B_CANNOT_SUBMIT', 'ADMIN', 'FINANCE_VIEW',
     $q$Why can I not submit a spend for approval?$q$,
     $a$For a Sakha, every spend needs bills. The bills must add up to exactly its amount. The system says "Every spend needs at least one bill: add the bill details before submitting." or "The bills add up to … but the spend is …; they must be equal." Add or remove bills while the entry is still a Draft. A head that repays a member also needs the member named on the entry.$a$, 'en', 1001),
    ('ADMIN_FAQ_FIN_B_WAITING', 'ADMIN', 'FINANCE_VIEW',
     $q$An entry has been waiting for approval for a long time. Why?$q$,
     $a$Open the entry. Read the card "Approval". It says who the entry is waiting for. Or it says in red that the seat is empty and nobody has been named in Governance to act for it. Until the seat is filled or someone is named, nobody can approve. Nobody else can approve instead. That includes the NSS ERP Administrator.$a$, 'en', 1002),
    ('ADMIN_FAQ_FIN_B_CREATED_BY_YOU', 'ADMIN', 'FINANCE_VIEW',
     $q$The system says "You created this record, so someone else must approve it." What does that mean?$q$,
     $a$The person who records an entry, a payment or a transfer cannot approve it. Another person who is allowed to approve must do it. Only the NSS ERP Administrator is excepted. That is marked in the audit trail. Office-bearers who approve through Finance approvals follow their own rule. The Treasurer may approve an entry that the Treasurer recorded. A later step may not be taken by the person who recorded it.$a$, 'en', 1003),
    ('ADMIN_FAQ_FIN_B_PAUSED', 'ADMIN', 'FINANCE_VIEW',
     $q$Why are "+ New receipt" and "+ New payment" greyed out?$q$,
     $a$New receipts and payments are made only in the active financial year, while it is open. The buttons are greyed out in these cases. The year is closing or closed. The year is not yet open. The year is no longer the active year. The Sangha has started closing its own books for the year. An amber note gives the reason. The buttons work again in the next financial year. You can still finish what is already under way, such as approving, issuing and completing.$a$, 'en', 1004),
    ('ADMIN_FAQ_FIN_B_NO_HEAD', 'ADMIN', 'FINANCE_VIEW',
     $q$I cannot find the finance head I need when recording a transaction.$q$,
     $a$The list shows only heads that are active. They must belong to the same Sangha as the scope. They must match the type. An Income takes an income head. An Expense takes an expense head. If the list is empty, the page says "This scope's Sangha has no matching finance head. Add one under Finance → Heads & Accounts." Create the head. Or switch it on if it is inactive.$a$, 'en', 1005),
    ('ADMIN_FAQ_FIN_B_BYELAW', 'ADMIN', 'FINANCE_VIEW',
     $q$Why can nobody execute a payment or transfer of the Kendra?$q$,
     $a$Money of the Kendra and of the central Mahila Sangha can leave only in a set way. There must be a Governing Body resolution. For the Kendra there must also be the President's written order. The seated Treasurer pays it out. The seated Secretary countersigns. The Secretary must be a different person. Open "Bye-Law authority" and record the authority first. If the Treasurer or Secretary seat is empty, the system says so. Nothing can go on until the seat is filled. The NSS ERP Administrator cannot sign for them.$a$, 'en', 1006),
    ('ADMIN_FAQ_FIN_B_TRANSFER_FUND', 'ADMIN', 'FINANCE_VIEW',
     $q$Why is my transfer refused with "The source fund holds only …"?$q$,
     $a$A transfer can never take more out of a fund than the fund holds. Choose a smaller amount. Or choose a different source fund. Money counts as moved only when the transfer is executed.$a$, 'en', 1007),

    -- ===== Admin: UPI Collections =====
    ('ADMIN_FAQ_FIN_B_NEEDS_BOOKING', 'ADMIN', 'FINANCE_VIEW',
     $q$A payment shows "Needs booking". What do I do?$q$,
     $a$The payer paid, but the system could not book it. Open the request. Read the red "Held for review" reason. For example, a different amount was received. Or the request had been cancelled or had expired. Or no open financial year covers the payment date. Fix the cause. Then press "Book this payment". Only people who approve finance entries see it. A payment of a different amount cannot be booked by hand. Settle the difference with the payer outside the app.$a$, 'en', 1008),
    ('ADMIN_FAQ_FIN_B_NO_HEAD_UPI', 'ADMIN', 'FINANCE_VIEW',
     $q$Why does "Ask for a UPI payment" offer no finance head?$q$,
     $a$Only heads that can be collected online are offered. They are active money-in heads. Their payment portal is open. They have a receiving account. The page says "No finance head can be collected by UPI yet. Open its payment portal under Finance heads." Open the portal of the head on Heads & Accounts.$a$, 'en', 1009),
    ('ADMIN_FAQ_FIN_B_PAID_BY_HAND', 'ADMIN', 'FINANCE_VIEW',
     $q$Can I mark a UPI request as paid myself?$q$,
     $a$No. A request becomes Paid only through the bank's own signed message. Press "Check status" to ask for the latest news. A practice system with the demo gateway has a TEST MODE box. It lets you play the payer. A real system does not.$a$, 'en', 1010),

    -- ===== Admin: Finance Heads =====
    ('ADMIN_FAQ_FIN_B_CANNOT_DELETE_HEAD', 'ADMIN', 'FINANCE_VIEW',
     $q$Why can I not delete a finance head?$q$,
     $a$Two kinds of head cannot be deleted. One has had money recorded or requested on it. The other is a Sakha's copy of a Kendra head. Money history is never erased. The page offers "Switch off" instead. Members stop seeing the head. Nothing new can use it. Everything recorded stays. You can switch it on again later.$a$, 'en', 1011),
    ('ADMIN_FAQ_FIN_B_LIMIT_LOCKED', 'ADMIN', 'FINANCE_VIEW',
     $q$Why are the Treasurer's limit and "Needs no approval" greyed out for me?$q$,
     $a$They decide how much the Treasurer may approve alone. So the Treasurer cannot change them. The Sakha's President or Secretary sets them. An administrator who has been given a Finance role can set them too. The page says "Set by the Sakha's President or Secretary: the Treasurer cannot change their own approval limit."$a$, 'en', 1012),
    ('ADMIN_FAQ_FIN_B_MEMBERS_CANNOT_PAY', 'ADMIN', 'FINANCE_VIEW',
     $q$Members of my Sakha cannot pay a Pranami. What is missing?$q$,
     $a$Check three things. First, the head must be active. Its payment portal must be Open on Heads & Accounts. Second, the Sakha must have a receiving account with a payment gateway. For a head copied from the Kendra, the Sakha must have chosen that account. Third, the payment gateway must be set up on the server. The checklist "Go live with Razorpay" shows what is ready. Online payment is also paused while the financial year, or the Sangha's books for it, are closing or closed.$a$, 'en', 1013),

    -- ===== Member: Pranami and Finance approvals =====
    ('MEMBER_FAQ_FIN_B_PAUSED', 'MEMBER', NULL,
     $q$Why is the "Pay online" button greyed out?$q$,
     $a$Online payment is paused. The financial year, or your Sangha's books for it, are closing or closed. An amber note on the card says which. Payment starts again when the next financial year opens. Your earlier receipts stay under History.$a$, 'en', 1240),
    ('MEMBER_FAQ_FIN_B_WAITING_BANK', 'MEMBER', NULL,
     $q$I paid, but the card still says the payment is waiting for the bank. What do I do?$q$,
     $a$Wait on the payment page. It checks by itself. It shows "Payment received. Thank you!" when the bank confirms. You may have left the page. Then press "Resume payment" on the card. To stop the payment, press "Cancel payment" and start again. A payment shows under History, with its receipt, once your Sakha or the Kendra has recorded it.$a$, 'en', 1241),
    ('MEMBER_FAQ_FIN_B_TOGETHER', 'MEMBER', NULL,
     $q$Why can I not tick Pranami of my Sakha and the Kendra together?$q$,
     $a$One payment goes into one account. You can pay Pranami of the same Sangha together. Your Sakha's Pranami and the Kendra's are paid separately. Once you tick one, you cannot tick the cards of the other Sangha.$a$, 'en', 1242),
    ('MEMBER_FAQ_FIN_B_RECEIPT', 'MEMBER', NULL,
     $q$Where is my receipt?$q$,
     $a$Press "History" at the top of the Pranami page. Find the payment. Press "Download PDF". A receipt is made by itself when an online payment is booked. If it says "No receipt yet", the payment has not been recorded as received. A payment of several Pranami gives each one its own receipt. "Download payment summary (PDF)" gives one page that lists them all.$a$, 'en', 1243),
    ('MEMBER_FAQ_FIN_B_APPROVALS_MENU', 'MEMBER', NULL,
     $q$Why do I not see "Finance approvals" in my menu?$q$,
     $a$It shows only while something waits for you. That can be an entry, a transfer or a change to the approval rules. You must be the office-bearer whose seat the next step needs. When nothing waits, the item is hidden.$a$, 'en', 1244)
ON CONFLICT (faq_code, language_code) DO NOTHING;
