-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Admin "Correspondence" (the Correspondence register)
-- File: 11_guide_content_en_correspondence.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read from frontend/admin.html (tab correspondence) and
-- frontend/assets/js/admin.js (the Correspondence functions), api/routers/correspondence.py, api/helpers.py
-- (reference numbers) and database/seed/01_foundation/02_master_data.sql (mediums, finance relationship types, statuses)
-- on 2026-12-05.
-- Who sees what in the app: CORRESPONDENCE_VIEW or CORRESPONDENCE_MANAGE shows the Correspondence menu and the list;
-- CORRESPONDENCE_MANAGE shows every button that creates or changes something. The member side (Applications) is written elsewhere.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('ADMIN_CORR_SCREEN', 'ADMIN', 'Correspondence', 'Correspondence section by section',
     $t$Every part of the Correspondence register list, in the order it appears on the screen.$t$,
     'CORRESPONDENCE_VIEW', 'en', 600),
    ('ADMIN_CORR_FIND', 'ADMIN', 'Correspondence', 'Finding a letter in the register',
     $t$Use the status tabs, the organization search and the direction filter, and open a letter.$t$,
     'CORRESPONDENCE_VIEW', 'en', 601),
    ('ADMIN_CORR_REGISTER', 'ADMIN', 'Correspondence', 'Choosing which register to file in',
     $t$Every letter belongs to one organization's register. This is how you choose it.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 602),
    ('ADMIN_CORR_RECEIVE', 'ADMIN', 'Correspondence', 'Registering a letter you received (Receive Application)',
     $t$Enter a letter that has come to your organization, with its sender.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 603),
    ('ADMIN_CORR_SEND', 'ADMIN', 'Correspondence', 'Registering a letter you sent (Send Application)',
     $t$Enter a letter that your organization is sending, with its recipient.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 604),
    ('ADMIN_CORR_CIRCULAR', 'ADMIN', 'Correspondence', 'Sending a circular to many organizations',
     $t$One letter from a Kendra, Anchalika Sangha or Zilla Sangha to every organization of one type below it.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 605),
    ('ADMIN_CORR_RECORD', 'ADMIN', 'Correspondence', 'A letter''s record page section by section',
     $t$Everything on the page that opens when you press a letter in the register.$t$,
     'CORRESPONDENCE_VIEW', 'en', 606),
    ('ADMIN_CORR_REPLY', 'ADMIN', 'Correspondence', 'Replying to a letter',
     $t$Write a reply that is linked to the letter it answers.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 607),
    ('ADMIN_CORR_DISPATCH', 'ADMIN', 'Correspondence', 'Dispatching a letter to the recipient''s register',
     $t$Give the receiving organization its own copy of a letter you sent it.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 608),
    ('ADMIN_CORR_RESPONSIBLE', 'ADMIN', 'Correspondence', 'Assigning or changing the responsible party',
     $t$Say which person or organization must act on a letter.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 609),
    ('ADMIN_CORR_STATUS', 'ADMIN', 'Correspondence', 'The four statuses of a letter and how they change',
     $t$What Registered, Pending Action, Actioned and Closed mean, and what moves a letter from one to the next.$t$,
     'CORRESPONDENCE_VIEW', 'en', 610),
    ('ADMIN_CORR_DOCUMENT', 'ADMIN', 'Correspondence', 'Attaching a document to a letter',
     $t$Link a document that is already in the system to a letter.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 611),
    ('ADMIN_CORR_FINANCE', 'ADMIN', 'Correspondence', 'Adding a finance reference to a letter',
     $t$Note which financial transaction a letter is about.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 612),
    ('ADMIN_CORR_HISTORY', 'ADMIN', 'Correspondence', 'Reading a letter''s reply thread and activity',
     $t$See where a letter sits among its replies and everything that was done to it.$t$,
     'CORRESPONDENCE_VIEW', 'en', 613),
    ('ADMIN_CORR_APPLICATIONS', 'ADMIN', 'Correspondence', 'Letters that come from members'' applications',
     $t$How an application sent by a member appears in the register.$t$,
     'CORRESPONDENCE_VIEW', 'en', 614)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== Tour of the list =====
    ('ADMIN_CORR_SCREEN', 1, $s$Press Correspondence in the menu on the left. The menu item is shown to an administrator who may view or manage the correspondence register. The page has two views: the list described here, and a record page that opens when you press a letter (see "A letter's record page section by section").$s$, 'admin-screen-correspondence.png', 'The Correspondence register'),
    ('ADMIN_CORR_SCREEN', 2, $s$Along the top are five status tabs: All, Registered, Pending Action, Actioned and Closed. The tab you pressed is highlighted, and the list shows only letters in that status. These tabs, the filters and the list are hidden while the Send Application or Receive Application form is open.$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 3, $s$The card is titled "Correspondence Register". Beside the title a small tag says how many letters match, for example "12 total".$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 4, $s$Two buttons sit at the top right of the card: "+ Send Application" and "+ Receive Application". Only an administrator who may manage the correspondence register sees them. See "Registering a letter you sent (Send Application)" and "Registering a letter you received (Receive Application)".$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 5, $s$"Organization" is a search box ("Search by organization name…"). Type at least two letters, then press the organization in the list that appears. The list then shows only that organization's register, and a line says "Filtering by this organization's register." with a Clear link that removes the filter.$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 6, $s$"Direction" is a list with three choices: All, Inward and Outward. Inward means a letter that came to the organization. Outward means a letter that the organization sent.$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 7, $s$While the list is loading a small turning circle is shown. If the list cannot be loaded a red message appears: "You do not have permission to view the Correspondence Register." or a message saying why it failed. When nothing matches, the page says "No correspondence found."$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 8, $s$The table has six columns. Reference No. is the number the letter was given. Direction shows the tag INWARD or OUTWARD. Date is the date of the letter. Subject is the subject you entered. Sender / Recipient shows the sender, an arrow and the recipient; a dash stands for a part that is empty. Status shows the tag REGISTERED, PENDING_ACTION, ACTIONED or CLOSED.$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 9, $s$Press anywhere on a row to open that letter's record page.$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 10, $s$The list shows 20 letters at a time, newest date first. When there are more than 20, a bar under the table says "Page 1 of 3" (for example) with Prev and Next buttons. Prev is greyed out on the first page and Next on the last.$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 11, $s$You see only the letters of the registers within your administrator scope. A Sakha administrator sees the Sakha's letters. An administrator with NSS-wide reach sees every register. If you have no scope the list is empty.$s$, NULL, NULL),

    -- ===== Finding a letter =====
    ('ADMIN_CORR_FIND', 1, $s$Press Correspondence in the menu. The Correspondence Register opens on the All tab.$s$, NULL, NULL),
    ('ADMIN_CORR_FIND', 2, $s$To see letters in one status, press Registered, Pending Action, Actioned or Closed. The list changes at once and returns to page 1. Press All to remove the status filter.$s$, NULL, NULL),
    ('ADMIN_CORR_FIND', 3, $s$To see one organization's register, type at least two letters of its name in Organization and press the organization in the list that appears. Only organizations inside your scope are offered. Press Clear to remove this filter.$s$, NULL, NULL),
    ('ADMIN_CORR_FIND', 4, $s$To see only letters received or only letters sent, choose Inward or Outward in Direction. Choose All to remove it.$s$, NULL, NULL),
    ('ADMIN_CORR_FIND', 5, $s$The status tab, the organization and the direction work together. For example, Pending Action with Outward shows only sent letters that are waiting for action.$s$, NULL, NULL),
    ('ADMIN_CORR_FIND', 6, $s$There is no box for typing a subject or a reference number. To find a letter, narrow the list with the filters, then use Prev and Next.$s$, NULL, NULL),
    ('ADMIN_CORR_FIND', 7, $s$Press a row to open the letter. Press "← Back to list" at the top of the record page to return to the register.$s$, NULL, NULL),

    -- ===== Choosing the register =====
    ('ADMIN_CORR_REGISTER', 1, $s$Every letter is filed in the register of one organization, and its reference number comes from that register. When you open Send Application or Receive Application the form first settles which register you are filing for.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 2, $s$If you can file for only one organization, a line shows "Register" and the organization's name, with a Change link at its right. Press Change if you need to search for another organization.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 3, $s$If you can file for more than one organization, the form shows "Filing For *" with tabs. A tab is shown only for a kind of organization you can file for. The tabs are: Kendra, Anchalika/Zilla, Patha Chakra, Sakha, Mahila Sangha and Advisory Board. An administrator with NSS-wide reach can file for any of them. Other administrators see only their own.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 4, $s$Press a tab. If that kind has just one organization, it is chosen for you. If it has several, a list "Select organization…" appears under the tabs. Choose the organization from it.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 5, $s$The chosen organization shows in a line with the word "Register". Its "Search instead" link opens the search box described next.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 6, $s$The search box is titled "Register Organization *" ("Search by organization name…"). Type at least two letters and press the organization in the list. This box is also what Change and Search instead open.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 7, $s$When you change the register, the recipient you had picked is cleared, because the choice of recipients depends on the register.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 8, $s$If you press Register & Send or Register Received Letter without a register, a red message says "Select the register organization."$s$, NULL, NULL),

    -- ===== Receive =====
    ('ADMIN_CORR_RECEIVE', 1, $s$Use this for a letter that has come to your organization, for example by post, e-mail or hand. Press "+ Receive Application" at the top right of the Correspondence Register. Only an administrator who may manage the register sees this button.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 2, $s$The list and filters are replaced by a card titled "Receive Application", with Cancel at its top right. Under the title a strip reads From, an arrow and To. From says "Fill in the sender below" until you have named the sender. To shows your register's organization.$s$, 'admin-corr-receive-1.png', 'The Receive Application card'),
    ('ADMIN_CORR_RECEIVE', 3, $s$Settle the register as described in "Choosing which register to file in". The page does not ask for the direction: Receive Application always files an INWARD letter.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 4, $s$"Date *" is filled with today's date. Change it to the date of the letter if it is different. A date in the future is refused and a red message says so.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 5, $s$Choose the "Medium *": how the letter arrived. The first choice is filled in for you. The list starts with Post, Email, Hand Delivery, Circular, Fax and Courier.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 6, $s$Type the "Subject *" (up to 255 characters; "What is this letter about?"). Type "Remarks" if you wish (optional, up to 2000 characters; "Optional notes or context").$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 7, $s$Under the heading Sender, choose the "Sender Type *": Person, Organization or External.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 8, $s$Person: type a name, a Person ID or a mobile number in "Sender (Person) *" ("Search by name, Person ID, mobile…") and press the person in the list. Then choose "Capacity *": Personal if the person wrote as an individual, Organizational if the person wrote on behalf of an organization. For Organizational, a box "Acting For Organization *" appears. Search and press the organization.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 9, $s$Organization: search and press the organization in "Sender (Organization) *" ("Search by organization name…").$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 10, $s$External: type the "External Sender Name *" and, if you know it, the "External Sender Organization". Use this for anyone who is not in the system.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 11, $s$Press "+ More options" if you need more. It opens: the box "This was addressed to a specific person or outside party, not the organization generally", which adds a Recipient section (Recipient Type *: Person, Organization or External, with the matching search or name boxes); the box "Correspondence date and received/sent date are different", which replaces the single date with "Correspondence Date *" and "Received/Sent Date *"; "Follow-up Date"; and Responsible Party with "Responsible Person" and "— or Responsible Organization". Choosing one of the two clears the other. Press "− Fewer options" to hide them again.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 12, $s$Press Register Received Letter. The button shows "Sending…" and is greyed out while it works. Cancel closes the form without saving.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 13, $s$If something is missing a red message appears at the top of the card. The messages are: "Select the register organization.", "Date is required.", "Correspondence date and received/sent date are required.", "Subject is required.", "Medium is required.", "Select the sender.", "Sender capacity (Personal/Organizational) is required.", "Select the organization the sender is acting for.", "Select the sender organization.", "Sender name is required for an external sender.", "Select the recipient.", "Select the recipient organization." and "Recipient name is required for an external recipient." The server may add its own reason, which is shown in the same place.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 14, $s$When it is saved, the form closes and the register list shows page 1 again. The letter is Registered and has its reference number, made by the system from the register organization's short code, the letters IN, the financial year and a running number, for example NSS/IN/2026-27/003. A new number starts each financial year.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 15, $s$If the register organization has no short code yet, the letter cannot be saved. The red message says: "This organization has no short code assigned, so a correspondence reference number cannot be generated for it yet. Ask an NSS-wide admin to assign a short code to this organization first."$s$, NULL, NULL),

    -- ===== Send =====
    ('ADMIN_CORR_SEND', 1, $s$Use this for a letter that your organization is sending out. Press "+ Send Application" at the top right of the Correspondence Register. Only an administrator who may manage the register sees this button.$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 2, $s$A card titled "Send Application" opens, with Cancel at its top right. The strip under the title reads From, an arrow and To. From shows your register's organization ("Your organization" until one is chosen). To says "Choose the recipient below" until the recipient is chosen. The page does not ask for the direction: Send Application always files an OUTWARD letter.$s$, 'admin-corr-send-1.png', 'The Send Application card'),
    ('ADMIN_CORR_SEND', 3, $s$Settle the register as described in "Choosing which register to file in". Only for a Kendra, Anchalika Sangha or Zilla Sangha register, a box also appears: "Send as a circular — one letter to every organization of a type under this one". See "Sending a circular to many organizations". Leave it unticked for an ordinary letter.$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 4, $s$Fill in "Date *" (today's date is filled in), "Medium *", "Subject *" and, if you wish, "Remarks", as in "Registering a letter you received (Receive Application)".$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 5, $s$Under the heading Recipient, choose the "Recipient Type *": Person, Organization or External. At first Organization is chosen.$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 6, $s$Person: type a name, a Person ID or a mobile number in "Recipient (Person) *" and press the person in the list.$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 7, $s$Organization: type part of the name in "Recipient (Organization) *" ("Search organizations under this register…") and press the organization. A note says "Only organizations under" the register "can be picked here." So you can address only the organizations below your register. A Sakha, Patha Chakra, Anchalika Sangha, Zilla Sangha or Advisory Board register can also address the Kendra. If the register has no organizations below it, the note says it "has no child organizations — use a Person or External recipient instead."$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 8, $s$External: type the "External Recipient Name *" and, if you know it, the "External Recipient Organization".$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 9, $s$Press "+ More options" if you need more. It opens: the box "This was sent by a specific person or outside party, not the organization generally", which adds a Sender section (Sender Type *, with the same boxes as when receiving, including Capacity * and Acting For Organization * for a person); the box "Correspondence date and received/sent date are different"; "Follow-up Date"; and Responsible Party ("Responsible Person" or "— or Responsible Organization", optional; it can also be set later). Without the sender box ticked, the sender is your organization.$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 10, $s$Press Register & Send. The button shows "Sending…" while it works. Cancel closes the form without saving. The red messages are the same as those listed in "Registering a letter you received (Receive Application)", with these for the recipient: "Select the recipient.", "Select the recipient organization." and "Recipient name is required for an external recipient."$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 11, $s$When it is saved, the form closes and the list shows page 1 again. The letter is Registered and has its reference number, for example NSS/OUT/2026-27/003 (the letters OUT instead of IN).$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 12, $s$If the recipient is another organization of NSS, the system also files a copy automatically in that organization's own register as an INWARD letter, with its own number. You do not have to do anything more. This is called dispatching. If the copy could not be made, for example because the recipient organization has no short code yet, your letter is still saved and shows "Not yet dispatched"; see "Dispatching a letter to the recipient's register".$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 13, $s$Persons and outside parties have no register in the system, so a letter to them is saved as one record only.$s$, NULL, NULL),

    -- ===== Circular =====
    ('ADMIN_CORR_CIRCULAR', 1, $s$A circular is one letter sent in one go to every organization of one kind below yours, for example every Sakha under an Anchalika Sangha. Open "+ Send Application" and choose a register that is a Kendra, an Anchalika Sangha or a Zilla Sangha. Any other register does not show the circular box.$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 2, $s$Tick "Send as a circular — one letter to every organization of a type under this one". The Recipient section disappears. A list "Send To Every *" appears with "Select organization type…".$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 3, $s$Choose the kind of organization. The list offers only the kinds that really exist below the chosen register. Nilachala Kutira, Smruti Mandira and the Advisory Board are never offered. A note says: "Sent individually to every active organization of this type under" your organization "— each gets its own reference number in its own register." The To strip reads "All" followed by the kind, "under this organization".$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 4, $s$Fill in "Date *", "Medium *", "Subject *" and, if you wish, "Remarks". Under "+ More options" you may set the "Follow-up Date" and split the dates. The circular is always sent by your organization: the box for a specific sender is not offered, and the Responsible Party boxes are not used for a circular.$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 5, $s$Press Send Circular. If you did not choose a type, a red message says "Select which organization type to send to." The other messages are "Select the register organization.", "Date is required.", "Subject is required." and "Medium is required."$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 6, $s$A green message says "Circular sent to" the number "organization(s)." The form closes and the list returns to page 1.$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 7, $s$What was made: for each organization, one OUTWARD letter in your register with its own number, and one INWARD letter in that organization's own register with its own number, linked to each other. Every active organization of the chosen kind below you is included, however many levels down.$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 8, $s$If nothing can be sent, a red message tells you. "This organization has no descendant organizations to send a circular to." means there are no organizations below the register. "No active" followed by the type "organizations found under this organization." means none of that kind exists. Nothing is created in either case.$s$, NULL, NULL),

    -- ===== Record page tour =====
    ('ADMIN_CORR_RECORD', 1, $s$Press a row in the Correspondence Register. A turning circle shows while the letter loads. The page opens with "← Back to list" at the top left. Press it to return to the list. If the letter cannot be loaded a red message says why.$s$, 'admin-corr-record-1.png', 'The record page of a letter'),
    ('ADMIN_CORR_RECORD', 2, $s$The top card shows the letter's reference number in large letters and, under it, the name of the register organization it is filed in. At the right are two tags, the direction (INWARD or OUTWARD) and the status, and a Reply button. Only an administrator who may manage the register sees Reply. See "Replying to a letter".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 3, $s$Facts: Correspondence Date; Received/Sent Date; Follow-up Date (a dash when none was set); Medium (shown as a code, for example HAND_DELIVERY); and Subject. Remarks appears only when the letter has remarks.$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 4, $s$Sender shows the kind (PERSON, ORGANIZATION or EXTERNAL), a colon and the name. For a person, Sender Capacity shows PERSONAL or ORGANIZATIONAL, with the organization's name in brackets for the second. "Sender Local Sakha No. (at time of filing)" appears when the number was recorded when the letter was filed.$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 5, $s$Recipient shows the kind, a colon and the name.$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 6, $s$"Recipient's Own Register" appears only for an OUTWARD letter addressed to an organization. If the copy exists it says "Dispatched as inward" with the copy's reference number as a link, "in" the organization's name "'s register." Press the number to open the copy. If not, it says "Not yet dispatched —" and that the organization "has no inward copy of this letter in their own register", with the button "Dispatch to Recipient Register" for an administrator who may manage. See "Dispatching a letter to the recipient's register".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 7, $s$"Source" appears on an INWARD letter that was made from an outward letter: "Dispatched from outward" and that letter's number as a link.$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 8, $s$"In Reply To" appears when the letter is a reply. The number of the letter it answers is a link.$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 9, $s$"Responsible Party" shows only the kind: Person, Organization or Not assigned. It does not show the name.$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 10, $s$"Reassign Responsible Party" is a card for an administrator who may manage the register. See "Assigning or changing the responsible party".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 11, $s$"Documents" lists attached documents and has a "+ Add Document" link for an administrator who may manage the register. See "Attaching a document to a letter".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 12, $s$"Finance References" lists the financial transactions noted for the letter and has a "+ Add Reference" link. See "Adding a finance reference to a letter".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 13, $s$"History" shows the "Reply Thread" and the "Activity" of the letter. See "Reading a letter's reply thread and activity".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 14, $s$A letter that is Actioned or Closed also shows "Close or reopen". See "The four statuses of a letter and how they change".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 15, $s$If another person changes this letter while you are looking at it, the page refreshes itself, unless a form on it is open.$s$, NULL, NULL),

    -- ===== Reply =====
    ('ADMIN_CORR_REPLY', 1, $s$Open the letter you want to answer and press Reply at the top right of its card. Only an administrator who may manage the register sees this button.$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 2, $s$The Send Application or Receive Application form opens already filled in. A reply to a received letter is an outward letter (Send Application). A reply to a letter that was sent is an inward letter (Receive Application). A line at the top says "Replying to" and the number of the letter.$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 3, $s$The register is the same register that holds the original letter. The Subject is the original subject with "Re: " in front. The other party is filled in from the original: its sender becomes the recipient, or its recipient becomes the sender.$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 4, $s$Check the Date, choose the Medium, and change the Subject if you want. If the sender is a person, choose "Capacity *" again, as it is not copied. Fill in anything else you need, as in "Registering a letter you sent (Send Application)".$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 5, $s$Press Register & Send (or Register Received Letter). The reply is a letter of its own with its own number. It is linked to the original, which now shows "In Reply To" on the reply.$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 6, $s$The original letter moves by itself to Actioned, if it was Registered or Pending Action and the reply is filed in the same register. A letter that is already Actioned stays as it is. A Closed letter is never reopened by a reply.$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 7, $s$You must be allowed to work in the register of the original letter as well as in the register of the reply. If not, the red message tells you so.$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 8, $s$The letters of one conversation appear together under History, in Reply Thread.$s$, NULL, NULL),

    -- ===== Dispatch =====
    ('ADMIN_CORR_DISPATCH', 1, $s$Normally you never need this: when you register an outward letter to another NSS organization, its copy is filed in that organization's register by itself. Use this only when a letter shows "Not yet dispatched".$s$, NULL, NULL),
    ('ADMIN_CORR_DISPATCH', 2, $s$Open the letter. In "Recipient's Own Register" the page says "Not yet dispatched —" and that the recipient "has no inward copy of this letter in their own register". The button appears only for an administrator who may manage the register.$s$, NULL, NULL),
    ('ADMIN_CORR_DISPATCH', 3, $s$Press "Dispatch to Recipient Register". The button shows "Dispatching…" while it works.$s$, NULL, NULL),
    ('ADMIN_CORR_DISPATCH', 4, $s$The line changes to "Dispatched as inward" followed by the new number as a link. The copy is an INWARD letter in the recipient's register, with its own number, the same subject and remarks, the date received set to today, and the status Registered.$s$, NULL, NULL),
    ('ADMIN_CORR_DISPATCH', 5, $s$If it cannot be done a red message appears under the button. "This record has already been dispatched." means a copy already exists. "Cannot dispatch a letter to its own sending organization." means the recipient is the register's own organization. If the recipient organization has no short code, the message says: "This organization has no short code assigned, so a correspondence reference number cannot be generated for it yet. Ask an NSS-wide admin to assign a short code to this organization first." Ask that administrator to assign the code, then press the button again.$s$, NULL, NULL),
    ('ADMIN_CORR_DISPATCH', 6, $s$Only an outward letter addressed to an organization can be dispatched. A letter to a person or an outside party has no recipient register, so the section is not shown for it.$s$, NULL, NULL),

    -- ===== Responsible party =====
    ('ADMIN_CORR_RESPONSIBLE', 1, $s$The responsible party is the person or organization that must act on the letter. Open the letter and find the card "Reassign Responsible Party". It is shown to an administrator who may manage the register.$s$, 'admin-corr-responsible-1.png', 'The Reassign Responsible Party card'),
    ('ADMIN_CORR_RESPONSIBLE', 2, $s$In "Assign" choose Person, Organization or Clear.$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 3, $s$Person: type a name, a Person ID or a mobile number in "Person" and press the person in the list.$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 4, $s$Organization: type at least two letters of the name in "Organization" and press the organization in the list.$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 5, $s$Clear removes the responsible party, so no search box is needed.$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 6, $s$Press Save. The button shows "Saving…" while it works. If you chose Person or Organization without picking one, a red message says "Select the responsible person." or "Select the responsible organization."$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 7, $s$There is no green message. The page updates: "Responsible Party" shows Person, Organization or Not assigned, and the card goes back to its first state.$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 8, $s$A Registered letter moves by itself to Pending Action as soon as you assign a person or an organization. Clearing does not change the status. A letter in any other status keeps it.$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 9, $s$Who may do this: only someone the letter is directed at. That is the current responsible person; or the recipient, when the recipient is a person; or a seated office-bearer (not an ordinary member) of the governing body of the recipient organization. Being an administrator with scope is not enough, not even for the NSS ERP Administrator. Any other administrator gets a red message: "This correspondence record is not directed at you, so you cannot reassign responsibility for this correspondence record."$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 10, $s$One exception: when the recipient is an outside party, or an organization of a kind that has no governing body in the system, nobody can be directed at. Then any administrator who may manage the register and whose scope covers it can do this.$s$, NULL, NULL),

    -- ===== Statuses =====
    ('ADMIN_CORR_STATUS', 1, $s$Every letter has one of four statuses, shown as a tag in the list and on the record page: REGISTERED (just filed), PENDING_ACTION (someone is responsible and must act), ACTIONED (the action has been done) and CLOSED (finished). The status tabs of the register use the same four names, written as Registered, Pending Action, Actioned and Closed.$s$, NULL, NULL),
    ('ADMIN_CORR_STATUS', 2, $s$A new letter always starts as Registered. You cannot choose another status when you file it.$s$, NULL, NULL),
    ('ADMIN_CORR_STATUS', 3, $s$Registered becomes Pending Action by itself when a responsible person or organization is assigned. See "Assigning or changing the responsible party".$s$, NULL, NULL),
    ('ADMIN_CORR_STATUS', 4, $s$Registered or Pending Action becomes Actioned by itself when a reply is filed in the same register. See "Replying to a letter".$s$, NULL, NULL),
    ('ADMIN_CORR_STATUS', 5, $s$The other two moves are made by hand in the "Close or reopen" row of the letter. On an Actioned letter, press "Close this letter". On an Actioned or Closed letter, press "Reopen…", type why it is being reopened (required), then press "Reopen letter"; the letter goes back to Pending Action. Cancel closes the box. Only the person the letter is directed to may do this; anyone else sees the reason in a red message.$s$, 'admin-corr-reopen-1.png', 'The Reopen box of an Actioned letter'),
    ('ADMIN_CORR_STATUS', 6, $s$The same people who may assign a responsible party (see that topic) are the only ones who may change a status. Moving to the same status, or to one that is not allowed, is refused. Moving a Registered letter to Pending Action needs a responsible person or organization.$s$, NULL, NULL),
    ('ADMIN_CORR_STATUS', 7, $s$Every change of status is recorded under History, in Activity.$s$, NULL, NULL),

    -- ===== Documents =====
    ('ADMIN_CORR_DOCUMENT', 1, $s$Open the letter and find the card "Documents". It lists what is attached. A line says "No documents attached." when there is nothing. Press "+ Add Document" at the right of the heading. The link then says Cancel. Only an administrator who may manage the register sees it.$s$, NULL, NULL),
    ('ADMIN_CORR_DOCUMENT', 2, $s$"Document": if you may browse the system's documents, choose one from the list "Select…". Each choice shows the document's name, its type and its number. If you may not, a note says "You do not have permission to browse the document catalog — enter the document reference number directly below." and a box with "Document reference number" appears instead. Type the document's reference number there.$s$, NULL, NULL),
    ('ADMIN_CORR_DOCUMENT', 3, $s$"Purpose": choose Original (the letter itself, chosen at first), Response, Attachment or Supporting.$s$, NULL, NULL),
    ('ADMIN_CORR_DOCUMENT', 4, $s$Press Save. The button shows "Saving…" while it works. If nothing is chosen, a red message says "Select or enter a document reference number."$s$, NULL, NULL),
    ('ADMIN_CORR_DOCUMENT', 5, $s$The form closes and the document appears at the top of the list: a tag with the purpose, the document's identifier and the date it was attached.$s$, NULL, NULL),
    ('ADMIN_CORR_DOCUMENT', 6, $s$A document can be attached to a letter in any status, even Closed, and it does not change the status. The document must already exist in the system. This card does not upload files. If you may not see the list, the card says "You do not have permission to view attached documents."$s$, NULL, NULL),

    -- ===== Finance references =====
    ('ADMIN_CORR_FINANCE', 1, $s$Open the letter and find the card "Finance References". It lists the financial transactions noted for the letter, or says "No finance references." Press "+ Add Reference" at the right of the heading. The link then says Cancel. Only an administrator who may manage the register sees it.$s$, NULL, NULL),
    ('ADMIN_CORR_FINANCE', 2, $s$A note on the card explains that the number you enter is only a reference. The page does not look it up and does not check that it exists. Enter it exactly as you have it.$s$, NULL, NULL),
    ('ADMIN_CORR_FINANCE', 3, $s$Type the "Financial transaction reference number (free-form — not checked)" (the box shows "UUID" as the example of what to type). Choose the "Relationship Type": Payment, Receipt, Refund, Tax, Adjustment or Other. It says how the letter relates to the transaction.$s$, NULL, NULL),
    ('ADMIN_CORR_FINANCE', 4, $s$Press Save. The button shows "Saving…" while it works. A red message says "Financial transaction reference is required." or "Relationship type is required." if one is missing. If the server does not accept the value, its reason is shown in red in the same place.$s$, NULL, NULL),
    ('ADMIN_CORR_FINANCE', 5, $s$The form closes and the reference appears at the top of the list: a tag with the relationship, the number and the date it was added.$s$, NULL, NULL),
    ('ADMIN_CORR_FINANCE', 6, $s$If you may not see the list, the card says "You do not have permission to view finance references."$s$, NULL, NULL),

    -- ===== History =====
    ('ADMIN_CORR_HISTORY', 1, $s$Open the letter and go to the bottom card, "History". A turning circle shows while it loads. If you may not see it, a red message says "You do not have permission to view this record's history."$s$, NULL, NULL),
    ('ADMIN_CORR_HISTORY', 2, $s$"Reply Thread" appears only when the letter is part of a chain of replies. It lists the letters of the chain, oldest first. Each line has the reference number as a link, a status tag and the subject. Press a number to open that letter. The line with "(this letter)" is the one you are reading.$s$, NULL, NULL),
    ('ADMIN_CORR_HISTORY', 3, $s$"Activity" lists everything that was done to this letter. Each entry has a tag (for example CREATE or UPDATE), a sentence saying what happened, the date and, after a dash, the name of the person who did it.$s$, NULL, NULL),
    ('ADMIN_CORR_HISTORY', 4, $s$When nothing has been recorded the page says "No activity recorded yet."$s$, NULL, NULL),
    ('ADMIN_CORR_HISTORY', 5, $s$History cannot be edited or deleted from this page.$s$, NULL, NULL),

    -- ===== Members' applications =====
    ('ADMIN_CORR_APPLICATIONS', 1, $s$A member can send an application from the member pages (see the Applications page of the member guide). It is filed in the register of the member's own Sakha as an OUTWARD letter, dated today, with the member as the sender in a personal capacity, the medium Hand Delivery and the status Registered.$s$, NULL, NULL),
    ('ADMIN_CORR_APPLICATIONS', 2, $s$An administrator whose scope covers that Sakha finds it in the Correspondence Register like any other letter and opens it in the same way.$s$, NULL, NULL),
    ('ADMIN_CORR_APPLICATIONS', 3, $s$When the member's application has to be approved in steps, the Sakha President is shown as the responsible party while the first step is open. When the first step is approved, the responsible party becomes the person at the second step. When a step is rejected, the responsible party is cleared. Once the last step is approved, a letter that is still Registered moves to Pending Action.$s$, NULL, NULL),
    ('ADMIN_CORR_APPLICATIONS', 4, $s$The approval steps are decided by the Sakha President and the Kendra office-bearer on their own pages, not in the register. The record page in the register does not list the steps.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_CORR_NO_BUTTONS', 'ADMIN', 'CORRESPONDENCE_VIEW',
     $q$Why can I see the register but not the buttons + Send Application, + Receive Application, Reply or Save?$q$,
     $a$You may view the register but not manage it. Only an administrator who may manage the correspondence register sees the buttons that create or change a letter, a document or a finance reference. Ask the person who gives out roles if you need that.$a$, 'en', 600),
    ('ADMIN_FAQ_CORR_SHORT_CODE', 'ADMIN', 'CORRESPONDENCE_MANAGE',
     $q$A letter will not save and the message says the organization has no short code. What do I do?$q$,
     $a$Every reference number starts with the short code of the register organization. If the organization has none, no number can be made. The message says: "This organization has no short code assigned, so a correspondence reference number cannot be generated for it yet. Ask an NSS-wide admin to assign a short code to this organization first." When the code has been assigned, register the letter again. A sent letter that could not be copied into the recipient's register is dispatched afterwards with the button "Dispatch to Recipient Register".$a$, 'en', 601),
    ('ADMIN_FAQ_CORR_NOT_DIRECTED', 'ADMIN', 'CORRESPONDENCE_MANAGE',
     $q$Why does it say "This correspondence record is not directed at you" when I assign a responsible party?$q$,
     $a$Only the people the letter is directed at may change who is responsible: the current responsible person, the recipient if a person, or a seated office-bearer of the recipient organization's governing body. Being an administrator is not enough. Ask one of them to do it.$a$, 'en', 602),
    ('ADMIN_FAQ_CORR_CLOSE', 'ADMIN', 'CORRESPONDENCE_VIEW',
     $q$How do I close a letter, or reopen a closed one?$q$,
     $a$Open the letter. When it is Actioned, press "Close this letter". To bring an Actioned or Closed letter back, press "Reopen…", give the reason and press "Reopen letter". A letter moves to Pending Action when a responsible party is assigned, and to Actioned when a reply is filed.$a$, 'en', 603),
    ('ADMIN_FAQ_CORR_NO_CIRCULAR', 'ADMIN', 'CORRESPONDENCE_MANAGE',
     $q$Why is the box "Send as a circular" not on my form?$q$,
     $a$The box is shown only on Send Application, and only when the register you chose is a Kendra, an Anchalika Sangha or a Zilla Sangha. A Sakha or Patha Chakra register never shows it. Check the register in the line or tabs at the top of the form.$a$, 'en', 604),
    ('ADMIN_FAQ_CORR_MISSING_LETTER', 'ADMIN', 'CORRESPONDENCE_VIEW',
     $q$I cannot find a letter in the register. Why?$q$,
     $a$Check three things. The status tab at the top may be set to one status, so press All. The Organization filter may be set to another register, so press Clear. The Direction filter may be set to Inward or Outward, so choose All. Also, you see only the registers inside your administrator scope, so a letter filed in another organization's register is not shown to you.$a$, 'en', 605)
ON CONFLICT (faq_code, language_code) DO NOTHING;
