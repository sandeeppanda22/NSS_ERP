-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Admin "People" screens, part A
--         (Registration Approvals, Sakha Transfer / Darshak, Member Credentials, Create Person,
--          Create Sangha Sevi, Change Password)
-- File: 07_guide_content_en_admin_people_a.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md),
--            writing rules docs/03_Solution/modules/guide/02_content_writing_rules.md
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read on 2026-12-05 from frontend/admin.html and frontend/assets/js/admin.js
-- (tabs claims, changeRequests, credentials, create, createSS, password and the Issue / Promote / Credential Timeline
-- windows), frontend/assets/js/nss-datepicker.js and nss-config.js, and from api/routers/claim_approval.py,
-- membership_change_request.py, admin.py (persons, sangha-sevi, users, credentials) and auth.py (change-password).
-- These topics replace the short topic ADMIN_APPROVE_REGISTRATION in 01_… (the owner deletes that one).
-- Who sees what in the app: MEMBERSHIP_APPROVE (registration claims, change-request decisions), MEMBERSHIP_VIEW
-- (change requests and credentials lists), MEMBERSHIP_MANAGE (issue and promote), PERSON_MANAGE (Create Person,
-- Create Sangha Sevi); Change Password is for every administrator.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 'ADMIN', 'People', 'Registration Approvals section by section',
     $t$A walk through the Registration Approvals screen, where you decide if a new person may join.$t$,
     'MEMBERSHIP_APPROVE', 'en', 300),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 'ADMIN', 'People', 'Approving a registration request',
     $t$Say yes to a person who asked to join. They get a Sangha Sevi ID and can sign in.$t$,
     'MEMBERSHIP_APPROVE', 'en', 301),
    ('ADMIN_PEOPLE_CLAIMS_REJECT', 'ADMIN', 'People', 'Rejecting a registration request',
     $t$Say no to a request and write down why.$t$,
     'MEMBERSHIP_APPROVE', 'en', 302),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 'ADMIN', 'People', 'Correcting a registration request before you decide',
     $t$Fix a waiting request. You can change the name, Sakha, membership type, numbers, contact details or Aadhaar number.$t$,
     'MEMBERSHIP_APPROVE', 'en', 303),

    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 'ADMIN', 'People', 'Sakha Transfer / Darshak section by section',
     $t$A walk through the screen where members ask to move to another Sakha or to visit another Sakha as a Darshak.$t$,
     'MEMBERSHIP_VIEW', 'en', 305),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 'ADMIN', 'People', 'Releasing or rejecting a request as the member''s current Sakha',
     $t$The first answer. The member's own Sakha lets the request go, or says no.$t$,
     'MEMBERSHIP_APPROVE', 'en', 306),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 'ADMIN', 'People', 'Accepting or rejecting a request as the destination Sakha',
     $t$The second answer. The Sakha the member wants to join says yes, or says no.$t$,
     'MEMBERSHIP_APPROVE', 'en', 307),

    ('ADMIN_PEOPLE_CREDS_TOUR', 'ADMIN', 'People', 'Member Credentials section by section',
     $t$A walk through the screen that shows if each member has a good Anumati Patra or Parichaya Patra card.$t$,
     'MEMBERSHIP_VIEW', 'en', 310),
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 'ADMIN', 'People', 'Opening a member''s credential timeline',
     $t$See every card a member has ever had.$t$,
     'MEMBERSHIP_VIEW', 'en', 311),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 'ADMIN', 'People', 'Issuing a credential to a member who has none or whose credential has lapsed',
     $t$Give a member the card their membership type needs.$t$,
     'MEMBERSHIP_MANAGE', 'en', 312),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 'ADMIN', 'People', 'Promoting a Darshaka to Regular Member',
     $t$Make a Darshaka a Regular Member and give them the Parichaya Patra.$t$,
     'MEMBERSHIP_MANAGE', 'en', 313),

    ('ADMIN_PEOPLE_CREATE_TOUR', 'ADMIN', 'People', 'Create Person section by section',
     $t$A walk through the Create Person screen, from finding a person to giving them a login.$t$,
     'PERSON_MANAGE', 'en', 320),
    ('ADMIN_PEOPLE_CREATE_PERSON', 'ADMIN', 'People', 'Creating a new person (Step 1)',
     $t$Add a person who is not in the system yet.$t$,
     'PERSON_MANAGE', 'en', 321),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 'ADMIN', 'People', 'Making the person a Sangha Sevi (Step 2)',
     $t$Give the person a Sangha Sevi ID, a Sakha, a Local Sakha Number and a Patra.$t$,
     'PERSON_MANAGE', 'en', 322),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 'ADMIN', 'People', 'Giving the person a login (Step 3)',
     $t$Set a first password so the person can sign in.$t$,
     'PERSON_MANAGE', 'en', 323),

    ('ADMIN_PEOPLE_CREATESS_TOUR', 'ADMIN', 'People', 'Create Sangha Sevi section by section',
     $t$A walk through the screen that makes a person who is already in the system a Sangha Sevi.$t$,
     'PERSON_MANAGE', 'en', 330),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 'ADMIN', 'People', 'Creating a Sangha Sevi for an existing person',
     $t$Pick the person, fill in the membership details and save. You can also make a login.$t$,
     'PERSON_MANAGE', 'en', 331),
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 'ADMIN', 'People', 'Restoring a deactivated Sangha Sevi',
     $t$Bring back a person's old Sangha Sevi record with the same ID.$t$,
     'PERSON_MANAGE', 'en', 332),

    ('ADMIN_PEOPLE_PASSWORD_TOUR', 'ADMIN', 'People', 'Change Password section by section',
     $t$A walk through the screen where you change your own password.$t$,
     NULL, 'en', 340),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 'ADMIN', 'People', 'Changing your own password',
     $t$Pick a new password for your own sign-in.$t$,
     NULL, 'en', 341)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== Registration Approvals: tour =====
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 1, $s$Registration Approvals is where you decide if a person may join. Find it in the Admin Console left menu. A number beside the name tells you how many requests are waiting. Only administrators who may approve memberships or manage user accounts see this menu item.$s$, 'admin-screen-claims.png', 'The Registration Approvals screen'),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 2, $s$At the top are three tabs: Pending, Approved and Rejected. The tab you are on is highlighted. Pending shows a small number when requests are waiting. Press a tab to see the requests with that status. You start at page 1.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 3, $s$Under the tabs is a card. Its heading is the tab name in capital letters, then "Registration Claims". An example is "PENDING Registration Claims". On the right, a tag tells you how many there are, like "12 total".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 4, $s$If there is nothing to show, the card says "No pending claims found.", "No approved claims found." or "No rejected claims found.". Which one you see depends on the tab.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 5, $s$The table has six columns. Person ID is the person's code. Name is the person's name. Sakha is the Sakha, a local branch, that the person asked to join. Membership is a tag such as Darshaka or Regular Member. Local No. is the Local Sakha Number, the person's number in their Sakha. Submitted is the date of the request. Local No. can also say "To be generated". That means the system gives a number when you approve. A dash means the person says they have a number but did not give it.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 6, $s$Press a column heading to sort the whole list by it. Press it again to turn the order around. Sorting always goes back to page 1. With no sorting, the request that has waited longest is at the top.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 7, $s$Press a person's row to open the request. You can also press the View → button at the end of the row.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 8, $s$When there are more than 20 requests, a bar under the table shows the page, like "Page 1 of 3". It has Prev and Next buttons. Prev is grey on the first page. Next is grey on the last page.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 9, $s$You see only requests for Sakhas inside your own area. An administrator for the whole of NSS sees all of them.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 10, $s$An open request shows "← Back to list" at the top left. Press it to go back to the list. The list is read again, so it is up to date.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 11, $s$The request card shows the person's name, then "Person ID:" and the ID. On the right is a tag with the status. It says PENDING, APPROVED or REJECTED. While the status is PENDING, an Edit button sits beside the tag.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 12, $s$The card then shows these details. Claimed Sakha is the Sakha the person asked for. Membership Type is the kind of member. "Existing member before this system?" is answered "Yes — legacy member" or "No — new member". Local Sakha Number is the number in the Sakha. The last one is the card number. It is called Anumati Patra Number for a Darshaka. It is called Parichaya Patra Number for everyone else.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 13, $s$Under the Local Sakha Number and the card number you may see "(will be generated on approval)". That is normal for a new member. You may see "(missing — correct before approving)". It means the person said they were a member before, but gave no number. Press Edit and fill it in. If you do not, approval is refused.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 14, $s$Next come Joining Date, Mobile and Email. Joining Date says "(not provided)" if the person left it out. Mobile and Email show a dash if they are empty.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 15, $s$A person may also visit another Sakha as a Darshak. A Darshak is a visitor who attends another Sakha. Then three more details appear. They are "Also attending as Darshak at", "Existing Darshak there before this system?" and "Local Sakha Number (Darshak Sakha)". The second one is answered "Yes — legacy" or "No — new there".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 16, $s$An Approved or Rejected request has a green or red box. The box says "APPROVED" or "REJECTED" by the administrator's name. It shows the date and time of the decision. If the administrator wrote remarks, they follow in italics.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 17, $s$A Pending request shows more. A red message appears if the decision failed. A red notice appears when the Sakha has no short code: "This Sakha has no short_code assigned yet. An NSS admin must set it first — approval will fail until then." There is a box called "Admin Remarks (required for rejection)". It says "Optional for approval, required for rejection...". There are two buttons, Approve & Activate and Reject. See "Approving a registration request" and "Rejecting a registration request".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 18, $s$Press Edit to fix the request. The details turn into a form. See "Correcting a registration request before you decide".$s$, NULL, NULL),

    -- ===== Registration Approvals: approve =====
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 1, $s$A person who registers as a member cannot sign in until an administrator says yes. Press Registration Approvals in the left menu. The Pending tab is open.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 2, $s$Press the person's row to open the request. You can also press View →.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 3, $s$Read the details. Look at the Claimed Sakha, Membership Type, and if the person was a member before. Look at the Local Sakha Number, the card number, Joining Date and the contact details. If something is wrong or missing, press Edit and fix it first. See "Correcting a registration request before you decide".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 4, $s$A person who was a member before this system needs both numbers. One is the Local Sakha Number. The other is the number printed on their card. A new member needs neither, because the system gives both. If the numbers break this rule, the system refuses and shows a red message.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 5, $s$If you want, type a note in Admin Remarks. The note is kept with your decision.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 6, $s$Press Approve & Activate. It turns grey while your decision is being sent. It is also grey and cannot be pressed when this red notice shows: "This Sakha has no short_code assigned yet. An NSS admin must set it first — approval will fail until then." That means the Sakha has no short code. Ask an NSS administrator to set it. Then come back.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 7, $s$A message box opens. It says "Claim approved successfully." and shows the person's Sangha Sevi ID. It also says "The user account is now ACTIVE — the member can log in using the password they set during registration." Press OK.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 8, $s$The system did these things for you. It made the person's Sangha Sevi record and ID. If the person is not a Darshaka and already had an ID, it linked to that one. It saved the Sakha and the Local Sakha Number. That is the number given, or the next number in that Sakha. For a new Sangha Sevi it issued the card their type needs. A Darshaka gets an Anumati Patra. Everyone else gets a Parichaya Patra. It saved the second Sakha if the person visits one as a Darshak. It made the login Active.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 9, $s$The list comes back. The request is no longer in Pending. The number beside the menu name goes down by one. You can now find the request on the Approved tab.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 10, $s$The person signs in with the Sangha Sevi ID. They use the password they chose when they registered.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 11, $s$Sometimes approval cannot be done. A red message above the Admin Remarks box tells you why. Nothing is changed. Here are some reasons. The request was already decided: "Claim is already APPROVED." or "Claim is already REJECTED.". The request belongs to a Sakha outside your area: "You do not have admin scope for this organization.". A legacy number or card number is missing, written wrongly, or used by someone else. A Darshaka is saved as also attending another Sakha.$s$, NULL, NULL),

    -- ===== Registration Approvals: reject =====
    ('ADMIN_PEOPLE_CLAIMS_REJECT', 1, $s$Open the request as shown in "Approving a registration request". Press Registration Approvals, then the Pending tab, then the person's row.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_REJECT', 2, $s$Type the reason in Admin Remarks. You must write a reason. The Reject button stays grey until you type something.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_REJECT', 3, $s$Press Reject. The system does not ask you to confirm. Check your reason before you press.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_REJECT', 4, $s$The list comes back. The request is no longer in Pending. It is now on the Rejected tab. Open it there to see "REJECTED" with your name, the date and time, and your reason in italics. The person's login is not turned on.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_REJECT', 5, $s$Sometimes it cannot be done. A red message tells you why. The request may have been decided already: "Claim is already APPROVED." or "Claim is already REJECTED.". Or it may belong to a Sakha outside your area: "You do not have admin scope for this organization.".$s$, NULL, NULL),

    -- ===== Registration Approvals: edit =====
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 1, $s$You can edit only a Pending request. Open it. Press Edit at the top right of the request card. A blue note says: "Edit registration details before approving. Changes update both the claim and person records." So a name, mobile number, email or Aadhaar number that you change here changes on the person too.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 2, $s$First Name and Last Name: type the right names. The system gives each name a capital first letter.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 3, $s$Claimed Sakha: pick the right Sakha from the list "Select Sakha...". You can pick only a Sakha inside your own area. The system refuses any other. You can pick only a Sakha or a Sakha Asana.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 4, $s$Membership Type: pick from the list "Select type...". Say you change it to Darshaka, and the request names a second Sakha where the person visits as a Darshak. That second Sakha is removed. A Darshaka cannot visit another Sakha as a Darshak. A Darshaka moves to the other Sakha instead.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 5, $s$Local Sakha Number: tick "Legacy member (already has a Local Sakha Number and card number)" only if the person was a member before this system. A box opens for the Local Sakha Number. If you do not tick it, the text "Auto-generated on approval." shows. The system gives the number.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 6, $s$The next box is Anumati Patra Number or Parichaya Patra Number. Its name follows the membership type. For a legacy member, type the number just as it is printed on the card, like 345/2026/2027. The box shows "Existing number on the card, e.g. 345/2026/2027". For a new member the box says "Auto-generated on approval."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 7, $s$The person may also visit another Sakha as a Darshak. Then one more group appears. It is "Local Sakha Number (Darshak Sakha)". It has a tick box, "Legacy Darshak there (already has a number)". Tick it and type the old number from that Sakha. Or leave it empty, and a number is given on approval.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 8, $s$If you untick a legacy box, the number you typed for it is cleared. The rule is the same for every number. A legacy member must have the number. Anyone else must not.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 9, $s$Joining Date: type the date as DD/MM/YYYY. The slashes come by themselves. Or press the calendar icon and pick a day. The calendar has Today and Clear buttons. A wrong date shows a message under it, like "Invalid date — day must be between 01 and 31." or "That date does not exist on the calendar.".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 10, $s$Next are Country Code, Mobile Number and Email. The Country Code box shows +91. Type digits only in Mobile Number. Fix them if needed. The page checks the number and the email before it sends anything. A red message shows if something is wrong. Examples are "A country phone code (e.g. +91) is required with a mobile number." and "Mobile number must contain digits only (no spaces, dashes, or country code)."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 11, $s$Aadhaar number is optional. Under its label it says "Leave blank to keep what is on file." Type the 12 digits. Spaces appear by themselves, as in "XXXX XXXX XXXX". A note shows: "Stored encrypted and used only by authorised administrators." A wrong number shows a red message: "Aadhaar number must be exactly 12 digits (spaces or hyphens allowed), must not start with 0 or 1 and must pass the Verhoeff checksum." The box never shows the number that is already saved.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 12, $s$To remove an Aadhaar number that is saved, tick "Clear stored Aadhaar". The Aadhaar box then turns grey.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 13, $s$Press Save Changes. Only the things you changed are sent. If you changed nothing, the form just closes. After a save, the form closes and the request shows the new details. Press Cancel to close the form without saving.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 14, $s$Sometimes the changes cannot be saved. A red message shows at the top of the form. Nothing is changed. Here are some reasons. "Cannot edit a APPROVED claim." means someone decided the request meanwhile. "Not authorized for this organization." or "Not authorized for the new organization." means a Sakha outside your area. The mobile number or email may be in the wrong form. A legacy number or card number may be missing, written wrongly, or used by someone else.$s$, NULL, NULL),

    -- ===== Sakha Transfer / Darshak: tour =====
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 1, $s$Members make requests from their own dashboard. This screen lists them. A Sakha Transfer means moving to another Sakha. Apply for Darshak means visiting another Sakha as a Darshak and staying in their own Sakha. A number beside the menu name shows how many wait for the first answer. Administrators who may view or approve memberships see this menu item.$s$, 'admin-screen-changeRequests.png', 'The Sakha Transfer / Darshak screen'),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 2, $s$Every request needs two answers, in this order. First, the member's own Sakha lets the request go. Then the Sakha the member asked to join accepts it. Only then is the request Completed.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 3, $s$At the top are four tabs. Pending Release waits for the first answer. It shows a number when some wait. Pending Accept has been released and waits for the second answer. Completed is finished. Rejected was refused by either Sakha.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 4, $s$The card heading is the tab name, then "Change Requests". An example is "Pending Release Change Requests". A tag on the right shows the count, like "5 total". When nothing matches, the card says "No change requests found for this filter."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 5, $s$The table has seven columns: Sangha Sevi ID, Name, Type, From Sakha, To Sakha, Status and Requested. Type is a tag that says Transfer or Darshak. Requested is the date the member made the request. The Status tag says "Awaiting your current Sakha", "Awaiting destination Sakha", "Completed", "Rejected by current Sakha" or "Rejected by destination Sakha".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 6, $s$Press a row to open the request. You can also press View → at the end of the row.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 7, $s$When there are more than 20 requests, "Page 1 of 2" appears under the table with Prev and Next. The Rejected tab works differently. It shows the 20 newest refused by the current Sakha, and the 20 newest refused by the destination Sakha. Prev and Next do not reach older ones.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 8, $s$You see a request if one of the two Sakhas is inside your own area. An administrator for the whole of NSS sees all of them.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 9, $s$An open request shows "← Back to list" at the top left. It also shows the member's name, "Sangha Sevi ID:" with the ID, and a status tag.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 10, $s$The details are Request Type, From Sakha, To Sakha, Requested and Reason. Request Type says "Sakha Transfer" or "Apply for Darshak". Requested is a date. Reason holds the member's own words, or "(not provided)". Effective Date shows only when the request is Completed.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 11, $s$After the first answer, a box says "Source Sakha released" or "Source Sakha rejected". It shows the date, the time and any remarks. After the second answer, a box says "Destination Sakha accepted" or "Destination Sakha rejected" in the same way. For an accepted request it also shows "New Local Sakha Number:" and the number given.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 12, $s$Below that, a red message shows if an answer could not be saved. While the request is Awaiting your current Sakha, you see a Remarks box. You also see the buttons Release to Destination and Reject. While it is Awaiting destination Sakha, you see a legacy tick box, a Remarks box, and the buttons Accept and Reject. A Completed or Rejected request has no buttons. See "Releasing or rejecting a request as the member's current Sakha" and "Accepting or rejecting a request as the destination Sakha".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 13, $s$You cannot make a request from this screen. The member makes it from their own dashboard. They open the Membership tab. They press Request Sakha Transfer or Apply for Darshak.$s$, NULL, NULL),

    -- ===== Sakha Transfer / Darshak: source decision =====
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 1, $s$This answer belongs to the member's own Sakha. That is the Sakha they leave, or the one they belong to now. It is the "From Sakha". You must be allowed to approve memberships. The From Sakha must be inside your own area.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 2, $s$Press Sakha Transfer / Darshak in the left menu. The Pending Release tab is open. Press the request's row.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 3, $s$Read Request Type, From Sakha, To Sakha and Reason.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 4, $s$Remarks is optional if you release. It is required if you reject. The box shows "Optional to release, required to reject..."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 5, $s$To say yes, press Release to Destination. The system does not ask you to confirm. The request now waits for the destination Sakha. Its tag changes to "Awaiting destination Sakha". The page shows "Source Sakha released" with the date, the time and your remarks.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 6, $s$To say no, type the reason in Remarks. Then press Reject. Reject stays grey until you type something. The request ends. Its tag says "Rejected by current Sakha". A box says "Source Sakha rejected". You can find it on the Rejected tab.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 7, $s$The number beside the menu name goes down. Press "← Back to list" to go back.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 8, $s$Sometimes it cannot be done. A red message tells you why. One example is "You can only release this member's affiliation within your admin scope." It shows when the From Sakha is outside your area. Another reason is that someone else already answered, so the request no longer waits for this answer.$s$, NULL, NULL),

    -- ===== Sakha Transfer / Darshak: destination decision =====
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 1, $s$This answer belongs to the Sakha the member asked to join. It is the "To Sakha". You must be allowed to approve memberships. The To Sakha must be inside your own area. You can answer only after the current Sakha has released the request.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 2, $s$Press Sakha Transfer / Darshak in the left menu. Press the Pending Accept tab. Then press the request's row.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 3, $s$Check that the page shows "Source Sakha released". Read Request Type, From Sakha, To Sakha and Reason.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 4, $s$Most times, leave the tick box "This is a legacy-import record (manually assign the Local Sakha Number)" empty. The system then gives the member the next Local Sakha Number of the destination Sakha.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 5, $s$Tick the box only if the member already has a number at the destination Sakha from before this system. A box opens called "Local Sakha Number". It shows "Legacy number as previously recorded". Type the number. Accept stays grey until you do.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 6, $s$Remarks is optional if you accept. It is required if you reject. The box shows "Optional to accept, required to reject..."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 7, $s$To say yes, press Accept. The system does not ask you to confirm. The request becomes Completed. The page shows "Destination Sakha accepted" with the date, the time and your remarks. It also shows "New Local Sakha Number:" and the number. An Effective Date shows too. It is the next Dola Purnima, on or after today, that is confirmed in the festival calendar.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 8, $s$Here is what the system did when you pressed Accept. For a Sakha Transfer, it opened the member's record at the destination Sakha. It closed the record at the old Sakha. It moved the member's home Sakha to the destination. It wrote the move in the member's history. For Apply for Darshak, it opened a second record at the destination Sakha as a Darshak. The member stays in their own Sakha. A Darshaka cannot apply to visit another Sakha as a Darshak. That request is refused.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 9, $s$To say no, type the reason in Remarks. Then press Reject. Reject stays grey until you type something. The request ends. Its tag says "Rejected by destination Sakha". A box says "Destination Sakha rejected".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 10, $s$Sometimes it cannot be done. A red message tells you why. One example is "You can only accept this member into this Sakha within your admin scope." It shows when the To Sakha is outside your area. Another is "No confirmed Dola Purnima date is on file on or after today. An administrator must enter/confirm it in the festival reference calendar first." Nothing is changed then. Ask an administrator to confirm the date in the Festival Calendar. Then press Accept again. A Local Sakha Number that is already used at the destination Sakha is also refused.$s$, NULL, NULL),

    -- ===== Member Credentials: tour =====
    ('ADMIN_PEOPLE_CREDS_TOUR', 1, $s$Member Credentials shows, for every active member, if they hold the one good card their membership type needs. A Darshaka needs an Anumati Patra. Everyone else needs a Parichaya Patra. Find it in the Admin Console left menu. A number beside the name shows how many members have a lapsed card. Administrators who may view or manage memberships, or manage users, see it.$s$, 'admin-screen-credentials.png', 'The Member Credentials screen'),
    ('ADMIN_PEOPLE_CREDS_TOUR', 2, $s$The card heading is "Member Credentials". A tag on the right shows the count, like "250 total". Under it is a note: "Every active Sangha Sevi should hold exactly one valid credential — an Anumati Patra for a Darshaka, a Parichaya Patra for everyone else. This view flags anyone missing theirs, nearing expiry, or already lapsed."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 3, $s$Search: type a Sangha Sevi ID or part of a name in the box "Sangha Sevi ID or name...". Then press Enter, or press the Search button.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 4, $s$Credential Health has five choices: All, Missing, Lapsed, Expiring soon and OK. The list changes as soon as you choose. Missing means the member has no good card of the kind they need. Lapsed means the card ended before today. Expiring soon means it ends within the next 60 days. OK means it is good and not near its end.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 5, $s$Membership Type has five choices: All, Darshaka, Regular Member, Associate Member and Honorary Member. The list changes as soon as you choose.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 6, $s$Clear empties all three filters and shows the full list. It is grey when no filter is set.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 7, $s$If the list cannot be read, a red message takes its place. One example is "You do not have permission to view member credentials." When no member matches, the screen says "No members match these filters."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 8, $s$The table has nine columns. Sangha Sevi ID is the member's code. Name is the member's name. Type is the membership type. Sakha is the member's Sakha. Expected Credential says Anumati Patra or Parichaya Patra. Number is the card number, or a dash. Valid To is the date the card ends. Health is a tag: MISSING, LAPSED, EXPIRING or OK. Actions holds buttons.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 9, $s$The worst cases come first. The order is Missing, then Lapsed, then Expiring, then OK. Inside each group, the names go in order. The page shows 50 members at a time. When there are more, "Page 1 of 4" appears under the table with Prev and Next.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 10, $s$You see only members of Sakhas inside your own area. An administrator for the whole of NSS sees everyone.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 11, $s$Press anywhere on a member's row to open the member's credential timeline. See "Opening a member's credential timeline".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 12, $s$Actions has buttons for an administrator who may manage memberships. Issue shows on a row whose Health is MISSING or LAPSED. Promote shows on the row of a Darshaka. Other people see no buttons. See "Issuing a credential to a member who has none or whose credential has lapsed" and "Promoting a Darshaka to Regular Member".$s$, NULL, NULL),

    -- ===== Member Credentials: timeline =====
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 1, $s$In Member Credentials, press a member's row. Do not press a button.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 2, $s$A window opens. Its heading is the member's name. Under it are the Sangha Sevi ID and the membership type.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 3, $s$Each card the member ever held has its own box. The box shows Anumati Patra or Parichaya Patra, the card number, and a status tag. The tag says ACTIVE, EXPIRED, LAPSED or CANCELLED. Under the number you see "Issued" with a date. You see "Valid" with the start and end dates. If the card has one, you also see the Sakha number printed on it.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 4, $s$Under each box are small lines. They tell the story of that card. Each line has the date, what happened, the change of status in brackets, and any remarks.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 5, $s$If the member never had a card, the window says "No Anumati or Parichaya Patra has ever been issued to this member."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 6, $s$You cannot change anything in this window. Press Close to leave it.$s$, NULL, NULL),

    -- ===== Member Credentials: issue =====
    ('ADMIN_PEOPLE_CREDS_ISSUE', 1, $s$Issue is for a member whose Health is MISSING or LAPSED. You must be allowed to manage memberships. The member's Sakha must be inside your own area. Press Issue on the member's row.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 2, $s$A window opens with the title Issue Credential. It shows the member's name and the card that will be issued. A Darshaka gets an Anumati Patra. Everyone else gets a Parichaya Patra.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 3, $s$Document Number is optional. Leave it empty and the system gives the next number. The box says "Leave blank to auto-generate". Type a number only if the system never gave it, such as an old card. The note says so. If the number has a year in it, the year must be the year of issue.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 4, $s$For a Parichaya Patra only, there is a tick box. It says "Sakha President authorises re-issue of a lapsed Parichaya Patra". A lapsed Parichaya Patra cannot be renewed late. Say you leave Document Number empty and the card ended before today. Then the system refuses with "This member's Parichaya Patra lapsed on" and the date, then "and cannot be renewed late. The member must re-apply for an Anumati Patra to re-enter the membership cycle, unless the Sakha President authorises an exception." Tick the box only when the Sakha President has allowed the exception.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 5, $s$Remarks is optional. Write a short note. It is shown in the card's history as "Recorded on the credential's history".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 6, $s$Press Issue. The window closes. The list is read again. The member's row shows the new number and the new Valid To date. No other message shows. Press Cancel to close the window without issuing.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 7, $s$Sometimes it cannot be done. A red message shows inside the window. Nothing is issued. Here are some reasons. The member already has a good card of that kind. A number typed by hand is already used, or has the wrong year. No confirmed Dola Purnima date is on file for the card. An administrator must confirm it in the Festival Calendar first. The member is outside your area.$s$, NULL, NULL),

    -- ===== Member Credentials: promote =====
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 1, $s$Promote is for a Darshaka who becomes a Regular Member. You must be allowed to manage memberships. The member's Sakha must be inside your own area. Press Promote on the Darshaka's row.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 2, $s$A window opens with the title Promote to Regular. It shows the member's name and "Darshaka → Regular Member". A note tells you what happens: "This expires the current Anumati Patra, archives the Darshak Sakha affiliation, opens a new Regular affiliation with a fresh local number, and issues the Parichaya Patra. The Sangha Sevi ID does not change."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 3, $s$Effective Date is optional. Type DD/MM/YYYY or pick from the calendar. The box says "Defaults to the most recent Dola Purnima on or before today." Leave it empty to use that date.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 4, $s$Parichaya Patra Number is optional. Leave it empty and the system gives the next number. The box says "Leave blank to auto-generate".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 5, $s$Remarks is optional. Write a short note. It is kept with the promotion.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 6, $s$Press Promote. The system does not ask you to confirm. Check the member first. The window closes. The list is read again. The member is now a Regular Member with a new Parichaya Patra. The Sangha Sevi ID stays the same. No other message shows. Press Cancel to close the window without promoting.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 7, $s$Sometimes it cannot be done. A red message shows inside the window. Nothing is changed. Here are some reasons. The member is not a Darshaka. The member has no open Sakha record. No confirmed Dola Purnima date is on file on or before today. Type an Effective Date, or ask an administrator to confirm the date in the Festival Calendar.$s$, NULL, NULL),

    -- ===== Create Person: tour =====
    ('ADMIN_PEOPLE_CREATE_TOUR', 1, $s$Create Person is one screen with three steps. Step 1: find or add a person. Step 2: make the person a Sangha Sevi, which is a member with an ID. Step 3: give the person a login. Find it in the Admin Console left menu. Administrators who may manage users or persons see it. To add a new person, you must be allowed to manage persons.$s$, 'admin-screen-create.png', 'The Create Person screen'),
    ('ADMIN_PEOPLE_CREATE_TOUR', 2, $s$The card heading is "Create Person & User Account". At the top of the card, a red box shows any problem. A green box shows what was just done.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 3, $s$Step 1 is Person. "Search Existing Person" has a box that says "Name, Person ID, mobile, or email (min 2 chars)". It also has a Search button. Search stays grey until you type at least 2 letters. Results also show while you type.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 4, $s$The results are a table. It has Person ID, Name, Mobile, Email and a Select button. Press a heading to sort. If there are too many, a note says something like "40 matches — showing 20, refine your search to narrow it down". If nobody is found, it says "No persons found. You can create a new person below."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 5, $s$Press Select, or press the row, to choose a person. A box called "Selected person" shows the initials, name, Person ID, mobile and email. It has a Change button to choose someone else. A warning shows if the person already has a login: "⚠ This person already has a user account." Another warning shows if the login was deleted before: "⚠ This person has a deactivated account — submitting Step 3 will restore it with the new password, not create a second one."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 6, $s$The button "▸ Create New Person" opens the new-person form. The button then reads "▾ Hide New Person Form". The button is hidden once a person is selected. The form has these fields: First Name *, Middle Name, Last Name *, Date of Birth *, Gender *, Code, Mobile, Email and Aadhaar number (optional). A star means you must fill the field. See "Creating a new person (Step 1)".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 7, $s$Step 2 is Sangha Sevi (Membership). It shows after you select a person. Administrators who may manage users or persons see it. Its fields are Membership Type *, Organization (Sakha) *, Sangha Joining Date, the tick box "Legacy member (already has a Local Sakha Number and card number)", the Local Sakha Number, and the Anumati Patra or Parichaya Patra Number. Its buttons are Create Sangha Sevi and Skip for now. See "Making the person a Sangha Sevi (Step 2)".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 8, $s$Step 3 is Account Credentials. It shows after Step 2 is done or skipped. Its fields are Initial Password and the tick box "Force password change on first login". Its button is Create Account. See "Giving the person a login (Step 3)".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 9, $s$You may choose another person. What you typed for the first person is kept while the page stays open. It comes back if you choose that first person again. The password is never kept.$s$, NULL, NULL),

    -- ===== Create Person: new person =====
    ('ADMIN_PEOPLE_CREATE_PERSON', 1, $s$Press Create Person in the left menu. First search for the person, so nobody is added twice. Type a name, Person ID, mobile number or email. Press Search. If the right person is in the list, press Select. Then go to "Making the person a Sangha Sevi (Step 2)".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 2, $s$If the person is not in the list, press "▸ Create New Person". A form opens.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 3, $s$Type First Name and Last Name. You must fill both. If the person has a middle name, type it in Middle Name. Each name is saved with a capital first letter.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 4, $s$Date of Birth: type it as DD/MM/YYYY. The slashes come by themselves. Or press the calendar icon and pick a day. The calendar has Today and Clear buttons and a choice of month and year. A date in the future is refused with "Date of birth cannot be in the future." Other messages are "Invalid date — day must be between 01 and 31.", "Invalid date — month must be between 01 and 12." and "That date does not exist on the calendar."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 5, $s$Gender: pick from the list "Select...".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 6, $s$Contact: fill Code, Mobile and Email. The Code box shows +91. The Mobile box shows "10 digit mobile". You must fill at least one of Mobile or Email. A mobile number or email may belong to someone already. Then a red note shows under the box. It says "Also used by" with that person's name and Person ID. You cannot create that person again.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 7, $s$Aadhaar number is optional. Type the 12 digits. Spaces appear by themselves. A note shows: "Stored encrypted and used only by authorised administrators." A wrong number shows a red message: "Aadhaar number must be exactly 12 digits (spaces or hyphens allowed), must not start with 0 or 1 and must pass the Verhoeff checksum."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 8, $s$Press Create Person. The button stays grey until you fill First Name, Last Name, Date of Birth and Gender. You must also fill Mobile or Email.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 9, $s$The form closes. The new person is selected for you. They have a new Person ID. Go on to Step 2.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 10, $s$Sometimes it cannot be done. A red message at the top tells you why. Examples are "First name is required.", "Last name is required.", "Date of birth is required.", "Gender is required.", "At least one of mobile_number or email is required.", "A person with this mobile number already exists." and "A person with this email already exists." The mobile number and the email are also checked for their form. One example is "Mobile number must contain digits only (no spaces, dashes, or country code)." Another message says the email address is not valid.$s$, NULL, NULL),

    -- ===== Create Person: Step 2 =====
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 1, $s$Step 2 shows after you select a person. It makes the person a Sangha Sevi. That is a member with a Sangha Sevi ID. Maybe the person already has a Sangha Sevi ID. Then press Skip for now. If you try to make another, the system refuses with "This person already has a Sangha Sevi record."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 2, $s$Membership Type: pick from the list "Select...".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 3, $s$Organization (Sakha): pick the member's Sakha. Your area may hold only one Sakha. Then its name shows in a grey box with the note "Auto-selected — this is the only Sakha in your scope." You can pick only a Sakha inside your own area.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 4, $s$Sangha Joining Date is optional. Type DD/MM/YYYY or pick from the calendar.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 5, $s$Local Sakha Number. For a new member, leave "Legacy member (already has a Local Sakha Number and card number)" empty. The text "Auto-generated — the next number in this Sakha's series is assigned on submit." shows. Tick the box only if the person was a member before this system.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 6, $s$If you tick the box, the Sakha's short code appears with a box for the number on the card. The box says "Existing number on the card, e.g. 1192 *". Under it you see "ERP ID:" with the whole number as it will be saved. Maybe the Sakha has no short code. Then a red note says "This Sakha has no short_code assigned yet. An NSS admin must set it first."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 7, $s$After you pick a Membership Type, a line below shows the card for that type. A Darshaka gets an Anumati Patra Number. The others get a Parichaya Patra Number. For a new member the line says it "Will be assigned automatically on submit". The card is good from one Dola Purnima to the next. You do not type the issue date or the year. For a legacy member, a box opens that says "Existing number on the card, e.g. 345/2026/2027 *". A note says "Format: number/year/next year (e.g. 345/2026/2027), exactly as printed on the card."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 8, $s$Press Create Sangha Sevi. It stays grey until you pick a Membership Type and a Sakha. For a legacy member, you must also type the card number. While it works, the button says "Creating...".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 9, $s$A green message says "Sangha Sevi created — ID:" with the new Sangha Sevi ID. Then it says "Anumati Patra issued:" or "Parichaya Patra issued:" with the card number. Step 3 appears.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 10, $s$If you press Skip for now, Step 2 is not done. Step 3 appears at once. Members sign in with their Sangha Sevi ID. So skip only when the person already has one.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 11, $s$Sometimes it cannot be done. A red message at the top tells you why. Here are some reasons. The legacy number or card number is missing, written wrongly, or used by someone else. The person already has a Sangha Sevi record. Or the Sakha is outside your area: "You can only create Sangha Sevi records within your admin scope."$s$, NULL, NULL),

    -- ===== Create Person: Step 3 =====
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 1, $s$Step 3 is Account Credentials. It shows after Step 2 is done or skipped.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 2, $s$Initial Password: type the first password. It needs 8 to 128 characters. It needs at least one capital letter and at least one number. The box shows "Min 8 chars, 1 uppercase, 1 digit". An eye icon in the box shows or hides what you typed.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 3, $s$"Force password change on first login" is ticked at first. So the person must choose their own password when they sign in. Untick it only if the person should keep the password you typed.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 4, $s$Press Create Account. The button stays grey until you type a password. While it works, the button says "Creating...".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 5, $s$A green message says "User account created for" and the person's name. The form is emptied, ready for the next person. The new login is Active at once.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 6, $s$Maybe the person's old login was deleted. Then it is brought back with the new password. A second login is not made.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 7, $s$Sometimes it cannot be done. A red message at the top tells you why. One example is "A user account already exists for this person." The password may be too short, or lack a capital letter or a number. Or the person is outside your area: "You can only create accounts within your admin scope."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 8, $s$Tell the person the password face to face or by phone. Never send it in an open message.$s$, NULL, NULL),

    -- ===== Create Sangha Sevi: tour =====
    ('ADMIN_PEOPLE_CREATESS_TOUR', 1, $s$Create Sangha Sevi makes a person who is already in the system a Sangha Sevi. A Sangha Sevi is a member with a Sangha Sevi ID. Find it in the Admin Console left menu. Administrators who may manage users or persons see it. To add a person who is not in the system yet, use Create Person first.$s$, 'admin-screen-createSS.png', 'The Create Sangha Sevi screen'),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 2, $s$The card heading is "Create Sangha Sevi". A red box at the top shows any problem. A green box shows what was just done.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 3, $s$Step 1 is Search Person. The box "Search by Name, Person ID, mobile, or email" says "Min 2 characters". Next to it is a Search button. It stays grey until you type at least 2 letters. Results also show while you type.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 4, $s$The results are a table. It has Person ID, Name, Mobile, Email and Sakha. Each row has a button at the end. Press a heading to sort. When there are more people than fit, a note says something like "40 matches — showing 20, refine your search to narrow it down". When nobody is found, it says: No persons found. Create a person first via the "Create Person" tab.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 5, $s$Some rows cannot be selected. A person who is already a Sangha Sevi has a red tag "SS:" with the ID beside the name. The row says "Already SS" where the Select button would be. If the record is deactivated, the row says "Deactivated SS" and has an Activate button. A person whose request still waits has an orange tag, "Pending Approval". If you may approve memberships, you see a "View & Approve" button. Others see "Pending". Every other person has a Select button.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 6, $s$"View & Approve" opens Registration Approvals at that request. See "Approving a registration request". "Activate" is in "Restoring a deactivated Sangha Sevi".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 7, $s$After you choose someone, a box called "Selected person" shows the name and Person ID. It has a Change button to choose another person.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 8, $s$Step 2 is Membership Details. Its fields are Membership Type *, Organization (Sakha) *, Sangha Joining Date, the legacy tick box and Local Sakha Number, and the Anumati Patra or Parichaya Patra Number. At the bottom, an administrator who may manage users sees "Also create a login account for this member". It has Initial Password * and "Force password change on first login". The button is Create Sangha Sevi. See "Creating a Sangha Sevi for an existing person".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 9, $s$You may choose another person. What you typed for the first person is kept while the page stays open. It comes back if you choose that first person again. The password is never kept.$s$, NULL, NULL),

    -- ===== Create Sangha Sevi: create =====
    ('ADMIN_PEOPLE_CREATESS_CREATE', 1, $s$Press Create Sangha Sevi in the left menu. Type at least 2 letters of the person's name, Person ID, mobile number or email. Press Search.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 2, $s$Press Select on the right row. If the person is not in the list, make them first in Create Person. Some rows cannot be selected. They show a red message: "This person is already a Sangha Sevi (ID: " the ID "). Cannot create another." or "This person has a pending registration claim. Approve or reject it first." or, for a deactivated record, "This person already has a deactivated Sangha Sevi record (ID: " the ID "). A new one cannot be created; the record has to be restored." A person keeps one Sangha Sevi ID for life.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 3, $s$Step 2 appears. Membership Type: pick from "Select...".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 4, $s$Organization (Sakha): pick the Sakha. Your area may hold only one Sakha. Then it is filled in for you in a grey box with "Auto-selected — this is the only Sakha in your scope." You can pick only a Sakha inside your own area.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 5, $s$Sangha Joining Date is optional. Type DD/MM/YYYY or pick from the calendar.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 6, $s$Legacy or new. A person who was a member before this system already has a Local Sakha Number and a card number. Tick "Legacy member (already has a Local Sakha Number and card number)". A box opens beside the Sakha's short code. Type the number on the card there. The box says "Existing number on the card, e.g. 1192 *". Below it, type the card number. That box says "Existing number on the card, e.g. 345/2026/2027 *". The format is number/year/next year, just as printed on the card. The line "ERP ID:" shows the whole Local Sakha Number as it will be saved.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 7, $s$A new member needs neither number. Leave the box empty. For the Local Sakha Number you see "Auto-generated — the next number in this Sakha's series is assigned on submit." The card line says it "Will be assigned automatically on submit". A Darshaka gets an Anumati Patra. The others get a Parichaya Patra. The card is good from one Dola Purnima to the next. The system fills in the number, the issue date and the validity. You type none of them.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 8, $s$Maybe the Sakha has no short code. Then a red note says "This Sakha has no short_code assigned yet. An NSS admin must set it first." Ask an NSS administrator to set it.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 9, $s$You can give the member a login at the same time. Tick "Also create a login account for this member". Only an administrator who may manage users sees this. The note says "Login is by Sangha Sevi ID — the account becomes usable as soon as this record is created." Type the Initial Password *. It needs 8 to 128 characters, one capital letter and one number. The eye icon shows what you typed. "Force password change on first login" is ticked at first. So the member chooses their own password when they sign in.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 10, $s$Press Create Sangha Sevi. It stays grey until you choose the person, the Membership Type and the Sakha. If the login is ticked, you must also type the password. For a legacy member, you must also type the card number. While it works, the button says "Creating...".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 11, $s$A green message says "Sangha Sevi created — ID:" with the new ID. If a login was made, it then says "Login account created (login with the Sangha Sevi ID).". Last it says "Anumati Patra issued:" or "Parichaya Patra issued:" with the card number. The form is emptied for the next person.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 12, $s$Sometimes it cannot be done. A red message at the top tells you why. Here are some reasons. The legacy number or card number is missing, written wrongly, or used by someone else. "A user account already exists for this person.". The password is weak. Or the Sakha is outside your area: "You can only create Sangha Sevi records within your admin scope." Nothing is created then.$s$, NULL, NULL),

    -- ===== Create Sangha Sevi: restore =====
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 1, $s$A person keeps one Sangha Sevi ID for life. Say their record was deactivated. You cannot make a new one. The old record is restored instead, with the same ID.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 2, $s$In Create Sangha Sevi, search for the person. Find the row with the red tag "SS:" and the text "Deactivated SS". It has an Activate button. Press it.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 3, $s$A box opens with the title Restore Sangha Sevi. It asks: Restore Sangha Sevi, then the ID, for the person's name? It also says "The membership and its Sakha affiliation are reactivated. Login access is not restored." Press Restore.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 4, $s$A message says "Sangha Sevi" and the ID "has been restored." The list is read again. The row now says "Already SS".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 5, $s$Restoring does not bring back the login. To let the person sign in again, give them a login in Create Person, Step 3. Or use User Accounts if they still have a login.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 6, $s$Sometimes it cannot be done. A red message tells you why. Here are some reasons. The person is outside your area. The record is already active. Or no Sakha record was closed when it was deactivated, so it cannot be restored by itself.$s$, NULL, NULL),

    -- ===== Change Password: tour =====
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 1, $s$Your password is on the Settings page: press Settings in the left menu (of the Admin Console or of your dashboard), then Sign-in & security. Everyone has it. It changes only your own password. To set the password of another person, see "Resetting a password".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 2, $s$The card heading is "Your password". A red box at the top of the card shows a problem. A green box shows that it worked.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 3, $s$Current password: type the password you use now. An eye icon in the box shows or hides what you typed.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 4, $s$New password: type the new one. The box shows "Min 8 characters, 1 capital letter, 1 digit". It has the same eye icon.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 5, $s$Confirm new password: type the new password again.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 6, $s$The new password needs 8 to 128 characters, at least one capital letter and at least one digit. After every change a confirmation email is sent to you.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 7, $s$The button "Change password" stays grey until all three boxes are filled. While it works, it says "Changing...". See "Changing your own password".$s$, NULL, NULL),

    -- ===== Change Password: task =====
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 1, $s$Press Settings in the left menu, then Sign-in & security.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 2, $s$Type the password you use now in Current password.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 3, $s$Type the new password in New password. Type the same one again in Confirm new password. The new password needs 8 to 128 characters. It needs at least one capital letter and at least one number. It must not be the same as the old one.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 4, $s$Press "Change password".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 5, $s$A green message says "Password changed. A confirmation has been sent to your email." The three boxes are emptied.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 6, $s$If it fails, a red message tells you why. "Passwords do not match." means the new password and the second one differ. Nothing is sent. "Current password is incorrect." and "New password must differ from the current password." are also possible. Another message says the new password needs a capital letter or a number, or has the wrong length.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 7, $s$Do not tell your password to anyone.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_PEOPLE_APPROVE_GREY', 'ADMIN', 'MEMBERSHIP_APPROVE',
     $q$Approve & Activate is grey and I cannot press it. Why?$q$,
     $a$Look for a red notice above the Admin Remarks box. It says: "This Sakha has no short_code assigned yet. An NSS admin must set it first — approval will fail until then." The Sakha the person asked to join has no short code. The system cannot make a Local Sakha Number without it. Ask an NSS administrator to set the short code of the Sakha. Then open the request again. The button is also grey for a moment while a decision is being sent. If you change the Sakha with Edit, the check is made for the new Sakha.$a$, 'en', 300),
    ('ADMIN_FAQ_PEOPLE_LEGACY', 'ADMIN', 'MEMBERSHIP_APPROVE',
     $q$When do I tick "Legacy member (already has a Local Sakha Number and card number)"?$q$,
     $a$Tick it only for a person who was a member before this system. That person still has their old Local Sakha Number. They also have the number printed on their Anumati Patra or Parichaya Patra card. Then you must type both numbers. Type the card number just as printed, like 345/2026/2027. For anyone else, leave the box empty. The system gives both numbers itself. If you type a number for a person who is not legacy, the system refuses it. The same rule works in Registration Approvals, Create Person and Create Sangha Sevi.$a$, 'en', 301),
    ('ADMIN_FAQ_PEOPLE_REJECT_REASON', 'ADMIN', 'MEMBERSHIP_APPROVE',
     $q$Why can I not press Reject, and what happens to the person?$q$,
     $a$Reject needs a reason. It stays grey until you type something in Admin Remarks. It does not ask you to confirm, so check the request before you press it. The request moves to the Rejected tab. It shows your name, the date and your reason. The person's login is not turned on.$a$, 'en', 302),
    ('ADMIN_FAQ_PEOPLE_CHANGEREQ_WAITING', 'ADMIN', 'MEMBERSHIP_VIEW',
     $q$I released a Sakha Transfer request, but it is not finished. Why?$q$,
     $a$A request needs two answers. Your release is the first one. After it, the request waits on the Pending Accept tab with the tag "Awaiting destination Sakha". It waits for the Sakha the member asked to join. The request is Completed only when that Sakha presses Accept. Then the member's record moves. If that Sakha presses Reject, the request ends as "Rejected by destination Sakha". You can answer for the other Sakha only if both Sakhas are inside your own area.$a$, 'en', 303),
    ('ADMIN_FAQ_PEOPLE_NO_ISSUE_BUTTON', 'ADMIN', 'MEMBERSHIP_MANAGE',
     $q$There is no Issue button on a member's row. Why?$q$,
     $a$Issue shows only on a row whose Health is MISSING or LAPSED. Only an administrator who may manage memberships sees it. A member whose card is OK or EXPIRING already has a good card. Promote shows only on the rows of Darshakas. Say a Parichaya Patra has lapsed. It cannot be renewed late, unless the Sakha President allows an exception. Tick the box in the Issue window only with that permission.$a$, 'en', 304),
    ('ADMIN_FAQ_PEOPLE_CANNOT_SELECT_PERSON', 'ADMIN', 'PERSON_MANAGE',
     $q$In Create Sangha Sevi I cannot select a person. What does it mean?$q$,
     $a$The row tells you why. "Already SS" means the person already has a Sangha Sevi ID. "Deactivated SS" means their record was deactivated. Press Activate to bring it back with the same ID. A person keeps one ID for life. "Pending Approval" means the person registered and nobody has decided yet. Approve or reject the request in Registration Approvals first. If the person is not in the list at all, create them in Create Person.$a$, 'en', 305)
ON CONFLICT (faq_code, language_code) DO NOTHING;
