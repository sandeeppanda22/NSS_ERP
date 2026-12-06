-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Member screens "Family", "Applications" and "Pending Items" (tasks and tour)
-- File: 05_guide_content_en_member_family_apps.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read from frontend/dashboard.html and frontend/assets/js/dashboard.js
-- (tabs family, sendApplication, pendingItems) on 2026-12-05. The section-by-section tours of Family and Applications
-- are the topics MEMBER_FAMILY / MEMBER_SEND_APPLICATION in 01_…. The sample member has no family, no application and
-- no pending decision, so the pictures for the family windows and the decision boxes are not taken yet.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('MEMBER_PENDING_ITEMS', 'MEMBER', 'Getting started', 'Your Pending Items page',
     $t$Everything that is waiting for your decision, in one place.$t$, NULL, 'en', 45),
    ('MEMBER_FAMILY_CREATE', 'MEMBER', 'Your details', 'Creating your family',
     $t$Start a family group. You become its founding member and Head.$t$, NULL, 'en', 71),
    ('MEMBER_FAMILY_ADD', 'MEMBER', 'Your details', 'Adding a person to your family',
     $t$Only the Head or an Admin of the family can do this.$t$, NULL, 'en', 72),
    ('MEMBER_FAMILY_ROLES', 'MEMBER', 'Your details', 'Head and Admin actions in a family',
     $t$Make someone the Head, give or take away Admin rights, or remove a person.$t$, NULL, 'en', 73),
    ('MEMBER_APPLICATION_WRITE', 'MEMBER', 'Documents and messages', 'Writing an application',
     $t$Send an application to your Sakha or to an office-bearer.$t$, NULL, 'en', 91),
    ('MEMBER_APPLICATION_DECIDE', 'MEMBER', 'Documents and messages', 'Deciding an application that is waiting for you',
     $t$For office-bearers who must approve an application before it moves on.$t$, NULL, 'en', 92)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    ('MEMBER_PENDING_ITEMS', 1, $s$Press Pending Items, the first entry in the left menu. When nothing needs you, the page says "All caught up. Nothing is waiting on your decision right now."$s$, 'member-screen-pendingItems.png', 'The Pending Items page when nothing is waiting'),
    ('MEMBER_PENDING_ITEMS', 2, $s$When something does wait for you, a box appears for each kind. You see only the boxes that apply to you.$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 3, $s$"Acting Delegation — Awaiting My Approval": an admin has named you to act on another member's behalf. A table shows the Position, Governance Body, Period and Reason. Press Approve to start acting in that position, or Reject if you are not available.$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 4, $s$"Applications — Awaiting My Decision": an application that needs your approval. See "Deciding an application that is waiting for you".$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 5, $s$"Sakha Re-parent Approvals — Awaiting My Decision": for a seated President. It shows the Sakha and the place it wants to move to, who is asking and why, and each step of the approval with its status; your own step is marked "(your decision)". Type Remarks if you wish, then press Approve or Reject. Remarks are required when you reject, or a box says "Remarks are required when rejecting."$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 6, $s$"Membership Status Changes — Awaiting My Decision": for the Parichalak (or the person acting for that seat) and the Kendra President. It shows the member's name and ID, the change from one status to another, the Sakha, the effective date, who asked and the Reason. Press Approve or Reject. A reason is required to reject, or a box says "Give a reason for rejecting the request."$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 7, $s$"Elections — Open For My Vote": a table of the Election, the Body and when Voting Ends. Press Vote Now to go to the Governance page, where you cast your vote.$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 8, $s$"Registration Claims — Awaiting My Review": shown only to admins who can approve registrations. It gives a count and a Review Claims button that opens the Admin Console.$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 9, $s$Finance approvals have their own entry in the left menu, which appears only when something waits for you.$s$, NULL, NULL),

    ('MEMBER_FAMILY_CREATE', 1, $s$Press Family in the left menu. If you have no family, press Create My Family. If you are already in one and want a separate family of your own, press Own Family beside the Members count.$s$, 'member-create-family-1.png', 'The Create My Family window'),
    ('MEMBER_FAMILY_CREATE', 2, $s$A window opens, titled Create My Family. It says "You will be the founding member and head."$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 3, $s$Family Name is required. Type a name, for example "Panda Paribara".$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 4, $s$Country, State and District are optional. They only narrow the list of Sakhas below. State opens after you choose a Country, and District after you choose a State.$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 5, $s$Sakha is required. Choose your Sakha from the list. If the list is empty, a note says "No Sakhas found" for that area.$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 6, $s$Formed Date and Remarks are optional.$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 7, $s$If you are already in a family, a yellow note warns you: "Creating a new family will remove you from your current family."$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 8, $s$Press Create Family. The button stays grey until you have typed a name and chosen a Sakha, and reads "Creating..." while it works. A red message tells you if something is wrong. Cancel or the cross closes the window without creating anything.$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 9, $s$Your new family opens on the Family page, with you as Head.$s$, 'member-family-1.png', 'The Family page with the new family'),

    ('MEMBER_FAMILY_ADD', 1, $s$Press Family in the left menu. The Add button, beside the Members count, is shown only to the family's Head and Admins. If you do not see it, you are an ordinary member. Ask your Head.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 2, $s$Press Add. A window opens, titled "Add Member to Family".$s$, 'member-family-add-1.png', 'The Add Member to Family window'),
    ('MEMBER_FAMILY_ADD', 3, $s$In Search Person, type at least 2 characters of a Person ID, Sangha Sevi ID, ERP number, Kendra number or name. Results appear as you type, in a table with Person ID, Name, Gender, DOB, Mobile and Status. Press a column heading to sort. The count shows "N results", or "N of M — refine to narrow" when there are many.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 4, $s$If nobody appears, the window says "No matching persons found (or already in this family)."$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 5, $s$Press the person's row. A green box confirms "Selected:" with their name and Person ID.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 6, $s$If that person is already in another family, a yellow box lists it under "Already a member of:" and warns that the person will be moved: removed from the old family and added to yours, and shown as a ghost box in the old family's tree.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 7, $s$Relationship Type is required. Choose how the person is related to you from the list. It is grouped as Immediate Family (Spouse, Father, Mother, Son, Daughter, Brother, Sister), In-Laws, Grandparents / Grandchildren, Step Relations and Other (Uncle, Aunt, Nephew, Niece, Cousin, Guardian, Ward, Other Relative).$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 8, $s$For an in-law, a yellow box asks "Connected Through (Spouse)". Choose which existing member the in-law is connected through, or choose "Spouse not in Family Tree". If you choose neither, a red message says "Please select which existing member is the spouse, or choose 'Spouse not in Family Tree'."$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 9, $s$A blue box "Auto-inferred Relations" may list links the system will create by itself when you add this person.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 10, $s$Family Tree Link places the person in the tree. It is filled in from the relationship, and you can change it: No tree link, "Parent of (new person is parent)" or "Spouse of". Then choose the Target member.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 11, $s$Remarks is optional.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 12, $s$Press Add Member. The button stays grey until you have chosen a person and a relationship (and, for an in-law, the spouse choice). It reads "Adding..." while it works. Cancel or the cross closes the window.$s$, NULL, NULL),

    ('MEMBER_FAMILY_ROLES', 1, $s$These actions are for the family's Head, and for Admins the Head has named. A plain member sees none of them.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ROLES', 2, $s$The Head sees a small three-dot menu beside every other member in the Members list. It offers Make Head, Assign Admin (or Revoke Admin, if the person is already an Admin) and Remove.$s$, 'member-family-menu-1.png', 'The three-dot menu beside a family member'),
    ('MEMBER_FAMILY_ROLES', 3, $s$Make Head opens "Transfer Headship". It says "You will no longer be the Head of this family." and names the person who "will become the new Head". It adds that the new Head gains full control over family records, membership and financial visibility, and that your own membership is unaffected. Press Transfer Headship to confirm ("Transferring..." shows while it works), or Cancel.$s$, 'member-family-make-head-1.png', 'The Transfer Headship window'),
    ('MEMBER_FAMILY_ROLES', 4, $s$Assign Admin opens "Assign Family Admin", which "Grants management rights over this family". The person "will become a Family Admin" and can: edit family details, add and remove members, and view financial records. Press Assign Admin to confirm, or Cancel.$s$, 'member-family-assign-admin-1.png', 'The Assign Family Admin window'),
    ('MEMBER_FAMILY_ROLES', 5, $s$Revoke Admin asks "Revoke admin role from" that person. Press Revoke to confirm.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ROLES', 6, $s$Remove asks "Remove" that person "from this family? This action can be reversed by an admin." Press Remove to confirm.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ROLES', 7, $s$An Admin who is not the Head can use Add, and sees a small cross ("Remove from family") beside each member. An Admin cannot make anyone Head or assign Admins.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ROLES', 8, $s$If something cannot be done, a red message in the window, or in a message box, says why.$s$, NULL, NULL),

    ('MEMBER_APPLICATION_WRITE', 1, $s$Press Applications in the left menu, then Create Application at the top right of the card.$s$, 'member-screen-sendApplication.png', 'The Applications page, Create Application tab'),
    ('MEMBER_APPLICATION_WRITE', 2, $s$"Address this application to" is required. Choose who it goes to: "My own Sakha (as an organization)", "A specific office-bearer of my Sakha", or "A Kendra-level office-bearer (routed via my Sakha President)".$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 3, $s$Women members also see "A specific office-bearer of my Sakha's Mahila Parichalana Mandali" and "A central Mahila Parichalana Mandali office-bearer (routed via my Sakha President)". Men also see "A specific office-bearer of my Sakha's Sevak Sangha".$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 4, $s$For every choice except "My own Sakha", a table lists the office-bearers with their Name and Position(s). Press the round button beside the person you want. If the list is empty, a note says so, for example "No office-bearers found for your Sakha." or "No Kendra office-bearers found."$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 5, $s$For the two "routed via my Sakha President" choices, a note explains: the application first goes to your Sakha President for approval, and only becomes visible to the office-bearer once approved.$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 6, $s$Subject is required. Write a short title, for example "Request for renewal of Parichaya Patra".$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 7, $s$Follow-up Date is optional: pick a date from the calendar. Remarks / Details is optional: describe what you need.$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 8, $s$Press Submit Application. The button reads "Sending…" while it works. If the subject is empty, a red message says "Please enter a subject." If you have not chosen a person, it says "Please select a recipient."$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 9, $s$A box confirms "Your application has been submitted." and the page opens History, where you can follow it.$s$, NULL, NULL),

    ('MEMBER_APPLICATION_DECIDE', 1, $s$When an application needs your decision, a yellow box "Awaiting your decision" appears at the top of the Applications page. The same item is listed on the Pending Items page under "Applications — Awaiting My Decision".$s$, NULL, NULL),
    ('MEMBER_APPLICATION_DECIDE', 2, $s$Each item shows the subject, its reference number and who sent it, "Your role" (your position and step number), who it is "Addressed to", a status tag, the approval chain and the sender's remarks.$s$, NULL, NULL),
    ('MEMBER_APPLICATION_DECIDE', 3, $s$Remarks (optional) is a box for your own note.$s$, NULL, NULL),
    ('MEMBER_APPLICATION_DECIDE', 4, $s$Press Approve & Forward if another step follows yours, or Approve if yours is the last step. Press Reject to refuse. The buttons stay grey while the decision is being saved.$s$, NULL, NULL),
    ('MEMBER_APPLICATION_DECIDE', 5, $s$If it cannot be saved, a message box says why. If you no longer hold the seat that approves this step, the system refuses your decision.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('MEMBER_FAQ_NO_ADD_BUTTON', 'MEMBER', NULL,
     $q$Why is there no Add button on my Family page?$q$,
     $a$Only the family's Head and Admins can add people. Ask your Head to add the person, or to make you an Admin.$a$, 'en', 150),
    ('MEMBER_FAQ_NEW_FAMILY_LEAVES_OLD', 'MEMBER', NULL,
     $q$If I create my own family, what happens to my current one?$q$,
     $a$You are removed from your current family and become the Head of the new one. The window warns you before you create it.$a$, 'en', 160),
    ('MEMBER_FAQ_GHOST', 'MEMBER', NULL,
     $q$What is the faded "ghost" box in the family tree?$q$,
     $a$It marks a person who moved to another family. Press it, in your own family, to see the family they moved to.$a$, 'en', 170),
    ('MEMBER_FAQ_ROUTED_VIA_PRESIDENT', 'MEMBER', NULL,
     $q$What does "routed via my Sakha President" mean?$q$,
     $a$Your Sakha President must approve the application first. Only after that can the Kendra or central Mahila office-bearer see it.$a$, 'en', 180),
    ('MEMBER_FAQ_NO_AWAITING_BOX', 'MEMBER', NULL,
     $q$Why do I not see "Awaiting your decision"?$q$,
     $a$It appears only for people who must approve other members' applications, such as a seated Sakha President. Most members will never see it.$a$, 'en', 190),
    ('MEMBER_FAQ_ALL_CAUGHT_UP', 'MEMBER', NULL,
     $q$Pending Items says "All caught up". Is something wrong?$q$,
     $a$No. It means nothing is waiting for your decision right now.$a$, 'en', 200)
ON CONFLICT (faq_code, language_code) DO NOTHING;
