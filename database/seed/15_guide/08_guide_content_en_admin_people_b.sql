-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Admin "People" screens (part B: directories and organizations)
-- File: 08_guide_content_en_admin_people_b.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read from frontend/admin.html, frontend/assets/js/admin.js,
-- nss-person-info.js and nss-config.js (tabs personDir, memberDir, orgHierarchy, assignSakha, organizations and
-- createOrg, and the Profile Details and Aadhaar windows) and from api/routers/admin.py, person.py, membership.py,
-- membership_status.py and api/services/org_reparent_service.py, membership_status_service.py on 2026-12-05.
-- Replaces the short topics ADMIN_FIND_MEMBER, ADMIN_FIND_PERSON and ADMIN_ORGANIZATION_HIERARCHY of file 01.
-- Setting a short code is covered by ADMIN_SET_SAKHA_SHORT_CODE in file 02 and is not repeated here.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('ADMIN_DIR_PERSON_TOUR', 'ADMIN', 'People', 'Person Directory section by section',
     $t$Every part of the Person Directory: search, filters, the list and the opened person.$t$,
     'PERSON_VIEW', 'en', 350),
    ('ADMIN_DIR_PERSON_EDIT', 'ADMIN', 'People', 'Correcting a person''s details',
     $t$Change a person's name, contact details or Aadhaar number in the Profile Details window.$t$,
     'PERSON_MANAGE', 'en', 351),
    ('ADMIN_DIR_PERSON_AADHAAR', 'ADMIN', 'People', 'Revealing a person''s full Aadhaar number',
     $t$See the whole number when only the last four digits are shown. Each reveal is recorded.$t$,
     'PERSON_VIEW_SENSITIVE', 'en', 352),
    ('ADMIN_DIR_MEMBER_TOUR', 'ADMIN', 'People', 'Member Directory section by section',
     $t$Every part of the Member Directory: status tiles, filters, the list and the opened member.$t$,
     'MEMBERSHIP_VIEW', 'en', 353),
    ('ADMIN_DIR_MEMBER_STATUS_REQUEST', 'ADMIN', 'People', 'Asking for a change of membership status',
     $t$Ask for a member to be marked Suspended, Lapsed, Expelled, Deceased or Active again.$t$,
     'MEMBERSHIP_VIEW', 'en', 354),
    ('ADMIN_DIR_MEMBER_STATUS_DECIDE', 'ADMIN', 'People', 'Approving, rejecting or cancelling a status change',
     $t$For the Parichalak and the Kendra President, and for the person who asked.$t$,
     'MEMBERSHIP_VIEW', 'en', 355),
    ('ADMIN_DIR_MEMBER_PATRA_CORRECT', 'ADMIN', 'People', 'Correcting a Parichaya Patra or Anumati Patra number',
     $t$Fix a card number that was typed wrongly.$t$,
     'MEMBERSHIP_MANAGE', 'en', 356),
    ('ADMIN_DIR_MEMBER_TRANSFER_NOTICE', 'ADMIN', 'People', 'The Sakha Transfer and Apply for Darshak buttons',
     $t$What these two buttons do in the Member Directory, and where the real request is made.$t$,
     'MEMBERSHIP_VIEW', 'en', 357),
    ('ADMIN_DIR_HIERARCHY_TOUR', 'ADMIN', 'People', 'Organization Hierarchy section by section',
     $t$Walk down the organization tree, level by level.$t$,
     'ORGANIZATION_VIEW', 'en', 358),
    ('ADMIN_ORGS_ASSIGN_TOUR', 'ADMIN', 'People', 'Assign Sakhas to Anchalika/Zilla Sangha section by section',
     $t$Every part of the screen that places each Sakha under an Anchalika or Zilla Sangha.$t$,
     'ORGANIZATION_VIEW', 'en', 359),
    ('ADMIN_ORGS_ASSIGN_MOVE', 'ADMIN', 'People', 'Moving a Sakha under an Anchalika or Zilla Sangha',
     $t$A direct change for some administrators, a request that needs four approvals for everyone else.$t$,
     'ORGANIZATION_VIEW', 'en', 360),
    ('ADMIN_ORGS_ASSIGN_CANCEL', 'ADMIN', 'People', 'Cancelling a request to move a Sakha',
     $t$Withdraw a move request that is still waiting for approval.$t$,
     'ORGANIZATION_VIEW', 'en', 361),
    ('ADMIN_ORGS_LIST_TOUR', 'ADMIN', 'People', 'Organizations section by section',
     $t$Every part of the Organizations list: search, sorting, the organization card and its buttons.$t$,
     'ORGANIZATION_VIEW', 'en', 362),
    ('ADMIN_ORGS_EDIT', 'ADMIN', 'People', 'Editing an organization''s details',
     $t$Change an organization's name, address and contact details.$t$,
     'ORGANIZATION_MANAGE', 'en', 363),
    ('ADMIN_ORGS_CREATE_TOUR', 'ADMIN', 'People', 'Create Organization section by section',
     $t$Every field of the Create New Organization form and which ones change with the type.$t$,
     'PERSON_MANAGE', 'en', 364),
    ('ADMIN_ORGS_CREATE', 'ADMIN', 'People', 'Creating an Anchalika, Zilla, Patha Chakra or Sakha',
     $t$Add a new organization and see what happens when you save.$t$,
     'PERSON_MANAGE', 'en', 365),
    ('ADMIN_ORGS_CREATE_WING', 'ADMIN', 'People', 'Creating a Kumari Sangha or Sevak Sangha',
     $t$Add a wing to an existing Sakha.$t$,
     'PERSON_MANAGE', 'en', 366)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== Person Directory: the tour =====
    ('ADMIN_DIR_PERSON_TOUR', 1, $s$Press Person Directory in the left menu of the Admin Console, under Directories & Reference. The page is titled Person Directory. At its top right a count says "N shown", or "N of M shown — refine filters to see the rest" when more people match than the list can hold. The list holds at most 500 people.$s$, 'admin-screen-personDir.png', 'The Person Directory'),
    ('ADMIN_DIR_PERSON_TOUR', 2, $s$Who you see: an administrator with reach over the whole of NSS sees every person. An administrator limited to certain organizations sees only the people whose active membership is inside those organizations. A person with no active membership yet, for example someone who has registered but is not approved, is not shown to a limited administrator.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_TOUR', 3, $s$Search: type a name, Person ID, mobile number or email. The box says "Name, Person ID, mobile or email (min 2 chars)". Nothing happens while only one character is typed. The list updates a moment after you stop typing, or at once when you press Enter. A name matches when it starts with what you typed, or when it is spelled almost the same. Person ID, mobile and email match when they start with what you typed.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_TOUR', 4, $s$Gender, Marital Status and Blood Group are three lists, each starting at All. Choose a value in any of them and the list changes at once. They work together with the search box.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_TOUR', 5, $s$Clear: grey until you have typed a search, chosen a filter or sorted a column. Press it to empty the search box, set the three lists back to All, remove the sorting and close any opened person.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_TOUR', 6, $s$Column headings: Person (with a small "ID" beside it), Gender, Marital, Blood, Mobile and Email. Press a heading to sort by it, press it again to reverse the order. The sign ↕ means not sorted, ↑ means A to Z, ↓ means Z to A. Press the small "ID" to sort by Person ID. Sorting is done on the whole register, so the first 500 people in the chosen order are shown.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_TOUR', 7, $s$Each row shows a round badge with the person's initials, the full name, the Person ID under it, Gender, Marital, Blood, Mobile (with its country code) and Email. A dash (—) means nothing is recorded. If nobody matches, the list says "No persons found." A red message "You do not have permission to view persons." appears if your account is not allowed to see this list.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_TOUR', 8, $s$Press a row to open the person just below it. Press the same row again to close it. A small line at the bottom of the list says "Select a person to expand full details" while nobody is open.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_TOUR', 9, $s$The opened person has a heading with the initials, the full name, the Person ID and the gender. A small spinner turns while the details load. At the right of the heading, an administrator who may manage users or persons sees the Edit details button. See "Correcting a person's details".$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_TOUR', 10, $s$Details: Person ID, then Date of Birth, Gender, Marital Status, Blood Group, Mobile, Email, Emergency Contact (name, relationship and phone) and Remarks. Only the lines that have a value are shown.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_TOUR', 11, $s$Aadhaar: when a number is on file and you are allowed to see it, a line shows "XXXX-XXXX-" and the last four digits, with "(full number on file)" if the whole number is stored. Administrators who are not allowed see no Aadhaar line at all. A Reveal Aadhaar button may follow. See "Revealing a person's full Aadhaar number".$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_TOUR', 12, $s$Addresses: if the person has addresses, a section titled Addresses shows one small card for each. A card shows the kind of address, a green "Primary" tag on the main one, the street lines, then the city or village, district, state, PIN code and country.$s$, NULL, NULL),

    -- ===== Person Directory: correcting details =====
    ('ADMIN_DIR_PERSON_EDIT', 1, $s$Only an administrator who may manage users or persons sees the Edit details button. You can edit only people inside your own reach. For anyone else a red message says "You can only edit profile details within your admin scope."$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_EDIT', 2, $s$Press Edit details on the opened person in the Person Directory or in the Member Directory. The same window also opens from the Profile details button on an account's details page. It is titled Profile Details and shows the person's name. A spinner shows while it loads.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_EDIT', 3, $s$The window first shows the details to read: Full Name, Date of Birth, Gender, Marital Status, Blood Group, Mobile, Email, Emergency Contact, Remarks, and the Aadhaar line if there is one. Close shuts the window. You can also press outside the window or the Esc key.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_EDIT', 4, $s$Press Edit at the top right of the window. The window now shows boxes: First Name * (required), Middle Name, Last Name, Date of Birth (a calendar; a date after today is not allowed), Gender, Marital Status and Blood Group (each a list that starts at "Select..."), Mobile Number (a short box for the country code, "+91", then the number), Email, Emergency Contact Name, Emergency Contact Phone, Relationship and Remarks.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_EDIT', 5, $s$Below them: "Aadhaar number (optional)". If a number is on file, a note says "Currently on file: XXXX-XXXX-" and the last four digits, and "(full number on file). Leave blank to keep it." Type the 12 digits as XXXX XXXX XXXX; spaces appear by themselves. A grey note says "Stored encrypted and used only by authorised administrators."$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_EDIT', 6, $s$If the number is not acceptable, a red note says "Aadhaar number must be exactly 12 digits (spaces or hyphens allowed), must not start with 0 or 1 and must pass the Verhoeff checksum." The number is stored only for one person: if it already belongs to another person, a red message says "This Aadhaar number is already on record for another person. If you are already registered, contact your Sakha administrator."$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_EDIT', 7, $s$To remove a stored number, tick "Clear stored Aadhaar". The Aadhaar box then turns grey. Leaving the box empty without ticking this changes nothing.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_EDIT', 8, $s$"Reason for Correction (optional, recorded in audit log)": you may write why you are changing the details, for example "corrected spelling per Aadhaar". The reason is kept in the audit log.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_EDIT', 9, $s$Press Save. The button stays grey while First Name is empty. If First Name is empty a red message says "First name is required." A green message says "Profile updated." and the window shows the new details to read. The directory and any open account page show the new details too. Cancel (top right) throws away your changes and returns to reading.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_EDIT', 10, $s$If something is refused, a red message in the window says why, for example a mobile number that is not valid for its country code, or an email that is not an email address.$s$, NULL, NULL),

    -- ===== Person Directory: Aadhaar reveal =====
    ('ADMIN_DIR_PERSON_AADHAAR', 1, $s$The Reveal Aadhaar button appears next to the masked number only for an administrator who holds the permission to view sensitive personal details, and only when the whole number is stored (the line says "(full number on file)"). You find it on the opened person in the Person Directory, and in the Profile Details window.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_AADHAAR', 2, $s$Press Reveal Aadhaar. A box titled Reveal Aadhaar asks: "This reveal is recorded in the audit log. Show the full Aadhaar number?" with the buttons Reveal and Cancel. Cancel closes the box and nothing is shown.$s$, 'admin-aadhaar-confirm-1.png', 'The Reveal Aadhaar question box'),
    ('ADMIN_DIR_PERSON_AADHAAR', 3, $s$Press Reveal. A window titled Aadhaar number opens with the person's name and, in large type, the 12 digits in groups of four. Under it: "This reveal has been recorded in the audit log. Close this window when done."$s$, 'admin-aadhaar-reveal-1.png', 'The Aadhaar number window'),
    ('ADMIN_DIR_PERSON_AADHAAR', 4, $s$Press Close when you have read it. The number is wiped from the screen as the window closes and is never shown again unless you reveal it again.$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_AADHAAR', 5, $s$If it cannot be shown, a red message appears in the window: "You are not permitted to view this person's Aadhaar number." (the person is outside your reach), "No full Aadhaar number is on record for this person.", "Too many reveal requests. Please wait a minute and try again." (there is a limit on reveals per minute), "The stored Aadhaar number could not be read. Contact the system administrator." or "Unable to connect to server."$s$, NULL, NULL),
    ('ADMIN_DIR_PERSON_AADHAAR', 6, $s$Every reveal is written to the audit log with who did it and for which person, but not the number itself. To add, replace or remove a number, see "Correcting a person's details".$s$, NULL, NULL),

    -- ===== Member Directory: the tour =====
    ('ADMIN_DIR_MEMBER_TOUR', 1, $s$Press Member Directory in the left menu of the Admin Console, under Directories & Reference. The page is titled Member Directory. At its top right a count says "N shown", or "N of M shown — refine filters to see the rest" when more members match than the list can hold (at most 500).$s$, 'admin-screen-memberDir.png', 'The Member Directory'),
    ('ADMIN_DIR_MEMBER_TOUR', 2, $s$Who you see: an administrator with reach over the whole of NSS sees every member. An administrator limited to certain organizations sees only the members who belong to those organizations.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 3, $s$Status tiles across the top: first "Total members", then one tile for each membership status: Active, Suspended, Lapsed, Expelled and Deceased, each with its number. The numbers follow your search and your other filters, but not the status itself. Press a tile to list only members of that status; the chosen tile is highlighted. Press the same tile again, or "Total members", to see all statuses.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 4, $s$Search: type a name, Sangha Sevi ID, Person ID, Sakha ID, mobile number, email, Sakha number or Kendra number. The box says "Name, SS / Person / Sakha ID, mobile, email, Sakha or Kendra No. (min 2 chars)". Nothing happens while only one character is typed. The list updates a moment after you stop typing, or at once when you press Enter.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 5, $s$Four lists, each starting at All: Membership Type (for example Darshaka, Regular Member, Associate Member), Membership Status (the five statuses above), Org Type and Org Name. A change applies at once.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 6, $s$Org Name is grey until you choose an Org Type, and says "Select an Org Type first" under it. When you choose an Org Type, the Org Name list shows only organizations of that type. If that type has only one organization, it is already chosen for you and the note says "Only one organization of this type".$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 7, $s$Clear: grey until you have typed a search, chosen a filter or sorted a column. Press it to empty the search, set all four lists back to All, remove the sorting and close any opened member.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 8, $s$Column headings: Member (with a small "ID" beside it for the Sangha Sevi ID), Type, Membership Status, Sakha, Sakha No., Mobile and Joined. Press a heading to sort, press again to reverse; ↕ means not sorted, ↑ A to Z, ↓ Z to A.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 9, $s$Each row shows the initials badge, the member's name with the Sangha Sevi ID under it, the membership type, a coloured tag with the membership status, the Sakha, the Sakha number, the mobile (with country code) and the joining date. A dash (—) means nothing is recorded. If nobody matches, the list says "No members found." A red message "You do not have permission to view members." appears if your account is not allowed to see this list.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 10, $s$Press a row to open the member just below it; press it again to close. The heading shows the initials, name, Sangha Sevi ID, status tag and membership type. Three buttons: Edit details (only for an administrator who may manage users or persons; see "Correcting a person's details"), Sakha Transfer and Apply for Darshak (see "The Sakha Transfer and Apply for Darshak buttons").$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 11, $s$Facts under the heading: Sangha Sevi ID, Person ID, Type, Membership Status, and, when recorded, Organization, Local Sakha No., Mobile, Email, Sangha Joining Date and Renewal Due.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 12, $s$Below the facts are four tabs: Membership Status, Sakha Affiliations, Credentials and Journey. The last three show a small number: how many items each holds.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 13, $s$Membership Status tab: the current status as a coloured tag, a Change status button when you may ask for a change, any request that is waiting, and the history of earlier statuses. Each history line shows the status, the dates it applied ("→ now" for the current one) and the reason. See "Asking for a change of membership status" and "Approving, rejecting or cancelling a status change".$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 14, $s$Sakha Affiliations tab: one small card for each Sakha the member is or was attached to: the Sakha name, a tag with the affiliation status, the Local Sakha number, and "From" the start date "to" the end date, or "(current)". If there is none it says "No Sakha affiliations recorded."$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 15, $s$Credentials tab: a section Parichaya Patra and a section Anumati Patra, with one card for each card the member holds. A card shows the card number, a tag with its status, the button ✎ Correct, "Valid" from and to dates, and, for a Parichaya Patra, the Sakha it is linked to. If there is none it says "No Parichaya or Anumati Patra on record." See "Correcting a Parichaya Patra or Anumati Patra number".$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 16, $s$Journey tab: a heading Membership Journey, then one line for each event in the member's life in NSS: the date, the kind of event, a reference after a dot, and any remarks under it. If there is none it says "No journey events recorded." A status change that has been approved adds a line here.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TOUR', 17, $s$A small line at the bottom of the list says "Select a member to expand full details" while nobody is open.$s$, NULL, NULL),

    -- ===== Member Directory: asking for a status change =====
    ('ADMIN_DIR_MEMBER_STATUS_REQUEST', 1, $s$A member's Membership Status is one of Active, Suspended, Lapsed, Expelled or Deceased. It is not changed directly. Someone asks for the change and the Parichalak, or the Kendra President, approves it. Nothing changes until then.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_STATUS_REQUEST', 2, $s$Who may ask: a member of the Governing Body of the member's own Sakha, a member of the Kendra Governing Body, or an administrator who may manage memberships and whose reach covers the member's Sakha. Nobody may ask for a change to their own status.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_STATUS_REQUEST', 3, $s$In the Member Directory press the member's row, then the Membership Status tab. The Change status button shows only if you may ask, no request is already waiting for this member, and the member is not Deceased.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_STATUS_REQUEST', 4, $s$Press Change status. A form opens. New status *: choose from the list ("Select..."). It offers every status except the one the member already has. Effective date *: starts as today; a day after today cannot be chosen. Reason *: write why the status is changing; it is kept in the history (at least 3 characters, at most 500).$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_STATUS_REQUEST', 5, $s$A note under the form says "Nothing changes until the Parichalak (or the delegate acting for the seat) or the Kendra President approves."$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_STATUS_REQUEST', 6, $s$Press Send for approval (it says "Sending..." while it works). A green message says "Status change sent for approval." and the form closes. The tab now shows the request: the old and new status, "effective" and the date, your reason, and "Waiting for the Parichalak / Kendra President. Requested by" your name. Cancel closes the form without sending.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_STATUS_REQUEST', 7, $s$If something is missing, a red note in the form says "Choose the new status, the effective date and give a reason." Other red notes: "The effective date cannot be in the future.", "The member already has this status.", "A deceased member's status cannot be changed.", "You cannot request a change to your own membership status." and "A status change for this member is already waiting for approval."$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_STATUS_REQUEST', 8, $s$Once a change to Suspended, Expelled or Deceased is approved, that member cannot sign in and cannot be marked at Sangha Puja.$s$, NULL, NULL),

    -- ===== Member Directory: deciding =====
    ('ADMIN_DIR_MEMBER_STATUS_DECIDE', 1, $s$Open the member's Membership Status tab. While a request is waiting it shows the old and new status, the effective date, the reason and "Waiting for the Parichalak / Kendra President."$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_STATUS_DECIDE', 2, $s$Only the person who holds the Parichalak seat (or the delegate acting for it) or the Kendra President can decide. Having an administrator role is not enough. They see a box "Remarks (required to reject)" with the buttons Approve and Reject. They cannot decide a change to their own membership, or a request they asked for themselves: a message says "You cannot decide a change to your own membership status." or "You cannot decide a request you filed yourself."$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_STATUS_DECIDE', 3, $s$Press Approve. A green message says "Status change approved." The member's status changes, a new line is added to the history, and a line is added to the Journey tab. If the member's status changed in the meantime, the approval is refused with "The member's status changed after this request was filed; reject it and raise a new one."$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_STATUS_DECIDE', 4, $s$To refuse, type the reason in Remarks and press Reject. Without a reason (at least 3 characters) a box says "Give a reason for rejecting the request." A green message says "Request rejected." and the status stays as it was.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_STATUS_DECIDE', 5, $s$Everyone who is not able to decide sees a Cancel request button instead. Only the person who asked can use it; anyone else gets a box saying "Only the person who filed the request can cancel it." A green message says "Request cancelled." and a new request may then be made.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_STATUS_DECIDE', 6, $s$If a decision cannot be made, a box shows the reason, for example "Only the Parichalak (or the delegate acting for the seat) or the Kendra President can decide a membership status change." or "This request has already been decided."$s$, NULL, NULL),

    -- ===== Member Directory: Patra number =====
    ('ADMIN_DIR_MEMBER_PATRA_CORRECT', 1, $s$Use this only to fix a card number that was typed wrongly when the card was issued. It does not issue or renew a card.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_PATRA_CORRECT', 2, $s$In the Member Directory press the member's row, then the Credentials tab. On the card press ✎ Correct (hover text: "Correct number (admin)").$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_PATRA_CORRECT', 3, $s$A small form opens under the card. The box is labelled "Corrected Parichaya Patra Number" (or "Corrected Anumati Patra Number") and already holds the current number. A number looks like "e.g. 12/2026/2027". It can be up to 30 characters.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_PATRA_CORRECT', 4, $s$"Reason (optional)": you may say why. It is kept in the audit log with the old and the new number.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_PATRA_CORRECT', 5, $s$Press Save (grey while the number box is empty; it says "Saving..." while it works). The form closes and the card shows the new number. No green message appears. Cancel closes the form without changing anything.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_PATRA_CORRECT', 6, $s$The new number follows the same rules as when the card is issued: a number without the years gets the right year pair added, and a number that includes years must match the year of the card's issue date. If it does not, or if another card already has that number, a red note appears in the form. If you type the number it already has, nothing changes.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_PATRA_CORRECT', 7, $s$You need the permission to manage memberships (or to manage users), and the card's Sakha must be inside your reach. If the card has no Sakha recorded, only an administrator with reach over all of NSS can correct it. Otherwise a red note says so.$s$, NULL, NULL),

    -- ===== Member Directory: Sakha Transfer / Apply for Darshak buttons =====
    ('ADMIN_DIR_MEMBER_TRANSFER_NOTICE', 1, $s$In the opened member's heading, the buttons Sakha Transfer and Apply for Darshak do not start a request. The member asks for these themselves from their own dashboard. Each button shows a box that tells you so.$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TRANSFER_NOTICE', 2, $s$Sakha Transfer opens a box titled Sakha Transfer. It says that a Sakha transfer moves the member's affiliation to a receiving Sakha, subject to that Sakha's release and the destination Sakha's acceptance; that the member files it from their dashboard (Membership tab → Request Sakha Transfer); and that you review it under "Sakha Transfer / Darshak".$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TRANSFER_NOTICE', 3, $s$Apply for Darshak opens a box titled Apply for Darshak. It says that a Darshak attends another Sangha without transferring membership, so the member keeps their base Sakha and Local Sakha ERP ID; that the member files it from their dashboard (Membership tab → Apply for Darshak); and that you review it under "Sakha Transfer / Darshak".$s$, NULL, NULL),
    ('ADMIN_DIR_MEMBER_TRANSFER_NOTICE', 4, $s$Press OK in the box to close it. Nothing is changed.$s$, NULL, NULL),

    -- ===== Organization Hierarchy =====
    ('ADMIN_DIR_HIERARCHY_TOUR', 1, $s$Press Organization Hierarchy in the left menu of the Admin Console, under Directories & Reference. The page is titled Organization Hierarchy. At its top right a count says how many organizations are on the current level: "N at top level", or "N under" and the name of the organization you have gone into.$s$, 'admin-screen-orgHierarchy.png', 'The Organization Hierarchy'),
    ('ADMIN_DIR_HIERARCHY_TOUR', 2, $s$The screen shows one level of the tree at a time. It starts at the top level. If there are no organizations at all it says "No organizations found." If it cannot load, a red message says "You do not have permission to view the hierarchy." or "Failed to load hierarchy."$s$, NULL, NULL),
    ('ADMIN_DIR_HIERARCHY_TOUR', 3, $s$The line of names at the top is the path you have followed. It starts with All Organizations and adds each organization you went into, separated by "/". Press All Organizations to return to the top. Press any earlier name to go back to that level. The last name is the level you are on and cannot be pressed.$s$, NULL, NULL),
    ('ADMIN_DIR_HIERARCHY_TOUR', 4, $s$Drill into: a list that starts at "— select an organization —". It offers the organizations on this level that have others inside them, each with the number inside in brackets. Choose one to go into it.$s$, NULL, NULL),
    ('ADMIN_DIR_HIERARCHY_TOUR', 5, $s$Each row shows the organization's name, its code in small grey type, a coloured tag with its type and a coloured tag with its status. If it has organizations inside it, the right side says "N inside →". Press that row to go into it. A row with nothing inside cannot be pressed. If a level is empty it says "No organizations at this level."$s$, NULL, NULL),
    ('ADMIN_DIR_HIERARCHY_TOUR', 6, $s$This screen is for looking only. To change an organization, see "Editing an organization's details". To place a Sakha under an Anchalika or Zilla Sangha, see "Moving a Sakha under an Anchalika or Zilla Sangha".$s$, NULL, NULL),

    -- ===== Assign Sakhas: the tour =====
    ('ADMIN_ORGS_ASSIGN_TOUR', 1, $s$Press Assign Sakhas in the left menu of the Admin Console, under Directories & Reference. The page is titled Assign Sakhas to Anchalika/Zilla Sangha. At its top right a count says "N Sakha Sangha / Sakha Asana(s)": the number of Sakhas you can see here.$s$, 'admin-screen-assignSakha.png', 'The Assign Sakhas screen'),
    ('ADMIN_ORGS_ASSIGN_TOUR', 2, $s$The note at the top explains the screen. Sakha Sanghas start directly under Nilachala Saraswata Sangha (the Kendra), and this screen places each one under its real Anchalika Sangha or Zilla Sangha. Only Kendra Governing Body members and the NSS_ERP_ADMIN super administrator change a Sakha's (or Sakha Asana's) parent directly. For everyone else the change is submitted for approval: the Sakha President, then the leaving Anchalika/Zilla President, then the destination Anchalika/Zilla President, then the Kendra President. It applies only once the final approval is given.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_TOUR', 3, $s$You see only the Sakhas inside your own reach. The choice of Anchalika and Zilla Sanghas to move them under covers the whole of NSS.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_TOUR', 4, $s$Messages appear above the list: red for an error, green for a success, yellow for a request that was sent for approval.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_TOUR', 5, $s$A search box says "Search Sakha name or code…". It narrows the list as you type. Beside it a tick box "Only unassigned (still under Kendra)" shows only the Sakhas that are not yet under any Anchalika or Zilla Sangha. If nothing matches the list says "No Sakha Sangha matches."$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_TOUR', 6, $s$Each Sakha is one row: its name, its code in small grey type, and a tag. The tag says "Unassigned (under Kendra)" or "Under" followed by the name of its present parent.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_TOUR', 7, $s$At the right of the row is a list that starts at "— Select Anchalika/Zilla —" (it first shows the present parent when there is one). It offers every Anchalika Sangha and Zilla Sangha, each with its type in brackets. Next to it is the Assign button. Assign is grey until you choose a parent that is different from the present one, while the row is saving, and while a request for that Sakha is waiting.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_TOUR', 8, $s$When a request has been made for the Sakha, a line under the row shows its state as a coloured tag (PENDING, APPROVED, REJECTED or CANCELLED), the text "Re-parent to" and the new parent, "requested by" and the name, and a Cancel request button when you may cancel. Under it, each approval step is listed with its own tag and a label such as "Step 2 - Destination Anchalika/Zilla President: <name>". If a decision came with remarks they follow as "Remarks:".$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_TOUR', 9, $s$To make a move, see "Moving a Sakha under an Anchalika or Zilla Sangha". To withdraw a request, see "Cancelling a request to move a Sakha".$s$, NULL, NULL),

    -- ===== Assign Sakhas: moving =====
    ('ADMIN_ORGS_ASSIGN_MOVE', 1, $s$Press Assign Sakhas in the left menu. Find the Sakha: type its name or code in the search box, or tick "Only unassigned (still under Kendra)".$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_MOVE', 2, $s$In that Sakha's row, open the list "— Select Anchalika/Zilla —" and choose the Anchalika Sangha or Zilla Sangha that the Sakha should belong to.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_MOVE', 3, $s$Press Assign. The button says "Saving…" while it works.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_MOVE', 4, $s$If you are a Kendra Governing Body member or the NSS_ERP_ADMIN super administrator, the change is made at once. A green message says "<Sakha> assigned to <parent>." and the tag in the row now says "Under" and the new parent. Any request that was still waiting for that Sakha is closed, because the direct change replaces it.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_MOVE', 5, $s$For anyone else, the Sakha is not moved. A yellow message says "<Sakha>: moving to <parent> was submitted for approval and has NOT been applied yet. Approval chain:" followed by the steps. The list in the row goes back to the present parent, and a line with the tag PENDING appears under the row.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_MOVE', 6, $s$The approvals go in this order, and each must be given before the next one can be: (1) the Sakha President; (2) the President of the Anchalika or Zilla Sangha the Sakha is leaving (this step is left out when the Sakha is now directly under the Kendra); (3) the President of the destination Anchalika or Zilla Sangha; (4) the Kendra President, whose approval is last.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_MOVE', 7, $s$When a step has no seated President, or the person who made the request is the one who holds that seat, that step goes to the Kendra President instead, and the step's label says "routed to Kendra President" with the reason. Steps that would fall to the Kendra President one after another become one step. If the Kendra Governing Body has no seated President, the request is refused with "The Kendra Governing Body has no seated President, so a Sakha re-parent request cannot be routed for approval."$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_MOVE', 8, $s$Each President decides on their own dashboard, in a box titled "Sakha Re-parent Approvals — Awaiting My Decision", with the buttons Approve and Reject and a box "Remarks (required to reject)". Only the person who holds the seat now (or the delegate acting for it) can decide; an administrator role does not help. The person who made the request cannot decide any step of it. When the last step is approved the Sakha moves to the new parent. A Reject closes the request and the Sakha stays where it was.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_MOVE', 9, $s$A request is checked again when the final approval is given. If by then the Sakha is no longer active, is no longer a Sakha or Sakha Asana, is already under that parent, or the move is no longer allowed, the request is cancelled and the Sakha is not moved.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_MOVE', 10, $s$Red messages you may meet: "This Sakha already has a re-parent request awaiting approval. Cancel it or wait for its decision before filing another.", "The Sakha is already under that parent.", "An organization cannot be re-parented under one of its own descendants." and "Parent organization not found."$s$, NULL, NULL),

    -- ===== Assign Sakhas: cancelling =====
    ('ADMIN_ORGS_ASSIGN_CANCEL', 1, $s$In Assign Sakhas, find the Sakha whose line shows the tag PENDING. The Cancel request button shows only to the person who made the request, a Kendra Governing Body member and the NSS_ERP_ADMIN super administrator.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_CANCEL', 2, $s$Press Cancel request. A green message says "Re-parent request for <Sakha> cancelled." The tag becomes CANCELLED and the Assign button works again.$s$, NULL, NULL),
    ('ADMIN_ORGS_ASSIGN_CANCEL', 3, $s$If the request has already been decided, a red message says "This request is already" followed by its state. If you are not allowed, it says "Only the requester, a Kendra Governing Body member or the NSS_ERP_ADMIN may cancel this request."$s$, NULL, NULL),

    -- ===== Organizations: the tour =====
    ('ADMIN_ORGS_LIST_TOUR', 1, $s$Press Organizations in the left menu of the Admin Console. The page is titled Organizations. At its top right a count says "N total".$s$, 'admin-screen-organizations.png', 'The Organizations list'),
    ('ADMIN_ORGS_LIST_TOUR', 2, $s$Who you see: an administrator with reach over the whole of NSS sees every organization. An administrator limited to certain organizations sees only those and the ones inside them.$s$, NULL, NULL),
    ('ADMIN_ORGS_LIST_TOUR', 3, $s$Search box: "Search by name, code, or short code...". The list updates a moment after you stop typing, or when you press Enter or the Search button. Beside it is a list "All Types" to show one kind of organization only. This list does not offer Nilachala Kutira, Smruti Mandira, Kumari Sangha, Sevak Sangha, Mahila Sangha, Paribarik Asana or Advisory Board; those organizations still appear under All Types.$s$, NULL, NULL),
    ('ADMIN_ORGS_LIST_TOUR', 4, $s$Sort by: seven small words Code, Name, Short Code, Type, City / Village, District and State. Press one to sort the whole list by it, starting again from page 1. Press again to reverse. ↕ means not sorted, ↑ A to Z, ↓ Z to A. Until you press one, the list is in order of Code.$s$, NULL, NULL),
    ('ADMIN_ORGS_LIST_TOUR', 5, $s$Each organization is a card. The title is its name. Under it, in small type, are its organization code and its type code. At the right of the title is the Short Code, or a dash (—) if it has none, then the buttons.$s$, NULL, NULL),
    ('ADMIN_ORGS_LIST_TOUR', 6, $s$View Dashboard (on every card) opens that organization's dashboard in the Admin Console.$s$, NULL, NULL),
    ('ADMIN_ORGS_LIST_TOUR', 7, $s$Short Code and Edit Details appear only on cards of organizations that are inside your reach. Short Code opens a small box to set the code; see "Setting a Sakha's short code". Edit Details opens the form described in "Editing an organization's details".$s$, NULL, NULL),
    ('ADMIN_ORGS_LIST_TOUR', 8, $s$The card's lines: Address, Country, State, District, City / Village, PIN Code, Phone, Mobile, Email (NSS), Website (NSS) and YouTube (NSS). A dash means nothing is recorded. The lines marked (NSS) are the common NSS address, website and channel that every organization carries.$s$, NULL, NULL),
    ('ADMIN_ORGS_LIST_TOUR', 9, $s$If the organization has its own email, website or YouTube channel, extra lines Email (Own), Website (Own) and YouTube (Own) appear after them. They are shown only when filled.$s$, NULL, NULL),
    ('ADMIN_ORGS_LIST_TOUR', 10, $s$The list shows 50 organizations a page. When there are more, Previous and Next buttons appear at the bottom with "Page X of Y". Previous is grey on page 1 and Next on the last page. If nothing matches the list says "No organizations found."$s$, NULL, NULL),

    -- ===== Organizations: editing =====
    ('ADMIN_ORGS_EDIT', 1, $s$Press Organizations in the left menu and find the organization (search or sort). The Edit Details button shows only on organizations inside your reach. An administrator with reach over the whole of NSS can edit all of them.$s$, NULL, NULL),
    ('ADMIN_ORGS_EDIT', 2, $s$Press Edit Details. The card's lines turn into boxes. Organization Name: the name. The name of an Advisory Board organization cannot be changed; the answer is "The name of a 'ADVISORY_BOARD' organization is fixed and cannot be changed."$s$, NULL, NULL),
    ('ADMIN_ORGS_EDIT', 3, $s$Address: shown for every kind except Anchalika Sangha, Zilla Sangha and Patha Chakra, which never have a building address. Country, State and District: lists that depend on each other. State stays grey until a Country is chosen, District until a State is chosen. These three are available for every kind.$s$, NULL, NULL),
    ('ADMIN_ORGS_EDIT', 4, $s$City / Village and PIN Code: shown for the same kinds as Address, and grey until a District is chosen. Type a city or village name; names already known are suggested, and choosing one of them fills in its PIN code when known. A new name is added. To set a PIN code you must have a State and a Country; to set a city or village you must have a District. Otherwise a red message says "State and Country are required to set PIN Code." or "District is required to set City/Village."$s$, NULL, NULL),
    ('ADMIN_ORGS_EDIT', 5, $s$Phone, Code (the country code, "+91") and Mobile. The Mobile box shows what a number for that country looks like. Then "Email (Own — optional, NSS default always shown)", "Website URL (Own — optional)" and "YouTube Channel URL (Own — optional)". These replace nothing: the NSS common email, website and channel stay shown on the card.$s$, NULL, NULL),
    ('ADMIN_ORGS_EDIT', 6, $s$Emptying a box and saving removes the old value.$s$, NULL, NULL),
    ('ADMIN_ORGS_EDIT', 7, $s$This form has no box for the parent. To move a Sakha under an Anchalika or Zilla Sangha use Assign Sakhas; see "Moving a Sakha under an Anchalika or Zilla Sangha".$s$, NULL, NULL),
    ('ADMIN_ORGS_EDIT', 8, $s$Press Save Changes. A green message says "Organization updated." and the card shows the new values. Cancel closes the form without changing anything. If you changed nothing, a red message says "No changes to save."$s$, NULL, NULL),
    ('ADMIN_ORGS_EDIT', 9, $s$A red message tells you if something is not accepted, for example an email that is not an email address, a mobile number that does not fit its country, or "You can only edit organizations within your admin scope."$s$, NULL, NULL),

    -- ===== Create Organization: the tour =====
    ('ADMIN_ORGS_CREATE_TOUR', 1, $s$Press Create Organization in the left menu, under Organizations. The menu entry is shown only to the NSS_ERP_ADMIN super administrator and to administrators who have a Sakha-level reach. The page is titled Create New Organization.$s$, 'admin-screen-createOrg.png', 'The Create New Organization form'),
    ('ADMIN_ORGS_CREATE_TOUR', 2, $s$A red message above the form shows a problem, and a green message shows that the organization was created.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 3, $s$Organization Name *: required. The box shows "e.g. Jagatsinghpur Sakha Sangha". Up to 200 characters.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 4, $s$Organization Type *: required. The list starts at "— Select Type —" and offers Anchalika Sangha, Zilla Sangha, Patha Chakra and Sakha Sangha, and also Kumari Sangha and Sevak Sangha. Other kinds of organization cannot be created here. Choosing a type changes the rest of the form.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 5, $s$Parent Organization: for an Anchalika Sangha, a Zilla Sangha or a Patha Chakra it is a grey box with the name of the Kendra and "(KENDRA)", and the note "Auto-resolved — this type always reports to the Kendra." (If there is no active Kendra the box says "No active Kendra found".)$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 6, $s$Parent Organization for a Sakha Sangha: a list that starts at "— None (Top Level) —" and offers the Anchalika Sanghas and Zilla Sanghas, each with its type in brackets. A Sakha Sangha must have a parent chosen.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 7, $s$Parent Organization for a Kumari Sangha or Sevak Sangha: a list that starts at "— Select Sakha —". Notes under it: "Loading eligible Sakhas…", "Auto-selected — this is the only Sakha in your scope." (the list is then locked) or "No eligible Sakha found (each Sakha may only have one)."$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 8, $s$For a Sakha Sangha only: "Does this Sakha have its own premises? *" with the choices "Yes — has its own premises" and "No — meets as a Sakha Asana (no dedicated premises)". A note says "Stored as Sakha Sangha either way (ORG-BR-098); this only records whether it currently has dedicated premises."$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 9, $s$For a Kumari Sangha or Sevak Sangha the rest of the form is replaced by an orange note, "Part of the parent Sakha." It says this Kumari Sangha (or Sevak Sangha) has no organization code or short code of its own, because it is a wing of the selected Sakha (Sangha or Asana), which already holds those; and that its address, location and contact details are taken automatically from that Sakha. Choose the parent Sakha; there is nothing else to enter.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 10, $s$Organization Code: a grey box you cannot type in. It shows the code the new organization will receive ("Generating…" while it looks, or a dash). Before you choose a type it says "Select an organization type to preview its code." Afterwards: "Auto-generated from the <type> sequence. Assigned only on submit — the real code may differ if another org of this type is created first."$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 11, $s$Short Code: optional, "3-5 chars", turned into capitals as you type. While it checks a note says "Checking…". If another organization has it, a red note says "Already used by" the organization's name, its type, and "— inactive" when that organization is no longer active. Choose a different code.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 12, $s$Address Line 1 ("Street address"): not shown for an Anchalika Sangha, Zilla Sangha or Patha Chakra.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 13, $s$Country, State and District: lists that depend on each other (State is grey until a Country is chosen, District until a State is chosen). For an Anchalika Sangha, a Zilla Sangha or a Patha Chakra all three carry a red star and are required, because these have no building but must record the area they look after.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 14, $s$City / Village ("Type city or village name") and PIN Code ("e.g. 751024"): not shown for an Anchalika Sangha, Zilla Sangha or Patha Chakra, and grey until a District is chosen. Choosing a known village fills in its PIN code when known.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 15, $s$Phone ("Landline"), Code (the country code, "+91"), Mobile, Email ("org@example.com"), Website URL ("https://...") and YouTube Channel URL ("https://youtube.com/..."). All are optional. The Mobile box shows what a number for that country looks like.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_TOUR', 16, $s$The Create Organization button is grey until both a name and a type are filled in. It says "Creating..." while it works. See "Creating an Anchalika, Zilla, Patha Chakra or Sakha" and "Creating a Kumari Sangha or Sevak Sangha".$s$, NULL, NULL),

    -- ===== Create Organization: task =====
    ('ADMIN_ORGS_CREATE', 1, $s$Only the NSS_ERP_ADMIN super administrator may create an Anchalika Sangha, Zilla Sangha, Patha Chakra or Sakha Sangha, and only that administrator is offered these types in the list. A Sakha administrator is offered only Kumari Sangha and Sevak Sangha, for their own Sakha.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE', 2, $s$Press Create Organization in the left menu. Type the Organization Name. Choose the Organization Type.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE', 3, $s$Anchalika Sangha, Zilla Sangha or Patha Chakra: the parent is the Kendra and cannot be changed. Choose the Country, State and District it looks after. All three are required. If one is missing, a red message says, for example, "ANCHALIKA_SANGHA requires country, state, and district."$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE', 4, $s$Sakha Sangha: choose the Parent Organization, which must be an Anchalika Sangha or a Zilla Sangha, and answer the question about premises. If you leave the parent at "— None (Top Level) —" the server refuses and says that a Sakha Sangha needs a parent organization that is an Anchalika Sangha or a Zilla Sangha. Fill in the address and contact boxes you know.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE', 5, $s$If you type a Short Code, wait for the check. If it says "Already used by", choose another. The code can also be set later; see "Setting a Sakha's short code".$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE', 6, $s$Press Create Organization. If an email or mobile number is not valid, a red message names it, for example "x" is not a valid email address. and nothing is created.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE', 7, $s$A green message says: Organization "<name>" created successfully (code: <code>). The form is emptied so another can be made. The code is the one that came from the sequence at that moment.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE', 8, $s$A new Sakha Sangha also receives its Governing Body automatically. The new organization appears in Organizations, in the Organization Hierarchy and, for a Sakha, in Assign Sakhas.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE', 9, $s$Other red messages: "Short Code is already used by <name>.", "Short code '<code>' already exists." and "Organization type '<type>' is unique and already exists. Cannot create another."$s$, NULL, NULL),

    -- ===== Create Organization: Kumari / Sevak =====
    ('ADMIN_ORGS_CREATE_WING', 1, $s$A Kumari Sangha or Sevak Sangha is a wing of a Sakha. It may be created by the NSS_ERP_ADMIN super administrator or by the Sakha's own administrator. Anyone else is refused with "Only NSS_ERP_ADMIN or the Sakha's own NSS_ERP_SAKHA_ADMIN may create or update a Kumari/Sevak Sangha (ORG-BR-101)."$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_WING', 2, $s$Press Create Organization in the left menu. Type the Organization Name and choose Kumari Sangha or Sevak Sangha as the type.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_WING', 3, $s$Choose the Sakha in the list "— Select Sakha —". A Sakha administrator sees only their own Sakha or Sakhas. If there is only one, it is chosen for you and the note says "Auto-selected — this is the only Sakha in your scope." If every Sakha already has this wing, the note says "No eligible Sakha found (each Sakha may only have one)."$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_WING', 4, $s$Nothing else is asked: the orange note "Part of the parent Sakha." says the code, address and contact details come from the Sakha.$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_WING', 5, $s$Press Create Organization. A green message says: Organization "<name>" created successfully (wing of its parent Sakha — no separate code).$s$, NULL, NULL),
    ('ADMIN_ORGS_CREATE_WING', 6, $s$An administrator of a Sakha cannot create a wing for a different Sakha: the answer is "A Sakha admin may only act on a Sakha within their own admin_scope (ORG-BR-101)."$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_DIR_PERSON_NOT_IN_LIST', 'ADMIN', 'PERSON_VIEW',
     $q$I cannot find a person in the Person Directory. Why?$q$,
     $a$Check three things. First, the search needs at least 2 characters. Second, an administrator limited to certain organizations sees only people whose active membership is inside those organizations, so someone who has registered but is not yet approved is not shown. Third, the list holds at most 500 people: if the count says "N of M shown — refine filters to see the rest", type more of the name or choose a filter.$a$, 'en', 350),
    ('ADMIN_FAQ_DIR_NO_AADHAAR_LINE', 'ADMIN', 'PERSON_VIEW_SENSITIVE',
     $q$A person has no Aadhaar line, or no Reveal Aadhaar button. Why?$q$,
     $a$The Aadhaar line shows only when a number is on file and your account is allowed to see it. The Reveal Aadhaar button shows only to an administrator who holds the permission to view sensitive personal details, and only when the whole number is stored: the line must say "(full number on file)". Without that permission you see no Aadhaar line at all.$a$, 'en', 351),
    ('ADMIN_FAQ_DIR_MEMBER_NO_CHANGE_STATUS', 'ADMIN', 'MEMBERSHIP_VIEW',
     $q$There is no Change status button for a member. Why?$q$,
     $a$The button shows only when you may ask for a change, no change is already waiting for this member, and the member is not Deceased. You may ask if you sit on the Governing Body of the member's Sakha or of the Kendra, or if you are an administrator who may manage memberships and reach that Sakha. Nobody can ask for a change to their own status. If a request is already waiting, it appears on the tab instead and must be decided or cancelled first.$a$, 'en', 352),
    ('ADMIN_FAQ_DIR_MEMBER_WHO_APPROVES', 'ADMIN', 'MEMBERSHIP_VIEW',
     $q$I am a Kendra administrator. Why can I not approve a status change?$q$,
     $a$A membership status change can be approved only by the person who holds the Parichalak seat now (or the delegate acting for that seat) or by the Kendra President. An administrator role does not give this right, and nobody may decide a change to their own status or a request they asked for themselves.$a$, 'en', 353),
    ('ADMIN_FAQ_DIR_MEMBER_TRANSFER', 'ADMIN', 'MEMBERSHIP_VIEW',
     $q$I pressed Sakha Transfer in the Member Directory and only a box appeared. Where do I make the transfer?$q$,
     $a$The member makes it themselves from their own dashboard (Membership tab, Request Sakha Transfer). The button in the Member Directory only explains this. You review the request under "Sakha Transfer / Darshak". The same holds for Apply for Darshak.$a$, 'en', 354),
    ('ADMIN_FAQ_DIR_COUNT_TILES', 'ADMIN', 'MEMBERSHIP_VIEW',
     $q$What do the numbers in the tiles above the Member Directory mean?$q$,
     $a$Each tile counts the members who hold that membership status, under your search and your other filters (but not the status filter itself). "Total members" is the sum of all the statuses. Press a tile to list only that status; press it again to see all.$a$, 'en', 355),
    ('ADMIN_FAQ_ORGS_ASSIGN_NOT_MOVED', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$I pressed Assign and the Sakha did not move. Why?$q$,
     $a$Only Kendra Governing Body members and the NSS_ERP_ADMIN super administrator move a Sakha directly. For everyone else Assign sends a request, and a yellow message says it "has NOT been applied yet". The Sakha moves only when all the steps are approved: the Sakha President, the President of the Anchalika or Zilla Sangha it is leaving (if any), the President of the destination, and last the Kendra President. The request is shown under the Sakha's row with its steps. You can withdraw it with Cancel request.$a$, 'en', 356),
    ('ADMIN_FAQ_ORGS_ASSIGN_BUTTON_GREY', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$The Assign button is grey. Why?$q$,
     $a$It is grey until you choose a parent in the list, when the parent you chose is the one the Sakha already has, while the row is saving, and while a request for that Sakha is waiting. Cancel the waiting request or wait for its decision.$a$, 'en', 357),
    ('ADMIN_FAQ_ORGS_NO_EDIT_BUTTON', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$An organization has no Edit Details or Short Code button. Why?$q$,
     $a$These buttons show only on organizations inside your own reach. A Sakha administrator, for example, can edit their own Sakha but not another one. View Dashboard is shown on every card.$a$, 'en', 358),
    ('ADMIN_FAQ_ORGS_CHANGE_PARENT', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$How do I change which Anchalika or Zilla Sangha a Sakha belongs to? The Edit Details form has no such box.$q$,
     $a$Use Assign Sakhas in the left menu. See "Moving a Sakha under an Anchalika or Zilla Sangha". The Edit Details form changes only the name, address and contact details.$a$, 'en', 359),
    ('ADMIN_FAQ_ORGS_NO_ADDRESS_FIELDS', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$An Anchalika Sangha, Zilla Sangha or Patha Chakra has no Address, City / Village or PIN Code boxes. Why?$q$,
     $a$These three have no building of their own, so they never carry a building address. They record only the Country, State and District they look after. When you create one, those three are required.$a$, 'en', 360),
    ('ADMIN_FAQ_ORGS_CANNOT_CREATE_TYPE', 'ADMIN', 'PERSON_MANAGE',
     $q$Why can I not create an Anchalika Sangha, Zilla Sangha, Patha Chakra or Sakha?$q$,
     $a$Only the NSS_ERP_ADMIN super administrator can. A Sakha administrator can create only a Kumari Sangha or Sevak Sangha for their own Sakha, and the list offers only those two. The Kendra, Nilachala Kutira, Smruti Mandira and the Advisory Board already exist once each and cannot be created again.$a$, 'en', 361),
    ('ADMIN_FAQ_ORGS_PREMISES_ASANA', 'ADMIN', 'PERSON_MANAGE',
     $q$What does the question "Does this Sakha have its own premises?" change?$q$,
     $a$The form says: "Stored as Sakha Sangha either way (ORG-BR-098); this only records whether it currently has dedicated premises." The answer "No — meets as a Sakha Asana (no dedicated premises)" is recorded for the Sakha, but the organization is created as a Sakha Sangha in both cases.$a$, 'en', 362),
    ('ADMIN_FAQ_ORGS_WING_NO_CODE', 'ADMIN', 'PERSON_MANAGE',
     $q$A Kumari Sangha or Sevak Sangha has no organization code or short code. Is that a fault?$q$,
     $a$No. A wing is part of its Sakha and shares the Sakha's identity. Its code and address and contact details come from the Sakha, and the form says there is nothing else to enter. The green message after creating it says "wing of its parent Sakha — no separate code".$a$, 'en', 363),
    ('ADMIN_FAQ_ORGS_HIERARCHY_ROW_STUCK', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$In Organization Hierarchy I cannot press some rows. Why?$q$,
     $a$Only an organization with others inside it can be opened; its row says "N inside →". A row with nothing inside cannot be pressed. To go back, press the names at the top, starting with All Organizations.$a$, 'en', 364)
ON CONFLICT (faq_code, language_code) DO NOTHING;
