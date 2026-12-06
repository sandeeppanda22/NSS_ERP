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
     $t$You can change three things yourself. The Sangha office changes everything else.$t$, NULL, 'en', 51),
    ('MEMBER_ADDRESS', 'MEMBER', 'Your details', 'Adding, changing or removing an address',
     $t$Keep your addresses right. Choose which one is your main address.$t$, NULL, 'en', 52),
    ('MEMBER_SESSIONS', 'MEMBER', 'Your details', 'Signing out another device',
     $t$See where your account is signed in. Sign out a device you do not use any more.$t$, NULL, 'en', 53),
    ('MEMBER_APPLY_DARSHAK', 'MEMBER', 'Your details', 'Applying to attend another Sangha as a Darshak',
     $t$Go to another Sangha. Keep your own Sakha.$t$, NULL, 'en', 61),
    ('MEMBER_SAKHA_TRANSFER', 'MEMBER', 'Your details', 'Moving to another Sakha',
     $t$Ask to move to a new home Sakha. Both Sakhas must say yes.$t$, NULL, 'en', 62)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    ('MEMBER_PERSONAL_EDIT', 1, $s$Press Personal in the left menu.$s$, NULL, NULL),
    ('MEMBER_PERSONAL_EDIT', 2, $s$Find the Personal Information card. Press Edit. The card turns into a small form.$s$, 'member-personal-edit-1.png', 'The Personal Information card in edit mode'),
    ('MEMBER_PERSONAL_EDIT', 3, $s$You can change three things. The first is Mobile Number. It has two boxes. The small box is the country code. It starts as +91. The long box is the number. The second is Email. It is your email address. The third is Date of Birth. Pick it from a calendar. You cannot pick a date in the future.$s$, NULL, NULL),
    ('MEMBER_PERSONAL_EDIT', 4, $s$Your name, gender and other details are not in this form. They may be wrong. Ask the Sangha office to fix them.$s$, NULL, NULL),
    ('MEMBER_PERSONAL_EDIT', 5, $s$Press Save. The button reads "Saving..." for a moment. Then the form closes. A green message shows at the top of the card. The card shows your new details. The message stays until you press Edit again.$s$, NULL, NULL),
    ('MEMBER_PERSONAL_EDIT', 6, $s$You may press Save without changing anything. Then a red message says "No changes detected." Your mobile number or email may not be right. Then a red message above the form says what to fix. Fix it. Press Save again.$s$, NULL, NULL),
    ('MEMBER_PERSONAL_EDIT', 7, $s$Press Cancel to leave without saving.$s$, NULL, NULL),

    ('MEMBER_ADDRESS', 1, $s$Press Personal in the left menu. Find the Address card. Each address has a heading, such as Permanent Address. The one marked Primary is your main address.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 2, $s$To add an address, press Add address. It is at the top right of the card. A form opens.$s$, 'member-address-form-1.png', 'The Add address form'),
    ('MEMBER_ADDRESS', 3, $s$You must fill in Address Type. Choose it from the list. You must fill in Address Line 1. Type the house or street. Address Line 2 and Landmark are optional. You can leave them empty.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 4, $s$Choose the Country. Then choose the State. The State list opens only after you choose a Country.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 5, $s$Next are District, City / Village, Postal Code (PIN) and Post Office. Fill them in this order. Each box is a list. You can pick from it. You can also type in it. District opens after State. City / Village and PIN open after District. Post Office opens after PIN.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 6, $s$You may type a place that is not on the list. Then a note says "New place — will be reviewed by your Sakha admin; your address is saved meanwhile." Your address is still saved.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 7, $s$Remarks is optional. Is this your main address? Then tick "Make this my primary address".$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 8, $s$Press Save. Something may be missing. Then a red message tells you. It may say "Please choose an address type.", "Address line 1 is required.", "Choose a district before the city / village or PIN." or "Choose a PIN before the post office." Press Cancel to close the form without saving.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 9, $s$To change an address, press Edit on it. The same form opens. It already has the details filled in.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 10, $s$To make another address your main one, press Make primary on it. Only addresses that are not primary have this button.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 11, $s$To delete an address, press Remove. A box asks "Remove this address?". Press Remove to say yes. Press cancel to keep the address.$s$, NULL, NULL),
    ('MEMBER_ADDRESS', 12, $s$While the form is open, the Make primary, Edit and Remove buttons are hidden. First press Save or Cancel on the form.$s$, NULL, NULL),

    ('MEMBER_SESSIONS', 1, $s$Press Personal in the left menu. Find the Active Sessions card on the right.$s$, 'member-sessions-1.png', 'The Active Sessions card'),
    ('MEMBER_SESSIONS', 2, $s$Each line is a device where your account is signed in. It shows the device name, such as Chrome on macOS. It shows the network address of the device. It shows when the device was last used. The device you use now has a green tag "This device".$s$, NULL, NULL),
    ('MEMBER_SESSIONS', 3, $s$To sign out another device, press Log out beside it. A box asks "Log out this device? It will need to sign in again." Press Log Out to say yes. Press cancel to stop.$s$, NULL, NULL),
    ('MEMBER_SESSIONS', 4, $s$The line "This device" has no Log out button. To sign out of the device you use now, press the Sign out icon. It is at the bottom of the left menu, beside your name.$s$, NULL, NULL),
    ('MEMBER_SESSIONS', 5, $s$You may see a device you do not know. Press Log out on it. Then tell the Sangha office.$s$, NULL, NULL),

    ('MEMBER_APPLY_DARSHAK', 1, $s$Press Membership in the left menu.$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 2, $s$Press Apply for Darshak at the top left. You may not see it. Then you are a Darshaka. A Darshaka moves to another Sakha instead. See "Moving to another Sakha".$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 3, $s$A window opens. Its title is Apply for Darshak. It says you can attend another Sangha without moving your membership. It says you keep your current Sakha and Local Sakha ERP ID.$s$, 'member-apply-darshak-1.png', 'The Apply for Darshak window'),
    ('MEMBER_APPLY_DARSHAK', 4, $s$Find "Sakha to attend". Choose the Sakha from the list.$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 5, $s$Reason is optional. You can write a note. The Sakha that checks your request reads it.$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 6, $s$Press Submit Request. The button stays grey until you choose a Sakha. To close the window without sending, press Cancel. You can also press the cross at the top right, or the Esc key.$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 7, $s$A box tells you it worked: "Your request has been submitted and is awaiting your current Sakha's decision."$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 8, $s$Watch your request under My Change Requests on the Membership page. Its tag first says "Awaiting your current Sakha". Then it says "Awaiting destination Sakha". At the end it says "Completed". If a Sakha says no, the tag says "Rejected by current Sakha" or "Rejected by destination Sakha".$s$, NULL, NULL),
    ('MEMBER_APPLY_DARSHAK', 9, $s$You can have only one open request at a time. You may already have one. Then a red message in the window says "This member already has an open change request; it must be decided before another is filed." The Sakha you choose must be a different Sakha from your current one.$s$, NULL, NULL),

    ('MEMBER_SAKHA_TRANSFER', 1, $s$Press Membership in the left menu.$s$, NULL, NULL),
    ('MEMBER_SAKHA_TRANSFER', 2, $s$Press Request Sakha Transfer. It is next to Apply for Darshak.$s$, NULL, NULL),
    ('MEMBER_SAKHA_TRANSFER', 3, $s$A window opens. Its title is Request Sakha Transfer. It says you ask to move to another Sakha. That Sakha must approve. Your current Sakha must let you go.$s$, 'member-sakha-transfer-1.png', 'The Request Sakha Transfer window'),
    ('MEMBER_SAKHA_TRANSFER', 4, $s$Find "Destination Sakha". Choose the Sakha you want to move to. Reason is optional.$s$, NULL, NULL),
    ('MEMBER_SAKHA_TRANSFER', 5, $s$Press Submit Request. The button stays grey until you choose a Sakha. Press Cancel, the cross or the Esc key to close the window without sending.$s$, NULL, NULL),
    ('MEMBER_SAKHA_TRANSFER', 6, $s$A box tells you it worked: "Your request has been submitted and is awaiting your current Sakha's decision."$s$, NULL, NULL),
    ('MEMBER_SAKHA_TRANSFER', 7, $s$Your current Sakha decides first. If it says yes, the destination Sakha decides next. Watch this under My Change Requests on the Membership page. The tag may read "Completed". Then your Current Sakha changes to the new one.$s$, NULL, NULL),
    ('MEMBER_SAKHA_TRANSFER', 8, $s$You can have only one open request at a time. The destination must be a different Sakha from your current one. If you break a rule, a red message in the window tells you.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('MEMBER_FAQ_CHANGE_NAME', 'MEMBER', NULL,
     $q$Why can I not change my name or gender?$q$,
     $a$On the Personal page you can change only your mobile number, email and date of birth. Ask the Sangha office to change anything else.$a$, 'en', 70),
    ('MEMBER_FAQ_NO_DARSHAK_BUTTON', 'MEMBER', NULL,
     $q$Why is there no Apply for Darshak button?$q$,
     $a$A Darshaka does not see it. A Darshaka who wants to attend another Sakha asks to move there. Press Request Sakha Transfer.$a$, 'en', 80),
    ('MEMBER_FAQ_PRIMARY_ADDRESS', 'MEMBER', NULL,
     $q$What is a primary address?$q$,
     $a$It is your main address. It is marked Primary on the Address card. You can have many addresses. Only one is primary. To change it, press Make primary on another address.$a$, 'en', 90),
    ('MEMBER_FAQ_NEW_PLACE', 'MEMBER', NULL,
     $q$My village or PIN is not in the list. What do I do?$q$,
     $a$Type it in the box. Your address is saved. Your Sakha admin looks at the new place later.$a$, 'en', 100),
    ('MEMBER_FAQ_THIS_DEVICE', 'MEMBER', NULL,
     $q$What does "This device" mean on the Personal page?$q$,
     $a$It marks the device you use right now. You see it in the Active Sessions list. Other devices have a Log out button.$a$, 'en', 110),
    ('MEMBER_FAQ_ONE_REQUEST', 'MEMBER', NULL,
     $q$Why can I not send a second request to attend or move?$q$,
     $a$You can have only one open request at a time. Wait until it is Completed or Rejected. Then send the next one.$a$, 'en', 120)
ON CONFLICT (faq_code, language_code) DO NOTHING;
