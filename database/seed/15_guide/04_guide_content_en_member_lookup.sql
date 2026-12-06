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
     $t$Look for a Sakha or Patha Chakra by place or name. See who leads it.$t$, NULL, 'en', 200),
    ('MEMBER_DIRECTORY', 'MEMBER', 'Finding Sakhas and members', 'Finding a member in the Member Directory',
     $t$Look for a member by name, Sangha Sevi ID, mobile number or email.$t$, NULL, 'en', 210)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    ('MEMBER_FIND_SAKHA', 1, $s$Press Find a Sakha in the left menu. The card is titled "Find a Sakha / Patha Chakra". At its top right is a count such as "176 of 176". The first number is how many results match your choices. The second number is how many exist.$s$, 'member-screen-findOrg.png', 'The Find a Sakha page'),
    ('MEMBER_FIND_SAKHA', 2, $s$At the top are two tick boxes, Sakha Sangha and Patha Chakra. Both are ticked at first. Untick one to hide that kind. Both may be unticked. Then the page says "Select Sakha Sangha, Patha Chakra, or both to search."$s$, NULL, NULL),
    ('MEMBER_FIND_SAKHA', 3, $s$Country, State and District make the list shorter. Country starts as "All countries". The State list opens only after you choose a Country. The District list opens only after you choose a State.$s$, NULL, NULL),
    ('MEMBER_FIND_SAKHA', 4, $s$Search is a box. Type a name, a PIN code or a district in it, such as "Angul". The list gets shorter as you type.$s$, NULL, NULL),
    ('MEMBER_FIND_SAKHA', 5, $s$Each result shows a name in bold letters. Beside it is a tag, Sakha Sangha or Patha Chakra. Under it you see the city or village, district, state and country. Then you see the PIN and phone number, if they are saved.$s$, NULL, NULL),
    ('MEMBER_FIND_SAKHA', 6, $s$A Sakha may have a President or Secretary. Then their names and mobile numbers show under the address. A Patha Chakra shows none.$s$, NULL, NULL),
    ('MEMBER_FIND_SAKHA', 7, $s$Nothing may match. Then the page says "No Sakha Sangha or Patha Chakra matches your filters." Clear the Search box. Or choose "All" in the lists.$s$, NULL, NULL),
    ('MEMBER_FIND_SAKHA', 8, $s$This page is only for looking. It has no buttons. You may want to attend another Sakha, or move to one. Use Apply for Darshak or Request Sakha Transfer on the Membership page.$s$, NULL, NULL),

    ('MEMBER_DIRECTORY', 1, $s$Press Member Directory in the left menu. At the top right of the card is a count such as "2 of 2". The first number is how many members the page shows. The second number is how many match.$s$, 'member-screen-memberDirectory.png', 'The Member Directory page'),
    ('MEMBER_DIRECTORY', 2, $s$Find the Search box. Type a name, a Sangha Sevi ID, a mobile number or an email in it. The list gets shorter as you type.$s$, NULL, NULL),
    ('MEMBER_DIRECTORY', 3, $s$Sakha is a list. It starts as "All Sakhas". Choose one Sakha. Then you see only its members.$s$, NULL, NULL),
    ('MEMBER_DIRECTORY', 4, $s$The table has eight columns. Photo is a round tag with the member's initials. Name is the member's name. Beside it a tag says "President" or "Secretary" for those two offices. Next come Sangha Sevi ID, Status (such as Active) and Type (such as Regular Member). Then come Sakha, Location and Contact. Location is the city or village and the district. Contact is the mobile number with its country code, and the email. A dash means nothing is saved.$s$, NULL, NULL),
    ('MEMBER_DIRECTORY', 5, $s$Nobody may match. Then the page says "No members match your search."$s$, NULL, NULL),
    ('MEMBER_DIRECTORY', 6, $s$There may be more members than the page shows. Then a button "Show more" appears below the table. It shows the counts, such as "Show more (50 of 400)". Press it to see more members.$s$, NULL, NULL),
    ('MEMBER_DIRECTORY', 7, $s$Every signed-in member can open the Member Directory. It shows contact details when they are saved. You can only read it. It has no buttons to edit or message a member.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('MEMBER_FAQ_DIRECTORY_PRIVACY', 'MEMBER', NULL,
     $q$Who can see my phone number and email?$q$,
     $a$Every signed-in member can see them in the Member Directory, if they are saved. Do you mind this? Speak to the Sangha office.$a$, 'en', 130),
    ('MEMBER_FAQ_FIND_SAKHA_STATE', 'MEMBER', NULL,
     $q$Why can I not choose a State or District on Find a Sakha?$q$,
     $a$The lists open one after the other. Choose a Country first. Then the State list opens. Choose a State. Then the District list opens.$a$, 'en', 140)
ON CONFLICT (faq_code, language_code) DO NOTHING;
