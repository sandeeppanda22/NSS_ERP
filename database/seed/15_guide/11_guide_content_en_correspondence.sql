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
     $t$A walk through the letter register, one part at a time, in the order you see it.$t$,
     'CORRESPONDENCE_VIEW', 'en', 600),
    ('ADMIN_CORR_FIND', 'ADMIN', 'Correspondence', 'Finding a letter in the register',
     $t$Use the tabs and filters to find a letter. Then open it.$t$,
     'CORRESPONDENCE_VIEW', 'en', 601),
    ('ADMIN_CORR_REGISTER', 'ADMIN', 'Correspondence', 'Choosing which register to file in',
     $t$Every letter is kept in the register of one organization. Here is how to pick it.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 602),
    ('ADMIN_CORR_RECEIVE', 'ADMIN', 'Correspondence', 'Registering a letter you received (Receive Application)',
     $t$Write down a letter that came to your organization. Say who sent it.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 603),
    ('ADMIN_CORR_SEND', 'ADMIN', 'Correspondence', 'Registering a letter you sent (Send Application)',
     $t$Write down a letter that your organization is sending. Say who gets it.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 604),
    ('ADMIN_CORR_CIRCULAR', 'ADMIN', 'Correspondence', 'Sending a circular to many organizations',
     $t$Send one letter to all organizations of one kind below you. A Kendra, Anchalika Sangha or Zilla Sangha can do this.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 605),
    ('ADMIN_CORR_RECORD', 'ADMIN', 'Correspondence', 'A letter''s record page section by section',
     $t$A walk through the page that opens when you press a letter in the register.$t$,
     'CORRESPONDENCE_VIEW', 'en', 606),
    ('ADMIN_CORR_REPLY', 'ADMIN', 'Correspondence', 'Replying to a letter',
     $t$Write an answer that is tied to the letter it answers.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 607),
    ('ADMIN_CORR_DISPATCH', 'ADMIN', 'Correspondence', 'Dispatching a letter to the recipient''s register',
     $t$Give the other organization its own copy of a letter you sent it.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 608),
    ('ADMIN_CORR_RESPONSIBLE', 'ADMIN', 'Correspondence', 'Assigning or changing the responsible party',
     $t$Choose the person or organization who must act on a letter.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 609),
    ('ADMIN_CORR_STATUS', 'ADMIN', 'Correspondence', 'The four statuses of a letter and how they change',
     $t$Learn what Registered, Pending Action, Actioned and Closed mean. Learn what moves a letter from one to the next.$t$,
     'CORRESPONDENCE_VIEW', 'en', 610),
    ('ADMIN_CORR_DOCUMENT', 'ADMIN', 'Correspondence', 'Attaching a document to a letter',
     $t$Join a document that is already in the system to a letter.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 611),
    ('ADMIN_CORR_FINANCE', 'ADMIN', 'Correspondence', 'Adding a finance reference to a letter',
     $t$Write down which money record a letter is about.$t$,
     'CORRESPONDENCE_MANAGE', 'en', 612),
    ('ADMIN_CORR_HISTORY', 'ADMIN', 'Correspondence', 'Reading a letter''s reply thread and activity',
     $t$See the replies that go with a letter. See everything that was done to it.$t$,
     'CORRESPONDENCE_VIEW', 'en', 613),
    ('ADMIN_CORR_APPLICATIONS', 'ADMIN', 'Correspondence', 'Letters that come from members'' applications',
     $t$See how an application from a member shows up in the register.$t$,
     'CORRESPONDENCE_VIEW', 'en', 614)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== Tour of the list =====
    ('ADMIN_CORR_SCREEN', 1, $s$Press Correspondence in the menu on the left. Only an administrator who may view or manage the letter register sees this menu item. The page has two views. One is the list. The other is a record page that opens when you press a letter (see "A letter's record page section by section").$s$, 'admin-screen-correspondence.png', 'The Correspondence register'),
    ('ADMIN_CORR_SCREEN', 2, $s$Look at the top. You see five tabs: All, Registered, Pending Action, Actioned and Closed. The tab you pressed turns bright. The list then shows only letters with that status. The tabs, the filters and the list hide while the Send Application or Receive Application form is open.$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 3, $s$Look at the card. Its title is "Correspondence Register". A small tag beside the title tells how many letters match, for example "12 total".$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 4, $s$Look at the top right of the card. There are two buttons: "+ Send Application" and "+ Receive Application". Only an administrator who may manage the letter register sees them. See "Registering a letter you sent (Send Application)" and "Registering a letter you received (Receive Application)".$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 5, $s$"Organization" is a search box ("Search by organization name…"). Type at least two letters. A list appears. Press the organization you want. The list now shows only that organization's letters. A line says "Filtering by this organization's register." Next to it is a Clear link. Press Clear to remove the filter.$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 6, $s$"Direction" is a list with three choices: All, Inward and Outward. Inward means a letter that came to the organization. Outward means a letter that the organization sent.$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 7, $s$While the list loads, you see a small turning circle. Sometimes the list cannot load. Then a red message appears: "You do not have permission to view the Correspondence Register." Or it tells you why it failed. When no letter matches, the page says "No correspondence found."$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 8, $s$The table has six columns. Reference No. is the number the letter was given. Direction shows the tag INWARD or OUTWARD. Date is the date of the letter. Subject is the subject that was typed. Sender / Recipient shows the sender, an arrow, and the recipient. A dash means that part is empty. Status shows the tag REGISTERED, PENDING_ACTION, ACTIONED or CLOSED.$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 9, $s$Press anywhere on a row. That letter's record page opens.$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 10, $s$The list shows 20 letters at a time. The newest date comes first. When there are more than 20, a bar under the table says "Page 1 of 3" (for example). The bar has Prev and Next buttons. Prev is grey on the first page. Next is grey on the last page.$s$, NULL, NULL),
    ('ADMIN_CORR_SCREEN', 11, $s$You see only letters from the registers inside your administrator scope. Your scope is the part of NSS you look after. A Sakha administrator sees the letters of that Sakha. A Sakha is a local branch. An administrator who looks after all of NSS sees every register. If you have no scope, the list is empty.$s$, NULL, NULL),

    -- ===== Finding a letter =====
    ('ADMIN_CORR_FIND', 1, $s$Press Correspondence in the menu. The Correspondence Register opens on the All tab.$s$, NULL, NULL),
    ('ADMIN_CORR_FIND', 2, $s$To see letters of one status, press Registered, Pending Action, Actioned or Closed. The list changes at once. It goes back to page 1. Press All to see every status again.$s$, NULL, NULL),
    ('ADMIN_CORR_FIND', 3, $s$To see one organization's register, type at least two letters of its name in Organization. Press the organization in the list that appears. The list offers only organizations inside your scope. Press Clear to remove this filter.$s$, NULL, NULL),
    ('ADMIN_CORR_FIND', 4, $s$To see only letters that came in, or only letters that went out, choose Inward or Outward in Direction. Choose All to remove this filter.$s$, NULL, NULL),
    ('ADMIN_CORR_FIND', 5, $s$The status tab, the organization and the direction work together. For example, Pending Action with Outward shows only sent letters that wait for action.$s$, NULL, NULL),
    ('ADMIN_CORR_FIND', 6, $s$There is no box for a subject or a reference number. Use the filters to make the list short. Then press Prev and Next to look through it.$s$, NULL, NULL),
    ('ADMIN_CORR_FIND', 7, $s$Press a row to open the letter. Press "← Back to list" at the top of the record page. The register opens again.$s$, NULL, NULL),

    -- ===== Choosing the register =====
    ('ADMIN_CORR_REGISTER', 1, $s$Every letter is kept in the register of one organization. Its reference number comes from that register. When you open Send Application or Receive Application, the form first asks which register you are filing for.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 2, $s$Sometimes you can file for only one organization. Then a line shows "Register" and the organization's name. At its right is a Change link. Press Change to search for another organization.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 3, $s$Sometimes you can file for more than one organization. Then the form shows "Filing For *" with tabs. A tab shows only for a kind of organization you can file for. The tabs are: Kendra, Anchalika/Zilla, Patha Chakra, Sakha, Mahila Sangha and Advisory Board. An administrator who looks after all of NSS can file for any of them. Other administrators see only their own.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 4, $s$Press a tab. If that kind has only one organization, it is chosen for you. If it has several, a list "Select organization…" appears under the tabs. Choose your organization from the list.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 5, $s$The organization you chose shows in a line with the word "Register". Press its "Search instead" link. A search box opens. The next step describes it.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 6, $s$The search box is titled "Register Organization *" ("Search by organization name…"). Type at least two letters. Press the organization in the list. Change and Search instead also open this box.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 7, $s$When you change the register, the recipient you picked is cleared. The choice of recipients depends on the register.$s$, NULL, NULL),
    ('ADMIN_CORR_REGISTER', 8, $s$Say you press Register & Send or Register Received Letter with no register chosen. A red message says "Select the register organization."$s$, NULL, NULL),

    -- ===== Receive =====
    ('ADMIN_CORR_RECEIVE', 1, $s$Use this for a letter that came to your organization, for example by post, e-mail or hand. Press "+ Receive Application" at the top right of the Correspondence Register. Only an administrator who may manage the register sees this button.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 2, $s$The list and filters go away. A card titled "Receive Application" opens. It has Cancel at its top right. Under the title is a strip that reads From, an arrow and To. From says "Fill in the sender below" until you name the sender. To shows your register's organization.$s$, 'admin-corr-receive-1.png', 'The Receive Application card'),
    ('ADMIN_CORR_RECEIVE', 3, $s$Choose the register as described in "Choosing which register to file in". The page does not ask for the direction. Receive Application always makes an INWARD letter.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 4, $s$"Date *" already shows today's date. Change it to the date on the letter if that is different. A date in the future is refused. A red message says so.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 5, $s$Choose the "Medium *". This is how the letter arrived. The first choice is already filled in. The list starts with Post, Email, Hand Delivery, Circular, Fax and Courier.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 6, $s$Type the "Subject *". It can have up to 255 characters. The box asks "What is this letter about?" You may also type "Remarks". This is optional and can have up to 2000 characters. The box says "Optional notes or context".$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 7, $s$Find the heading Sender. Choose the "Sender Type *": Person, Organization or External.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 8, $s$Choose Person. Type a name, a Person ID or a mobile number in "Sender (Person) *" ("Search by name, Person ID, mobile…"). Press the person in the list. Then choose "Capacity *". Choose Personal if the person wrote for himself or herself. Choose Organizational if the person wrote for an organization. For Organizational, a box "Acting For Organization *" appears. Search and press the organization.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 9, $s$Choose Organization. Search in "Sender (Organization) *" ("Search by organization name…"). Press the organization.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 10, $s$Choose External. Type the "External Sender Name *". If you know it, type the "External Sender Organization" too. External means anyone who is not in the system.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 11, $s$Press "+ More options" if you need more boxes. It opens these parts. First, the box "This was addressed to a specific person or outside party, not the organization generally". It adds a Recipient section (Recipient Type *: Person, Organization or External, with the matching search or name boxes). Second, the box "Correspondence date and received/sent date are different". It replaces the single date with "Correspondence Date *" and "Received/Sent Date *". Third, "Follow-up Date". Fourth, Responsible Party with "Responsible Person" and "— or Responsible Organization". Fill in only one of the two. Choosing one clears the other. Press "− Fewer options" to hide them again.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 12, $s$Press Register Received Letter. The button shows "Sending…" and turns grey while it works. Press Cancel to close the form without saving.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 13, $s$If something is missing, a red message appears at the top of the card. The messages are: "Select the register organization.", "Date is required.", "Correspondence date and received/sent date are required.", "Subject is required.", "Medium is required.", "Select the sender.", "Sender capacity (Personal/Organizational) is required.", "Select the organization the sender is acting for.", "Select the sender organization.", "Sender name is required for an external sender.", "Select the recipient.", "Select the recipient organization." and "Recipient name is required for an external recipient." The server may add its own reason. It shows in the same place.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 14, $s$When the letter is saved, the form closes. The list shows page 1 again. The letter has the status Registered. It has a reference number. The system makes the number from four parts: the register organization's short code, the letters IN, the financial year, and a running number. An example is NSS/IN/2026-27/003. A new count starts each financial year.$s$, NULL, NULL),
    ('ADMIN_CORR_RECEIVE', 15, $s$Sometimes the register organization has no short code yet. Then the letter cannot be saved. The red message says: "This organization has no short code assigned, so a correspondence reference number cannot be generated for it yet. Ask an NSS-wide admin to assign a short code to this organization first."$s$, NULL, NULL),

    -- ===== Send =====
    ('ADMIN_CORR_SEND', 1, $s$Use this for a letter that your organization is sending out. Press "+ Send Application" at the top right of the Correspondence Register. Only an administrator who may manage the register sees this button.$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 2, $s$A card titled "Send Application" opens. It has Cancel at its top right. Under the title is a strip that reads From, an arrow and To. From shows your register's organization. It says "Your organization" until you choose one. To says "Choose the recipient below" until you choose the recipient. The page does not ask for the direction. Send Application always makes an OUTWARD letter.$s$, 'admin-corr-send-1.png', 'The Send Application card'),
    ('ADMIN_CORR_SEND', 3, $s$Choose the register as described in "Choosing which register to file in". For a Kendra, Anchalika Sangha or Zilla Sangha register only, one more box appears: "Send as a circular — one letter to every organization of a type under this one". See "Sending a circular to many organizations". Leave it empty for an ordinary letter.$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 4, $s$Fill in "Date *". Today's date is already there. Then fill in "Medium *" and "Subject *". If you wish, fill in "Remarks". Do it the same way as in "Registering a letter you received (Receive Application)".$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 5, $s$Find the heading Recipient. Choose the "Recipient Type *": Person, Organization or External. At first Organization is chosen.$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 6, $s$Choose Person. Type a name, a Person ID or a mobile number in "Recipient (Person) *". Press the person in the list.$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 7, $s$Choose Organization. Type part of the name in "Recipient (Organization) *" ("Search organizations under this register…"). Press the organization. A note says "Only organizations under" the register "can be picked here." So you can write only to organizations below your register. A Sakha, Patha Chakra, Anchalika Sangha, Zilla Sangha or Advisory Board register can also write to the Kendra. Sometimes the register has no organizations below it. Then the note says it "has no child organizations — use a Person or External recipient instead."$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 8, $s$Choose External. Type the "External Recipient Name *". If you know it, type the "External Recipient Organization" too.$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 9, $s$Press "+ More options" if you need more boxes. It opens these parts. First, the box "This was sent by a specific person or outside party, not the organization generally". It adds a Sender section (Sender Type *, with the same boxes as when receiving, including Capacity * and Acting For Organization * for a person). Second, the box "Correspondence date and received/sent date are different". Third, "Follow-up Date". Fourth, Responsible Party ("Responsible Person" or "— or Responsible Organization"). This is optional. You can set it later too. If you do not tick the sender box, the sender is your organization.$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 10, $s$Press Register & Send. The button shows "Sending…" while it works. Press Cancel to close the form without saving. The red messages are the same as those in "Registering a letter you received (Receive Application)". For the recipient, they are: "Select the recipient.", "Select the recipient organization." and "Recipient name is required for an external recipient."$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 11, $s$When the letter is saved, the form closes. The list shows page 1 again. The letter has the status Registered. It has a reference number. An example is NSS/OUT/2026-27/003. It says OUT instead of IN.$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 12, $s$Say the recipient is another NSS organization. Then the system files a copy in that organization's own register by itself. The copy is an INWARD letter with its own number. You do nothing more. This is called dispatching. Sometimes the copy cannot be made, for example when the recipient organization has no short code yet. Your letter is still saved. It shows "Not yet dispatched". See "Dispatching a letter to the recipient's register".$s$, NULL, NULL),
    ('ADMIN_CORR_SEND', 13, $s$A person or an outside party has no register in the system. A letter to them is saved as one record only.$s$, NULL, NULL),

    -- ===== Circular =====
    ('ADMIN_CORR_CIRCULAR', 1, $s$A circular is one letter that goes to every organization of one kind below yours. An example is every Sakha under an Anchalika Sangha. A Sakha is a local branch. Press "+ Send Application". Choose a register that is a Kendra, an Anchalika Sangha or a Zilla Sangha. Other registers do not show the circular box.$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 2, $s$Tick "Send as a circular — one letter to every organization of a type under this one". The Recipient section goes away. A list "Send To Every *" appears. It says "Select organization type…".$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 3, $s$Choose the kind of organization. The list offers only the kinds that really exist below the register you chose. Nilachala Kutira, Smruti Mandira and the Advisory Board are never offered. A note says: "Sent individually to every active organization of this type under" your organization "— each gets its own reference number in its own register." The To strip reads "All" and then the kind, "under this organization".$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 4, $s$Fill in "Date *", "Medium *" and "Subject *". If you wish, fill in "Remarks". Press "+ More options" if you want to set the "Follow-up Date" or split the dates. Your organization is always the sender of a circular. So the box for a specific sender is not offered. The Responsible Party boxes are not used for a circular.$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 5, $s$Press Send Circular. If you did not choose a type, a red message says "Select which organization type to send to." The other messages are "Select the register organization.", "Date is required.", "Subject is required." and "Medium is required."$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 6, $s$A green message says "Circular sent to" and a number, then "organization(s)." The form closes. The list goes back to page 1.$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 7, $s$Here is what the system makes for each organization. It makes one OUTWARD letter in your register, with its own number. It makes one INWARD letter in that organization's own register, with its own number. The two letters are linked. Every active organization of that kind below you is included, however far down it is.$s$, NULL, NULL),
    ('ADMIN_CORR_CIRCULAR', 8, $s$Sometimes nothing can be sent. Then a red message tells you. "This organization has no descendant organizations to send a circular to." means there are no organizations below the register. "No active" and then the type and "organizations found under this organization." means none of that kind exists. In both cases nothing is made.$s$, NULL, NULL),

    -- ===== Record page tour =====
    ('ADMIN_CORR_RECORD', 1, $s$Press a row in the Correspondence Register. A turning circle shows while the letter loads. Then the page opens. At the top left you see "← Back to list". Press it to go back to the list. If the letter cannot load, a red message says why.$s$, 'admin-corr-record-1.png', 'The record page of a letter'),
    ('ADMIN_CORR_RECORD', 2, $s$Look at the top card. It shows the letter's reference number in big letters. Under it is the name of the register organization that holds the letter. At the right are two tags: the direction (INWARD or OUTWARD) and the status. A Reply button is there too. Only an administrator who may manage the register sees Reply. See "Replying to a letter".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 3, $s$The card lists these facts: Correspondence Date; Received/Sent Date; Follow-up Date (a dash when none was set); Medium (shown as a code, for example HAND_DELIVERY); and Subject. Remarks shows only when the letter has remarks.$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 4, $s$Sender shows the kind (PERSON, ORGANIZATION or EXTERNAL), a colon and the name. For a person, Sender Capacity shows PERSONAL or ORGANIZATIONAL. For ORGANIZATIONAL, the organization's name is in brackets. "Sender Local Sakha No. (at time of filing)" shows when the number was saved at filing time.$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 5, $s$Recipient shows the kind, a colon and the name.$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 6, $s$"Recipient's Own Register" shows only for an OUTWARD letter sent to an organization. If the copy exists, it says "Dispatched as inward". The copy's reference number is a link. Then it says "in" and the organization's name and "'s register." Press the number to open the copy. If there is no copy, it says "Not yet dispatched —". It also says the organization "has no inward copy of this letter in their own register". An administrator who may manage the register sees the button "Dispatch to Recipient Register". See "Dispatching a letter to the recipient's register".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 7, $s$"Source" shows on an INWARD letter that was made from an outward letter. It says "Dispatched from outward". The number of that letter is a link.$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 8, $s$"In Reply To" shows when the letter is a reply. The number of the letter it answers is a link.$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 9, $s$"Responsible Party" shows only the kind: Person, Organization or Not assigned. It does not show the name.$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 10, $s$"Reassign Responsible Party" is a card. An administrator who may manage the register sees it. See "Assigning or changing the responsible party".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 11, $s$"Documents" lists the documents joined to the letter. It has a "+ Add Document" link. An administrator who may manage the register sees the link. See "Attaching a document to a letter".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 12, $s$"Finance References" lists the money records noted for the letter. It has a "+ Add Reference" link. See "Adding a finance reference to a letter".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 13, $s$"History" shows the "Reply Thread" and the "Activity" of the letter. See "Reading a letter's reply thread and activity".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 14, $s$A letter that is Actioned or Closed also shows "Close or reopen". See "The four statuses of a letter and how they change".$s$, NULL, NULL),
    ('ADMIN_CORR_RECORD', 15, $s$Someone else may change this letter while you look at it. Then the page refreshes by itself. It does not refresh while a form on the page is open.$s$, NULL, NULL),

    -- ===== Reply =====
    ('ADMIN_CORR_REPLY', 1, $s$Open the letter you want to answer. Press Reply at the top right of its card. Only an administrator who may manage the register sees this button.$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 2, $s$The Send Application or Receive Application form opens. Some boxes are already filled in. A reply to a received letter is an outward letter (Send Application). A reply to a letter that was sent is an inward letter (Receive Application). A line at the top says "Replying to" and the number of the letter.$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 3, $s$The register is the same register that holds the first letter. The Subject is the first subject with "Re: " in front. The other side is filled in from the first letter. Its sender becomes the recipient. Or its recipient becomes the sender.$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 4, $s$Check the Date. Choose the Medium. Change the Subject if you want. If the sender is a person, choose "Capacity *" again. It is not copied. Fill in anything else you need. Do it the same way as in "Registering a letter you sent (Send Application)".$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 5, $s$Press Register & Send (or Register Received Letter). The reply is a letter of its own with its own number. It is linked to the first letter. The reply now shows "In Reply To".$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 6, $s$The first letter moves to Actioned by itself. This happens if it was Registered or Pending Action, and the reply is filed in the same register. A letter that is already Actioned stays as it is. A Closed letter is never reopened by a reply.$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 7, $s$You must be allowed to work in the register of the first letter. You must be allowed to work in the register of the reply too. If not, a red message tells you so.$s$, NULL, NULL),
    ('ADMIN_CORR_REPLY', 8, $s$The letters of one talk appear together. Look under History, in Reply Thread.$s$, NULL, NULL),

    -- ===== Dispatch =====
    ('ADMIN_CORR_DISPATCH', 1, $s$You do not need this most of the time. When you register an outward letter to another NSS organization, its copy is filed in that organization's register by itself. Use this only when a letter shows "Not yet dispatched".$s$, NULL, NULL),
    ('ADMIN_CORR_DISPATCH', 2, $s$Open the letter. Find "Recipient's Own Register". The page says "Not yet dispatched —". It also says the recipient "has no inward copy of this letter in their own register". Only an administrator who may manage the register sees the button.$s$, NULL, NULL),
    ('ADMIN_CORR_DISPATCH', 3, $s$Press "Dispatch to Recipient Register". The button shows "Dispatching…" while it works.$s$, NULL, NULL),
    ('ADMIN_CORR_DISPATCH', 4, $s$The line changes to "Dispatched as inward". The new number follows as a link. The copy is an INWARD letter in the recipient's register. It has its own number. It has the same subject and remarks. Its date received is today. Its status is Registered.$s$, NULL, NULL),
    ('ADMIN_CORR_DISPATCH', 5, $s$Sometimes it cannot be done. Then a red message appears under the button. "This record has already been dispatched." means a copy already exists. "Cannot dispatch a letter to its own sending organization." means the recipient is the register's own organization. If the recipient organization has no short code, the message says: "This organization has no short code assigned, so a correspondence reference number cannot be generated for it yet. Ask an NSS-wide admin to assign a short code to this organization first." Ask that administrator to assign the code. Then press the button again.$s$, NULL, NULL),
    ('ADMIN_CORR_DISPATCH', 6, $s$Only an outward letter to an organization can be dispatched. A letter to a person or an outside party has no recipient register. So this part does not show for it.$s$, NULL, NULL),

    -- ===== Responsible party =====
    ('ADMIN_CORR_RESPONSIBLE', 1, $s$The responsible party is the person or organization that must act on the letter. Open the letter. Find the card "Reassign Responsible Party". An administrator who may manage the register sees it.$s$, 'admin-corr-responsible-1.png', 'The Reassign Responsible Party card'),
    ('ADMIN_CORR_RESPONSIBLE', 2, $s$In "Assign", choose Person, Organization or Clear.$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 3, $s$Choose Person. Type a name, a Person ID or a mobile number in "Person". Press the person in the list.$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 4, $s$Choose Organization. Type at least two letters of the name in "Organization". Press the organization in the list.$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 5, $s$Choose Clear to remove the responsible party. You do not need a search box for this.$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 6, $s$Press Save. The button shows "Saving…" while it works. Say you chose Person or Organization but picked no one. Then a red message says "Select the responsible person." or "Select the responsible organization."$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 7, $s$No green message appears. The page changes instead. "Responsible Party" shows Person, Organization or Not assigned. The card goes back to how it first looked.$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 8, $s$A Registered letter moves to Pending Action by itself as soon as you assign a person or an organization. Clearing does not change the status. A letter in any other status keeps its status.$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 9, $s$Only someone the letter is directed at may do this. That is the current responsible person. Or it is the recipient, when the recipient is a person. Or it is a seated office-bearer of the governing body of the recipient organization. An ordinary member does not count. Being an administrator with scope is not enough. This is true even for the NSS ERP Administrator. Any other administrator sees a red message: "This correspondence record is not directed at you, so you cannot reassign responsibility for this correspondence record."$s$, NULL, NULL),
    ('ADMIN_CORR_RESPONSIBLE', 10, $s$There is one exception. Sometimes the recipient is an outside party. Or the recipient is an organization of a kind that has no governing body in the system. Then nobody can be directed at. In that case, any administrator who may manage the register and whose scope covers it can do this.$s$, NULL, NULL),

    -- ===== Statuses =====
    ('ADMIN_CORR_STATUS', 1, $s$Every letter has one of four statuses. A tag shows it in the list and on the record page. REGISTERED means just filed. PENDING_ACTION means someone is responsible and must act. ACTIONED means the action is done. CLOSED means finished. The status tabs of the register use the same four names. They are written Registered, Pending Action, Actioned and Closed.$s$, NULL, NULL),
    ('ADMIN_CORR_STATUS', 2, $s$A new letter always starts as Registered. You cannot choose another status when you file it.$s$, NULL, NULL),
    ('ADMIN_CORR_STATUS', 3, $s$Registered becomes Pending Action by itself when you assign a responsible person or organization. See "Assigning or changing the responsible party".$s$, NULL, NULL),
    ('ADMIN_CORR_STATUS', 4, $s$Registered or Pending Action becomes Actioned by itself when a reply is filed in the same register. See "Replying to a letter".$s$, NULL, NULL),
    ('ADMIN_CORR_STATUS', 5, $s$You make the other two moves by hand. Use the "Close or reopen" row of the letter. On an Actioned letter, press "Close this letter". On an Actioned or Closed letter, press "Reopen…". A box opens. Type why you reopen it. This is required. Press "Reopen letter". The letter goes back to Pending Action. Press Cancel to close the box. Only the person the letter is directed to may do this. Anyone else sees the reason in a red message.$s$, 'admin-corr-reopen-1.png', 'The Reopen box of an Actioned letter'),
    ('ADMIN_CORR_STATUS', 6, $s$The same people who may assign a responsible party are the only ones who may change a status. (See that topic.) Moving to the same status is refused. Moving to a status that is not allowed is refused. To move a Registered letter to Pending Action, it needs a responsible person or organization.$s$, NULL, NULL),
    ('ADMIN_CORR_STATUS', 7, $s$Every change of status is written down. Look under History, in Activity.$s$, NULL, NULL),

    -- ===== Documents =====
    ('ADMIN_CORR_DOCUMENT', 1, $s$Open the letter. Find the card "Documents". It lists what is joined to the letter. When there is nothing, a line says "No documents attached." Press "+ Add Document" at the right of the heading. The link now says Cancel. Only an administrator who may manage the register sees it.$s$, NULL, NULL),
    ('ADMIN_CORR_DOCUMENT', 2, $s$Look at "Document". Say you may browse the system's documents. Then choose one from the list "Select…". Each choice shows the document's name, its type and its number. Say you may not browse them. Then a note says "You do not have permission to browse the document catalog — enter the document reference number directly below." A box with "Document reference number" appears. Type the document's reference number in it.$s$, NULL, NULL),
    ('ADMIN_CORR_DOCUMENT', 3, $s$Choose the "Purpose". The choices are Original, Response, Attachment and Supporting. Original means the letter itself. It is chosen at first.$s$, NULL, NULL),
    ('ADMIN_CORR_DOCUMENT', 4, $s$Press Save. The button shows "Saving…" while it works. If you chose nothing, a red message says "Select or enter a document reference number."$s$, NULL, NULL),
    ('ADMIN_CORR_DOCUMENT', 5, $s$The form closes. The document shows at the top of the list. You see a tag with the purpose, the document's identifier, and the date it was joined.$s$, NULL, NULL),
    ('ADMIN_CORR_DOCUMENT', 6, $s$You can join a document to a letter in any status, even Closed. It does not change the status. The document must already be in the system. This card does not upload files. Say you may not see the list. Then the card says "You do not have permission to view attached documents."$s$, NULL, NULL),

    -- ===== Finance references =====
    ('ADMIN_CORR_FINANCE', 1, $s$Open the letter. Find the card "Finance References". It lists the money records noted for the letter. Or it says "No finance references." Press "+ Add Reference" at the right of the heading. The link now says Cancel. Only an administrator who may manage the register sees it.$s$, NULL, NULL),
    ('ADMIN_CORR_FINANCE', 2, $s$A note on the card explains something. The number you type is only a reference. The page does not look it up. It does not check that it exists. Type it exactly as you have it.$s$, NULL, NULL),
    ('ADMIN_CORR_FINANCE', 3, $s$Type the "Financial transaction reference number (free-form — not checked)". The box shows "UUID" as an example of what to type. Choose the "Relationship Type": Payment, Receipt, Refund, Tax, Adjustment or Other. It tells how the letter belongs to the money record.$s$, NULL, NULL),
    ('ADMIN_CORR_FINANCE', 4, $s$Press Save. The button shows "Saving…" while it works. If one box is empty, a red message says "Financial transaction reference is required." or "Relationship type is required." Sometimes the server does not accept the value. Then its reason shows in red in the same place.$s$, NULL, NULL),
    ('ADMIN_CORR_FINANCE', 5, $s$The form closes. The reference shows at the top of the list. You see a tag with the relationship, the number, and the date it was added.$s$, NULL, NULL),
    ('ADMIN_CORR_FINANCE', 6, $s$Say you may not see the list. Then the card says "You do not have permission to view finance references."$s$, NULL, NULL),

    -- ===== History =====
    ('ADMIN_CORR_HISTORY', 1, $s$Open the letter. Go to the bottom card, "History". A turning circle shows while it loads. Say you may not see it. Then a red message says "You do not have permission to view this record's history."$s$, NULL, NULL),
    ('ADMIN_CORR_HISTORY', 2, $s$"Reply Thread" shows only when the letter is part of a chain of replies. It lists the letters of the chain. The oldest is first. Each line has the reference number as a link, a status tag and the subject. Press a number to open that letter. The line with "(this letter)" is the one you are reading.$s$, NULL, NULL),
    ('ADMIN_CORR_HISTORY', 3, $s$"Activity" lists everything that was done to this letter. Each entry has a tag (for example CREATE or UPDATE). It has a sentence that says what happened. It has the date. After a dash, it has the name of the person who did it.$s$, NULL, NULL),
    ('ADMIN_CORR_HISTORY', 4, $s$When nothing has been written down, the page says "No activity recorded yet."$s$, NULL, NULL),
    ('ADMIN_CORR_HISTORY', 5, $s$You cannot change or delete History on this page.$s$, NULL, NULL),

    -- ===== Members' applications =====
    ('ADMIN_CORR_APPLICATIONS', 1, $s$A member can send an application from the member pages. See the Applications page of the member guide. It is filed in the register of the member's own Sakha. A Sakha is a local branch. It is an OUTWARD letter. It has today's date. The member is the sender, in a personal capacity. The medium is Hand Delivery. The status is Registered.$s$, NULL, NULL),
    ('ADMIN_CORR_APPLICATIONS', 2, $s$An administrator whose scope covers that Sakha finds it in the Correspondence Register like any other letter. Open it the same way.$s$, NULL, NULL),
    ('ADMIN_CORR_APPLICATIONS', 3, $s$Sometimes the member's application needs approval in steps. While the first step is open, the Sakha President is shown as the responsible party. When the first step is approved, the responsible party becomes the person at the second step. When a step is rejected, the responsible party is cleared. When the last step is approved, a letter that is still Registered moves to Pending Action.$s$, NULL, NULL),
    ('ADMIN_CORR_APPLICATIONS', 4, $s$The Sakha President and the Kendra office-bearer decide the steps on their own pages. They do not decide them in the register. The record page in the register does not list the steps.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_CORR_NO_BUTTONS', 'ADMIN', 'CORRESPONDENCE_VIEW',
     $q$Why can I see the register but not the buttons + Send Application, + Receive Application, Reply or Save?$q$,
     $a$You may look at the register, but you may not manage it. Only an administrator who may manage the letter register sees the buttons that make or change a letter, a document or a finance reference. Ask the person who gives out roles if you need this.$a$, 'en', 600),
    ('ADMIN_FAQ_CORR_SHORT_CODE', 'ADMIN', 'CORRESPONDENCE_MANAGE',
     $q$A letter will not save and the message says the organization has no short code. What do I do?$q$,
     $a$Every reference number starts with the short code of the register organization. If the organization has no code, no number can be made. The message says: "This organization has no short code assigned, so a correspondence reference number cannot be generated for it yet. Ask an NSS-wide admin to assign a short code to this organization first." Wait until the code is assigned. Then register the letter again. A sent letter may not have been copied into the recipient's register. Send that copy later with the button "Dispatch to Recipient Register".$a$, 'en', 601),
    ('ADMIN_FAQ_CORR_NOT_DIRECTED', 'ADMIN', 'CORRESPONDENCE_MANAGE',
     $q$Why does it say "This correspondence record is not directed at you" when I assign a responsible party?$q$,
     $a$Only the people the letter is directed at may change who is responsible. They are the current responsible person, the recipient if a person, or a seated office-bearer of the recipient organization's governing body. Being an administrator is not enough. Ask one of them to do it.$a$, 'en', 602),
    ('ADMIN_FAQ_CORR_CLOSE', 'ADMIN', 'CORRESPONDENCE_VIEW',
     $q$How do I close a letter, or reopen a closed one?$q$,
     $a$Open the letter. When it is Actioned, press "Close this letter". To bring an Actioned or Closed letter back, press "Reopen…". Type the reason. Press "Reopen letter". A letter moves to Pending Action when you assign a responsible party. It moves to Actioned when a reply is filed.$a$, 'en', 603),
    ('ADMIN_FAQ_CORR_NO_CIRCULAR', 'ADMIN', 'CORRESPONDENCE_MANAGE',
     $q$Why is the box "Send as a circular" not on my form?$q$,
     $a$The box shows only on Send Application. It shows only when the register you chose is a Kendra, an Anchalika Sangha or a Zilla Sangha. A Sakha or Patha Chakra register never shows it. Look at the line or tabs at the top of the form to check which register you chose.$a$, 'en', 604),
    ('ADMIN_FAQ_CORR_MISSING_LETTER', 'ADMIN', 'CORRESPONDENCE_VIEW',
     $q$I cannot find a letter in the register. Why?$q$,
     $a$Check three things. First, the status tab at the top may be set to one status. Press All. Second, the Organization filter may show another register. Press Clear. Third, the Direction filter may be set to Inward or Outward. Choose All. You also see only the registers inside your administrator scope. A letter filed in another organization's register is not shown to you.$a$, 'en', 605)
ON CONFLICT (faq_code, language_code) DO NOTHING;
