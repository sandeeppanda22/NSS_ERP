-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Member screens "Find a Sakha" and "Member Directory"
-- File: 04_guide_content_en_member_lookup.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read from frontend/dashboard.html (tab findOrg / memberDirectory) on 2026-12-05
-- and checked against the screen pictures. Both screens are read-only: they have no save, edit or delete buttons.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('MEMBER_FIND_SAKHA', 'MEMBER', 'Finding Sakhas and members', 'Finding a Sakha or Patha Chakra',
     $t$Look up any Sakha or Patha Chakra by place or name, and see who leads it.$t$, NULL, 'en', 200),
    ('MEMBER_DIRECTORY', 'MEMBER', 'Finding Sakhas and members', 'Finding a member in the Member Directory',
     $t$Search every member by name, Sangha Sevi ID, mobile number or email.$t$, NULL, 'en', 210)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    ('MEMBER_FIND_SAKHA', 1, $s$Press Find a Sakha in the left menu. The card is titled "Find a Sakha / Patha Chakra". At its top right is a count such as "176 of 176": how many results match your choices, out of how many exist.$s$, 'member-screen-findOrg.png', 'The Find a Sakha page'),
    ('MEMBER_FIND_SAKHA', 2, $s$At the top are two tick boxes, Sakha Sangha and Patha Chakra. Both are ticked at first. Untick one to hide that kind. If both are unticked, the page says "Select Sakha Sangha, Patha Chakra, or both to search."$s$, NULL, NULL),
    ('MEMBER_FIND_SAKHA', 3, $s$Country, State and District narrow the list. Country starts as "All countries". The State list opens only after you choose a Country, and the District list only after you choose a State.$s$, NULL, NULL),
    ('MEMBER_FIND_SAKHA', 4, $s$Search is a box for a name, a PIN code or a district, for example "Angul". The list narrows as you type.$s$, NULL, NULL),
    ('MEMBER_FIND_SAKHA', 5, $s$Each result shows the name in bold with a tag (Sakha Sangha or Patha Chakra). Under it are the city or village, district, state and country, then the PIN and phone number when they are on record.$s$, NULL, NULL),
    ('MEMBER_FIND_SAKHA', 6, $s$For a Sakha that has a President or Secretary, their names and mobile numbers are shown under the address. A Patha Chakra shows none.$s$, NULL, NULL),
    ('MEMBER_FIND_SAKHA', 7, $s$If nothing matches, the page says "No Sakha Sangha or Patha Chakra matches your filters." Clear the Search box or choose "All" in the lists.$s$, NULL, NULL),
    ('MEMBER_FIND_SAKHA', 8, $s$This page is for looking only and has no buttons. To attend another Sakha, or to move to one, use Apply for Darshak or Request Sakha Transfer on the Membership page.$s$, NULL, NULL),

    ('MEMBER_DIRECTORY', 1, $s$Press Member Directory in the left menu. At the top right of the card is a count such as "2 of 2": how many members are shown, out of how many match.$s$, 'member-screen-memberDirectory.png', 'The Member Directory page'),
    ('MEMBER_DIRECTORY', 2, $s$In the Search box, type a name, a Sangha Sevi ID, a mobile number or an email. The list narrows as you type.$s$, NULL, NULL),
    ('MEMBER_DIRECTORY', 3, $s$Sakha is a list that starts as "All Sakhas". Choose one Sakha to see only its members.$s$, NULL, NULL),
    ('MEMBER_DIRECTORY', 4, $s$The table has eight columns. Photo is a round tag with the member's initials. Name is the member's name, with a tag "President" or "Secretary" beside it for those two offices. Sangha Sevi ID, Status (for example Active) and Type (for example Regular Member) follow. Then come Sakha, Location (city or village and district) and Contact (mobile number with its country code, and email). A dash means nothing is on record.$s$, NULL, NULL),
    ('MEMBER_DIRECTORY', 5, $s$If nobody matches, the page says "No members match your search."$s$, NULL, NULL),
    ('MEMBER_DIRECTORY', 6, $s$When there are more members than the page shows, a button "Show more" appears below the table, with the counts, for example "Show more (50 of 400)". Press it to load more.$s$, NULL, NULL),
    ('MEMBER_DIRECTORY', 7, $s$The Member Directory is open to every signed-in member and shows contact details where they are on record. It is for reading only: it has no buttons to edit or message a member.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('MEMBER_FAQ_DIRECTORY_PRIVACY', 'MEMBER', NULL,
     $q$Who can see my phone number and email?$q$,
     $a$Every signed-in member can see them in the Member Directory, if they are on record. If you have a concern about this, speak to the Sangha office.$a$, 'en', 130),
    ('MEMBER_FAQ_FIND_SAKHA_STATE', 'MEMBER', NULL,
     $q$Why can I not choose a State or District on Find a Sakha?$q$,
     $a$The lists open in order. Choose a Country first, then the State list opens. Choose a State, then the District list opens.$a$, 'en', 140)
ON CONFLICT (faq_code, language_code) DO NOTHING;
