-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Member screens "Personal" and "Membership" (tasks)
-- File: 03_guide_content_en_member_profile.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, button, message and rule below was read from frontend/dashboard.html,
-- frontend/assets/js/dashboard.js, nss-person-info.js, nss-config.js and
-- api/routers/membership_change_request.py (2026-12-05), and checked against the screen pictures.
-- The section-by-section tours of the two screens are the topics MEMBER_PERSONAL / MEMBER_MEMBERSHIP in 01_….
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('MEMBER_PERSONAL_EDIT', 'MEMBER', 'Your details', 'Changing your phone, email or date of birth',
     $t$You can change three things yourself. Everything else is changed by the Sangha office.$t$, NULL, 'en', 51),
    ('MEMBER_ADDRESS', 'MEMBER', 'Your details', 'Adding, changing or removing an address',
     $t$Keep your addresses up to date, and choose which one is your main address.$t$, NULL, 'en', 52),
    ('MEMBER_SESSIONS', 'MEMBER', 'Your details', 'Signing out another device',
     $t$See where your account is signed in and sign out a device you no longer use.$t$, NULL, 'en', 53),
    ('MEMBER_APPLY_DARSHAK', 'MEMBER', 'Your details', 'Applying to attend another Sangha as a Darshak',
     $t$Attend another Sangha and keep your own Sakha.$t$, NULL, 'en', 61),
    ('MEMBER_SAKHA_TRANSFER', 'MEMBER', 'Your details', 'Moving to another Sakha',
     $t$Ask to move your home Sakha. Both Sakhas must agree.$t$, NULL, 'en', 62)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    ('MEMBER_PERSONAL_EDIT', 1, $s$Press Personal in the left menu.$s$, NULL, NULL),
    ('MEMBER_PERSONAL_EDIT', 2, $s$On the Personal Information card, press Edit. The card turns into a small form.$s$, 'member-personal-edit-1.png', 'The Personal Information card in edit mode'),
    ('MEMBER_PERSONAL_EDIT', 3, $s$You can change three things. Mobile Number has two boxes: the small one is the country code (it starts as +91) and the long one is the number. Email is your email address. Date of Birth is picked from a calendar; a date in the future cannot be chosen.$s$, NULL, NULL),
    ('MEMBER_PERSONAL_EDIT', 4, $s$Your name, gender and other details are not in this form. If they are wrong, ask the Sangha office to correct them.$s$, NULL, NULL),
    ('MEMBER_PERSONAL_EDIT', 5, $s$Press Save. While it works the button reads "Saving...". When it is done the form closes, a green message at the top of the card confirms the change, and the card shows your new details. The message stays until you press Edit again.$s$, NULL, NULL),
    ('MEMBER_PERSONAL_EDIT', 6, $s$If you pressed Save without changing anything, a red message says "No changes detected." If the mobile number or email is not valid, a red message above the form says what to correct. Fix it and press Save again.$s$, NULL, NULL),
    ('MEMBER_PERSONAL_EDIT', 7, $s$To leave without saving, press Cancel.$s$, NULL, NULL),

    ('MEMBER_ADDRESS', 1, $s$Press Personal in the left menu and find the Address card. Each address is headed by its type, for example Permanent Address. The one marked Primary is your main address.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 2, $s$To add an address, press Add address at the top right of the card. A form opens.$s$, 'member-address-form-1.png', 'The Add address form'),
    ('MEMBER_ADDRESS', 3, $s$Address Type is required: choose it from the list. Address Line 1 is required: type the house or street. Address Line 2 and Landmark are optional.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 4, $s$Choose the Country and then the State. The State list opens only after you choose a Country.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 5, $s$District, City / Village, Postal Code (PIN) and Post Office work in order. Each box is a list you can pick from, and you can also type in it. District opens after State. City / Village and PIN open after District. Post Office opens after PIN.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 6, $s$If you type a place that is not on the list, a note says "New place — will be reviewed by your Sakha admin; your address is saved meanwhile." Your address is still saved.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 7, $s$Remarks is optional. Tick "Make this my primary address" if this is your main address.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 8, $s$Press Save. If something is missing, a red message tells you: "Please choose an address type.", "Address line 1 is required.", "Choose a district before the city / village or PIN." or "Choose a PIN before the post office." Press Cancel to close the form without saving.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 9, $s$To change an address, press Edit on it. The same form opens with its details filled in.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 10, $s$To make a different address your main one, press Make primary on it. This button is shown only on addresses that are not primary.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 11, $s$To delete an address, press Remove. A box asks "Remove this address?". Press Remove to confirm, or cancel to keep it.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 12, $s$While the form is open, the Make primary, Edit and Remove buttons are hidden. Save or Cancel the form first.$s$, NULL, NULL),

    ('MEMBER_SESSIONS', 1, $s$Press Personal in the left menu and find the Active Sessions card on the right.$s$, 'member-sessions-1.png', 'The Active Sessions card'),
    ('MEMBER_SESSIONS', 2, $s$Each line is a device where your account is signed in. It shows the device name (for example Chrome on macOS), its network address, and when it was last used. The device you are using now has a green tag "This device".$s$, NULL, NULL),
    ('MEMBER_SESSIONS', 3, $s$To sign out another device, press Log out beside it. A box asks "Log out this device? It will need to sign in again." Press Log Out to confirm, or cancel.$s$, NULL, NULL),
    ('MEMBER_SESSIONS', 4, $s$There is no Log out button on "This device". To sign out of the device you are using, press the Sign out icon at the bottom of the left menu, beside your name.$s$, NULL, NULL),
    ('MEMBER_SESSIONS', 5, $s$If you see a device you do not recognise, log it out and tell the Sangha office.$s$, NULL, NULL),

    ('MEMBER_APPLY_DARSHAK', 1, $s$Press Membership in the left menu.$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 2, $s$Press Apply for Darshak at the top left. If you do not see it, you are a Darshaka: a Darshaka moves to another Sakha instead (see "Moving to another Sakha").$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 3, $s$A window opens, titled Apply for Darshak. It says you can attend another Sangha without transferring your membership, and that you keep your current Sakha and Local Sakha ERP ID.$s$, 'member-apply-darshak-1.png', 'The Apply for Darshak window'),
    ('MEMBER_APPLY_DARSHAK', 4, $s$Under "Sakha to attend", choose the Sakha from the list.$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 5, $s$Reason is optional. You can write a note for the Sakha that will review your request.$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 6, $s$Press Submit Request. The button stays grey until you have chosen a Sakha. To close the window without sending, press Cancel, the cross at the top right, or the Esc key.$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 7, $s$A box confirms: "Your request has been submitted and is awaiting your current Sakha's decision."$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 8, $s$Follow your request under My Change Requests on the Membership page. Its tag moves from "Awaiting your current Sakha" to "Awaiting destination Sakha" and then "Completed". It ends as "Rejected by current Sakha" or "Rejected by destination Sakha" if either Sakha says no.$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 9, $s$You can have only one open request at a time. A red message in the window says so if you already have one: "This member already has an open change request; it must be decided before another is filed." The Sakha you choose must also be different from your current Sakha.$s$, NULL, NULL),

    ('MEMBER_SAKHA_TRANSFER', 1, $s$Press Membership in the left menu.$s$, NULL, NULL),
    ('MEMBER_SAKHA_TRANSFER', 2, $s$Press Request Sakha Transfer, next to Apply for Darshak.$s$, NULL, NULL),
    ('MEMBER_SAKHA_TRANSFER', 3, $s$A window opens, titled Request Sakha Transfer. It says you are asking to move to another Sakha, subject to its approval and your current Sakha's release.$s$, 'member-sakha-transfer-1.png', 'The Request Sakha Transfer window'),
    ('MEMBER_SAKHA_TRANSFER', 4, $s$Under "Destination Sakha", choose the Sakha you want to move to. Reason is optional.$s$, NULL, NULL),
    ('MEMBER_SAKHA_TRANSFER', 5, $s$Press Submit Request. The button stays grey until you have chosen a Sakha. Cancel, the cross or the Esc key closes the window without sending.$s$, NULL, NULL),
    ('MEMBER_SAKHA_TRANSFER', 6, $s$A box confirms: "Your request has been submitted and is awaiting your current Sakha's decision."$s$, NULL, NULL),
    ('MEMBER_SAKHA_TRANSFER', 7, $s$Your current Sakha decides first. If it agrees, the destination Sakha decides next. Follow this under My Change Requests on the Membership page. When the tag reads "Completed", your Current Sakha changes to the new one.$s$, NULL, NULL),
    ('MEMBER_SAKHA_TRANSFER', 8, $s$You can have only one open request at a time, and the destination must be a different Sakha from your current one. A red message in the window tells you if either rule is broken.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('MEMBER_FAQ_CHANGE_NAME', 'MEMBER', NULL,
     $q$Why can I not change my name or gender?$q$,
     $a$On the Personal page you can change only your mobile number, email and date of birth. For anything else, ask the Sangha office.$a$, 'en', 70),
    ('MEMBER_FAQ_NO_DARSHAK_BUTTON', 'MEMBER', NULL,
     $q$Why is there no Apply for Darshak button?$q$,
     $a$It is not shown to a Darshaka. A Darshaka who wants to attend another Sakha asks to move there with Request Sakha Transfer.$a$, 'en', 80),
    ('MEMBER_FAQ_PRIMARY_ADDRESS', 'MEMBER', NULL,
     $q$What is a primary address?$q$,
     $a$It is your main address, marked Primary on the Address card. You can have several addresses but only one is primary. Press Make primary on another address to change it.$a$, 'en', 90),
    ('MEMBER_FAQ_NEW_PLACE', 'MEMBER', NULL,
     $q$My village or PIN is not in the list. What do I do?$q$,
     $a$Type it in the box. Your address is saved, and your Sakha admin reviews the new place afterwards.$a$, 'en', 100),
    ('MEMBER_FAQ_THIS_DEVICE', 'MEMBER', NULL,
     $q$What does "This device" mean on the Personal page?$q$,
     $a$It marks the device you are using right now in the Active Sessions list. Other devices have a Log out button.$a$, 'en', 110),
    ('MEMBER_FAQ_ONE_REQUEST', 'MEMBER', NULL,
     $q$Why can I not send a second request to attend or move?$q$,
     $a$You can have only one open request at a time. Wait until it is Completed or Rejected, then send the next one.$a$, 'en', 120)
ON CONFLICT (faq_code, language_code) DO NOTHING;
