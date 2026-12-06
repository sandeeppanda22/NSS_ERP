-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Admin "People" screens (User Accounts and the account windows)
-- File: 06_guide_content_en_admin_accounts.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read from frontend/admin.html and frontend/assets/js/admin.js
-- (tabs users and detail, and the Reset Password, Create Account and Assign Role windows) and api/routers/auth.py
-- on 2026-12-05, and checked against the screen pictures. The list tour itself is ADMIN_USER_ACCOUNTS in 01_….
-- Who sees what in the app: ADMIN_USER_MANAGE or PERSON_MANAGE for the account buttons, ADMIN_ROLE_MANAGE for roles.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('ADMIN_USER_DETAIL', 'ADMIN', 'People', 'An account''s details page',
     $t$See everything about one login: its facts, its roles and its buttons.$t$,
     'ADMIN_USER_VIEW', 'en', 141),
    ('ADMIN_ACCOUNT_STATUS', 'ADMIN', 'People', 'Activating, locking, deleting or reactivating an account',
     $t$Decide whether a person can sign in.$t$,
     'ADMIN_USER_MANAGE', 'en', 142),
    ('ADMIN_RESET_PASSWORD', 'ADMIN', 'People', 'Resetting a password',
     $t$Give a person a new password.$t$,
     'ADMIN_USER_MANAGE', 'en', 143),
    ('ADMIN_CREATE_ACCOUNT', 'ADMIN', 'People', 'Creating a login for a member who has none',
     $t$For a Sangha Sevi who has an ID but cannot sign in yet.$t$,
     'ADMIN_USER_MANAGE', 'en', 144),
    ('ADMIN_ASSIGN_ROLE', 'ADMIN', 'People', 'Giving or taking away a role',
     $t$Give a role to an account, or take one away.$t$,
     'ADMIN_ROLE_MANAGE', 'en', 145)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    ('ADMIN_USER_DETAIL', 1, $s$Go to User Accounts. Press a person's row. The details page opens. At the top left you see "← Back to list". Press it to go back to the list.$s$, 'admin-user-detail-1.png', 'The account details page'),
    ('ADMIN_USER_DETAIL', 2, $s$The Account Details card lists Person ID, Sangha Sevi ID, Name and Sakha Sangha. A Sakha is a local branch. Next comes the Local Sakha No. For a Darshaka it reads "Local Sakha No. (Darshak)". The member can also go to another Sakha as a Darshak. Then you see the Darshak No., the word "at" and that Sakha.$s$, NULL, NULL),
    ('ADMIN_USER_DETAIL', 3, $s$The same card shows more rows. Status tells if the login works. Force PW Change says Yes or No. Failed Attempts counts wrong passwords in a row. Locked Until is the time a short lock ends. Last Login is the last time the person came in. PW Expires is the day the password runs out. Created is the day the login was made.$s$, NULL, NULL),
    ('ADMIN_USER_DETAIL', 4, $s$Look under the rows for buttons. Only an admin who can manage users sees them. Activate shows if the account is Locked or Pending Approval. Lock Account shows if it is Active. Reset Password, Profile details and Delete Account also show. On your own account you do not see Activate, Lock Account or Delete Account.$s$, NULL, NULL),
    ('ADMIN_USER_DETAIL', 5, $s$A deleted account is Inactive. Then a box says "This account has been deleted (INACTIVE). Set a new password to reactivate it." The box has a New Password field and a Reactivate button. Read "Activating, locking, deleting or reactivating an account" to learn how.$s$, NULL, NULL),
    ('ADMIN_USER_DETAIL', 6, $s$Role Assignments is a table. It has Role, Scope, Organization, Active and Assigned. Active shows a tick or a cross. Assigned shows the date. Press a column name to sort. With no roles it says "No roles assigned." An admin who can manage roles sees the Assign Role button at the top right of the card. That admin sees a Revoke button on each active role. On their own role it says "Your role". Read "Giving or taking away a role" to learn how.$s$, NULL, NULL),
    ('ADMIN_USER_DETAIL', 7, $s$Auto-Granted Access (§63) shows only when the person has some. It lists access that comes by itself from a seat on a governance body, such as President or Secretary. It is not a saved role. It has no Revoke button. It ends by itself when the person leaves the seat.$s$, NULL, NULL),

    ('ADMIN_ACCOUNT_STATUS', 1, $s$Only an Active account can sign in. A Locked or Inactive account is refused. A Pending Approval person is told that the registration is waiting for approval.$s$, NULL, NULL),
    ('ADMIN_ACCOUNT_STATUS', 2, $s$A person is Locked or Pending Approval. To let them sign in, press Activate. It is on their row in User Accounts. It is also on their details page. A box asks: Activate account for the person? Press Activate. A green message says "Account status changed to ACTIVE."$s$, NULL, NULL),
    ('ADMIN_ACCOUNT_STATUS', 3, $s$To stop an Active person from signing in, press Lock on the row. On the details page, press Lock Account. Then say yes in the box. The message says "Account status changed to LOCKED." Press Activate later to let them in again.$s$, NULL, NULL),
    ('ADMIN_ACCOUNT_STATUS', 4, $s$You cannot change your own account. You cannot delete it. A box says "You cannot change your own account status." or "You cannot delete your own account."$s$, NULL, NULL),
    ('ADMIN_ACCOUNT_STATUS', 5, $s$To delete a login, press Delete on the row. On the details page, press Delete Account. The box says: Delete the login account for the person? This revokes all roles and disables login. The person and their membership are NOT removed. Press Delete, the red button, to say yes. The account becomes Inactive.$s$, NULL, NULL),
    ('ADMIN_ACCOUNT_STATUS', 6, $s$To bring back a deleted account, press its row. The details page opens. Type a New Password with at least 8 characters. Press Reactivate. A short password gets a red message. It says "Enter a new password (min 8 characters) to reactivate this account." A good password gets a green message. It says "Account reactivated." At the next sign-in the person is asked to change that password.$s$, NULL, NULL),
    ('ADMIN_ACCOUNT_STATUS', 7, $s$Sometimes a job cannot be done. Then a message box or a red message tells you why.$s$, NULL, NULL),

    ('ADMIN_RESET_PASSWORD', 1, $s$Press Reset PW on the person's row in User Accounts. Or press Reset Password on their details page. You can reset any account that is not deleted. This includes your own.$s$, NULL, NULL),
    ('ADMIN_RESET_PASSWORD', 2, $s$A window opens. Its title is Reset Password. It says "Resetting password for" and shows the person.$s$, 'admin-reset-password-1.png', 'The Reset Password window'),
    ('ADMIN_RESET_PASSWORD', 3, $s$Type the New Password. It needs at least 8 characters. It needs one capital letter. It needs one number. Press the eye icon to see what you typed.$s$, NULL, NULL),
    ('ADMIN_RESET_PASSWORD', 4, $s$The box "Force password change on next login" starts with a tick. The person must then choose their own password when they sign in. Take the tick away only if the person should keep the password you typed.$s$, NULL, NULL),
    ('ADMIN_RESET_PASSWORD', 5, $s$Press Reset. The button stays grey until you type a password. A green message says "Password reset successfully." The window shuts by itself. A red message tells you if the password is not accepted. Cancel shuts the window. Nothing is changed.$s$, NULL, NULL),
    ('ADMIN_RESET_PASSWORD', 6, $s$Tell the person the new password face to face or by phone. Never send it in an open message.$s$, NULL, NULL),

    ('ADMIN_CREATE_ACCOUNT', 1, $s$A Sangha Sevi can have an ID but no login. An example is a person written in a paper register. To give them a login, press "+ Create Account". It is at the top right of User Accounts.$s$, NULL, NULL),
    ('ADMIN_CREATE_ACCOUNT', 2, $s$A window opens. Its title is Create Account. It says "Pick a Sangha Sevi who has an SS ID but no login yet." Type an SS ID or a name in the search box. Press Search. Each result shows the SS ID, the name and the Sakha. A Sakha is a local branch. A tag "Restore" marks a person whose old account was switched off.$s$, 'admin-create-account-1.png', 'The Create Account window'),
    ('ADMIN_CREATE_ACCOUNT', 3, $s$If nobody fits, the window says "No Sangha Sevis without a usable login match this search."$s$, NULL, NULL),
    ('ADMIN_CREATE_ACCOUNT', 4, $s$Press the person. The window now says "For" and shows their SS ID and name. Type the Initial Password. It needs at least 8 characters, one capital letter and one number.$s$, NULL, NULL),
    ('ADMIN_CREATE_ACCOUNT', 5, $s$The box "Force password change on first login" starts with a tick. The person then chooses their own password when they sign in.$s$, NULL, NULL),
    ('ADMIN_CREATE_ACCOUNT', 6, $s$You may pick a "Restore" person. Then a note says "This person's account was deactivated. Submitting will restore it in place with the password below, not create a second account." The window title becomes Restore Access.$s$, NULL, NULL),
    ('ADMIN_CREATE_ACCOUNT', 7, $s$Press Create Account. For a Restore person, press Restore Access. The button stays grey until you type a password. A green message says "Account created for" or "Access restored for" and shows the SS ID. The list loads again. Back takes you to the list of people. Cancel shuts the window.$s$, NULL, NULL),

    ('ADMIN_ASSIGN_ROLE', 1, $s$A role says what a person can do. Its scope says where. To give a role, open the person's details page. Press Assign Role at the top right of the Role Assignments card. Only admins who can manage roles see this button.$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 2, $s$A window opens. Its title is Assign Role. It says "Assigning role to" and shows the person and their Sakha. A Sakha is a local branch.$s$, 'admin-assign-role-1.png', 'The Assign Role window'),
    ('ADMIN_ASSIGN_ROLE', 3, $s$Pick a Role from the list "Select a role...". A role the person already has is not in the list. The one exception is a role that can still be given for another organization.$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 4, $s$Scope Level fills in by itself from the role. It is grey. Each role has one fixed scope. You cannot change it.$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 5, $s$Some roles belong to an organization. A Sakha admin is one example. For these, an Organization list shows up. Pick one. For a Sakha role, a button "Suggested: Member's Sakha" gives you the member's own Sakha.$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 6, $s$"Current roles" lists the roles the person has now.$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 7, $s$Press Assign. The button stays grey until you pick a role. If the role needs an organization, pick that too. A green message says "Role assigned successfully." The window shuts. Cancel shuts the window. Nothing is changed.$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 8, $s$To take a role away, find its row in the Role Assignments table. Press Revoke. A box asks "Revoke this role assignment?" Say yes. A green message says "Role revoked."$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 9, $s$You cannot revoke your own role. Your row says "Your role". A box says "You cannot revoke your own role — this would remove your own access."$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_CANNOT_SIGN_IN', 'ADMIN', 'ADMIN_USER_VIEW',
     $q$A member says they cannot sign in. What do I check?$q$,
     $a$Open their account in User Accounts. Look at Status. Only Active can sign in. Pending Approval means the registration is not approved yet. Locked and Inactive are refused. Next look at Failed Attempts and Locked Until. Wrong passwords in a row lock the account for a short time. If you need to, press Reset Password.$a$, 'en', 170),
    ('ADMIN_FAQ_DELETE_ACCOUNT_EFFECT', 'ADMIN', 'ADMIN_USER_MANAGE',
     $q$What does Delete do to a member?$q$,
     $a$It deletes only the login. All roles are taken away. The person cannot sign in. The person and their membership stay. You can bring the account back later. Set a new password to do that.$a$, 'en', 180),
    ('ADMIN_FAQ_ROLE_SCOPE_FIXED', 'ADMIN', 'ADMIN_ROLE_MANAGE',
     $q$Why can I not change the Scope Level when assigning a role?$q$,
     $a$Each role has one fixed scope. When you pick the role, the list fills in by itself and turns grey.$a$, 'en', 190),
    ('ADMIN_FAQ_AUTO_ACCESS', 'ADMIN', 'ADMIN_USER_VIEW',
     $q$A person has access that is not in their Role Assignments. Where does it come from?$q$,
     $a$Look at the Auto-Granted Access (§63) card on their details page. It comes from a seat on a governance body, such as President or Secretary. It ends by itself when the seat ends. You cannot take it away by hand.$a$, 'en', 200)
ON CONFLICT (faq_code, language_code) DO NOTHING;
