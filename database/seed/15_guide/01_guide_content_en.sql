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
     $t$Type your ID and your password. The Sangha office gave them to you.$t$, NULL, 'en', 10),
    ('MEMBER_FORGOT_PASSWORD', 'MEMBER', 'Getting started', 'I forgot my password',
     $t$The app cannot send you a code yet. The Sangha office can give you a new password.$t$, NULL, 'en', 20),
    ('MEMBER_REGISTER', 'MEMBER', 'Getting started', 'Registering as a new member',
     $t$Fill in a form with four steps. The Sangha office looks at it and says yes.$t$, NULL, 'en', 30),
    ('MEMBER_DASHBOARD', 'MEMBER', 'Getting started', 'Finding your way around your dashboard',
     $t$The list on the left shows every page you can open.$t$, NULL, 'en', 40),
    ('MEMBER_PERSONAL', 'MEMBER', 'Your details', 'Your Personal page, section by section',
     $t$See what each box on the Personal page shows and what each button does.$t$, NULL, 'en', 50),
    ('MEMBER_MEMBERSHIP', 'MEMBER', 'Your details', 'Your Membership page, section by section',
     $t$See what each box on the Membership page shows and what its two buttons do.$t$, NULL, 'en', 60),
    ('MEMBER_FAMILY', 'MEMBER', 'Your details', 'Your Family page, section by section',
     $t$See the family tree, the side panel, the list of people and who can do what.$t$, NULL, 'en', 70),
    ('MEMBER_DOCUMENTS', 'MEMBER', 'Documents and messages', 'Your Documents page: Parichaya Patra and Anumati Patra',
     $t$See the cards the Sangha gave you, with their numbers and dates. You can only read them.$t$, NULL, 'en', 80),
    ('MEMBER_SEND_APPLICATION', 'MEMBER', 'Documents and messages', 'Your Applications page, section by section',
     $t$Write a letter of request to your Sakha or a leader. Then watch what happens to it in History.$t$, NULL, 'en', 90),
    ('ADMIN_ACCESS_EXPLAINED', 'ADMIN', 'Admin basics', 'How your admin access works',
     $t$Your admin access has two parts. One part is what you may do. The other part is where you may do it.$t$,
     NULL, 'en', 100),
    ('ADMIN_USER_ACCOUNTS', 'ADMIN', 'People', 'The User Accounts list, section by section',
     $t$See every login account. Learn how to search and sort, and what each column and button does.$t$,
     'ADMIN_USER_VIEW', 'en', 140)
ON CONFLICT (topic_code, language_code) DO NOTHING;

-- ── Steps ────────────────────────────────────────────────

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.screenshot_file, v.screenshot_alt
FROM (VALUES
    ('MEMBER_SIGN_IN', 1, $s$Open the Nilachala Saraswata Sangha website. Use Chrome, Edge or Safari. These are programs that show web pages.$s$, 'member-sign-in-1.png', 'The sign-in screen'),
    ('MEMBER_SIGN_IN', 2, $s$Find the box called Person ID / Sangha Sevi ID. Type your Sangha Sevi ID or Person ID in it. It looks like SS1 or P1.$s$, 'member-sign-in-2.png', 'The Person ID / Sangha Sevi ID box'),
    ('MEMBER_SIGN_IN', 3, $s$Find the box called Password. Type your password in it. Press the eye icon to see what you typed.$s$, 'member-sign-in-3.png', 'The Password box with the eye icon'),
    ('MEMBER_SIGN_IN', 4, $s$Press Sign In.$s$, NULL, NULL),
    ('MEMBER_SIGN_IN', 5, $s$The screen may ask you to make a new password. Type one with 8 or more characters. It needs one capital letter and one number. Type it again. Then press save.$s$, NULL, NULL),
    ('MEMBER_SIGN_IN', 6, $s$Now you see your dashboard. This is the home page for members.$s$, 'member-dashboard-1.png', 'The member dashboard'),

    ('MEMBER_FORGOT_PASSWORD', 1, $s$Go to the sign-in screen. Press Forgot Password?$s$, 'member-forgot-password-1.png', 'The Forgot Password link'),
    ('MEMBER_FORGOT_PASSWORD', 2, $s$Type your Person ID or Sangha Sevi ID. It looks like SS1. Press Send Reset OTP.$s$, NULL, NULL),
    ('MEMBER_FORGOT_PASSWORD', 3, $s$The reset code may not come to you yet. Do not wait for it. Call or visit the Sangha office. Ask them to reset your password. They will give you a temporary password.$s$, NULL, NULL),
    ('MEMBER_FORGOT_PASSWORD', 4, $s$Sign in with the temporary password. Then the app asks you to make your own password.$s$, NULL, NULL),

    ('MEMBER_REGISTER', 1, $s$Open the registration page. Use the link the Sangha office gave you. Or press Register here at the bottom of the sign-in screen.$s$, NULL, NULL),
    ('MEMBER_REGISTER', 2, $s$Step 1 is Personal Details. Type your name, contact details and address. The form tells you where. Press Next.$s$, NULL, NULL),
    ('MEMBER_REGISTER', 3, $s$Step 2 is Membership Claim Details. Choose your Sakha. A Sakha is your local branch of the Sangha. Were you a member before this app? Then type your old membership number where the form asks. Press Next.$s$, NULL, NULL),
    ('MEMBER_REGISTER', 4, $s$Step 3 is Password Creation. Choose a password. Press Next.$s$, NULL, NULL),
    ('MEMBER_REGISTER', 5, $s$Step 4 is Success, Pending Approval. Your request is saved. You cannot sign in yet. First the Sangha office must say yes.$s$, NULL, NULL),

    ('MEMBER_DASHBOARD', 1, $s$Look at the menu on the left. It lists your pages: Pending Items, Personal, Membership, Family, Find a Sakha, Member Directory, Attendance, Governance, Pranami, Documents, Applications and User Guide.$s$, 'member-dashboard-1.png', 'The dashboard with its left menu'),
    ('MEMBER_DASHBOARD', 2, $s$Pending Items shows anything that waits for you.$s$, NULL, NULL),
    ('MEMBER_DASHBOARD', 3, $s$Press any name in the menu. That page opens. You do not need to sign in again.$s$, NULL, NULL),
    ('MEMBER_DASHBOARD', 4, $s$You may use a phone or a small screen. Press the menu icon at the top. The menu opens.$s$, NULL, NULL),

    ('MEMBER_PERSONAL', 1, $s$Press Personal in the left menu. The page shows four cards. Personal Information and Address are on the left. Active Sessions and Membership Snapshot are on the right.$s$, 'member-personal-1.png', 'The Personal page with its four cards'),
    ('MEMBER_PERSONAL', 2, $s$Look at Personal Information. At the top are small tags. They show your Sangha Sevi ID, your membership type and your status, such as Active. Below are your Full Name, Person Code, Date of Birth, Gender, Marital Status, Blood Group, Mobile, Email, Emergency Contact and Remarks. A row with nothing saved is left out. After those come your Sakha Sangha and your Sangha Joining Date.$s$, NULL, NULL),
    ('MEMBER_PERSONAL', 3, $s$The Edit button on this card changes three things only. They are your mobile number, email and date of birth. See "Changing your phone, email or date of birth".$s$, 'member-personal-edit-1.png', 'The Personal Information card in edit mode'),
    ('MEMBER_PERSONAL', 4, $s$Look at Address. It lists every address you gave. Each has a heading, such as Permanent Address. The one marked Primary is your main address. The card has an Add address button. Each address has Make primary, Edit and Remove buttons. See "Adding, changing or removing an address".$s$, NULL, NULL),
    ('MEMBER_PERSONAL', 5, $s$Look at Active Sessions. It lists the devices where your account is signed in. Each shows the device name, its network address and when it was last used. The tag "This device" marks the one you use now. Every other device has a Log out button. See "Signing out another device".$s$, NULL, NULL),
    ('MEMBER_PERSONAL', 6, $s$Look at Membership Snapshot. It is a short summary. It shows your Sangha Sevi ID, Sakha Sangha ID, type, status and Sakha. It also shows your Parichaya Patra number. A Darshaka sees the Anumati Patra number instead. Some people also attend another Sangha as a Darshak. They see a Darshak number line too. You can only read this card.$s$, NULL, NULL),
    ('MEMBER_PERSONAL', 7, $s$Some things you cannot change yourself, such as your name, gender or Sakha. Tell the Sangha office. They will change it.$s$, NULL, NULL),

    ('MEMBER_MEMBERSHIP', 1, $s$Press Membership in the left menu. At the top are two buttons. Below them are Membership Details and Account Information, side by side. Under those are Sakha Affiliations, Journey Timeline and My Change Requests.$s$, 'member-membership-1.png', 'The Membership page'),
    ('MEMBER_MEMBERSHIP', 2, $s$Apply for Darshak is the button at the top left. It lets you attend another Sangha. You stay a member of your own Sakha. A Darshaka does not see this button. A Darshaka moves to another Sakha instead. See "Applying to attend another Sangha as a Darshak".$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 3, $s$Request Sakha Transfer is the button next to it. It asks to move your home Sakha. See "Moving to another Sakha".$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 4, $s$Membership Details shows your Sangha Sevi ID, Person ID, Sakha Sangha ID, Type, Status and Current Sakha. You may attend another Sangha as a Darshak. Then two more lines show: Currently Attending Sangha (Darshak) and Darshak Sakha Sangha ID. Sangha Joining Date and Renewal Due show when they are saved.$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 5, $s$Account Information shows your Account Status and your Last Login. It shows when your Password Expires. It shows how many Roles Assigned you have.$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 6, $s$Sakha Affiliations lists each Sakha you belong to now or in the past. Each row shows the Sakha Sangha ID and the Sakha name. It shows a status tag such as ACTIVE. It shows how you joined, such as ENROLLMENT. It shows the dates. A Sakha you belong to now ends with "present".$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 7, $s$Journey Timeline lists what happened in your membership, in order. Each line has its date and any note. When nothing happened yet, it says "No journey events recorded".$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 8, $s$My Change Requests lists the requests you made. Each has a status tag. The tags are: Awaiting your current Sakha, Awaiting destination Sakha, Completed, Rejected by current Sakha, and Rejected by destination Sakha.$s$, NULL, NULL),
    ('MEMBER_MEMBERSHIP', 9, $s$Your Parichaya Patra number is on the Personal page, in Membership Snapshot. A Darshaka sees the Anumati Patra number there instead. A number may be missing or wrong. Ask the Sangha office.$s$, NULL, NULL),

    ('MEMBER_FAMILY', 1, $s$Press Family in the left menu. You may not be in a family group yet. Then the page says "No Family Record. You are not currently linked to any family group." It shows a Create My Family button. See "Creating your family".$s$, 'member-screen-family.png', 'The Family page when you have no family'),
    ('MEMBER_FAMILY', 2, $s$You may be in a family. Then the page has two parts side by side. The Family Tree is on the left. A side panel is on the right. It shows Family Info, the person you chose, the Members list and the Head History.$s$, NULL, NULL),
    ('MEMBER_FAMILY', 3, $s$Look at the Family Tree. The family name is at the top right of the tree. Each box is one person. Press a person. Their details show in the side panel. The family may have no links yet. Then the tree says "No family graph links found."$s$, NULL, NULL),
    ('MEMBER_FAMILY', 4, $s$A person may move to another family. They stay in the old tree as a faded "ghost" box. In your own family, press the ghost box. The family they moved to opens. A yellow bar says "Viewing" that family. Press the bar, or its Back tag, to return to your own family.$s$, NULL, NULL),
    ('MEMBER_FAMILY', 5, $s$Family Info shows the family's ID, its Status, Name, Sakha and the date it was Formed.$s$, NULL, NULL),
    ('MEMBER_FAMILY', 6, $s$Now look at the person you pressed. You see their initials, Person ID and tags. The tags are YOU for yourself, HEAD, ADMIN, and Active or Inactive. You see how they are related to you. Below are their DOB, Gender, Marital status, Blood group, Mobile and Email. You may be allowed to see one more thing. It is the last four digits of their Aadhaar number.$s$, NULL, NULL),
    ('MEMBER_FAMILY', 7, $s$The same card shows their Spouse. Press the spouse to see that person. It shows their Sangha Membership: Sangha Sevi ID, type, status, Sakha and Sakha Sangha ID. It shows their Parichaya Patra and Anumati Patra: number, status and the date it is valid to. It shows their Emergency Contact. A person may have no membership. Then it says "No record found."$s$, NULL, NULL),
    ('MEMBER_FAMILY', 8, $s$Members shows a count. Below it is one row for each person. A row shows the name, the tags (YOU, HEAD, ADMIN) and how they are related to you. A dash means yourself. Press a row to choose that person. Next to the count are two buttons, Add and Own Family.$s$, NULL, NULL),
    ('MEMBER_FAMILY', 9, $s$Only the family's Head and Admins see Add. See "Adding a person to your family". Own Family starts a new family just for you. See "Creating your family".$s$, NULL, NULL),
    ('MEMBER_FAMILY', 10, $s$Head History shows who was Head and the dates. The tag "Now" marks the Head today. When there is nothing to show, it says "No history."$s$, NULL, NULL),
    ('MEMBER_FAMILY', 11, $s$The Head sees a small three-dot menu beside every other member. An Admin sees a small cross. See "Head and Admin actions in a family".$s$, NULL, NULL),

    ('MEMBER_DOCUMENTS', 1, $s$Press Documents in the left menu. You see a Parichaya Patra card. Below it is an Anumati Patra card. At the top right of each card is a count of records, such as "1 record".$s$, 'member-screen-documents.png', 'The Documents page'),
    ('MEMBER_DOCUMENTS', 2, $s$Look at Parichaya Patra. Each record shows "Kendra #" and then the card number, such as 1/2026/2027. It shows a status tag such as ACTIVE. Under it are Issued, Valid, Sakha and Sakha Sangha ID. Issued is the day the card was given. Valid shows the dates the card works from and to. Sakha is the branch the card belongs to.$s$, NULL, NULL),
    ('MEMBER_DOCUMENTS', 3, $s$Look at Anumati Patra. Each record shows its number and a status tag. It shows the Issued date and the Valid dates. Associate members do not see this card. You may have none. Then it says "No Anumati Patra records".$s$, NULL, NULL),
    ('MEMBER_DOCUMENTS', 4, $s$A card may say "No Parichaya Patra records". Then the Sangha has not given you one yet. Ask the Sangha office.$s$, NULL, NULL),
    ('MEMBER_DOCUMENTS', 5, $s$This page is only for reading. It has no buttons. You cannot download, print or change a card here. A number or date may be wrong. Tell the Sangha office.$s$, NULL, NULL),

    ('MEMBER_SEND_APPLICATION', 1, $s$Press Applications in the left menu. The card is titled "Applications". At its top right are two buttons, Create Application and History. The open one is shown in colour.$s$, 'member-screen-sendApplication.png', 'The Applications page'),
    ('MEMBER_SEND_APPLICATION', 2, $s$Create Application is where you write a new application. See "Writing an application".$s$, NULL, NULL),
    ('MEMBER_SEND_APPLICATION', 3, $s$History lists every application you are part of. You may be the sender or you may be the one who gets it. Each row shows the subject, its reference number and its date. It shows small tags for your part, such as sender or recipient. It shows a status tag. When there are none, it says "You are not involved in any applications yet."$s$, NULL, NULL),
    ('MEMBER_SEND_APPLICATION', 4, $s$Press a row in History. It opens. You see who it was Addressed to. You see the Remarks. You see the Responsible party. It says "Assigned" or "Not yet assigned".$s$, NULL, NULL),
    ('MEMBER_SEND_APPLICATION', 5, $s$Some applications need approval. Then you also see an Approval chain. It is a row of circles. S is the Sender. Then comes one circle for each approval step. It shows the approver's position, name and status. D at the end means Delivered. A tick means approved. A cross means rejected.$s$, NULL, NULL),
    ('MEMBER_SEND_APPLICATION', 6, $s$A yellow box "Awaiting your decision" shows at the top. Only people who must approve other members' applications see it, such as a Sakha President. See "Deciding an application that is waiting for you".$s$, NULL, NULL),

    ('ADMIN_ACCESS_EXPLAINED', 1, $s$Your role decides what you may do. One role may approve registrations. Another role may only look at records.$s$, NULL, NULL),
    ('ADMIN_ACCESS_EXPLAINED', 2, $s$Your scope decides where you may do it. A Sakha admin can act for that one Sakha only.$s$, NULL, NULL),
    ('ADMIN_ACCESS_EXPLAINED', 3, $s$The NSS ERP Administrator can act across all of NSS. So can the Kendra Governing Body roles. Other admins act only inside their own scope.$s$, NULL, NULL),
    ('ADMIN_ACCESS_EXPLAINED', 4, $s$A menu item or button may be missing. Then you do not hold that role. Ask the NSS ERP Administrator to check your access.$s$, NULL, NULL),

    ('ADMIN_USER_ACCOUNTS', 1,$s$Press User Accounts in the left menu, under People. The card is titled "User Accounts". It shows a count such as "2 total". At its top right is "+ Create Account". Only admins who may manage users see it.$s$, 'admin-user-accounts-1.png', 'The User Accounts list'),
    ('ADMIN_USER_ACCOUNTS', 2, $s$Find the search box ("Search by ID or name..."). Type a Person ID, Sangha Sevi ID or name in it. You can also show one status only: All statuses, Active, Pending Approval, Locked or Inactive. Press Search. Or press Enter in the box.$s$, NULL, NULL),
    ('ADMIN_USER_ACCOUNTS', 3, $s$The table has these columns: Person ID, Sangha Sevi ID, Name, Sakha Sangha, Local Sakha No., Darshak No. (Other Sakha), Status, Force PW, Last Login, Created and Actions. Force PW says Yes when the person must change the password at the next sign-in. Press a column heading to sort by it. Press it again to reverse the order. The list then starts again from page 1.$s$, NULL, NULL),
    ('ADMIN_USER_ACCOUNTS', 4, $s$You may see a small note "(Claimed)" beside a Sakha or number. It means the person only said so when registering. Nobody has approved it yet. So there is no Sangha Sevi ID. A note "(Darshak)" beside a Local Sakha No. means that member is a Darshaka.$s$, NULL, NULL),
    ('ADMIN_USER_ACCOUNTS', 5, $s$Press anywhere on a row. The details of that account open. See "An account's details page".$s$, NULL, NULL),
    ('ADMIN_USER_ACCOUNTS', 6, $s$The Actions column is for admins who may manage users. Activate shows on a Locked or Pending Approval account. Lock shows on an Active account. Reset PW and Delete show on any account that is not deleted. On your own account you never see Activate, Lock or Delete. You do see Reset PW. A deleted (Inactive) account shows "Deleted — click row to reactivate" instead. See "Activating, locking, deleting or reactivating an account" and "Resetting a password".$s$, NULL, NULL),
    ('ADMIN_USER_ACCOUNTS', 7, $s$At the bottom are Prev and Next and "Page N of M". Nothing may match your search. Then the page says "No user accounts found."$s$, NULL, NULL)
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
     $a$Check your Person ID or Sangha Sevi ID. Check your password. Type them exactly as given. Capital letters matter. You may have registered a short time ago. Then the Sangha office may not have said yes yet. Ask the Sangha office.$a$, 'en', 10),
    ('MEMBER_FAQ_PASSWORD', 'MEMBER', NULL,
     $q$My password does not work. What now?$q$,
     $a$Ask the Sangha office to reset it. The app cannot send you a code yet.$a$, 'en', 20),
    ('MEMBER_FAQ_SAFE', 'MEMBER', NULL,
     $q$Is my information safe?$q$,
     $a$Only you can see your details. Sangha office staff who need them can see them too. You may have given an Aadhaar number. The screen shows only its last four digits. Members never see the full number.$a$, 'en', 30),
    ('MEMBER_FAQ_WHO_TO_ASK', 'MEMBER', NULL,
     $q$Who do I ask if something is wrong?$q$,
     $a$Ask the Sangha office. They can fix your records.$a$, 'en', 40),
    ('MEMBER_FAQ_PHONE', 'MEMBER', NULL,
     $q$Can I use the app on a phone?$q$,
     $a$Yes. The pages also open on phones and tablets. On a phone, press the menu icon at the top. The menu opens.$a$, 'en', 50),
    ('MEMBER_FAQ_PRINT', 'MEMBER', NULL,
     $q$How do I print this guide?$q$,
     $a$Press the Print button at the top of the guide page.$a$, 'en', 60),
    ('ADMIN_FAQ_NOT_SEE_PERSON', 'ADMIN', NULL,
     $q$Why can I not see a Sakha or a person?$q$,
     $a$Your scope decides which Sakhas and people you can see. You may need to see more. Ask the NSS ERP Administrator.$a$, 'en', 110),
    ('ADMIN_FAQ_APPROVE_GREYED', 'ADMIN', 'MEMBERSHIP_APPROVE',
     $q$Why is Approve & Activate greyed out?$q$,
     $a$The button stays grey in two cases. One case is when the Sakha on the request has no short code. The other is while a decision is being saved. First set the short code. See "Setting a Sakha's short code" in this guide.$a$, 'en', 120),
    ('ADMIN_FAQ_REJECT_GREYED', 'ADMIN', 'MEMBERSHIP_APPROVE',
     $q$Why is Reject greyed out?$q$,
     $a$To reject, you must give a reason. Type it in Admin Remarks first. Then press Reject.$a$, 'en', 130),
    ('ADMIN_FAQ_RECORDED', 'ADMIN', NULL,
     $q$Are my actions recorded?$q$,
     $a$Yes. Every change is saved with your name, the date and the time. Others can check it later.$a$, 'en', 140),
    ('ADMIN_FAQ_NO_MENU', 'ADMIN', NULL,
     $q$Why is a menu item missing?$q$,
     $a$You do not hold the role or permission for that page. Ask the NSS ERP Administrator if you need it.$a$, 'en', 150)
ON CONFLICT (faq_code, language_code) DO NOTHING;
