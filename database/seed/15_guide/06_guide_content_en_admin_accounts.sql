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
     $t$Everything about one login account, its roles, and the buttons on it.$t$,
     'ADMIN_USER_VIEW', 'en', 141),
    ('ADMIN_ACCOUNT_STATUS', 'ADMIN', 'People', 'Activating, locking, deleting or reactivating an account',
     $t$Control whether a person can sign in.$t$,
     'ADMIN_USER_MANAGE', 'en', 142),
    ('ADMIN_RESET_PASSWORD', 'ADMIN', 'People', 'Resetting a password',
     $t$Give a person a new password.$t$,
     'ADMIN_USER_MANAGE', 'en', 143),
    ('ADMIN_CREATE_ACCOUNT', 'ADMIN', 'People', 'Creating a login for a member who has none',
     $t$For a Sangha Sevi who has an ID but cannot sign in yet.$t$,
     'ADMIN_USER_MANAGE', 'en', 144),
    ('ADMIN_ASSIGN_ROLE', 'ADMIN', 'People', 'Giving or taking away a role',
     $t$Assign a role to an account, and revoke one.$t$,
     'ADMIN_ROLE_MANAGE', 'en', 145)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    ('ADMIN_USER_DETAIL', 1, $s$In User Accounts, press a person's row. The page opens with "← Back to list" at the top left. Press it to return to the list.$s$, 'admin-user-detail-1.png', 'The account details page'),
    ('ADMIN_USER_DETAIL', 2, $s$Account Details lists Person ID, Sangha Sevi ID, Name and Sakha Sangha. Then the Local Sakha No. (labelled "Local Sakha No. (Darshak)" for a Darshaka) and, if the member also attends another Sakha as a Darshak, the Darshak No. with "at" and that Sakha.$s$, NULL, NULL),
    ('ADMIN_USER_DETAIL', 3, $s$The same card shows Status, Force PW Change (Yes or No), Failed Attempts (wrong passwords in a row), Locked Until (the time a temporary lock ends), Last Login, PW Expires (when the password runs out) and Created.$s$, NULL, NULL),
    ('ADMIN_USER_DETAIL', 4, $s$Under the rows, an admin who may manage users sees buttons: Activate (if the account is Locked or Pending Approval), Lock Account (if Active), Reset Password, Profile details and Delete Account. You do not see Activate, Lock Account or Delete Account on your own account.$s$, NULL, NULL),
    ('ADMIN_USER_DETAIL', 5, $s$If the account was deleted (Inactive), a box says "This account has been deleted (INACTIVE). Set a new password to reactivate it." with a New Password box and a Reactivate button. See "Activating, locking, deleting or reactivating an account".$s$, NULL, NULL),
    ('ADMIN_USER_DETAIL', 6, $s$Role Assignments: a table of Role, Scope, Organization, Active (a tick or a cross) and Assigned (the date). Press a heading to sort. It says "No roles assigned." when there are none. An admin who may manage roles also sees the Assign Role button at the top right of the card, and a Revoke button on each active role, or "Your role" on their own. See "Giving or taking away a role".$s$, NULL, NULL),
    ('ADMIN_USER_DETAIL', 7, $s$Auto-Granted Access (§63): shown only when the person has some. It lists access that comes automatically from holding a seat on a governance body, for example President or Secretary. It is not a stored role, it has no Revoke button, and it ends by itself when the person leaves the seat.$s$, NULL, NULL),

    ('ADMIN_ACCOUNT_STATUS', 1, $s$Only an Active account can sign in. A Locked or Inactive account is refused, and a Pending Approval one is told that its registration is waiting for approval.$s$, NULL, NULL),
    ('ADMIN_ACCOUNT_STATUS', 2, $s$To let a Locked or Pending Approval person sign in, press Activate, either on their row in User Accounts or on their details page. A box asks: Activate account for the person? Press Activate. A green message says "Account status changed to ACTIVE."$s$, NULL, NULL),
    ('ADMIN_ACCOUNT_STATUS', 3, $s$To stop an Active person signing in, press Lock (on the row) or Lock Account (on the details page) and confirm. The message says "Account status changed to LOCKED." Activate them again to let them back in.$s$, NULL, NULL),
    ('ADMIN_ACCOUNT_STATUS', 4, $s$You cannot change or delete your own account. A box says "You cannot change your own account status." or "You cannot delete your own account."$s$, NULL, NULL),
    ('ADMIN_ACCOUNT_STATUS', 5, $s$To delete a login, press Delete (on the row) or Delete Account (on the details page). The box says: Delete the login account for the person? This revokes all roles and disables login. The person and their membership are NOT removed. Press Delete in red to confirm. The account becomes Inactive.$s$, NULL, NULL),
    ('ADMIN_ACCOUNT_STATUS', 6, $s$To bring a deleted account back, press its row, then on the details page type a New Password (at least 8 characters) and press Reactivate. If the password is too short, a red message says "Enter a new password (min 8 characters) to reactivate this account." A green message says "Account reactivated." The person is asked to change that password at next sign-in.$s$, NULL, NULL),
    ('ADMIN_ACCOUNT_STATUS', 7, $s$If something cannot be done, a message box or a red message says why.$s$, NULL, NULL),

    ('ADMIN_RESET_PASSWORD', 1, $s$Press Reset PW on the person's row in User Accounts, or Reset Password on their details page. Resetting is allowed on any account that is not deleted, including your own.$s$, NULL, NULL),
    ('ADMIN_RESET_PASSWORD', 2, $s$A window opens, titled Reset Password, with "Resetting password for" the person.$s$, 'admin-reset-password-1.png', 'The Reset Password window'),
    ('ADMIN_RESET_PASSWORD', 3, $s$Type the New Password. It needs at least 8 characters, one capital letter and one number. The eye icon shows what you typed.$s$, NULL, NULL),
    ('ADMIN_RESET_PASSWORD', 4, $s$"Force password change on next login" is ticked at first, so the person must choose their own password when they sign in. Untick it only if you want them to keep the one you typed.$s$, NULL, NULL),
    ('ADMIN_RESET_PASSWORD', 5, $s$Press Reset. The button stays grey until you have typed a password. A green message says "Password reset successfully." and the window closes by itself. A red message tells you if the password is not accepted. Cancel closes the window without changing anything.$s$, NULL, NULL),
    ('ADMIN_RESET_PASSWORD', 6, $s$Tell the person the new password in person or by phone, never in an open message.$s$, NULL, NULL),

    ('ADMIN_CREATE_ACCOUNT', 1, $s$A Sangha Sevi can have an ID but no login, for example one recorded from a paper register. To give them a login, press "+ Create Account" at the top right of User Accounts.$s$, NULL, NULL),
    ('ADMIN_CREATE_ACCOUNT', 2, $s$A window opens, titled Create Account: "Pick a Sangha Sevi who has an SS ID but no login yet." Type an SS ID or a name in the search box and press Search. Each result shows the SS ID, name and Sakha. A tag "Restore" marks a person whose old account was deactivated.$s$, 'admin-create-account-1.png', 'The Create Account window'),
    ('ADMIN_CREATE_ACCOUNT', 3, $s$If nobody matches, it says "No Sangha Sevis without a usable login match this search."$s$, NULL, NULL),
    ('ADMIN_CREATE_ACCOUNT', 4, $s$Press the person. The window now says "For" their SS ID and name. Type the Initial Password (at least 8 characters, one capital letter, one number).$s$, NULL, NULL),
    ('ADMIN_CREATE_ACCOUNT', 5, $s$"Force password change on first login" is ticked at first, so they choose their own password when they sign in.$s$, NULL, NULL),
    ('ADMIN_CREATE_ACCOUNT', 6, $s$For a "Restore" person, a note says "This person's account was deactivated. Submitting will restore it in place with the password below, not create a second account." The window is then titled Restore Access.$s$, NULL, NULL),
    ('ADMIN_CREATE_ACCOUNT', 7, $s$Press Create Account (or Restore Access). The button stays grey until a password is typed. A green message says "Account created for" or "Access restored for" the SS ID, and the list refreshes. Back returns to the list of people; Cancel closes the window.$s$, NULL, NULL),

    ('ADMIN_ASSIGN_ROLE', 1, $s$A role says what a person may do, and its scope says where. To give a role, open the person's details page and press Assign Role at the top right of the Role Assignments card. Only admins who may manage roles see this button.$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 2, $s$A window opens, titled Assign Role: "Assigning role to" the person (with their Sakha).$s$, 'admin-assign-role-1.png', 'The Assign Role window'),
    ('ADMIN_ASSIGN_ROLE', 3, $s$Choose a Role from the list "Select a role...". A role the person already holds is not offered again, unless the same role can still be given for another organization.$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 4, $s$Scope Level fills itself in from the role and is greyed out: each role has one fixed scope, which you cannot change.$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 5, $s$If the role belongs to an organization (for example a Sakha admin), an Organization list appears. Choose it. For a Sakha role, a "Suggested: Member's Sakha" button offers the member's own Sakha.$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 6, $s$"Current roles" lists what the person already holds.$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 7, $s$Press Assign. The button stays grey until a role (and an organization, if one is needed) is chosen. A green message says "Role assigned successfully." and the window closes. Cancel closes it without changing anything.$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 8, $s$To take a role away, press Revoke on its row in the Role Assignments table and confirm "Revoke this role assignment?" A green message says "Role revoked."$s$, NULL, NULL),
    ('ADMIN_ASSIGN_ROLE', 9, $s$You cannot revoke your own role: the row shows "Your role", and a box says "You cannot revoke your own role — this would remove your own access."$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_CANNOT_SIGN_IN', 'ADMIN', 'ADMIN_USER_VIEW',
     $q$A member says they cannot sign in. What do I check?$q$,
     $a$Open their account in User Accounts and look at Status. Only Active can sign in. Pending Approval means their registration is not approved yet. Locked and Inactive are refused. Also look at Failed Attempts and Locked Until: several wrong passwords in a row lock the account for a short time. If needed, press Reset Password.$a$, 'en', 170),
    ('ADMIN_FAQ_DELETE_ACCOUNT_EFFECT', 'ADMIN', 'ADMIN_USER_MANAGE',
     $q$What does Delete do to a member?$q$,
     $a$It deletes only the login. All roles are revoked and sign-in stops. The person and their membership stay, and you can reactivate the account later by setting a new password.$a$, 'en', 180),
    ('ADMIN_FAQ_ROLE_SCOPE_FIXED', 'ADMIN', 'ADMIN_ROLE_MANAGE',
     $q$Why can I not change the Scope Level when assigning a role?$q$,
     $a$Each role has one fixed scope, so the list is filled in and greyed out when you choose the role.$a$, 'en', 190),
    ('ADMIN_FAQ_AUTO_ACCESS', 'ADMIN', 'ADMIN_USER_VIEW',
     $q$A person has access that is not in their Role Assignments. Where does it come from?$q$,
     $a$Look at the Auto-Granted Access (§63) card on their details page. It comes from a seat on a governance body, such as President or Secretary, and ends by itself when the seat ends. It cannot be revoked by hand.$a$, 'en', 200)
ON CONFLICT (faq_code, language_code) DO NOTHING;
