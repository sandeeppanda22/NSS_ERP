-- =====================================================
-- NSS ERP
-- Module: User Guide — English content (Tier 1: getting started, your details, admin basics)
-- File: 01_guide_content_en.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's
-- later edits in the database are never overwritten, and new rows added to this
-- file reach existing databases on the next build.
-- Plain English for members with no technical background. Screenshot file names
-- point into frontend/assets/img/guide/ (a missing file shows "picture coming soon").
-- =====================================================

-- ── Topics ───────────────────────────────────────────────

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('MEMBER_SIGN_IN', 'MEMBER', 'Getting started', 'Signing in for the first time',
     $t$Use your Person ID or Sangha Sevi ID and the password the Sangha office gave you.$t$, NULL, 'en', 10),
    ('MEMBER_FORGOT_PASSWORD', 'MEMBER', 'Getting started', 'I forgot my password',
     $t$The app cannot send you a code yet. The Sangha office can reset your password for you.$t$, NULL, 'en', 20),
    ('MEMBER_REGISTER', 'MEMBER', 'Getting started', 'Registering as a new member',
     $t$Fill in the form in four steps. The Sangha office then checks it and approves it.$t$, NULL, 'en', 30),
    ('MEMBER_DASHBOARD', 'MEMBER', 'Getting started', 'Finding your way around your dashboard',
     $t$The menu on the left lists every page you can open.$t$, NULL, 'en', 40),
    ('MEMBER_PERSONAL', 'MEMBER', 'Your details', 'Your Personal page, section by section',
     $t$What each card on the Personal page shows and what each button does.$t$, NULL, 'en', 50),
    ('MEMBER_MEMBERSHIP', 'MEMBER', 'Your details', 'Your Membership page, section by section',
     $t$What each card on the Membership page shows and what its two buttons do.$t$, NULL, 'en', 60),
    ('MEMBER_FAMILY', 'MEMBER', 'Your details', 'Your Family page, section by section',
     $t$The family tree, the side panel, the members list and who may do what.$t$, NULL, 'en', 70),
    ('MEMBER_DOCUMENTS', 'MEMBER', 'Documents and messages', 'Your Documents page: Parichaya Patra and Anumati Patra',
     $t$The cards your Sangha has issued to you, with their numbers and dates. For reading only.$t$, NULL, 'en', 80),
    ('MEMBER_SEND_APPLICATION', 'MEMBER', 'Documents and messages', 'Your Applications page, section by section',
     $t$Write an application to your Sakha or an office-bearer, and follow it in History.$t$, NULL, 'en', 90),
    ('ADMIN_ACCESS_EXPLAINED', 'ADMIN', 'Admin basics', 'How your admin access works',
     $t$Your admin access has two parts: what you may do (your role) and where you may do it (your scope).$t$,
     NULL, 'en', 100),
    ('ADMIN_APPROVE_REGISTRATION', 'ADMIN', 'Admin basics', 'Approving new member registrations',
     $t$Check each new registration, then approve it or refuse it with a reason.$t$,
     'MEMBERSHIP_APPROVE', 'en', 110),
    ('ADMIN_FIND_MEMBER', 'ADMIN', 'Admin basics', 'Finding a member',
     $t$Search the Member Directory by name, Sangha Sevi ID or Sakha.$t$,
     'MEMBERSHIP_VIEW', 'en', 120),
    ('ADMIN_FIND_PERSON', 'ADMIN', 'Admin basics', 'Finding a person on the register',
     $t$The Person Directory lists everyone in the records, including people who are not yet members.$t$,
     'PERSON_VIEW', 'en', 130),
    ('ADMIN_USER_ACCOUNTS', 'ADMIN', 'Admin basics', 'Managing user accounts',
     $t$Activate or deactivate sign-in, reset a password and assign a role.$t$,
     'ADMIN_USER_MANAGE', 'en', 140),
    ('ADMIN_ORGANIZATION_HIERARCHY', 'ADMIN', 'Admin basics', 'Looking at the organization structure',
     $t$The Organization Hierarchy shows how each Sakha and body sits under the others.$t$,
     'ORGANIZATION_VIEW', 'en', 150)
ON CONFLICT (topic_code, language_code) DO NOTHING;

-- ── Steps ────────────────────────────────────────────────

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.screenshot_file, v.screenshot_alt
FROM (VALUES
    ('MEMBER_SIGN_IN', 1, $s$Open the Nilachala Saraswata Sangha website in Chrome, Edge or Safari.$s$, 'member-sign-in-1.png', 'The sign-in screen'),
    ('MEMBER_SIGN_IN', 2, $s$In the box called Person ID / Sangha Sevi ID, type your Sangha Sevi ID or Person ID, for example SS1 or P1.$s$, 'member-sign-in-2.png', 'The Person ID / Sangha Sevi ID box'),
    ('MEMBER_SIGN_IN', 3, $s$In the box called Password, type your password. Press the eye icon to check what you typed.$s$, 'member-sign-in-3.png', 'The Password box with the eye icon'),
    ('MEMBER_SIGN_IN', 4, $s$Press Sign In.$s$, NULL, NULL),
    ('MEMBER_SIGN_IN', 5, $s$If the screen asks you to create a new password, type one with at least 8 characters, including one capital letter and one number. Type it again, then press save.$s$, NULL, NULL),
    ('MEMBER_SIGN_IN', 6, $s$You are now on your dashboard, the home page for members.$s$, 'member-dashboard-1.png', 'The member dashboard'),

    ('MEMBER_FORGOT_PASSWORD', 1, $s$On the sign-in screen, press Forgot Password?$s$, 'member-forgot-password-1.png', 'The Forgot Password link'),
    ('MEMBER_FORGOT_PASSWORD', 2, $s$Type your Person ID or Sangha Sevi ID, for example SS1, and press Send Reset OTP.$s$, NULL, NULL),
    ('MEMBER_FORGOT_PASSWORD', 3, $s$The reset code may not reach you yet, so do not wait for it. Contact the Sangha office and ask them to reset your password. They will give you a temporary password.$s$, NULL, NULL),
    ('MEMBER_FORGOT_PASSWORD', 4, $s$Sign in with the temporary password. The app will then ask you to create your own password.$s$, NULL, NULL),

    ('MEMBER_REGISTER', 1, $s$Open the registration page. Use the link the Sangha office gave you, or press Register here at the bottom of the sign-in screen.$s$, NULL, NULL),
    ('MEMBER_REGISTER', 2, $s$Step 1, Personal Details: type your name, contact details and address as the form asks. Press Next.$s$, NULL, NULL),
    ('MEMBER_REGISTER', 3, $s$Step 2, Membership Claim Details: choose your Sakha. If you were a member before this app existed, type your existing membership number as the form asks. Press Next.$s$, NULL, NULL),
    ('MEMBER_REGISTER', 4, $s$Step 3, Password Creation: choose your password and press Next.$s$, NULL, NULL),
    ('MEMBER_REGISTER', 5, $s$Step 4, Success, Pending Approval: your request is saved. You cannot sign in until the Sangha office approves it.$s$, NULL, NULL),

    ('MEMBER_DASHBOARD', 1, $s$The menu on the left lists your pages: Pending Items, Personal, Membership, Family, Find a Sakha, Member Directory, Attendance, Governance, Pranami, Documents, Applications and User Guide.$s$, 'member-dashboard-1.png', 'The dashboard with its left menu'),
    ('MEMBER_DASHBOARD', 2, $s$Pending Items shows anything that is waiting for you.$s$, NULL, NULL),
    ('MEMBER_DASHBOARD', 3, $s$Press any item in the menu to open that page. You do not need to sign in again.$s$, NULL, NULL),
    ('MEMBER_DASHBOARD', 4, $s$On a phone or small screen, press the menu icon at the top to open the menu.$s$, NULL, NULL),

    ('MEMBER_PERSONAL', 1, $s$Press Personal in the left menu. The page has four cards: Personal Information and Address on the left, Active Sessions and Membership Snapshot on the right.$s$, 'member-personal-1.png', 'The Personal page with its four cards'),
    ('MEMBER_PERSONAL', 2, $s$Personal Information: at the top are small tags with your Sangha Sevi ID, your membership type and your status (for example Active). Below them are your Full Name, Person Code, Date of Birth, Gender, Marital Status, Blood Group, Mobile, Email, Emergency Contact and Remarks. A row with nothing on record is left out. After those come your Sakha Sangha and your Sangha Joining Date.$s$, NULL, NULL),
    ('MEMBER_PERSONAL', 3, $s$The Edit button on this card changes your mobile number, email and date of birth only. See "Changing your phone, email or date of birth".$s$, 'member-personal-edit-1.png', 'The Personal Information card in edit mode'),
    ('MEMBER_PERSONAL', 4, $s$Address: lists every address you have given, each headed by its type (for example Permanent Address). The one marked Primary is your main address. The buttons on this card are Add address, and per address Make primary, Edit and Remove. See "Adding, changing or removing an address".$s$, NULL, NULL),
    ('MEMBER_PERSONAL', 5, $s$Active Sessions: lists the devices signed in to your account, with the device name, its network address and when it was last used. The tag "This device" marks the one you are using now. Every other device has a Log out button. See "Signing out another device".$s$, NULL, NULL),
    ('MEMBER_PERSONAL', 6, $s$Membership Snapshot: a short summary of your Sangha Sevi ID, Sakha Sangha ID, your Parichaya Patra number (a Darshaka sees the Anumati Patra number instead), type, status and Sakha. A person who also attends another Sangha as a Darshak sees a Darshak number line too. This card is for reading only.$s$, NULL, NULL),
    ('MEMBER_PERSONAL', 7, $s$If something is wrong and you cannot change it yourself, such as your name, gender or Sakha, tell the Sangha office.$s$, NULL, NULL),

    ('MEMBER_MEMBERSHIP', 1, $s$Press Membership in the left menu. At the top are two buttons, then Membership Details and Account Information side by side, and below them Sakha Affiliations, Journey Timeline and My Change Requests.$s$, 'member-membership-1.png', 'The Membership page'),
    ('MEMBER_MEMBERSHIP', 2, $s$Apply for Darshak (top left): lets you attend another Sangha while staying a member of your own Sakha. It is not shown to a Darshaka, who moves to another Sakha instead. See "Applying to attend another Sangha as a Darshak".$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 3, $s$Request Sakha Transfer (next to it): asks to move your home Sakha. See "Moving to another Sakha".$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 4, $s$Membership Details shows your Sangha Sevi ID, Person ID, Sakha Sangha ID, Type, Status and Current Sakha. If you attend another Sangha as a Darshak, two more lines appear: Currently Attending Sangha (Darshak) and Darshak Sakha Sangha ID. Sangha Joining Date and Renewal Due appear when they are on record.$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 5, $s$Account Information shows your Account Status, your Last Login, when your Password Expires and how many Roles Assigned you have.$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 6, $s$Sakha Affiliations lists each Sakha you belong to or have belonged to: the Sakha Sangha ID there, the Sakha name, a status tag such as ACTIVE, how you joined (for example ENROLLMENT) and the dates, ending in "present" for a current one.$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 7, $s$Journey Timeline lists the events in your membership in order, each with its date and any note. It shows "No journey events recorded" when there are none.$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 8, $s$My Change Requests lists the requests you have made, with a status tag: Awaiting your current Sakha, Awaiting destination Sakha, Completed, Rejected by current Sakha, or Rejected by destination Sakha.$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 9, $s$Your Parichaya Patra number (Anumati Patra number for a Darshaka) is on the Personal page, in Membership Snapshot. If a number is missing or wrong, ask the Sangha office.$s$, NULL, NULL),

    ('MEMBER_FAMILY', 1, $s$Press Family in the left menu. If you are not in a family group, the page says "No Family Record. You are not currently linked to any family group." with a Create My Family button (see "Creating your family").$s$, 'member-screen-family.png', 'The Family page when you have no family'),
    ('MEMBER_FAMILY', 2, $s$If you are in a family, the page has two parts side by side: the Family Tree on the left, and a side panel on the right with Family Info, the person you selected, the Members list and the Head History.$s$, NULL, NULL),
    ('MEMBER_FAMILY', 3, $s$Family Tree: the family's name is at the top right of the tree. Each box is a person. Press a person to see their details in the side panel. If the family has no links yet, the tree says "No family graph links found."$s$, NULL, NULL),
    ('MEMBER_FAMILY', 4, $s$A person who has moved to another family stays in the old tree as a faded "ghost" box. Press it, in your own family, to open the family they moved to. A yellow bar then says "Viewing" that family; press it, or its Back tag, to return to your own family.$s$, NULL, NULL),
    ('MEMBER_FAMILY', 5, $s$Family Info: the family's ID, its Status, Name, Sakha and the date it was Formed.$s$, NULL, NULL),
    ('MEMBER_FAMILY', 6, $s$The person you pressed: their initials, Person ID and tags (YOU for yourself, HEAD, ADMIN, and Active or Inactive), and how they are related to you. Below are their DOB, Gender, Marital status, Blood group, Mobile and Email, and, if you are allowed to see it, the last four digits of their Aadhaar number.$s$, NULL, NULL),
    ('MEMBER_FAMILY', 7, $s$The same card shows their Spouse (press it to view the spouse), their Sangha Membership (Sangha Sevi ID, type and status, Sakha and Sakha Sangha ID), their Parichaya Patra and Anumati Patra (number, status and the date it is valid to), and their Emergency Contact. If there is no membership it says "No record found."$s$, NULL, NULL),
    ('MEMBER_FAMILY', 8, $s$Members: a count, then one row per person with their name, tags (YOU, HEAD, ADMIN) and their relationship to you (a dash for yourself). Press a row to select that person. Next to the count are the buttons Add and Own Family.$s$, NULL, NULL),
    ('MEMBER_FAMILY', 9, $s$Add is shown only to the family's Head and Admins. See "Adding a person to your family". Own Family starts a separate family of your own. See "Creating your family".$s$, NULL, NULL),
    ('MEMBER_FAMILY', 10, $s$Head History: who has been the Head and the dates, with a tag "Now" on the present Head. It says "No history." when there is none.$s$, NULL, NULL),
    ('MEMBER_FAMILY', 11, $s$The Head also sees a small three-dot menu beside every other member, and an Admin sees a small cross. See "Head and Admin actions in a family".$s$, NULL, NULL),

    ('MEMBER_DOCUMENTS', 1, $s$Press Documents in the left menu. The page has a Parichaya Patra card and, below it, an Anumati Patra card. Each card shows how many records it holds at its top right, for example "1 record".$s$, 'member-screen-documents.png', 'The Documents page'),
    ('MEMBER_DOCUMENTS', 2, $s$Parichaya Patra: each record shows "Kendra #" followed by the card's number (for example 1/2026/2027) and a status tag such as ACTIVE. Under it are Issued (the date it was issued), Valid (the dates it runs from and to), Sakha (the Sakha it belongs to) and Sakha Sangha ID.$s$, NULL, NULL),
    ('MEMBER_DOCUMENTS', 3, $s$Anumati Patra: each record shows its number and a status tag, with the Issued date and the Valid dates. This card is not shown to Associate members. If you have none, it says "No Anumati Patra records".$s$, NULL, NULL),
    ('MEMBER_DOCUMENTS', 4, $s$If a card shows "No Parichaya Patra records", none has been issued to you yet. Ask the Sangha office.$s$, NULL, NULL),
    ('MEMBER_DOCUMENTS', 5, $s$This page is for reading only. It has no buttons: you cannot download, print or change a card here. If a number or date is wrong, tell the Sangha office.$s$, NULL, NULL),

    ('MEMBER_SEND_APPLICATION', 1, $s$Press Applications in the left menu. The card is titled "Applications". At its top right are two buttons, Create Application and History. The one that is open is shown in colour.$s$, 'member-screen-sendApplication.png', 'The Applications page'),
    ('MEMBER_SEND_APPLICATION', 2, $s$Create Application is where you write a new application. See "Writing an application".$s$, NULL, NULL),
    ('MEMBER_SEND_APPLICATION', 3, $s$History lists every application you are involved in, in any role, not only the ones you sent. Each row shows the subject, its reference number and date, small tags for your role (for example, sender or recipient) and a status tag. It says "You are not involved in any applications yet." when there are none.$s$, NULL, NULL),
    ('MEMBER_SEND_APPLICATION', 4, $s$Press a row in History to open it. You see who it was Addressed to, the Remarks, and the Responsible party ("Assigned" or "Not yet assigned").$s$, NULL, NULL),
    ('MEMBER_SEND_APPLICATION', 5, $s$If the application needs approval, an Approval chain is shown too: a row of circles. S is the Sender, then one circle per approval step with the approver's position, name and status, and D at the end for Delivered. A tick means approved and a cross means rejected.$s$, NULL, NULL),
    ('MEMBER_SEND_APPLICATION', 6, $s$A yellow box "Awaiting your decision" appears at the top only for people who must approve other members' applications, such as a Sakha President. See "Deciding an application that is waiting for you".$s$, NULL, NULL),

    ('ADMIN_ACCESS_EXPLAINED', 1, $s$Your role decides what you may do. For example, one role may approve registrations and another may only look at records.$s$, NULL, NULL),
    ('ADMIN_ACCESS_EXPLAINED', 2, $s$Your scope decides where you may do it. For example, a Sakha admin can act for that one Sakha only.$s$, NULL, NULL),
    ('ADMIN_ACCESS_EXPLAINED', 3, $s$The NSS ERP Administrator, and the Kendra Governing Body roles, can act across all of NSS. Other admins act only inside their own scope.$s$, NULL, NULL),
    ('ADMIN_ACCESS_EXPLAINED', 4, $s$If a menu item or button is missing, you do not hold that role for it. Ask the NSS ERP Administrator to check your access.$s$, NULL, NULL),

    ('ADMIN_APPROVE_REGISTRATION', 1, $s$Press Registration Approvals in the left menu of the Admin Console.$s$, 'admin-registration-approvals-1.png', 'The Registration Approvals list'),
    ('ADMIN_APPROVE_REGISTRATION', 2, $s$The Pending tab lists the people waiting for a decision. Press View on a person's row to open the request. The Approved and Rejected tabs show earlier decisions.$s$, NULL, NULL),
    ('ADMIN_APPROVE_REGISTRATION', 3, $s$Check the claimed Sakha, the membership type, whether the person was a member before this system, the numbers and the contact details. Press Edit if something needs correcting.$s$, NULL, NULL),
    ('ADMIN_APPROVE_REGISTRATION', 4, $s$To accept, press Approve & Activate. The member then gets a Sangha Sevi ID and can sign in.$s$, 'admin-registration-approvals-2.png', 'The Approve & Activate button'),
    ('ADMIN_APPROVE_REGISTRATION', 5, $s$To refuse, type the reason in Admin Remarks first, then press Reject. The reason is required.$s$, NULL, NULL),

    ('ADMIN_FIND_MEMBER', 1, $s$Press Member Directory in the Admin Console.$s$, 'admin-member-directory-1.png', 'The Member Directory'),
    ('ADMIN_FIND_MEMBER', 2, $s$Type a name, Sangha Sevi ID or Person ID in the Search box. Part of a name is enough. You can also narrow the list with Membership Type, Membership Status, Org Type and Org Name. Press Clear to remove the filters.$s$, NULL, NULL),
    ('ADMIN_FIND_MEMBER', 3, $s$Press a row to open the member's record.$s$, NULL, NULL),
    ('ADMIN_FIND_MEMBER', 4, $s$Press a column heading to sort the list. Press it again to reverse the order.$s$, NULL, NULL),

    ('ADMIN_FIND_PERSON', 1, $s$Press Person Directory in the Admin Console.$s$, NULL, NULL),
    ('ADMIN_FIND_PERSON', 2, $s$Search by name or ID, then press a row to open the record.$s$, NULL, NULL),

    ('ADMIN_USER_ACCOUNTS', 1, $s$Press User Accounts in the Admin Console.$s$, 'admin-user-accounts-1.png', 'The User Accounts list'),
    ('ADMIN_USER_ACCOUNTS', 2, $s$Type a name or ID in the search box, choose a status if you wish, and press Search. Then press the person's row.$s$, NULL, NULL),
    ('ADMIN_USER_ACCOUNTS', 3, $s$To let someone sign in again, press Activate.$s$, NULL, NULL),
    ('ADMIN_USER_ACCOUNTS', 4, $s$To give someone a temporary password, press Reset Password.$s$, NULL, NULL),
    ('ADMIN_USER_ACCOUNTS', 5, $s$To give someone a role, press Assign Role, choose the role and where it applies, then save.$s$, NULL, NULL),

    ('ADMIN_ORGANIZATION_HIERARCHY', 1, $s$Press Organization Hierarchy in the Admin Console.$s$, NULL, NULL),
    ('ADMIN_ORGANIZATION_HIERARCHY', 2, $s$The tree shows how each Sakha and body sits under the others.$s$, NULL, NULL),
    ('ADMIN_ORGANIZATION_HIERARCHY', 3, $s$Press a name to open that organization.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, screenshot_file, screenshot_alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

-- ── Frequently asked questions ───────────────────────────

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('MEMBER_FAQ_CANNOT_SIGN_IN', 'MEMBER', NULL,
     $q$I cannot sign in. What do I do?$q$,
     $a$Check that you typed your Person ID or Sangha Sevi ID and your password exactly as given, including capital letters. If you registered recently, your request may still be waiting for approval. Ask the Sangha office.$a$, 'en', 10),
    ('MEMBER_FAQ_PASSWORD', 'MEMBER', NULL,
     $q$My password does not work. What now?$q$,
     $a$Ask the Sangha office to reset it for you. The app cannot send you a code yet.$a$, 'en', 20),
    ('MEMBER_FAQ_SAFE', 'MEMBER', NULL,
     $q$Is my information safe?$q$,
     $a$Your details are seen only by you and by Sangha office staff who need them. If you gave an Aadhaar number, the screen shows only its last four digits, and the full number is never shown to members.$a$, 'en', 30),
    ('MEMBER_FAQ_WHO_TO_ASK', 'MEMBER', NULL,
     $q$Who do I ask if something is wrong?$q$,
     $a$Ask the Sangha office. They can correct your records.$a$, 'en', 40),
    ('MEMBER_FAQ_PHONE', 'MEMBER', NULL,
     $q$Can I use the app on a phone?$q$,
     $a$Yes. Pages open on phones and tablets too. On a phone, press the menu icon at the top to open the menu.$a$, 'en', 50),
    ('MEMBER_FAQ_PRINT', 'MEMBER', NULL,
     $q$How do I print this guide?$q$,
     $a$Press the Print button at the top of the guide page.$a$, 'en', 60),
    ('ADMIN_FAQ_NOT_SEE_PERSON', 'ADMIN', NULL,
     $q$Why can I not see a Sakha or a person?$q$,
     $a$Your scope decides which Sakhas and people you can see. If you need more reach, ask the NSS ERP Administrator.$a$, 'en', 110),
    ('ADMIN_FAQ_APPROVE_GREYED', 'ADMIN', 'MEMBERSHIP_APPROVE',
     $q$Why is Approve & Activate greyed out?$q$,
     $a$Usually the Sakha on the request has no short code yet. Set one first: see "Setting a Sakha's short code" in this guide.$a$, 'en', 120),
    ('ADMIN_FAQ_REJECT_GREYED', 'ADMIN', 'MEMBERSHIP_APPROVE',
     $q$Why is Reject greyed out?$q$,
     $a$Rejecting needs a reason. Type it in Admin Remarks first, then press Reject.$a$, 'en', 130),
    ('ADMIN_FAQ_RECORDED', 'ADMIN', NULL,
     $q$Are my actions recorded?$q$,
     $a$Yes. Every change is recorded with your name, the date and the time, so it can be checked later.$a$, 'en', 140),
    ('ADMIN_FAQ_NO_MENU', 'ADMIN', NULL,
     $q$Why is a menu item missing?$q$,
     $a$You do not hold the role or permission for that page. Ask the NSS ERP Administrator if you need it.$a$, 'en', 150)
ON CONFLICT (faq_code, language_code) DO NOTHING;
