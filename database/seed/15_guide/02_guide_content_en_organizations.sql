-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Organizations (admin)
-- File: 02_guide_content_en_organizations.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's
-- later edits are never overwritten. Labels checked against frontend/admin.html
-- (Organizations tab, 2026-12-05). Screenshot files are made by
-- scripts/capture_guide_screenshots.py.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('ADMIN_SET_SAKHA_SHORT_CODE', 'ADMIN', 'Organizations', 'Setting a Sakha''s short code',
     $t$A Sakha needs a short code before its first member can be approved. Set the code here.$t$,
     'ORGANIZATION_VIEW', 'en', 160)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    ('ADMIN_SET_SAKHA_SHORT_CODE', 1, $s$Press Organizations in the left menu of the Admin Console.$s$, NULL, NULL),
    ('ADMIN_SET_SAKHA_SHORT_CODE', 2, $s$Type the Sakha's name in the search box. Press Search. The Sakha shows as a card. Look at the top right of the card, beside the View Dashboard button. A dash (—) there means no short code is set yet.$s$, 'admin-short-code-1.png', 'The Organizations list showing a Sakha with no short code'),
    ('ADMIN_SET_SAKHA_SHORT_CODE', 3, $s$Press Short Code on that Sakha's card. A small box opens at the top right of the card. It has Save and Cancel buttons.$s$, 'admin-short-code-2.png', 'The short code box open on the Sakha card'),
    ('ADMIN_SET_SAKHA_SHORT_CODE', 4, $s$Type the code. Use 3 to 5 letters or numbers. Do not use spaces. Small letters turn into capital letters by themselves.$s$, NULL, NULL),
    ('ADMIN_SET_SAKHA_SHORT_CODE', 5, $s$A red message may say "Already used by" another organization. Then choose a different code. One code can belong to one organization only.$s$, NULL, NULL),
    ('ADMIN_SET_SAKHA_SHORT_CODE', 6, $s$Press Save. A green message tells you it worked. The code now shows on the card in place of the dash.$s$, 'admin-short-code-3.png', 'The Sakha card showing its new short code'),
    ('ADMIN_SET_SAKHA_SHORT_CODE', 7, $s$Now you can approve new members for that Sakha in Registration Approvals. Press Short Code again to change the code later.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_SHORT_CODE_RULES', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$What can a short code be?$q$,
     $a$It is 3 to 5 capital letters or numbers, such as EKM. Do not use spaces or symbols. Two organizations cannot have the same code.$a$, 'en', 160)
ON CONFLICT (faq_code, language_code) DO NOTHING;
