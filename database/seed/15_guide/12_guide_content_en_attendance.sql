-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Attendance (admin and member sides)
-- File: 12_guide_content_en_attendance.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read from frontend/admin.html (tabs attPujas, attReviews, attWatchList),
-- frontend/dashboard.html (tabs attendance and attendanceRegister), frontend/assets/js/admin.js, dashboard.js,
-- attendance-register.js and api/routers/attendance.py on 2026-12-05.
-- Who sees what in the app: ATTENDANCE_VIEW or ATTENDANCE_MANAGE shows the three admin screens; ATTENDANCE_MANAGE shows
-- "+ New Weekly Sangha Puja", "Mark Attendance" and the member's Attendance Register tab. The review and exception actions
-- are decided by the live Secretary or President seat of the member's Sakha (the NSS ERP Administrator may also act).
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('ADMIN_ATT_PUJAS_TOUR', 'ADMIN', 'Attendance', 'Weekly Sangha Puja section by section',
     $t$A walk through the whole Weekly Sangha Puja page. You see the list of pujas, the marking page and the exception form.$t$,
     'ATTENDANCE_VIEW', 'en', 700),
    ('ADMIN_ATT_CREATE_PUJA', 'ADMIN', 'Attendance', 'Creating a Weekly Sangha Puja',
     $t$Add the puja of one Sakha for one day. Then you can mark who came.$t$,
     'ATTENDANCE_MANAGE', 'en', 701),
    ('ADMIN_ATT_MARK', 'ADMIN', 'Attendance', 'Marking attendance in the register',
     $t$Mark each member Present, Absent or Excused. Add visitors. Then save.$t$,
     'ATTENDANCE_MANAGE', 'en', 702),
    ('ADMIN_ATT_CONFLICTS', 'ADMIN', 'Attendance', 'When someone else has already marked a member',
     $t$Two people can mark the same puja. This shows what each question means and what to answer.$t$,
     'ATTENDANCE_MANAGE', 'en', 703),
    ('ADMIN_ATT_EXCEPTION', 'ADMIN', 'Attendance', 'Approving an attendance exception',
     $t$Write down that a member may stay away for a while. The reason can be illness or a trip.$t$,
     'ATTENDANCE_VIEW', 'en', 704),
    ('ADMIN_ATT_REVIEWS_TOUR', 'ADMIN', 'Attendance', 'Attendance Reviews section by section',
     $t$A walk through the whole Attendance Reviews page.$t$,
     'ATTENDANCE_VIEW', 'en', 710),
    ('ADMIN_ATT_REVIEW_ACTIONS', 'ADMIN', 'Attendance', 'Acting on an Attendance Review',
     $t$A member missed three pujas in a row. Here you close, defer, revisit, escalate or reopen the review.$t$,
     'ATTENDANCE_VIEW', 'en', 711),
    ('ADMIN_ATT_WATCH_TOUR', 'ADMIN', 'Attendance', 'Watch List & Stats section by section',
     $t$A walk through the whole Watch List & Stats page. You see members who may need help. You also see attendance percentages for each Sakha and each member.$t$,
     'ATTENDANCE_VIEW', 'en', 720),
    ('MEMBER_ATT_TOUR', 'MEMBER', 'Attendance', 'Attendance section by section',
     $t$Your own puja attendance, your percentage and your history.$t$,
     NULL, 'en', 1220),
    ('MEMBER_ATT_REGISTER_TOUR', 'MEMBER', 'Attendance', 'Attendance Register section by section',
     $t$This is for a person who marks attendance. It walks through the whole Attendance Register page.$t$,
     NULL, 'en', 1221),
    ('MEMBER_ATT_REG_CREATE', 'MEMBER', 'Attendance', 'Adding a puja in the Attendance Register',
     $t$Add your Sakha's puja for one day. Then start marking at once.$t$,
     NULL, 'en', 1222),
    ('MEMBER_ATT_REG_MARK', 'MEMBER', 'Attendance', 'Marking attendance in the Attendance Register',
     $t$Mark each member Present, Absent or Excused. Add visitors. Then save.$t$,
     NULL, 'en', 1223),
    ('MEMBER_ATT_REG_CONFLICTS', 'MEMBER', 'Attendance', 'When someone else has already marked a member',
     $t$Two people can mark the same puja. This shows what each question means and what to answer.$t$,
     NULL, 'en', 1224)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== ADMIN: Weekly Sangha Puja tour =====
    ('ADMIN_ATT_PUJAS_TOUR', 1, $s$Press Weekly Sangha Puja in the Attendance group of the left menu. You see this page if your role lets you view attendance. The page has three cards. The first is Weekly Sangha Puja, the list of pujas. The second is the marking register. It opens only after you press Mark Attendance on a puja. The third is Approve an Attendance Exception.$s$, 'admin-screen-attPujas.png', 'The Weekly Sangha Puja screen'),
    ('ADMIN_ATT_PUJAS_TOUR', 2, $s$Look at the top right of the Weekly Sangha Puja card. If you look after only one Sakha, its name shows as a tag. A Sakha is a local branch. Otherwise a list shows "All Sakhas (in scope)" and the Sakhas you may see. Pick one to see only its pujas.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 3, $s$Next to it is the button "+ New Weekly Sangha Puja". Only an administrator who may mark attendance sees it. After you press it, the button reads Cancel. Read "Creating a Weekly Sangha Puja" for the steps.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 4, $s$A form opens. It has Sakha, Puja Date and Remarks. It also has the button Create Weekly Sangha Puja. If the puja cannot be made, a red message shows above the fields.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 5, $s$The table lists the pujas. The newest is first. It shows up to 50. The columns are Sakha, Puja Date, Status, Marked, Present, Absent and Excused. Status says SCHEDULED while the date is today or later. It says CONDUCTED once the date has passed. Marked is how many members have a mark. The last column holds the button Mark Attendance. Only an administrator who may mark attendance sees it.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 6, $s$If there is nothing to show, the card says "No Weekly Sangha Puja events yet." If the list cannot open, a red message says "Failed to load Weekly Sangha Puja events."$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 7, $s$Press Mark Attendance. A second card opens below. Its title is "Weekly Sangha Puja — " and then the Sakha and the date. The button Done is at its top right. Done closes the register. Read "Marking attendance in the register" for the steps.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 8, $s$At the top of the register you see five things. Four are numbers: Present, Absent, Excused and Total. On the right is the attendance percentage with a bar, for example "80% attendance". A dash shows when no percentage can be worked out.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 9, $s$Under the numbers is a line such as "12 of 40 marked" with a bar. Next to it you may see "3 unsaved". These are changes you made and did not save yet. You may also see a short green note after saving. You may see "Reconnecting…" when the page cannot reach the server for a moment.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 10, $s$Below are five filter tags: All, Not marked, Present, Absent and Excused. Each has a number in brackets. Press one to show only those members. Further right, after "Mark all shown:", are three buttons: P, A and E. They set every member now shown to Present, Absent or Excused.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 11, $s$The search box says "Add a member — search name, Sangha Sevi ID, or local Sakha number…". Use it to add a member who is not on the list. An example is a visitor from another Sakha. The × button clears the box. Each result shows the name, the Sangha Sevi ID and the Local Sakha number. Each result also has a "+ Add" button.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 12, $s$The member table has the columns Sangha Sevi ID, Local Sakha No., Name and Status. Status holds three buttons: P for Present, A for Absent and E for Excused. Under each name is a small grey line. It tells who marked the member last and when. Or it says "Not marked". Or it says "Unsaved change".$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 13, $s$Visitors from other Sakhas show in a separate blue block. Its heading is "Darshak (Visitors)" with a count. The columns are Sangha Sevi ID, Name, Home Sakha and Status (P, A, E).$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 14, $s$The Save button is at the bottom right. It is grey until you change something. After a change it reads "Save 1 change" or "Save 5 changes". While it works it reads "Saving…".$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 15, $s$Sometimes the Sakha has no members who can attend. Then the register says "No active members found for this Sakha." If the members cannot open, a red message says "Failed to load this Sakha's member roster."$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 16, $s$The last card is Approve an Attendance Exception. It has the button "+ New Exception". The button reads Cancel once the form is open. The fields are Member, Exception Type, From Date, To Date (optional) and Remarks. The button is Approve Exception. A grey line says: "Only the Sakha's Secretary or President may approve — an NSS admin may also act (global oversight)." Read "Approving an attendance exception" for the steps.$s$, NULL, NULL),

    -- ===== ADMIN: create a puja =====
    ('ADMIN_ATT_CREATE_PUJA', 1, $s$A Weekly Sangha Puja is the puja of one Sakha on one date. A Sakha can have only one on a date. Make it first. Then you can mark attendance. Only an administrator who may mark attendance sees the button below.$s$, NULL, NULL),
    ('ADMIN_ATT_CREATE_PUJA', 2, $s$Open Weekly Sangha Puja. Press "+ New Weekly Sangha Puja" at the top right of the card. A form opens. The button now reads Cancel. Press Cancel to close the form without saving.$s$, 'admin-att-new-puja-1.png', 'The new Weekly Sangha Puja form'),
    ('ADMIN_ATT_CREATE_PUJA', 3, $s$Pick the Sakha from the list "Select a Sakha…". If you look after only one Sakha, it is filled in for you. It shows as plain text.$s$, NULL, NULL),
    ('ADMIN_ATT_CREATE_PUJA', 4, $s$Pick the Puja Date. You can also type Remarks. Remarks are optional.$s$, NULL, NULL),
    ('ADMIN_ATT_CREATE_PUJA', 5, $s$Press Create Weekly Sangha Puja. The button stays grey until you pick a Sakha and a date. For a moment it reads "Saving…". Then the form closes. The puja shows in the list.$s$, NULL, NULL),
    ('ADMIN_ATT_CREATE_PUJA', 6, $s$Sometimes the puja cannot be made. A red message shows above the fields. "A Weekly Sangha Puja event already exists for this Sakha on this date." means it was made before. Look for it in the list. "You can only create a Weekly Sangha Puja event within your admin scope." means this Sakha is not one of yours.$s$, NULL, NULL),

    -- ===== ADMIN: mark attendance =====
    ('ADMIN_ATT_MARK', 1, $s$Find the puja in the Weekly Sangha Puja list. Press Mark Attendance on it. You cannot mark before the puja date. If the puja is on a later day, saving is refused. The message is "Attendance cannot be marked before the puja date (the event is still SCHEDULED)."$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 2, $s$The register opens below the list. It shows every member of the Sakha who can attend. A member whose Membership Status is Suspended, Expelled or Deceased is not listed. Each member starts as Not marked. Or the member shows the mark already saved for this puja.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 3, $s$For each member press P for Present, A for Absent or E for Excused. The button you press gets a colour. Pressing the same button again does not remove the mark. To change a mark, press another button.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 4, $s$To mark many members at once, use "Mark all shown:" with P, A or E. It changes only the members you see now. To change only some, first press a filter tag such as Not marked. Then press P, A or E. A quick way is to mark everyone Present first. Then fix the few who were absent.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 5, $s$To add someone who is not on the list, use the search box. An example is a visitor from another Sakha. Type at least two letters of the name, the Sangha Sevi ID or the local Sakha number. While you type, it says "Searching…". With one letter it says "Keep typing — at least 2 characters." If nobody matches, or everybody who matches is on the list already, it says "No one found, or everyone matching is already listed below."$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 6, $s$Press the person in the results, or press its "+ Add" button. The person joins the list. A person from another Sakha joins the block "Darshak (Visitors)". The result showed "· Darshak from" and their home Sakha. Mark them with P, A or E like everyone else.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 7, $s$Watch the numbers at the top. The percentage is the number Present divided by everyone on the list except those marked Excused. Members not marked yet stay in the list. So the percentage goes up as you mark people Present. Members marked Excused are left out. So an excused absence does not lower it.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 8, $s$Nothing is saved until you press Save. A banner shows how many changes are waiting, for example "3 unsaved". Only the members you changed are saved. A member you did not touch is not saved. Say you set a member back to the mark already on file. That is no longer counted as a change.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 9, $s$Press Save. It reads, for example, "Save 3 changes". A green note says "Saved 3 changes." or "Saved 1 change." The register stays open. You can keep marking. The numbers in the puja list above are updated.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 10, $s$Sometimes you answer "Keep theirs" to every question. Then the note says "No changes were saved."$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 11, $s$The register updates itself. Another person may mark the same puja. Their marks show on your screen in a few seconds. The row flashes for a moment. When nobody is busy, the page asks less often. It does not ask while the page is hidden or another tab is open. If it cannot reach the server, it shows "Reconnecting…" and tries again.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 12, $s$A save can be refused. A red message above the register tells you why. "These members cannot be marked: " is followed by Sangha Sevi IDs with Suspended or Expelled. It means those members may not attend Sangha Puja. Nothing was saved. "You can only mark attendance for this Sakha within your admin scope." means this Sakha is not one of yours. "Failed to save attendance." means the save did not reach the server. Press Save again.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 13, $s$Say a member is marked Excused. You change the mark to Present or Absent. That takes away an approval. So it needs the Secretary or the President of the member's Sakha. For anyone else the save is refused. The message is "Only the Sakha's Secretary or President may approve or revoke an Excused Absence."$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 14, $s$When you finish, press Save first. Then press Done at the top right of the register. Done closes the register. It does not ask about changes you did not save.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 15, $s$Sometimes a member is marked Absent and has now missed three pujas in a row. Then an Attendance Review opens for that member by itself. Read "Attendance Reviews section by section". Absences inside an approved exception do not count towards the three.$s$, NULL, NULL),

    -- ===== ADMIN: conflicts =====
    ('ADMIN_ATT_CONFLICTS', 1, $s$Many people can mark the same puja at the same time. The page asks you before it changes a mark that someone else made. This way you never wipe out another person's work without knowing.$s$, NULL, NULL),
    ('ADMIN_ATT_CONFLICTS', 2, $s$Question 1 comes when you press P, A or E on a member. Another person already marked this member with a different mark. A box opens. Its title is "Marked by someone else". It says, for example, "Marked Present by Asha Devi at 10:32 — change it?" Press "Change it" to change the mark on your screen. Press "Keep their mark" to leave it. Your own earlier marks never cause a question.$s$, NULL, NULL),
    ('ADMIN_ATT_CONFLICTS', 3, $s$Question 2 comes when you use "Mark all shown:" and someone else marked some of the members shown. The box has the same title, "Marked by someone else". It says, for example, "2 members were marked by someone else. Change those marks to Present too?" ("1 member was marked by someone else. Change that mark to Present too?"). Press "Change all 2" (or "Change it") to change them too. Press "Skip them" to change everyone else and leave those. Members nobody else marked are changed either way.$s$, NULL, NULL),
    ('ADMIN_ATT_CONFLICTS', 4, $s$Question 3 comes when you press Save. Someone else changed a member after you last saw that member. A box opens. Its title is "Changed by someone else". It says "Someone else changed this member since you last saw them" (or "these members"). It lists each one, for example "Asha Devi (SS12): marked Present by Ravi at 10:32 — you chose Absent". Then it asks "Overwrite with your choice, or keep theirs?"$s$, NULL, NULL),
    ('ADMIN_ATT_CONFLICTS', 5, $s$Press "Overwrite these" to save your choice for those members. Press "Keep theirs" to drop your change for them. Your other changes are saved either way.$s$, NULL, NULL),
    ('ADMIN_ATT_CONFLICTS', 6, $s$You may have changed a row. Then someone else changes it to something different. That row turns shaded. It shows a line such as "Asha Devi marked Present at 10:32" (or "removed the mark"). When you press Save, Question 3 comes.$s$, NULL, NULL),
    ('ADMIN_ATT_CONFLICTS', 7, $s$The same person may change the same mark again. Then the page does not ask. Only a mark made by a different person is guarded this way.$s$, NULL, NULL),

    -- ===== ADMIN: exception =====
    ('ADMIN_ATT_EXCEPTION', 1, $s$An attendance exception says a member is excused for a time. An Absent mark inside the dates of an approved exception is not a normal absence. It does not count towards three absences in a row. It does not show on the Watch List.$s$, NULL, NULL),
    ('ADMIN_ATT_EXCEPTION', 2, $s$Open Weekly Sangha Puja. Go to the last card, Approve an Attendance Exception. Press "+ New Exception". Anyone who can view attendance sees this form. Only the Secretary or the President of the member's Sakha can approve. The NSS ERP Administrator can also approve.$s$, NULL, NULL),
    ('ADMIN_ATT_EXCEPTION', 3, $s$In Member, type at least two letters of the member's name or Sangha Sevi ID. A list of people shows under the box. Press the right person. The box then shows the name and the Sangha Sevi ID in brackets. If you type in the box again, the choice is cleared. Then pick again.$s$, NULL, NULL),
    ('ADMIN_ATT_EXCEPTION', 4, $s$Pick the Exception Type: Medical, Travel, Family Emergency or Other. Medical is picked at the start.$s$, NULL, NULL),
    ('ADMIN_ATT_EXCEPTION', 5, $s$Pick the From Date. Pick a To Date if the exception ends on a day. If you leave To Date (optional) empty, the exception has no end date. You can type Remarks.$s$, NULL, NULL),
    ('ADMIN_ATT_EXCEPTION', 6, $s$Press Approve Exception. The button stays grey until you pick a member and a From Date. When it works, the form closes and empties. No green message shows.$s$, NULL, NULL),
    ('ADMIN_ATT_EXCEPTION', 7, $s$Sometimes it fails. A red message shows above the fields. "Only the Sakha's Secretary or President may approve an attendance exception." means you do not hold that seat in the member's Sakha. "Member not found." means the member could not be found. "Only a seated Secretary/President (with their own Sangha Sevi ID) may approve an exception." means your login has no Sangha Sevi ID of its own.$s$, NULL, NULL),

    -- ===== ADMIN: reviews tour =====
    ('ADMIN_ATT_REVIEWS_TOUR', 1, $s$Press Attendance Reviews in the Attendance group of the left menu. A review opens by itself for a member marked Absent at three Weekly Sangha Pujas in a row. It does not open if that member already has a review that is not Closed. The page is one card. Its title is Attendance Reviews.$s$, 'admin-screen-attReviews.png', 'The Attendance Reviews screen'),
    ('ADMIN_ATT_REVIEWS_TOUR', 2, $s$At the top right of the card is a list of statuses. It has All statuses, Open, Deferred, Closed, Escalated to President and Escalated to Parichalak. Pick one to see only reviews with that status. The table changes as soon as you pick.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEWS_TOUR', 3, $s$The table has these columns. Member shows the name and the Sangha Sevi ID in brackets. Sakha is the member's home Sakha. Trigger Date is the date of the puja that made the third absence. Status is a coloured tag with the status name. Assigned To is the office the review waits for. A new review shows SECRETARY. The last column is Actions.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEWS_TOUR', 4, $s$Actions holds the buttons that fit the status. They are Close, Defer, Revisit, Escalate to President, Escalate to Parichalak and Reopen. Everyone who can view attendance sees them. Only the right office-holder can use them. Read "Acting on an Attendance Review".$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEWS_TOUR', 5, $s$A red message in the Actions column tells you why an action was refused. The buttons turn grey while an action is running.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEWS_TOUR', 6, $s$If no review fits the filter, the card says "No Attendance Reviews match this filter." If the list cannot open, a red message says "Failed to load Attendance Reviews."$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEWS_TOUR', 7, $s$Under the table is a grey note. It says: "Only the member's Sakha Secretary or President may act (NSS admin retains global oversight). A 403 here means you are not the currently-seated office-holder for this Sakha."$s$, NULL, NULL),

    -- ===== ADMIN: review actions =====
    ('ADMIN_ATT_REVIEW_ACTIONS', 1, $s$Only some people may act. They are the Secretary or the President of the member's own Sakha. The seat holder is the one shown in Governance today. An admin role does not give this right. An empty seat gives this right to nobody. The NSS ERP Administrator may act on any review.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 2, $s$A review that is Open can be closed, deferred or escalated. Press Close when the matter is settled (Secretary or President). Press Defer to put it aside for now (Secretary or President). Press Escalate to President to pass it up (Secretary or President).$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 3, $s$A review that is Deferred has one button, Revisit. It makes the review Open again (Secretary or President).$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 4, $s$A review that is Escalated to President has two buttons: Close and Escalate to Parichalak. Only the President may press them.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 5, $s$A review that is Closed has one button, Reopen. Only the President may use it. A Secretary cannot reopen a review.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 6, $s$A review that is Escalated to Parichalak has no buttons.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 7, $s$No box asks you to confirm. There is no place to type remarks. Press the button once. The list loads again. The Status tag changes. If you filtered the list by status, the review may leave the list. That happens because it no longer fits the filter.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 8, $s$Maybe you are not the right office-holder. Then a red message shows in the Actions column of that row. It reads "Only the Sakha's Secretary or President may" and then what you tried: "close this review", "defer this review", "revisit this review", "escalate this review to the President". Some actions are for the President alone. For those it reads "Only the Sakha's President may" and then "close this review" (when the review is Escalated to President), "escalate this review to the Parichalak" or "reopen this review".$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 9, $s$Someone else may have changed the review already. Then the message says "Cannot" and the action. After that come "a review in" and the status in capital letters. An example is "Cannot defer a review in CLOSED status." Load the page again to see the status now.$s$, NULL, NULL),

    -- ===== ADMIN: watch list tour =====
    ('ADMIN_ATT_WATCH_TOUR', 1, $s$Press Watch List & Stats in the Attendance group of the left menu. The page has three cards: Consecutive-Absence Watch List, Attendance Percentage — by Sakha and Attendance Percentage — by Member.$s$, 'admin-screen-attWatchList.png', 'The Watch List & Stats screen'),
    ('ADMIN_ATT_WATCH_TOUR', 2, $s$Consecutive-Absence Watch List shows members who missed their last two Weekly Sangha Pujas in a row. You see only members inside your reach. The newest is first. The columns are Member (name and Sangha Sevi ID in brackets), Sakha, Consecutive Absences and Last Puja. Consecutive Absences is a tag with a number. The number is always 2 here. Last Puja is the date of the latest of those absences.$s$, NULL, NULL),
    ('ADMIN_ATT_WATCH_TOUR', 3, $s$An absence inside an approved exception is not counted. A member who already has an Attendance Review that is not Closed is not listed here. The review follows that member instead. If nobody qualifies, the card says "No members currently on the watch list." If it cannot open, a red message says "Failed to load the Attendance watch list."$s$, NULL, NULL),
    ('ADMIN_ATT_WATCH_TOUR', 4, $s$Attendance Percentage — by Sakha: if you look after one Sakha, its name shows as a tag. Otherwise pick a Sakha from "Select a Sakha…". Five numbers show. Attendance is the percentage, or a dash. Puja Events is how many pujas have marks. The others are Present, Absent and Excused.$s$, NULL, NULL),
    ('ADMIN_ATT_WATCH_TOUR', 5, $s$This percentage is the number Present divided by Present plus Absent. It shows one number after the dot. Excused marks are left out. The register on the Weekly Sangha Puja page counts in another way. Read "Marking attendance in the register".$s$, NULL, NULL),
    ('ADMIN_ATT_WATCH_TOUR', 6, $s$Attendance Percentage — by Member: type at least two letters of a name or Sangha Sevi ID in the box "Search name or Sangha Sevi ID…". Press the person in the list. Five numbers show: Attendance, Present, Absent, Excused and Current Streak. Current Streak is the absences in a row up to today. Absences inside an approved exception are not counted.$s$, NULL, NULL),
    ('ADMIN_ATT_WATCH_TOUR', 7, $s$A red message shows if the numbers cannot be shown. Examples are "You can only view this Sakha's attendance statistics within your admin scope." and "Failed to load attendance statistics." and "Failed to load member attendance statistics."$s$, NULL, NULL),

    -- ===== MEMBER: own attendance tour =====
    ('MEMBER_ATT_TOUR', 1, $s$Press Attendance in the left menu. This page shows your own puja attendance. Every member has it. It has two cards: My Attendance and Puja History. Some members belong to a family group with other members. They get a third card, My Family's Attendance, after those two.$s$, 'member-screen-attendance.png', 'The Attendance screen'),
    ('MEMBER_ATT_TOUR', 2, $s$You may not hold an active Sangha Sevi membership yet. Then the page says "Attendance Records" and "Attendance history is available once you hold an active Sangha Sevi membership."$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 3, $s$My Attendance has the line "Your Weekly Sangha Puja attendance history." It shows five boxes. Attendance is your percentage. A dash shows when you have no marks yet. The next three are Present, Absent and Excused. The last is Current streak, with the words "consecutive absences". A bar under the boxes shows the percentage.$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 4, $s$Your percentage is the times you were Present divided by the times you were Present plus Absent. It shows one number after the dot. Times you were Excused are left out. Current streak is how many pujas in a row you were absent, counting back from the latest. An absence inside an exception approved for you is not counted.$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 5, $s$Puja History has the count "N recorded". It is a table of every puja where you were marked. The columns are Puja Date, Status, Sakha Attended and Darshak. Status says Present, Absent or Excused Absence. The tag "Darshak" shows when you went to a Sakha that is not your home Sakha.$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 6, $s$Before anyone marks you, the card says "No attendance recorded yet. Your Puja attendance will appear here once it is marked." The history shows up to 200 pujas.$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 7, $s$Sometimes something cannot open. Then a red message says "Failed to load your attendance history." or "Failed to load your attendance statistics."$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 8, $s$You cannot change your own attendance. If a mark looks wrong, tell the person who marks attendance in your Sakha.$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 9, $s$My Family's Attendance has the line "Weekly Sangha Puja attendance of the other members of your family group who hold a Sangha Sevi ID." It lists each of those people. You see the name and Sangha Sevi ID, and the percentage. You see the "Present", "Absent" and "Excused" counts, and a bar. You also see small tags with the date and status of their latest pujas. The newest is first. It shows up to eight. A person with no marks yet shows "No attendance recorded yet." You can only read this card. It does not show when you have no such family members. It never shows notes written by the person who marks attendance. If it cannot open, a red message says "Failed to load your family's attendance."$s$, 'member-attendance-family-1.png', 'The My Family''s Attendance card (invented sample figures)'),

    -- ===== MEMBER: register tour =====
    ('MEMBER_ATT_REGISTER_TOUR', 1, $s$Attendance Register shows in the left menu only if you were given the task of marking attendance. The heading is "Attendance Register". The line below is "Record Weekly Sangha Puja attendance for your Sakha." A Sakha is a local branch. You need no other administrator access.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 2, $s$Maybe no Sakha can be found for you. Then a red message says "No Sakha found for your Attendance Register access — contact an administrator."$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 3, $s$You may mark for only one Sakha. Then its name shows as a line of text. You may mark for several. Then a list called Sakha shows "Select a Sakha…" and the Sakhas. Pick one.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 4, $s$The card Weekly Sangha Puja lists the pujas of that Sakha. The newest is first. The button at the top right is "+ New Puja". It reads Cancel once the form is open. The columns are Puja Date, Status, Marked, Present, Absent and Excused. Status says SCHEDULED while the date is today or later. It says CONDUCTED once the date has passed. The last column holds the button Mark Attendance. It reads Edit Attendance once someone has marked at least one member.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 5, $s$If there is no puja yet, the card says "No Weekly Sangha Puja recorded yet — use “+ New Puja” to add one." If the list cannot open, a red message says "Failed to load Weekly Sangha Puja events."$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 6, $s$"+ New Puja" opens a form. It has Puja date, Remarks (optional) and the button "Create & Mark". For a moment the button reads "Creating…". Read "Adding a puja in the Attendance Register".$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 7, $s$Press Mark Attendance or Edit Attendance. The marking register takes the place of the list. Its title is "Weekly Sangha Puja — " and the date. The button Done is at its top right. Done closes the register and brings the list back.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 8, $s$At the top of the register you see Present, Absent, Excused and Total. On the right is the attendance percentage with a bar. A dash shows when it cannot be worked out. Below is a line such as "12 of 40 marked" with a bar. When they apply, you also see "3 unsaved", a green note after saving, and "Reconnecting…".$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 9, $s$Then come five filter tags: All, Not marked, Present, Absent and Excused. Each has a number. After "Mark all shown:" are the buttons P, A and E. They set every member now shown to Present, Absent or Excused.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 10, $s$The search box says "Add a member — search name, Sangha Sevi ID, or local Sakha number…". It adds someone who is not on the list. An example is a visitor from another Sakha. The × button clears the box.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 11, $s$The member table has the columns Sangha Sevi ID, Local Sakha No., Name and Status. Status holds the buttons P for Present, A for Absent and E for Excused. Under each name is a small grey line. It tells who marked the member last and when. Or it says "Not marked". Or it says "Unsaved change".$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 12, $s$Visitors from other Sakhas show in a block. Its heading is "Darshak (Visitors)" with a count. The columns are Sangha Sevi ID, Name, Home Sakha and Status (P, A, E).$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 13, $s$The Save button is at the bottom right. It is grey until you change something. Then it reads "Save 1 change" or "Save 5 changes". While it works it reads "Saving…".$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 14, $s$Sometimes the Sakha has no members who can attend. Then the register says "No active members found for this Sakha." If the members cannot open, a red message says "Failed to load this Sakha's member roster."$s$, NULL, NULL),

    -- ===== MEMBER: create puja =====
    ('MEMBER_ATT_REG_CREATE', 1, $s$A Weekly Sangha Puja is the puja of one Sakha on one date. Make it first. Then you can mark attendance. A Sakha can have only one on a date.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CREATE', 2, $s$Open Attendance Register. If you have several Sakhas, pick the Sakha. Press "+ New Puja". A form opens. The button now reads Cancel. Press Cancel to close the form without saving.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CREATE', 3, $s$Pick the Puja date. You can also type Remarks. Remarks are optional.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CREATE', 4, $s$Press "Create & Mark". The button stays grey until you pick a date. The puja is made and the list updates. Then the marking register for that puja opens at once.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CREATE', 5, $s$Sometimes the puja cannot be made. A red message shows in the form. "A Weekly Sangha Puja event already exists for this Sakha on this date." means it was made before. Find it in the list. Press Mark Attendance or Edit Attendance. "You can only create a Weekly Sangha Puja event within your admin scope." means this Sakha is not one you may mark.$s$, NULL, NULL),

    -- ===== MEMBER: mark attendance =====
    ('MEMBER_ATT_REG_MARK', 1, $s$Find the puja in the list. Press Mark Attendance on it. Press Edit Attendance if some marks exist. You cannot mark before the puja date. If the puja is on a later day, saving is refused. The message is "Attendance cannot be marked before the puja date (the event is still SCHEDULED)."$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 2, $s$The register opens. It shows every member of the Sakha who can attend. A member whose Membership Status is Suspended, Expelled or Deceased is not listed. Each member starts as Not marked. Or the member shows the mark already saved for this puja.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 3, $s$For each member press P for Present, A for Absent or E for Excused. The button you press gets a colour. To change a mark, press another button.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 4, $s$To mark many members at once, use "Mark all shown:" with P, A or E. It changes only the members you see now. To change only some, first press a filter tag such as Not marked. Then press P, A or E. A quick way is to mark everyone Present first. Then fix the few who were absent.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 5, $s$To add someone who is not on the list, use the search box. An example is a visitor from another Sakha. Type at least two letters of the name, the Sangha Sevi ID or the local Sakha number. With one letter it says "Keep typing — at least 2 characters." If nobody matches, or everybody who matches is on the list already, it says "No one found, or everyone matching is already listed below."$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 6, $s$Press the person in the results, or press its "+ Add" button. A person from another Sakha joins the block "Darshak (Visitors)". The result showed "· Darshak from" and their home Sakha. Mark them with P, A or E.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 7, $s$The percentage at the top is the number Present divided by everyone on the list except those marked Excused. Members not marked yet stay in the list. So the percentage goes up as you mark people Present.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 8, $s$Nothing is saved until you press Save. A banner shows how many changes wait, for example "3 unsaved". Only the members you changed are saved.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 9, $s$Press Save. It reads, for example, "Save 3 changes". A green note says "Saved 3 changes." or "Saved 1 change." The register stays open. You can keep marking.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 10, $s$Sometimes you answer "Keep theirs" to every question. Then the note says "No changes were saved."$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 11, $s$The register updates itself. Another person may mark the same puja. Their marks show on your screen in a few seconds. The row flashes for a moment. If it cannot reach the server, it shows "Reconnecting…" and tries again.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 12, $s$A save can be refused. A red message above the register tells you why. "These members cannot be marked: " is followed by Sangha Sevi IDs with Suspended or Expelled. It means those members may not attend Sangha Puja. Nothing was saved. "You can only mark attendance for this Sakha within your admin scope." means this Sakha is not one you may mark. "Failed to save attendance." means the save did not reach the server. Press Save again.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 13, $s$Say a member is marked Excused. You change the mark to Present or Absent. That takes away an approval. So it needs the Secretary or the President of the member's Sakha. For anyone else the save is refused. The message is "Only the Sakha's Secretary or President may approve or revoke an Excused Absence."$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 14, $s$When you finish, press Save first. Then press Done at the top right. Done closes the register. It does not ask about changes you did not save.$s$, NULL, NULL),

    -- ===== MEMBER: conflicts =====
    ('MEMBER_ATT_REG_CONFLICTS', 1, $s$Many people can mark the same puja at the same time. The page asks you before it changes a mark that someone else made. This way you never wipe out another person's work without knowing.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CONFLICTS', 2, $s$Question 1 comes when you press P, A or E on a member. Another person already marked this member with a different mark. A box opens. Its title is "Marked by someone else". It says, for example, "Marked Present by Asha Devi at 10:32 — change it?" Press "Change it" to change the mark on your screen. Press "Keep their mark" to leave it. Your own earlier marks never cause a question.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CONFLICTS', 3, $s$Question 2 comes when you use "Mark all shown:" and someone else marked some of the members shown. The box has the same title, "Marked by someone else". It says, for example, "2 members were marked by someone else. Change those marks to Present too?" ("1 member was marked by someone else. Change that mark to Present too?"). Press "Change all 2" (or "Change it") to change them too. Press "Skip them" to change everyone else and leave those.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CONFLICTS', 4, $s$Question 3 comes when you press Save. Someone else changed a member after you last saw that member. A box opens. Its title is "Changed by someone else". It says "Someone else changed this member since you last saw them" (or "these members"). It lists each one, for example "Asha Devi (SS12): marked Present by Ravi at 10:32 — you chose Absent". Then it asks "Overwrite with your choice, or keep theirs?"$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CONFLICTS', 5, $s$Press "Overwrite these" to save your choice for those members. Press "Keep theirs" to drop your change for them. Your other changes are saved either way.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CONFLICTS', 6, $s$You may have changed a row. Then someone else changes it to something different. That row turns shaded. It shows a line such as "Asha Devi marked Present at 10:32" (or "removed the mark"). When you press Save, Question 3 comes.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_ATT_NO_MARK_BUTTON', 'ADMIN', 'ATTENDANCE_VIEW',
     $q$Why do I not see "+ New Weekly Sangha Puja" or "Mark Attendance"?$q$,
     $a$Only an administrator who may mark attendance sees those buttons. Some roles can only view attendance. Those roles see the lists, the Attendance Reviews and the Watch List & Stats. They cannot make a puja or mark anyone.$a$, 'en', 730),
    ('ADMIN_FAQ_ATT_PERCENT', 'ADMIN', 'ATTENDANCE_VIEW',
     $q$Why does the percentage in the register differ from the one in Watch List & Stats?$q$,
     $a$The two pages work it out in different ways. The marking register divides the number Present by everyone on the list except those marked Excused. So members you have not marked yet are counted. Watch List & Stats divides the number Present by Present plus Absent. It looks at all the pujas marked so far. It leaves out Excused marks.$a$, 'en', 731),
    ('ADMIN_FAQ_ATT_REVIEW_REFUSED', 'ADMIN', 'ATTENDANCE_VIEW',
     $q$I pressed Close, Defer or Escalate on a review and a red message refused it. Why?$q$,
     $a$Only the Secretary or the President of the member's own Sakha can act on a review. The seat holder is the one shown in Governance today. Some steps are for the President alone. They are closing a review that is Escalated to President, Escalate to Parichalak, and Reopen. An admin role does not give this right. Look in Governance to see who holds the seats. Ask them to act. The NSS ERP Administrator may act on any review.$a$, 'en', 732),
    ('ADMIN_FAQ_ATT_SOMEONE_ELSE', 'ADMIN', 'ATTENDANCE_MANAGE',
     $q$Why does a box say "Marked by someone else" or "Changed by someone else"?$q$,
     $a$Another person marked the same member for the same puja. The page asks before it replaces their mark. This way nobody's work is lost without being noticed. Choose "Change it" or "Overwrite these" to use your mark. Choose "Keep their mark" or "Keep theirs" to leave theirs. Read "When someone else has already marked a member".$a$, 'en', 733),
    ('ADMIN_FAQ_ATT_NOT_ON_WATCH', 'ADMIN', 'ATTENDANCE_VIEW',
     $q$A member has been absent several times but is not on the Watch List. Why?$q$,
     $a$The Watch List shows members whose last two pujas were both normal absences. An absence inside an approved exception does not count. A member who already has an Attendance Review that is not Closed is also left out. The review follows that member. Look in Attendance Reviews.$a$, 'en', 734),
    ('ADMIN_FAQ_ATT_CANNOT_MARK_MEMBER', 'ADMIN', 'ATTENDANCE_MANAGE',
     $q$A save was refused with "These members cannot be marked". What does it mean?$q$,
     $a$The message names members with Suspended or Expelled in brackets. Their Membership Status does not let them attend Sangha Puja. Nothing was saved. Take them out of your changes. Or ask for their Membership Status to be corrected. Then press Save again.$a$, 'en', 735),
    ('MEMBER_FAQ_ATT_PERCENT', 'MEMBER', NULL,
     $q$How is my attendance percentage worked out?$q$,
     $a$Take the pujas where you were Present. Divide that by the pujas where you were Present or Absent. Pujas where you were marked Excused are left out. You can see the numbers in the boxes on the Attendance page.$a$, 'en', 1230),
    ('MEMBER_FAQ_ATT_NO_REGISTER', 'MEMBER', NULL,
     $q$Why do I not see Attendance Register in my menu?$q$,
     $a$Attendance Register shows only for people given the task of marking attendance for a Sakha. Every member sees Attendance. It shows your own history. Should you be marking attendance? Then ask an administrator to give you that access.$a$, 'en', 1231),
    ('MEMBER_FAQ_ATT_NOT_SHOWN', 'MEMBER', NULL,
     $q$I was at the puja but my Attendance screen shows nothing for it. Why?$q$,
     $a$A puja shows in your Puja History only after someone marks you at it. Until then the page says "No attendance recorded yet. Your Puja attendance will appear here once it is marked." Ask the person who marks attendance in your Sakha. You cannot mark or change your own attendance.$a$, 'en', 1232),
    ('MEMBER_FAQ_ATT_DARSHAK_TAG', 'MEMBER', NULL,
     $q$What does the tag "Darshak" mean in my Puja History?$q$,
     $a$It means you went to a puja at a Sakha that is not your own home Sakha. The column Sakha Attended names the Sakha where you were marked.$a$, 'en', 1233),
    ('MEMBER_FAQ_ATT_SOMEONE_ELSE', 'MEMBER', NULL,
     $q$In the Attendance Register, why does a box say "Marked by someone else"?$q$,
     $a$Another person marked the same member for the same puja. The page asks before it replaces their mark. This way nobody's work is lost without being noticed. Choose "Change it" or "Overwrite these" to use your mark. Choose "Keep their mark" or "Keep theirs" to leave theirs.$a$, 'en', 1234),
    ('MEMBER_FAQ_ATT_FAMILY', 'MEMBER', NULL,
     $q$Can I see my family's attendance? Can I see anyone else's?$q$,
     $a$You can see the attendance of the other members of your own family group who hold a Sangha Sevi ID. It is on your Attendance page, in the card "My Family's Attendance". For each person you see the percentage. You see how many times they were Present, Absent and Excused. You also see the date and status of their latest pujas. Notes written by the person who marks attendance are not shown. You cannot see anyone outside your family group. You cannot see the attendance of a whole Sakha.$a$, 'en', 1235)
ON CONFLICT (faq_code, language_code) DO NOTHING;
