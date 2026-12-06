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
     $t$Every part of the Registration Approvals screen: the list, the Pending, Approved and Rejected tabs, and a request's details.$t$,
     'MEMBERSHIP_APPROVE', 'en', 300),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 'ADMIN', 'People', 'Approving a registration request',
     $t$Accept a person who registered, give them a Sangha Sevi ID and let them sign in.$t$,
     'MEMBERSHIP_APPROVE', 'en', 301),
    ('ADMIN_PEOPLE_CLAIMS_REJECT', 'ADMIN', 'People', 'Rejecting a registration request',
     $t$Refuse a registration request and record the reason.$t$,
     'MEMBERSHIP_APPROVE', 'en', 302),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 'ADMIN', 'People', 'Correcting a registration request before you decide',
     $t$Change a pending request's name, Sakha, membership type, numbers, contact details or Aadhaar number.$t$,
     'MEMBERSHIP_APPROVE', 'en', 303),

    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 'ADMIN', 'People', 'Sakha Transfer / Darshak section by section',
     $t$Every part of the screen that lists members' requests to change Sakha or to attend another Sakha as a Darshak.$t$,
     'MEMBERSHIP_VIEW', 'en', 305),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 'ADMIN', 'People', 'Releasing or rejecting a request as the member''s current Sakha',
     $t$The first decision: the Sakha the member is leaving, or attends now, releases the request or refuses it.$t$,
     'MEMBERSHIP_APPROVE', 'en', 306),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 'ADMIN', 'People', 'Accepting or rejecting a request as the destination Sakha',
     $t$The second decision: the Sakha the member asked to join accepts the request or refuses it.$t$,
     'MEMBERSHIP_APPROVE', 'en', 307),

    ('ADMIN_PEOPLE_CREDS_TOUR', 'ADMIN', 'People', 'Member Credentials section by section',
     $t$Every part of the screen that shows whether each member holds a valid Anumati Patra or Parichaya Patra.$t$,
     'MEMBERSHIP_VIEW', 'en', 310),
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 'ADMIN', 'People', 'Opening a member''s credential timeline',
     $t$See every Anumati Patra and Parichaya Patra a member has ever held.$t$,
     'MEMBERSHIP_VIEW', 'en', 311),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 'ADMIN', 'People', 'Issuing a credential to a member who has none or whose credential has lapsed',
     $t$Give a member the one credential their membership type needs.$t$,
     'MEMBERSHIP_MANAGE', 'en', 312),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 'ADMIN', 'People', 'Promoting a Darshaka to Regular Member',
     $t$Change a Darshaka into a Regular Member and issue the Parichaya Patra.$t$,
     'MEMBERSHIP_MANAGE', 'en', 313),

    ('ADMIN_PEOPLE_CREATE_TOUR', 'ADMIN', 'People', 'Create Person section by section',
     $t$Every part of the Create Person screen, from finding a person to giving them a login.$t$,
     'PERSON_MANAGE', 'en', 320),
    ('ADMIN_PEOPLE_CREATE_PERSON', 'ADMIN', 'People', 'Creating a new person (Step 1)',
     $t$Add a person who is not yet in the system.$t$,
     'PERSON_MANAGE', 'en', 321),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 'ADMIN', 'People', 'Making the person a Sangha Sevi (Step 2)',
     $t$Give the person a Sangha Sevi ID, a Sakha, a Local Sakha Number and a Patra.$t$,
     'PERSON_MANAGE', 'en', 322),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 'ADMIN', 'People', 'Giving the person a login (Step 3)',
     $t$Set the first password so the person can sign in.$t$,
     'PERSON_MANAGE', 'en', 323),

    ('ADMIN_PEOPLE_CREATESS_TOUR', 'ADMIN', 'People', 'Create Sangha Sevi section by section',
     $t$Every part of the screen that makes an existing person a Sangha Sevi.$t$,
     'PERSON_MANAGE', 'en', 330),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 'ADMIN', 'People', 'Creating a Sangha Sevi for an existing person',
     $t$Choose the person, fill in the membership details and create the record, with a login if you wish.$t$,
     'PERSON_MANAGE', 'en', 331),
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 'ADMIN', 'People', 'Restoring a deactivated Sangha Sevi',
     $t$Bring back a person's earlier Sangha Sevi record, with the same ID.$t$,
     'PERSON_MANAGE', 'en', 332),

    ('ADMIN_PEOPLE_PASSWORD_TOUR', 'ADMIN', 'People', 'Change Password section by section',
     $t$Every part of the screen where an administrator changes their own password.$t$,
     NULL, 'en', 340),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 'ADMIN', 'People', 'Changing your own password',
     $t$Choose a new password for your own sign-in.$t$,
     NULL, 'en', 341)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== Registration Approvals: tour =====
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 1, $s$Registration Approvals is where a person's request to join is checked and decided. It is in the Admin Console left menu. A number beside the menu name tells you how many requests are waiting. The menu item is shown only to administrators who may approve memberships or manage user accounts, the same rights the list and the decisions need.$s$, 'admin-screen-claims.png', 'The Registration Approvals screen'),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 2, $s$At the top are three tabs: Pending, Approved and Rejected. The tab you are on is highlighted. Pending shows a small number when requests are waiting. Pressing a tab shows the requests with that status, starting at page 1.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 3, $s$Below the tabs is a card. Its heading is the tab name in capital letters followed by "Registration Claims", for example "PENDING Registration Claims". On its right a tag says how many there are, for example "12 total".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 4, $s$If there is nothing to show, the card says "No pending claims found.", "No approved claims found." or "No rejected claims found.", according to the tab.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 5, $s$The table has these columns: Person ID, Name, Sakha (the Sakha the person asked to join), Membership (a tag such as Darshaka or Regular Member), Local No. and Submitted (the date the request was made). Local No. shows the person's existing Local Sakha Number, or "To be generated" when the system will give one when you approve, or a dash for a person who says they have a number but has not given it.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 6, $s$Press a column heading to sort the whole list by it. Press it again to reverse the order. Sorting always goes back to page 1. Without sorting, the request that has waited longest is at the top.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 7, $s$Press a person's row, or the View → button at the end of it, to open the request.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 8, $s$When there are more than 20 requests, a bar under the table says, for example, "Page 1 of 3", with Prev and Next buttons. Prev is grey on the first page and Next is grey on the last.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 9, $s$You see only the requests for Sakhas inside your own area. An administrator for the whole of NSS sees all of them.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 10, $s$An opened request shows "← Back to list" at the top left. Press it to return to the list; the list is read again, so it is up to date.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 11, $s$The request card shows the person's name, then "Person ID:" and the ID. On the right is a tag with the status: PENDING, APPROVED or REJECTED. While the status is PENDING, an Edit button is beside it.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 12, $s$The details are: Claimed Sakha; Membership Type; "Existing member before this system?" (the answer is "Yes — legacy member" or "No — new member"); Local Sakha Number; and the card number, labelled Anumati Patra Number for a Darshaka and Parichaya Patra Number for everyone else.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 13, $s$Under Local Sakha Number and the card number you may see "(will be generated on approval)". That is normal for a new member. "(missing — correct before approving)" means the person said they were a member before but gave no number; press Edit and fill it in, or approval will be refused.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 14, $s$Next come Joining Date ("(not provided)" if the person left it out), Mobile and Email (a dash if empty).$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 15, $s$If the person also attends another Sakha as a Darshak, three more details appear: "Also attending as Darshak at", "Existing Darshak there before this system?" ("Yes — legacy" or "No — new there") and "Local Sakha Number (Darshak Sakha)".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 16, $s$On an Approved or Rejected request, a green or red box says "APPROVED" or "REJECTED" by the administrator's name, on the date and time of the decision, followed by the remarks in italics if any were written.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 17, $s$On a Pending request you also see: a red message if the decision failed; a red notice "This Sakha has no short_code assigned yet. An NSS admin must set it first — approval will fail until then." when the Sakha has no short code; the box labelled "Admin Remarks (required for rejection)" ("Optional for approval, required for rejection..."); and the two buttons Approve & Activate and Reject. See "Approving a registration request" and "Rejecting a registration request".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_TOUR', 18, $s$Press Edit to correct the request. The details turn into a form. See "Correcting a registration request before you decide".$s$, NULL, NULL),

    -- ===== Registration Approvals: approve =====
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 1, $s$When a person registers and says they are a member, they cannot sign in until an administrator approves the request. Press Registration Approvals in the left menu. The Pending tab is open.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 2, $s$Press the person's row, or View →, to open the request.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 3, $s$Check the details: Claimed Sakha, Membership Type, whether the person was a member before this system, the Local Sakha Number, the card number, Joining Date and the contact details. If anything is wrong or missing, press Edit and correct it first (see "Correcting a registration request before you decide").$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 4, $s$A person who was a member before this system must have both numbers filled in: the Local Sakha Number and the number printed on their card. A new member must have neither: the system gives both. If the numbers do not follow this rule, approval is refused with a red message.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 5, $s$Optionally type a note in Admin Remarks. It is kept with the decision.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 6, $s$Press Approve & Activate. It stays grey while the decision is being sent. It is also grey, and cannot be pressed, when the red notice "This Sakha has no short_code assigned yet. An NSS admin must set it first — approval will fail until then." is showing: the Sakha has no short code. Ask an NSS administrator to set the Sakha's short code, then come back.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 7, $s$A message box opens: "Claim approved successfully." with the person's Sangha Sevi ID, and "The user account is now ACTIVE — the member can log in using the password they set during registration." Press OK.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 8, $s$What the system has done for you: it created the person's Sangha Sevi record and ID (a person who is not a Darshaka and already had one is linked to it instead); recorded the Sakha and the Local Sakha Number (the number given, or the next number in that Sakha's series); issued the card their type needs (an Anumati Patra for a Darshaka, a Parichaya Patra for everyone else) for a new Sangha Sevi; recorded the second Sakha if the person attends one as a Darshak; and made the login Active.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 9, $s$The list returns, the request has left Pending, and the number beside the menu name goes down by one. The request is now on the Approved tab.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 10, $s$The person signs in with the Sangha Sevi ID and the password they chose when they registered.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_APPROVE', 11, $s$If approval cannot be done, a red message above the Admin Remarks box says why, and nothing is changed. Examples: the request has already been decided ("Claim is already APPROVED." or "Claim is already REJECTED."); the request belongs to a Sakha outside your area ("You do not have admin scope for this organization."); a legacy number or card number is missing, wrongly written or already in use by someone else; a Darshaka is recorded as also attending another Sakha.$s$, NULL, NULL),

    -- ===== Registration Approvals: reject =====
    ('ADMIN_PEOPLE_CLAIMS_REJECT', 1, $s$Open the request as described in "Approving a registration request": Registration Approvals, the Pending tab, then the person's row.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_REJECT', 2, $s$Type the reason in Admin Remarks. A reason is required: the Reject button stays grey until something is typed.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_REJECT', 3, $s$Press Reject. There is no question to confirm, so check the reason first.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_REJECT', 4, $s$The list returns and the request has left Pending. It is now on the Rejected tab. Open it there to see "REJECTED" by your name, the date and time, and your reason in italics. The person's login is not activated.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_REJECT', 5, $s$If it cannot be done, a red message says why: the request was already decided ("Claim is already APPROVED." or "Claim is already REJECTED."), or it belongs to a Sakha outside your area ("You do not have admin scope for this organization.").$s$, NULL, NULL),

    -- ===== Registration Approvals: edit =====
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 1, $s$Only a Pending request can be edited. Open it and press Edit at the top right of the request card. A blue note says: "Edit registration details before approving. Changes update both the claim and person records." So a name, mobile number, email or Aadhaar number you change here is changed on the person as well.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 2, $s$First Name and Last Name: type the corrected names. The system writes each name with a capital first letter.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 3, $s$Claimed Sakha: choose the right Sakha from the list "Select Sakha...". You may only choose a Sakha inside your own area; the system refuses any other. Only a Sakha (or Sakha Asana) can be chosen.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 4, $s$Membership Type: choose from the list "Select type...". If you change it to Darshaka while the request names a second Sakha where the person attends as a Darshak, that second Sakha is removed, because a Darshaka cannot attend another Sakha as a Darshak (the Darshaka transfers instead).$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 5, $s$Local Sakha Number: tick "Legacy member (already has a Local Sakha Number and card number)" only if the person was already a member before this system. A box opens for the Local Sakha Number. If it is not ticked, the text "Auto-generated on approval." shows and the system will give the number.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 6, $s$Anumati Patra Number or Parichaya Patra Number (the label follows the membership type): for a legacy member, type the number exactly as printed on the card, for example 345/2026/2027 (the box shows "Existing number on the card, e.g. 345/2026/2027"). For a new member it says "Auto-generated on approval."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 7, $s$If the person also attends another Sakha as a Darshak, a further group appears: "Local Sakha Number (Darshak Sakha)", with a tick box "Legacy Darshak there (already has a number)". Tick it and type the existing number there, or leave it unticked to have a number given on approval.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 8, $s$Unticking a legacy box clears the number you had typed for it. The rule is the same for every number: a legacy member must have the number; anyone else must not.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 9, $s$Joining Date: type the date as DD/MM/YYYY (the slashes come by themselves) or press the calendar icon and choose a day. The calendar has Today and Clear buttons. A message such as "Invalid date — day must be between 01 and 31." or "That date does not exist on the calendar." shows under a wrong date.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 10, $s$Country Code (the box shows +91), Mobile Number (digits only) and Email: correct them if needed. Before anything is sent, the page checks the form of the number and the email and shows a red message, for example "A country phone code (e.g. +91) is required with a mobile number." or "Mobile number must contain digits only (no spaces, dashes, or country code)."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 11, $s$Aadhaar number (optional): under the label it says "Leave blank to keep what is on file." Type the 12 digits (spaces appear by themselves, as in "XXXX XXXX XXXX"). The note "Stored encrypted and used only by authorised administrators." shows. A wrong number shows a red message: "Aadhaar number must be exactly 12 digits (spaces or hyphens allowed), must not start with 0 or 1 and must pass the Verhoeff checksum." The box never shows the number already on file.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 12, $s$To remove an Aadhaar number already on file, tick "Clear stored Aadhaar". The Aadhaar box is then greyed out.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 13, $s$Press Save Changes. Only what you changed is sent. If you changed nothing, the form simply closes. When it is saved, the form closes and the request is shown again with the new details. Cancel closes the form without saving anything.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CLAIMS_EDIT', 14, $s$If the changes cannot be saved, a red message appears at the top of the form and nothing is changed. Examples: "Cannot edit a APPROVED claim." (the request was decided meanwhile), "Not authorized for this organization." or "Not authorized for the new organization." (a Sakha outside your area), a mobile number or email in the wrong form, or a legacy number or card number that is missing, wrongly written or already in use.$s$, NULL, NULL),

    -- ===== Sakha Transfer / Darshak: tour =====
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 1, $s$Sakha Transfer / Darshak lists the requests that members make from their own dashboard: a Sakha Transfer (moving to another Sakha) or Apply for Darshak (attending another Sakha as a Darshak while staying in their own). A number beside the menu name shows how many wait for the first decision. The menu item is shown to administrators who may view or approve memberships.$s$, 'admin-screen-changeRequests.png', 'The Sakha Transfer / Darshak screen'),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 2, $s$Every request needs two decisions, in this order: first the Sakha the member belongs to now releases it, then the Sakha the member asked to join accepts it. Only then is it Completed.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 3, $s$At the top are four tabs: Pending Release (waiting for the first decision; it shows a number when some wait), Pending Accept (released, waiting for the second decision), Completed, and Rejected (refused by either Sakha).$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 4, $s$The card heading is the tab name followed by "Change Requests", for example "Pending Release Change Requests", with a tag on the right such as "5 total". When nothing matches it says "No change requests found for this filter."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 5, $s$The table has: Sangha Sevi ID; Name; Type (a tag, Transfer or Darshak); From Sakha; To Sakha; Status; and Requested (the date the member made the request). The Status tag reads "Awaiting your current Sakha", "Awaiting destination Sakha", "Completed", "Rejected by current Sakha" or "Rejected by destination Sakha".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 6, $s$Press a row, or View → at its end, to open the request.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 7, $s$When there are more than 20 requests, "Page 1 of 2" with Prev and Next appears under the table. On the Rejected tab the page shows the 20 most recent refused by the current Sakha together with the 20 most recent refused by the destination Sakha, so Prev and Next do not reach older ones.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 8, $s$You see a request if either Sakha involved is inside your own area. An administrator for the whole of NSS sees all of them.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 9, $s$An opened request shows "← Back to list" at the top left, the member's name, "Sangha Sevi ID:" and the ID, and a status tag.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 10, $s$The details are: Request Type ("Sakha Transfer" or "Apply for Darshak"); From Sakha; To Sakha; Requested (date); Reason (the member's words, or "(not provided)"); and Effective Date, which appears only once the request is Completed.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 11, $s$After the first decision a box says "Source Sakha released" or "Source Sakha rejected", with the date and time and the remarks, if any. After the second, a box says "Destination Sakha accepted" or "Destination Sakha rejected" in the same way, and for an accepted request also "New Local Sakha Number:" with the number given.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 12, $s$Below that, a red message shows if a decision could not be made. While the request is Awaiting your current Sakha you see a Remarks box with Release to Destination and Reject. While it is Awaiting destination Sakha you see a legacy tick box, a Remarks box, Accept and Reject. A Completed or Rejected request has no buttons. See "Releasing or rejecting a request as the member's current Sakha" and "Accepting or rejecting a request as the destination Sakha".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_TOUR', 13, $s$An administrator cannot file a request from this screen. The member files it from their own dashboard, in the Membership tab, with Request Sakha Transfer or Apply for Darshak.$s$, NULL, NULL),

    -- ===== Sakha Transfer / Darshak: source decision =====
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 1, $s$This decision belongs to the Sakha the member is leaving (for a transfer) or belongs to now (for a Darshak request): the "From Sakha". You need the right to approve memberships and the From Sakha must be inside your own area.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 2, $s$Press Sakha Transfer / Darshak in the left menu. The Pending Release tab is open. Press the request's row.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 3, $s$Read Request Type, From Sakha, To Sakha and Reason.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 4, $s$Remarks: optional if you release, required if you reject. The box shows "Optional to release, required to reject..."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 5, $s$To agree, press Release to Destination. There is no question to confirm. The request now waits for the destination Sakha, and its tag changes to "Awaiting destination Sakha". The page shows "Source Sakha released" with the date and time and your remarks.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 6, $s$To refuse, type the reason in Remarks, then press Reject. Reject stays grey until something is typed. The request ends, with the tag "Rejected by current Sakha" and the box "Source Sakha rejected". It appears on the Rejected tab.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 7, $s$The number beside the menu name goes down. Press "← Back to list" to return.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_SOURCE', 8, $s$If it cannot be done, a red message says why. For example "You can only release this member's affiliation within your admin scope." when the From Sakha is outside your area, or that the request is no longer waiting for this decision because someone else has already decided it.$s$, NULL, NULL),

    -- ===== Sakha Transfer / Darshak: destination decision =====
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 1, $s$This decision belongs to the Sakha the member asked to join: the "To Sakha". You need the right to approve memberships and the To Sakha must be inside your own area. It is only possible after the current Sakha has released the request.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 2, $s$Press Sakha Transfer / Darshak in the left menu, then the Pending Accept tab, then the request's row.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 3, $s$Check that the page shows "Source Sakha released" and read Request Type, From Sakha, To Sakha and Reason.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 4, $s$Normally leave the tick box "This is a legacy-import record (manually assign the Local Sakha Number)" empty. The system then gives the member the next Local Sakha Number of the destination Sakha.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 5, $s$Tick it only if the member already has a number at the destination Sakha from before this system. A box "Local Sakha Number" opens ("Legacy number as previously recorded"). Type the number. Accept stays grey until you do.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 6, $s$Remarks: optional if you accept, required if you reject. The box shows "Optional to accept, required to reject..."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 7, $s$To agree, press Accept. There is no question to confirm. The request becomes Completed and the page shows "Destination Sakha accepted", with the date and time, your remarks and "New Local Sakha Number:" followed by the number. An Effective Date is also shown. It is the next Dola Purnima on or after today that is confirmed in the festival calendar.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 8, $s$What the system has done on Accept. For a Sakha Transfer: it opened the member's record at the destination Sakha, closed the record at the old Sakha, moved the member's home Sakha to the destination and noted the move in the member's history. For Apply for Darshak: it opened a second record at the destination Sakha as a Darshak; the member stays in their own Sakha. A Darshaka cannot apply to attend another Sakha as a Darshak: the request is refused.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 9, $s$To refuse, type the reason in Remarks and press Reject. Reject stays grey until something is typed. The request ends with the tag "Rejected by destination Sakha" and the box "Destination Sakha rejected".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CHANGEREQ_DEST', 10, $s$If it cannot be done, a red message says why. For example "You can only accept this member into this Sakha within your admin scope." when the To Sakha is outside your area, or "No confirmed Dola Purnima date is on file on or after today. An administrator must enter/confirm it in the festival reference calendar first." Nothing is changed in that case; ask an administrator to confirm the date in the Festival Calendar, then press Accept again. A Local Sakha Number already in use at the destination Sakha is also refused.$s$, NULL, NULL),

    -- ===== Member Credentials: tour =====
    ('ADMIN_PEOPLE_CREDS_TOUR', 1, $s$Member Credentials shows, for every active member, whether they hold the one valid card their membership type needs: an Anumati Patra for a Darshaka, a Parichaya Patra for everyone else. It is in the Admin Console left menu, with a number beside the name showing how many members' cards have lapsed. It is shown to administrators who may view or manage memberships or manage users.$s$, 'admin-screen-credentials.png', 'The Member Credentials screen'),
    ('ADMIN_PEOPLE_CREDS_TOUR', 2, $s$The card heading is "Member Credentials", with a tag on the right such as "250 total". Under it a note reads: "Every active Sangha Sevi should hold exactly one valid credential — an Anumati Patra for a Darshaka, a Parichaya Patra for everyone else. This view flags anyone missing theirs, nearing expiry, or already lapsed."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 3, $s$Search: type a Sangha Sevi ID or part of a name ("Sangha Sevi ID or name..."), then press Enter or the Search button.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 4, $s$Credential Health: All, Missing, Lapsed, Expiring soon or OK. The list changes as soon as you choose. Missing means the member holds no valid card of the kind they need. Lapsed means the card ran out before today. Expiring soon means it runs out within the next 60 days. OK means it is valid and not close to its end.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 5, $s$Membership Type: All, Darshaka, Regular Member, Associate Member or Honorary Member. The list changes as soon as you choose.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 6, $s$Clear puts all three filters back to empty and shows the full list. It is grey when no filter is set.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 7, $s$A red message replaces the list if it cannot be read, for example "You do not have permission to view member credentials." When no member matches, the screen says "No members match these filters."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 8, $s$The table has: Sangha Sevi ID; Name; Type (the membership type); Sakha; Expected Credential (Anumati Patra or Parichaya Patra); Number (the card number, or a dash); Valid To (the date the card ends); Health (a tag: MISSING, LAPSED, EXPIRING or OK); and Actions.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 9, $s$The worst cases are listed first: Missing, then Lapsed, then Expiring, then OK, and by name within each group. Fifty members are shown per page; when there are more, "Page 1 of 4" with Prev and Next appears under the table.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 10, $s$You see only members of Sakhas inside your own area. An administrator for the whole of NSS sees everyone.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 11, $s$Press anywhere on a member's row to open the member's credential timeline. See "Opening a member's credential timeline".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TOUR', 12, $s$In Actions, an administrator who may manage memberships sees: Issue, on a row whose Health is MISSING or LAPSED; and Promote, on a row of a Darshaka. Others see no buttons. See "Issuing a credential to a member who has none or whose credential has lapsed" and "Promoting a Darshaka to Regular Member".$s$, NULL, NULL),

    -- ===== Member Credentials: timeline =====
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 1, $s$In Member Credentials, press a member's row (not a button).$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 2, $s$A window opens. Its heading is the member's name, and under it are the Sangha Sevi ID and the membership type.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 3, $s$Each card the member has ever held is a box: Anumati Patra or Parichaya Patra, its number, and a status tag (ACTIVE, EXPIRED, LAPSED or CANCELLED). Under the number: "Issued" with the date, "Valid" with the start and end dates and, when there is one, the Sakha number printed on the card.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 4, $s$Under each box, small lines give the history of that card: the date, what happened, the change of status in brackets and any remarks.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 5, $s$If the member has never held a card, the window says "No Anumati or Parichaya Patra has ever been issued to this member."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_TIMELINE', 6, $s$Nothing can be changed in this window. Press Close to leave it.$s$, NULL, NULL),

    -- ===== Member Credentials: issue =====
    ('ADMIN_PEOPLE_CREDS_ISSUE', 1, $s$Issue is for a member whose Health is MISSING or LAPSED. You need the right to manage memberships, and the member's Sakha must be inside your own area. Press Issue on the member's row.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 2, $s$A window opens, titled Issue Credential, with the member's name and the card that will be issued (Anumati Patra for a Darshaka, Parichaya Patra for everyone else).$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 3, $s$Document Number (optional): leave it empty and the system gives the next number ("Leave blank to auto-generate"). Type a number only if it was never given by the system, for example an old card; the note says so. A number that carries a year must match the year of issue.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 4, $s$For a Parichaya Patra only, a tick box reads "Sakha President authorises re-issue of a lapsed Parichaya Patra". A lapsed Parichaya Patra cannot be renewed late: if you leave Document Number empty and the card ran out before today, the system refuses with "This member's Parichaya Patra lapsed on" the date "and cannot be renewed late. The member must re-apply for an Anumati Patra to re-enter the membership cycle, unless the Sakha President authorises an exception." Tick the box only when the Sakha President has authorised the exception.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 5, $s$Remarks (optional): a short note, shown on the card's history ("Recorded on the credential's history").$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 6, $s$Press Issue. The window closes and the list is read again, and the member's row shows the new number and Valid To date. No other message is shown. Cancel closes the window without issuing.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_ISSUE', 7, $s$A refusal appears in red inside the window and nothing is issued. Examples: the member already holds a valid card of that kind; a number typed by hand is already used or has the wrong year; no confirmed Dola Purnima date is on file for the card (an administrator must confirm it in the Festival Calendar first); the member is outside your area.$s$, NULL, NULL),

    -- ===== Member Credentials: promote =====
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 1, $s$Promote is for a Darshaka who becomes a Regular Member. You need the right to manage memberships, and the member's Sakha must be inside your own area. Press Promote on the Darshaka's row.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 2, $s$A window opens, titled Promote to Regular, with the member's name and "Darshaka → Regular Member". A note explains the effect: "This expires the current Anumati Patra, archives the Darshak Sakha affiliation, opens a new Regular affiliation with a fresh local number, and issues the Parichaya Patra. The Sangha Sevi ID does not change."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 3, $s$Effective Date (optional): type DD/MM/YYYY or choose from the calendar. It says "Defaults to the most recent Dola Purnima on or before today." Leave it empty to use that date.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 4, $s$Parichaya Patra Number (optional): leave it empty and the system gives the next number ("Leave blank to auto-generate").$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 5, $s$Remarks (optional): a short note kept with the promotion.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 6, $s$Press Promote. There is no question to confirm, so check the member first. The window closes and the list is read again: the member is now a Regular Member with a new Parichaya Patra. The Sangha Sevi ID stays the same. No other message is shown. Cancel closes the window without promoting.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREDS_PROMOTE', 7, $s$A refusal appears in red inside the window and nothing is changed. Examples: the member is not a Darshaka; the member has no open Sakha record; no confirmed Dola Purnima date is on file on or before today (type an Effective Date, or ask an administrator to confirm the date in the Festival Calendar).$s$, NULL, NULL),

    -- ===== Create Person: tour =====
    ('ADMIN_PEOPLE_CREATE_TOUR', 1, $s$Create Person is one screen in three steps: find or add a person, make the person a Sangha Sevi, and give the person a login. It is in the Admin Console left menu and is shown to administrators who may manage users or persons. Adding a new person needs the right to manage persons.$s$, 'admin-screen-create.png', 'The Create Person screen'),
    ('ADMIN_PEOPLE_CREATE_TOUR', 2, $s$The card heading is "Create Person & User Account". At the top of the card a red box shows any problem and a green box shows what was just done.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 3, $s$Step 1: Person. "Search Existing Person" has a box ("Name, Person ID, mobile, or email (min 2 chars)") and a Search button. Search stays grey until you type at least 2 characters. The results also appear while you type.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 4, $s$Results are a table with Person ID, Name, Mobile, Email and a Select button. Press a heading to sort. If there are too many, a note says, for example, "40 matches — showing 20, refine your search to narrow it down". If nobody is found it says "No persons found. You can create a new person below."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 5, $s$Press Select (or the row) to choose a person. A box "Selected person" shows the initials, name, Person ID, mobile and email, and a Change button to choose someone else. A warning "⚠ This person already has a user account." shows if the person has a login. "⚠ This person has a deactivated account — submitting Step 3 will restore it with the new password, not create a second one." shows if the login was deleted earlier.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 6, $s$The button "▸ Create New Person" opens the new-person form (it changes to "▾ Hide New Person Form"). It is hidden once a person is selected. The fields are: First Name *, Middle Name, Last Name *, Date of Birth *, Gender *, Code, Mobile, Email and Aadhaar number (optional). A star means the field is required. See "Creating a new person (Step 1)".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 7, $s$Step 2: Sangha Sevi (Membership) appears after a person is selected, for an administrator who may manage users or persons. Its fields are Membership Type *, Organization (Sakha) *, Sangha Joining Date, the legacy tick box "Legacy member (already has a Local Sakha Number and card number)", the Local Sakha Number, and the Anumati Patra or Parichaya Patra Number. Its buttons are Create Sangha Sevi and Skip for now. See "Making the person a Sangha Sevi (Step 2)".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 8, $s$Step 3: Account Credentials appears once Step 2 is done or skipped. Its fields are Initial Password and the tick box "Force password change on first login", and its button is Create Account. See "Giving the person a login (Step 3)".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_TOUR', 9, $s$If you choose another person, whatever you typed for the first person is kept for you while the page stays open, and comes back if you choose that person again. The password is never kept.$s$, NULL, NULL),

    -- ===== Create Person: new person =====
    ('ADMIN_PEOPLE_CREATE_PERSON', 1, $s$Press Create Person in the left menu. First search for the person (Step 1) so that nobody is added twice: type a name, Person ID, mobile number or email and press Search. If the right person is listed, press Select and go to "Making the person a Sangha Sevi (Step 2)".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 2, $s$If the person is not listed, press "▸ Create New Person". A form opens.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 3, $s$Type First Name and Last Name (both required) and, if there is one, Middle Name. Each name is saved with a capital first letter.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 4, $s$Date of Birth: type it as DD/MM/YYYY (the slashes come by themselves) or press the calendar icon and choose. The calendar has Today and Clear buttons and a month and year choice. A date in the future is refused with "Date of birth cannot be in the future." Other messages: "Invalid date — day must be between 01 and 31.", "Invalid date — month must be between 01 and 12." and "That date does not exist on the calendar."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 5, $s$Gender: choose from the list "Select...".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 6, $s$Contact: Code (the box shows +91), Mobile ("10 digit mobile") and Email. At least one of Mobile or Email is required. If the mobile number or email already belongs to someone in the system, a red note under the box says "Also used by" that person's name and Person ID. Such a person cannot be created again.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 7, $s$Aadhaar number (optional): type the 12 digits; spaces appear by themselves. The note "Stored encrypted and used only by authorised administrators." shows. A wrong number shows a red message: "Aadhaar number must be exactly 12 digits (spaces or hyphens allowed), must not start with 0 or 1 and must pass the Verhoeff checksum."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 8, $s$Press Create Person. The button stays grey until First Name, Last Name, Date of Birth, Gender and either Mobile or Email are filled in.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 9, $s$The form closes and the new person is selected for you, with a new Person ID. Go on to Step 2.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_PERSON', 10, $s$If it cannot be done, a red message at the top says why, for example "First name is required.", "Last name is required.", "Date of birth is required.", "Gender is required.", "At least one of mobile_number or email is required.", "A person with this mobile number already exists." or "A person with this email already exists." Mobile and email are also checked for their form, for example "Mobile number must contain digits only (no spaces, dashes, or country code)." or a message that the email address is not valid.$s$, NULL, NULL),

    -- ===== Create Person: Step 2 =====
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 1, $s$Step 2 appears after a person is selected. It makes the person a Sangha Sevi: a member with a Sangha Sevi ID. If the person already has a Sangha Sevi ID, press Skip for now instead; creating another is refused with "This person already has a Sangha Sevi record."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 2, $s$Membership Type: choose from the list "Select...".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 3, $s$Organization (Sakha): choose the member's Sakha. If your area holds only one Sakha, its name is shown in a grey box with the note "Auto-selected — this is the only Sakha in your scope." You can choose only a Sakha inside your own area.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 4, $s$Sangha Joining Date (optional): type DD/MM/YYYY or choose from the calendar.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 5, $s$Local Sakha Number. For a new member, leave "Legacy member (already has a Local Sakha Number and card number)" empty. The text "Auto-generated — the next number in this Sakha's series is assigned on submit." shows. Tick the box only if the person was already a member before this system.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 6, $s$If you tick it, the Sakha's short code appears with a box for the number on the card ("Existing number on the card, e.g. 1192 *"), and under it "ERP ID:" with the whole number as it will be saved. If the Sakha has no short code, a red note says "This Sakha has no short_code assigned yet. An NSS admin must set it first."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 7, $s$Once a Membership Type is chosen, a line below shows the card for that type: Anumati Patra Number for a Darshaka, Parichaya Patra Number for the others. For a new member it says it "Will be assigned automatically on submit", with validity from one Dola Purnima to the next; no issue date or year is typed by hand. For a legacy member a box opens ("Existing number on the card, e.g. 345/2026/2027 *") with the note "Format: number/year/next year (e.g. 345/2026/2027), exactly as printed on the card."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 8, $s$Press Create Sangha Sevi. It stays grey until a Membership Type and a Sakha are chosen and, for a legacy member, the card number is typed. While it works it says "Creating...".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 9, $s$A green message says "Sangha Sevi created — ID:" with the new Sangha Sevi ID, then "Anumati Patra issued:" or "Parichaya Patra issued:" with the card number. Step 3 appears.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 10, $s$If you press Skip for now, Step 2 is not done and Step 3 appears at once. Members sign in with their Sangha Sevi ID, so skip only when the person already has one.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_MEMBERSHIP', 11, $s$If it cannot be done, a red message at the top says why, for example that the legacy number or card number is missing, wrongly written or already in use; that the person already has a Sangha Sevi record; or "You can only create Sangha Sevi records within your admin scope." when the Sakha is outside your area.$s$, NULL, NULL),

    -- ===== Create Person: Step 3 =====
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 1, $s$Step 3, Account Credentials, appears once Step 2 is done or skipped.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 2, $s$Initial Password: type the first password. It needs 8 to 128 characters, at least one capital letter and at least one number (the box shows "Min 8 chars, 1 uppercase, 1 digit"). An eye icon in the box shows or hides what you typed.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 3, $s$"Force password change on first login" is ticked at first, so the person must choose their own password when they sign in. Untick it only if they should keep the one you typed.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 4, $s$Press Create Account. The button stays grey until a password is typed. While it works it says "Creating...".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 5, $s$A green message says "User account created for" and the person's name. The form is emptied, ready for the next person. The new login is Active at once.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 6, $s$If the person's earlier login had been deleted, it is brought back with the new password, not created twice.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 7, $s$If it cannot be done, a red message at the top says why, for example "A user account already exists for this person.", a password that is too short or lacks a capital letter or a number, or "You can only create accounts within your admin scope." when the person is outside your area.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATE_ACCOUNT', 8, $s$Tell the person the password in person or by phone, never in an open message.$s$, NULL, NULL),

    -- ===== Create Sangha Sevi: tour =====
    ('ADMIN_PEOPLE_CREATESS_TOUR', 1, $s$Create Sangha Sevi makes a person who is already in the system a Sangha Sevi (a member with a Sangha Sevi ID). It is in the Admin Console left menu and is shown to administrators who may manage users or persons. To add a person who is not yet in the system, use Create Person first.$s$, 'admin-screen-createSS.png', 'The Create Sangha Sevi screen'),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 2, $s$The card heading is "Create Sangha Sevi". A red box at the top shows any problem and a green box shows what was just done.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 3, $s$Step 1: Search Person. The box "Search by Name, Person ID, mobile, or email" ("Min 2 characters") has a Search button, which stays grey until you type at least 2 characters. The results also appear while you type.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 4, $s$The results table has Person ID, Name, Mobile, Email and Sakha, with a button at the end of each row. Press a heading to sort. A note says, for example, "40 matches — showing 20, refine your search to narrow it down" when there are more. When nobody is found it says: No persons found. Create a person first via the "Create Person" tab.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 5, $s$A person who is already a Sangha Sevi has a red tag "SS:" and the ID beside the name, and the text "Already SS" in place of a Select button. If the record is deactivated it says "Deactivated SS" with an Activate button. A person with a registration request still waiting has an orange tag "Pending Approval": an administrator who may approve memberships sees a "View & Approve" button, others see "Pending". These rows cannot be selected. Everyone else has a Select button.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 6, $s$"View & Approve" opens Registration Approvals at that request. See "Approving a registration request". "Activate" is described in "Restoring a deactivated Sangha Sevi".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 7, $s$After you choose someone, a box "Selected person" shows the name and Person ID, with a Change button to choose another person.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 8, $s$Step 2: Membership Details. Its fields are Membership Type *, Organization (Sakha) *, Sangha Joining Date, the legacy tick box and Local Sakha Number, and the Anumati Patra or Parichaya Patra Number. At the bottom, an administrator who may manage users sees "Also create a login account for this member" with Initial Password * and "Force password change on first login". The button is Create Sangha Sevi. See "Creating a Sangha Sevi for an existing person".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_TOUR', 9, $s$If you choose another person, what you typed for the first person is kept for you while the page stays open and comes back if you choose that person again. The password is never kept.$s$, NULL, NULL),

    -- ===== Create Sangha Sevi: create =====
    ('ADMIN_PEOPLE_CREATESS_CREATE', 1, $s$Press Create Sangha Sevi in the left menu. Type at least 2 characters of the person's name, Person ID, mobile number or email and press Search.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 2, $s$Press Select on the right row. If the person is not listed, create them first in Create Person. A row that cannot be selected gives a red message: "This person is already a Sangha Sevi (ID: " the ID "). Cannot create another." or "This person has a pending registration claim. Approve or reject it first." or, for a deactivated record, "This person already has a deactivated Sangha Sevi record (ID: " the ID "). A new one cannot be created; the record has to be restored." A person keeps one Sangha Sevi ID for life.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 3, $s$Step 2 appears. Membership Type: choose from "Select...".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 4, $s$Organization (Sakha): choose the Sakha. If your area holds only one Sakha, it is filled in as a grey box with "Auto-selected — this is the only Sakha in your scope." You can choose only a Sakha inside your own area.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 5, $s$Sangha Joining Date (optional): type DD/MM/YYYY or choose from the calendar.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 6, $s$Legacy or new. A person who was a member before this system has a Local Sakha Number and a card number already: tick "Legacy member (already has a Local Sakha Number and card number)", type the number on the card in the box that opens beside the Sakha's short code ("Existing number on the card, e.g. 1192 *"), and type the card number below it ("Existing number on the card, e.g. 345/2026/2027 *"; the format is number/year/next year, exactly as printed on the card). The line "ERP ID:" shows the whole Local Sakha Number as it will be saved.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 7, $s$A new member needs neither. Leave the box empty. "Auto-generated — the next number in this Sakha's series is assigned on submit." shows for the Local Sakha Number, and the card line says it "Will be assigned automatically on submit": an Anumati Patra for a Darshaka, a Parichaya Patra for the others, valid from one Dola Purnima to the next. The system fills in the number, the issue date and the validity itself; none is typed by hand.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 8, $s$If the Sakha has no short code, a red note says "This Sakha has no short_code assigned yet. An NSS admin must set it first." Ask an NSS administrator to set it.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 9, $s$To give the member a login at the same time, tick "Also create a login account for this member" (shown only to an administrator who may manage users). The note says "Login is by Sangha Sevi ID — the account becomes usable as soon as this record is created." Type the Initial Password * (8 to 128 characters, one capital letter, one number; the eye icon shows what you typed). "Force password change on first login" is ticked at first, so the member chooses their own password when they sign in.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 10, $s$Press Create Sangha Sevi. It stays grey until the person, Membership Type and Sakha are chosen, and also until the password is typed (if the login is ticked) and the card number is typed (for a legacy member). While it works it says "Creating...".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 11, $s$A green message says "Sangha Sevi created — ID:" with the new ID, then, if a login was made, "Login account created (login with the Sangha Sevi ID).", then "Anumati Patra issued:" or "Parichaya Patra issued:" with the card number. The form is emptied for the next person.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_CREATE', 12, $s$If it cannot be done, a red message at the top says why, for example that the legacy number or card number is missing, wrongly written or already in use; "A user account already exists for this person."; a weak password; or "You can only create Sangha Sevi records within your admin scope." when the Sakha is outside your area. Nothing is created in that case.$s$, NULL, NULL),

    -- ===== Create Sangha Sevi: restore =====
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 1, $s$A person keeps one Sangha Sevi ID for life. If their record was deactivated, a new one cannot be created; the old record is restored instead, with the same ID.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 2, $s$In Create Sangha Sevi, search for the person. A row with the red tag "SS:" and the text "Deactivated SS" has an Activate button. Press it.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 3, $s$A box titled Restore Sangha Sevi asks: Restore Sangha Sevi, the ID, for the person's name? "The membership and its Sakha affiliation are reactivated. Login access is not restored." Press Restore.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 4, $s$A message says "Sangha Sevi" and the ID "has been restored." and the list is read again; the row now says "Already SS".$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 5, $s$Restoring does not bring back the login. To let the person sign in again, give them a login in Create Person (Step 3), or in User Accounts if they still have one.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_CREATESS_RESTORE', 6, $s$If it cannot be done, a red message says why, for example that the person is outside your area, that the record is already active, or that it has no Sakha record that was closed by the deactivation, so it cannot be restored automatically.$s$, NULL, NULL),

    -- ===== Change Password: tour =====
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 1, $s$Change Password is near the bottom of the Admin Console left menu. Every administrator has it. It changes only your own password. To set another person's password, see "Resetting a password".$s$, 'admin-screen-password.png', 'The Change Password screen'),
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 2, $s$The card heading is "Change Your Password". A red box at the top of the card shows a problem and a green box shows success.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 3, $s$Current Password: the password you use now. An eye icon in the box shows or hides what you typed.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 4, $s$New Password: the box shows "Min 8 chars, 1 uppercase, 1 digit". It has the same eye icon.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 5, $s$Confirm New Password: the new password again.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 6, $s$Below the boxes: "Requirements: 8-128 characters, at least 1 uppercase letter, at least 1 digit."$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_TOUR', 7, $s$The button Change Password stays grey until all three boxes are filled in. While it works it says "Changing...". See "Changing your own password".$s$, NULL, NULL),

    -- ===== Change Password: task =====
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 1, $s$Press Change Password in the left menu.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 2, $s$Type your present password in Current Password.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 3, $s$Type the new password in New Password, and the same again in Confirm New Password. The new password must have 8 to 128 characters, at least one capital letter and at least one number, and must be different from the present one.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 4, $s$Press Change Password.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 5, $s$A green message says "Password changed successfully." and the three boxes are emptied.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 6, $s$If it fails, a red message says why: "Passwords do not match." (the new password and the confirmation differ; nothing is sent), "Current password is incorrect.", "New password must differ from the current password.", or a message that the new password needs a capital letter or a number or has the wrong length.$s$, NULL, NULL),
    ('ADMIN_PEOPLE_PASSWORD_CHANGE', 7, $s$Do not share your password with anyone.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_PEOPLE_APPROVE_GREY', 'ADMIN', 'MEMBERSHIP_APPROVE',
     $q$Approve & Activate is grey and I cannot press it. Why?$q$,
     $a$Look for a red notice above the Admin Remarks box: "This Sakha has no short_code assigned yet. An NSS admin must set it first — approval will fail until then." The Sakha the person asked to join has no short code, and the system cannot make a Local Sakha Number without it. Ask an NSS administrator to set the Sakha's short code, then open the request again. The button is also grey for a moment while a decision is being sent. If you change the Sakha by pressing Edit, the check is made for the new Sakha.$a$, 'en', 300),
    ('ADMIN_FAQ_PEOPLE_LEGACY', 'ADMIN', 'MEMBERSHIP_APPROVE',
     $q$When do I tick "Legacy member (already has a Local Sakha Number and card number)"?$q$,
     $a$Tick it only for a person who was already a member before this system and still has their old Local Sakha Number and the number printed on their Anumati Patra or Parichaya Patra card. Then both numbers must be typed: the card number as printed, for example 345/2026/2027. For anyone else leave it empty: the system gives both numbers itself, and a number typed for a person who is not legacy is refused. The same rule applies in Registration Approvals, Create Person and Create Sangha Sevi.$a$, 'en', 301),
    ('ADMIN_FAQ_PEOPLE_REJECT_REASON', 'ADMIN', 'MEMBERSHIP_APPROVE',
     $q$Why can I not press Reject, and what happens to the person?$q$,
     $a$Reject needs a reason: it stays grey until you type something in Admin Remarks. It does not ask you to confirm, so check the request before you press it. The request moves to the Rejected tab with your name, the date and your reason, and the person's login is not activated.$a$, 'en', 302),
    ('ADMIN_FAQ_PEOPLE_CHANGEREQ_WAITING', 'ADMIN', 'MEMBERSHIP_VIEW',
     $q$I released a Sakha Transfer request, but it is not finished. Why?$q$,
     $a$A request needs two decisions. Your release is the first. After it the request waits on the Pending Accept tab, with the tag "Awaiting destination Sakha", for the Sakha the member asked to join. Only when that Sakha presses Accept does the request become Completed and the member's record move. If that Sakha presses Reject, the request ends as "Rejected by destination Sakha". You cannot decide for the other Sakha unless both Sakhas are inside your own area.$a$, 'en', 303),
    ('ADMIN_FAQ_PEOPLE_NO_ISSUE_BUTTON', 'ADMIN', 'MEMBERSHIP_MANAGE',
     $q$There is no Issue button on a member's row. Why?$q$,
     $a$Issue appears only on a row whose Health is MISSING or LAPSED, and only for an administrator who may manage memberships. A member whose card is OK or EXPIRING already holds a valid card. Promote appears only on the rows of Darshakas. If the member's card lapsed and it is a Parichaya Patra, it cannot be renewed late unless the Sakha President authorises an exception: tick the box in the Issue window only with that authorisation.$a$, 'en', 304),
    ('ADMIN_FAQ_PEOPLE_CANNOT_SELECT_PERSON', 'ADMIN', 'PERSON_MANAGE',
     $q$In Create Sangha Sevi I cannot select a person. What does it mean?$q$,
     $a$The row tells you why. "Already SS" means the person already has a Sangha Sevi ID. "Deactivated SS" means their record was deactivated: press Activate to restore it with the same ID, because a person keeps one ID for life. "Pending Approval" means they registered and the request has not been decided: approve or reject it in Registration Approvals first. If the person is not listed at all, create them in Create Person.$a$, 'en', 305)
ON CONFLICT (faq_code, language_code) DO NOTHING;
