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
     $t$This page shows every job that is waiting for you to say yes or no.$t$, NULL, 'en', 45),
    ('MEMBER_FAMILY_CREATE', 'MEMBER', 'Your details', 'Creating your family',
     $t$Make a family group. You are its first member and its Head.$t$, NULL, 'en', 71),
    ('MEMBER_FAMILY_ADD', 'MEMBER', 'Your details', 'Adding a person to your family',
     $t$Only the Head or an Admin of the family can add a person.$t$, NULL, 'en', 72),
    ('MEMBER_FAMILY_ROLES', 'MEMBER', 'Your details', 'Head and Admin actions in a family',
     $t$Choose a new Head, give or take away Admin rights, or remove a person.$t$, NULL, 'en', 73),
    ('MEMBER_APPLICATION_WRITE', 'MEMBER', 'Documents and messages', 'Writing an application',
     $t$Send a written request to your Sakha, which is your local branch, or to an office-bearer.$t$, NULL, 'en', 91),
    ('MEMBER_APPLICATION_DECIDE', 'MEMBER', 'Documents and messages', 'Deciding an application that is waiting for you',
     $t$For office-bearers who must say yes before an application goes on.$t$, NULL, 'en', 92)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    ('MEMBER_PENDING_ITEMS', 1, $s$Press Pending Items. It is the first name in the menu on the left. If nothing needs you, the page says "All caught up. Nothing is waiting on your decision right now."$s$, 'member-screen-pendingItems.png', 'The Pending Items page when nothing is waiting'),
    ('MEMBER_PENDING_ITEMS', 2, $s$When something waits for you, a box shows up for each kind of job. You see only the boxes that are for you.$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 3, $s$"Acting Delegation — Awaiting My Approval": an admin has picked you to act for another member. A table shows the Position, Governance Body, Period and Reason. Press Approve to start acting in that position. Press Reject if you are not free.$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 4, $s$"Applications — Awaiting My Decision": a written request that needs your yes or no. Read "Deciding an application that is waiting for you" to learn how.$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 5, $s$"Sakha Re-parent Approvals — Awaiting My Decision": this box is for a seated President. A Sakha, which is a local branch, wants to move under a new place. The box shows the Sakha, the new place, who asked and why. It also lists each step of the approval with its status. Your own step says "(your decision)". Type Remarks if you want to. Then press Approve or Reject. When you reject, Remarks are needed. If you leave them empty, a box says "Remarks are required when rejecting."$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 6, $s$"Membership Status Changes — Awaiting My Decision": this box is for the Parichalak, or the person acting for that seat, and for the Kendra President. It shows the member's name and ID. It shows the change from one status to another, the Sakha, the effective date, who asked and the Reason. Press Approve or Reject. To reject, you must give a reason. If you leave it empty, a box says "Give a reason for rejecting the request."$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 7, $s$"Elections — Open For My Vote": a table shows the Election, the Body and when Voting Ends. Press Vote Now. The Governance page opens. You cast your vote there.$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 8, $s$"Registration Claims — Awaiting My Review": only admins who can approve registrations see this box. It shows a count and a Review Claims button. Press the button and the Admin Console opens.$s$, NULL, NULL),
    ('MEMBER_PENDING_ITEMS', 9, $s$Finance approvals have their own name in the left menu. That name shows up only when something waits for you.$s$, NULL, NULL),

    ('MEMBER_FAMILY_CREATE', 1, $s$Press Family in the left menu. If you have no family, press Create My Family. You may already be in a family and want a separate one. Then press Own Family, beside the Members count.$s$, 'member-create-family-1.png', 'The Create My Family window'),
    ('MEMBER_FAMILY_CREATE', 2, $s$A window opens. Its title is Create My Family. It says "You will be the founding member and head."$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 3, $s$Family Name must be filled in. Type a name, for example "Panda Paribara".$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 4, $s$Country, State and District are your choice. They only make the list of Sakhas below shorter. State opens after you pick a Country. District opens after you pick a State.$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 5, $s$Sakha must be filled in. Pick your Sakha from the list. A Sakha is your local branch. If the list is empty, a note says "No Sakhas found" for that place.$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 6, $s$Formed Date and Remarks are your choice. You can leave them empty.$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 7, $s$You may already be in a family. Then a yellow note warns you. It says "Creating a new family will remove you from your current family."$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 8, $s$Press Create Family. The button stays grey until you type a name and pick a Sakha. It says "Creating..." while it works. A red message tells you if something is wrong. Cancel or the cross shuts the window. Nothing is made.$s$, NULL, NULL),
    ('MEMBER_FAMILY_CREATE', 9, $s$Your new family opens on the Family page. You are the Head.$s$, 'member-family-1.png', 'The Family page with the new family'),

    ('MEMBER_FAMILY_ADD', 1, $s$Press Family in the left menu. Look beside the Members count for the Add button. Only the family's Head and Admins see it. You may not see it. Then you are an ordinary member. Ask your Head.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 2, $s$Press Add. A window opens. Its title is "Add Member to Family".$s$, 'member-family-add-1.png', 'The Add Member to Family window'),
    ('MEMBER_FAMILY_ADD', 3, $s$Find the person in Search Person. Type at least 2 letters or numbers. You can type a Person ID, Sangha Sevi ID, ERP number, Kendra number or a name. Results show up as you type. They are in a table with Person ID, Name, Gender, DOB, Mobile and Status. Press a column name to sort the table. A count shows "N results". When there are many, it shows "N of M — refine to narrow".$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 4, $s$If nobody shows up, the window says "No matching persons found (or already in this family)."$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 5, $s$Press the row of the person you want. A green box says "Selected:" and shows their name and Person ID.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 6, $s$That person may be in another family already. Then a yellow box lists it under "Already a member of:". The box warns that the person will be moved. They leave the old family and join yours. In the old family's tree they show as a ghost box.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 7, $s$Relationship Type must be filled in. Pick how the person is related to you. The list has groups. Immediate Family has Spouse, Father, Mother, Son, Daughter, Brother and Sister. The other groups are In-Laws, Grandparents / Grandchildren, Step Relations and Other. Other has Uncle, Aunt, Nephew, Niece, Cousin, Guardian, Ward and Other Relative.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 8, $s$For an in-law, a yellow box asks "Connected Through (Spouse)". Pick the family member the in-law is connected through. Or pick "Spouse not in Family Tree". If you pick neither, a red message says "Please select which existing member is the spouse, or choose 'Spouse not in Family Tree'."$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 9, $s$A blue box "Auto-inferred Relations" may show links. The system makes these links by itself when you add the person.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 10, $s$Family Tree Link puts the person in the tree. It fills in by itself from the relationship. You can change it. The choices are No tree link, "Parent of (new person is parent)" and "Spouse of". Then pick the Target member.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 11, $s$Remarks is your choice. You can leave it empty.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ADD', 12, $s$Press Add Member. The button stays grey until you pick a person and a relationship. For an in-law you must also make the spouse choice. The button says "Adding..." while it works. Cancel or the cross shuts the window.$s$, NULL, NULL),

    ('MEMBER_FAMILY_ROLES', 1, $s$These jobs are for the family's Head. They are also for the Admins the Head has picked. An ordinary member sees none of them.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ROLES', 2, $s$The Head sees a small three-dot menu beside every other member in the Members list. The menu has Make Head, Assign Admin and Remove. If the person is already an Admin, it shows Revoke Admin in place of Assign Admin.$s$, 'member-family-menu-1.png', 'The three-dot menu beside a family member'),
    ('MEMBER_FAMILY_ROLES', 3, $s$Press Make Head. A window "Transfer Headship" opens. It says "You will no longer be the Head of this family." It names the person who "will become the new Head". It also says the new Head gets full control of family records, membership and money details. It says your own membership stays the same. Press Transfer Headship to say yes. It says "Transferring..." while it works. Press Cancel to stop.$s$, 'member-family-make-head-1.png', 'The Transfer Headship window'),
    ('MEMBER_FAMILY_ROLES', 4, $s$Press Assign Admin. A window "Assign Family Admin" opens. It "Grants management rights over this family". The person "will become a Family Admin". A Family Admin can edit family details. A Family Admin can add and remove members. A Family Admin can view financial records. Press Assign Admin to say yes. Press Cancel to stop.$s$, 'member-family-assign-admin-1.png', 'The Assign Family Admin window'),
    ('MEMBER_FAMILY_ROLES', 5, $s$Press Revoke Admin. A box asks "Revoke admin role from" that person. Press Revoke to say yes.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ROLES', 6, $s$Press Remove. A box asks "Remove" that person "from this family? This action can be reversed by an admin." Press Remove to say yes.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ROLES', 7, $s$An Admin who is not the Head can use Add. This Admin sees a small cross ("Remove from family") beside each member. An Admin cannot make anyone Head. An Admin cannot give Admin rights to anyone.$s$, NULL, NULL),
    ('MEMBER_FAMILY_ROLES', 8, $s$Sometimes a job cannot be done. Then a red message in the window, or a message box, tells you why.$s$, NULL, NULL),

    ('MEMBER_APPLICATION_WRITE', 1, $s$Press Applications in the left menu. Then press Create Application. It is at the top right of the card.$s$, 'member-screen-sendApplication.png', 'The Applications page, Create Application tab'),
    ('MEMBER_APPLICATION_WRITE', 2, $s$"Address this application to" must be filled in. Pick who gets it. The choices are "My own Sakha (as an organization)", "A specific office-bearer of my Sakha" and "A Kendra-level office-bearer (routed via my Sakha President)".$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 3, $s$Women members see two more choices. They are "A specific office-bearer of my Sakha's Mahila Parichalana Mandali" and "A central Mahila Parichalana Mandali office-bearer (routed via my Sakha President)". Men see one more choice. It is "A specific office-bearer of my Sakha's Sevak Sangha".$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 4, $s$You may pick any choice except "My own Sakha". Then a table lists the office-bearers with their Name and Position(s). Press the round button beside the person you want. If the list is empty, a note tells you. It says, for example, "No office-bearers found for your Sakha." or "No Kendra office-bearers found."$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 5, $s$Two choices say "routed via my Sakha President". For these, a note explains the way. The application goes to your Sakha President first. The President says yes or no. After a yes, the office-bearer can see it.$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 6, $s$Subject must be filled in. Write a short title, for example "Request for renewal of Parichaya Patra".$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 7, $s$Follow-up Date is your choice. Pick a day from the calendar. Remarks / Details is your choice too. Write what you need.$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 8, $s$Press Submit Application. The button says "Sending…" while it works. If Subject is empty, a red message says "Please enter a subject." If you did not pick a person, it says "Please select a recipient."$s$, NULL, NULL),
    ('MEMBER_APPLICATION_WRITE', 9, $s$A box says "Your application has been submitted." Then the page opens History. You can watch your application there.$s$, NULL, NULL),

    ('MEMBER_APPLICATION_DECIDE', 1, $s$An application may need your yes or no. Then a yellow box "Awaiting your decision" shows at the top of the Applications page. The same job is on the Pending Items page. Look under "Applications — Awaiting My Decision".$s$, NULL, NULL),
    ('MEMBER_APPLICATION_DECIDE', 2, $s$Each job shows the subject, its reference number and who sent it. It shows "Your role", which is your position and your step number. It shows who it is "Addressed to". It shows a status tag, the approval chain and the sender's remarks.$s$, NULL, NULL),
    ('MEMBER_APPLICATION_DECIDE', 3, $s$Remarks (optional) is a box for your own note. You can leave it empty.$s$, NULL, NULL),
    ('MEMBER_APPLICATION_DECIDE', 4, $s$Another step may come after yours. Then press Approve & Forward. If yours is the last step, press Approve. To say no, press Reject. The buttons stay grey while your answer is being saved.$s$, NULL, NULL),
    ('MEMBER_APPLICATION_DECIDE', 5, $s$Your answer may not be saved. Then a message box tells you why. You may no longer hold the seat that approves this step. Then the system refuses your answer.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('MEMBER_FAQ_NO_ADD_BUTTON', 'MEMBER', NULL,
     $q$Why is there no Add button on my Family page?$q$,
     $a$Only the family's Head and Admins can add people. Ask your Head to add the person. Or ask your Head to make you an Admin.$a$, 'en', 150),
    ('MEMBER_FAQ_NEW_FAMILY_LEAVES_OLD', 'MEMBER', NULL,
     $q$If I create my own family, what happens to my current one?$q$,
     $a$You leave your current family. You become the Head of the new one. The window warns you before you make it.$a$, 'en', 160),
    ('MEMBER_FAQ_GHOST', 'MEMBER', NULL,
     $q$What is the faded "ghost" box in the family tree?$q$,
     $a$It shows a person who moved to another family. Press it in your own family. You will see the family they moved to.$a$, 'en', 170),
    ('MEMBER_FAQ_ROUTED_VIA_PRESIDENT', 'MEMBER', NULL,
     $q$What does "routed via my Sakha President" mean?$q$,
     $a$Your Sakha President must say yes first. Your Sakha is your local branch. After that, the Kendra or central Mahila office-bearer can see your application.$a$, 'en', 180),
    ('MEMBER_FAQ_NO_AWAITING_BOX', 'MEMBER', NULL,
     $q$Why do I not see "Awaiting your decision"?$q$,
     $a$Only people who must approve other members' applications see it. A seated Sakha President is one of them. Most members never see it.$a$, 'en', 190),
    ('MEMBER_FAQ_ALL_CAUGHT_UP', 'MEMBER', NULL,
     $q$Pending Items says "All caught up". Is something wrong?$q$,
     $a$No. Nothing is wrong. It means nothing is waiting for your decision right now.$a$, 'en', 200)
ON CONFLICT (faq_code, language_code) DO NOTHING;
