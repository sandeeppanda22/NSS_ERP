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
     $t$Every part of the Weekly Sangha Puja screen: the list of pujas, the marking register and the exception form.$t$,
     'ATTENDANCE_VIEW', 'en', 700),
    ('ADMIN_ATT_CREATE_PUJA', 'ADMIN', 'Attendance', 'Creating a Weekly Sangha Puja',
     $t$Add the puja of one Sakha for one date, so that attendance can be marked for it.$t$,
     'ATTENDANCE_MANAGE', 'en', 701),
    ('ADMIN_ATT_MARK', 'ADMIN', 'Attendance', 'Marking attendance in the register',
     $t$Mark each member Present, Absent or Excused, add visitors, and save.$t$,
     'ATTENDANCE_MANAGE', 'en', 702),
    ('ADMIN_ATT_CONFLICTS', 'ADMIN', 'Attendance', 'When someone else has already marked a member',
     $t$What the questions mean when two people mark the same puja, and what to answer.$t$,
     'ATTENDANCE_MANAGE', 'en', 703),
    ('ADMIN_ATT_EXCEPTION', 'ADMIN', 'Attendance', 'Approving an attendance exception',
     $t$Record that a member may be absent for a period, for example for illness or travel.$t$,
     'ATTENDANCE_VIEW', 'en', 704),
    ('ADMIN_ATT_REVIEWS_TOUR', 'ADMIN', 'Attendance', 'Attendance Reviews section by section',
     $t$Every part of the Attendance Reviews screen.$t$,
     'ATTENDANCE_VIEW', 'en', 710),
    ('ADMIN_ATT_REVIEW_ACTIONS', 'ADMIN', 'Attendance', 'Acting on an Attendance Review',
     $t$Close, defer, revisit, escalate or reopen a review of a member who has been absent three times in a row.$t$,
     'ATTENDANCE_VIEW', 'en', 711),
    ('ADMIN_ATT_WATCH_TOUR', 'ADMIN', 'Attendance', 'Watch List & Stats section by section',
     $t$Every part of the Watch List & Stats screen: members at risk, and attendance percentages by Sakha and by member.$t$,
     'ATTENDANCE_VIEW', 'en', 720),
    ('MEMBER_ATT_TOUR', 'MEMBER', 'Attendance', 'Attendance section by section',
     $t$Your own Weekly Sangha Puja attendance, your percentage and your history.$t$,
     NULL, 'en', 1220),
    ('MEMBER_ATT_REGISTER_TOUR', 'MEMBER', 'Attendance', 'Attendance Register section by section',
     $t$For a person who has been given the task of marking attendance: every part of the Attendance Register screen.$t$,
     NULL, 'en', 1221),
    ('MEMBER_ATT_REG_CREATE', 'MEMBER', 'Attendance', 'Adding a puja in the Attendance Register',
     $t$Create the puja of your Sakha for a date and start marking straight away.$t$,
     NULL, 'en', 1222),
    ('MEMBER_ATT_REG_MARK', 'MEMBER', 'Attendance', 'Marking attendance in the Attendance Register',
     $t$Mark each member Present, Absent or Excused, add visitors, and save.$t$,
     NULL, 'en', 1223),
    ('MEMBER_ATT_REG_CONFLICTS', 'MEMBER', 'Attendance', 'When someone else has already marked a member',
     $t$What the questions mean when two people mark the same puja, and what to answer.$t$,
     NULL, 'en', 1224)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== ADMIN: Weekly Sangha Puja tour =====
    ('ADMIN_ATT_PUJAS_TOUR', 1, $s$Open Weekly Sangha Puja in the Attendance group of the left menu. You see this screen if your role lets you view attendance. The screen has three cards: Weekly Sangha Puja (the list of pujas), the marking register (only after you press Mark Attendance on a puja) and Approve an Attendance Exception.$s$, 'admin-screen-attPujas.png', 'The Weekly Sangha Puja screen'),
    ('ADMIN_ATT_PUJAS_TOUR', 2, $s$Top right of the Weekly Sangha Puja card: if your reach covers only one Sakha, its name is shown as a tag. Otherwise a list shows "All Sakhas (in scope)" and the Sakhas you may see. Choose one to show only its pujas.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 3, $s$Next to it is the button "+ New Weekly Sangha Puja". It shows only to an administrator who may mark attendance. After you press it the button reads Cancel. See "Creating a Weekly Sangha Puja".$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 4, $s$The form that opens has Sakha, Puja Date and Remarks, and the button Create Weekly Sangha Puja. A red message above the fields tells you if the puja could not be created.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 5, $s$The table lists the pujas, newest first (up to 50), with these columns: Sakha; Puja Date; Status (SCHEDULED while the date is today or later, CONDUCTED once the date has passed); Marked (how many members have a mark); Present; Absent; Excused. The last column holds the button Mark Attendance, shown only to an administrator who may mark attendance.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 6, $s$If there is nothing to show, the card says "No Weekly Sangha Puja events yet." If the list cannot be loaded, a red message says "Failed to load Weekly Sangha Puja events."$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 7, $s$After you press Mark Attendance, a second card opens below, titled "Weekly Sangha Puja — " followed by the Sakha and the date, with the button Done at its top right. Done closes the register. See "Marking attendance in the register".$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 8, $s$At the top of the register are five figures: Present, Absent, Excused and Total, and on the right the attendance percentage, for example "80% attendance", with a bar. When no percentage can be worked out it shows a dash.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 9, $s$Under the figures is a line such as "12 of 40 marked" with a bar. Next to it you may see "3 unsaved" (changes you have made and not saved), a short green note after saving, and "Reconnecting…" when the screen cannot reach the server for a moment.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 10, $s$Below that are five filter tags: All, Not marked, Present, Absent and Excused, each with a number in brackets. Press one to show only those members. Further right, after "Mark all shown:", are three buttons P, A and E that set every member now shown to Present, Absent or Excused.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 11, $s$The search box says "Add a member — search name, Sangha Sevi ID, or local Sakha number…". It is used to add a member who is not on the list, for example a visitor from another Sakha. The × button clears it. Results show the name, the Sangha Sevi ID and Local Sakha number, and a "+ Add" button.$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 12, $s$The member table has the columns Sangha Sevi ID, Local Sakha No., Name and Status. Status holds three buttons: P (Present), A (Absent) and E (Excused). Under each name a small grey line tells who last marked the member and when, or says "Not marked", or says "Unsaved change".$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 13, $s$Visitors from other Sakhas appear in a separate blue block headed "Darshak (Visitors)" with a count. Its columns are Sangha Sevi ID, Name, Home Sakha and Status (P, A, E).$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 14, $s$At the bottom right is the Save button. It is grey until you change something. Afterwards it reads "Save 1 change" or "Save 5 changes". While saving it reads "Saving…".$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 15, $s$If the Sakha has no members who can attend, the register says "No active members found for this Sakha." If the members cannot be loaded, a red message says "Failed to load this Sakha's member roster."$s$, NULL, NULL),
    ('ADMIN_ATT_PUJAS_TOUR', 16, $s$The last card is Approve an Attendance Exception, with the button "+ New Exception" (Cancel once open). Its fields are Member, Exception Type, From Date, To Date (optional) and Remarks, and the button Approve Exception. A grey line says: "Only the Sakha's Secretary or President may approve — an NSS admin may also act (global oversight)." See "Approving an attendance exception".$s$, NULL, NULL),

    -- ===== ADMIN: create a puja =====
    ('ADMIN_ATT_CREATE_PUJA', 1, $s$A Weekly Sangha Puja is the puja of one Sakha on one date. There can be only one for a Sakha on a date. It must exist before you can mark attendance. Only an administrator who may mark attendance sees the button below.$s$, NULL, NULL),
    ('ADMIN_ATT_CREATE_PUJA', 2, $s$Open Weekly Sangha Puja and press "+ New Weekly Sangha Puja" at the top right of the card. The form opens, and the button now reads Cancel. Press Cancel to close the form without saving.$s$, 'admin-att-new-puja-1.png', 'The new Weekly Sangha Puja form'),
    ('ADMIN_ATT_CREATE_PUJA', 3, $s$Choose the Sakha from the list "Select a Sakha…". If your reach covers only one Sakha it is filled in for you and shown as plain text.$s$, NULL, NULL),
    ('ADMIN_ATT_CREATE_PUJA', 4, $s$Choose the Puja Date. You may type Remarks, which are optional.$s$, NULL, NULL),
    ('ADMIN_ATT_CREATE_PUJA', 5, $s$Press Create Weekly Sangha Puja. The button stays grey until a Sakha and a date are chosen, and reads "Saving…" for a moment. The form closes and the puja appears in the list.$s$, NULL, NULL),
    ('ADMIN_ATT_CREATE_PUJA', 6, $s$If the puja cannot be created, a red message appears above the fields. "A Weekly Sangha Puja event already exists for this Sakha on this date." means it was already created: find it in the list. "You can only create a Weekly Sangha Puja event within your admin scope." means the Sakha is outside your reach.$s$, NULL, NULL),

    -- ===== ADMIN: mark attendance =====
    ('ADMIN_ATT_MARK', 1, $s$In the Weekly Sangha Puja list, press Mark Attendance on the puja. Attendance cannot be marked before the puja date. For a puja dated in the future, saving is refused with "Attendance cannot be marked before the puja date (the event is still SCHEDULED)."$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 2, $s$The register opens below the list with every member of the Sakha who can attend. A member whose Membership Status is Suspended, Expelled or Deceased is not listed. Everyone starts as Not marked, or with the mark already saved for this puja.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 3, $s$For each member press P for Present, A for Absent or E for Excused. The chosen button is coloured. Pressing the same button again does not remove the mark: to change it, press another button.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 4, $s$To mark many members at once, use "Mark all shown:" with P, A or E. It changes only the members now shown. To change only some, first press a filter tag such as Not marked, then press P, A or E. Marking all Present first and then correcting the few who were absent saves many presses.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 5, $s$To add someone who is not on the list, such as a visitor from another Sakha, type at least two characters of the name, Sangha Sevi ID or local Sakha number in the search box. While you type it says "Searching…"; with one character it says "Keep typing — at least 2 characters." If no one matches, or everyone matching is already on the list, it says "No one found, or everyone matching is already listed below."$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 6, $s$Press the person in the results, or its "+ Add" button. The person joins the list; a person from another Sakha joins the block "Darshak (Visitors)" and the result showed "· Darshak from" and their home Sakha. Mark them with P, A or E like anyone else.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 7, $s$Watch the figures at the top. The percentage is the number Present divided by everyone on the list except those marked Excused. Members not yet marked count in the list, so the percentage rises as you mark people Present. Those marked Excused are left out, so an excused absence does not lower it.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 8, $s$Nothing is saved until you press Save. The banner shows how many changes are waiting, for example "3 unsaved". Only the members you changed are saved: a member you did not touch is never saved, and a member you set back to the mark already on file is no longer counted as a change.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 9, $s$Press Save (it reads, for example, "Save 3 changes"). A green note says "Saved 3 changes." or "Saved 1 change." The register stays open so you can keep marking, and the figures in the puja list above are refreshed.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 10, $s$If you have answered "Keep theirs" to every question, the note says "No changes were saved."$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 11, $s$The register keeps itself up to date. When another person marks the same puja, their marks appear on your screen within a few seconds and the row flashes briefly. While nobody is doing anything the screen asks less often, and it does not ask at all while the page is hidden or another tab is open. If it cannot reach the server it shows "Reconnecting…" and tries again.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 12, $s$A save can be refused. A red message above the register says why. "These members cannot be marked: " followed by Sangha Sevi IDs with Suspended or Expelled means those members may not attend Sangha Puja, and nothing was saved. "You can only mark attendance for this Sakha within your admin scope." means the Sakha is outside your reach. "Failed to save attendance." means the save did not reach the server: press Save again.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 13, $s$Changing a member who is already marked Excused to Present or Absent takes away an approval, so it needs the Secretary or President of the member's Sakha. For anyone else the save is refused with "Only the Sakha's Secretary or President may approve or revoke an Excused Absence."$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 14, $s$When you have finished, press Done at the top right of the register. Press Save first: Done closes the register without asking about unsaved changes.$s$, NULL, NULL),
    ('ADMIN_ATT_MARK', 15, $s$When a member is marked Absent and has now been absent at three pujas in a row, an Attendance Review is opened for them automatically. See "Attendance Reviews section by section". Absences that fall inside an approved exception do not count towards the three.$s$, NULL, NULL),

    -- ===== ADMIN: conflicts =====
    ('ADMIN_ATT_CONFLICTS', 1, $s$Several people may mark the same puja at the same time. So that nobody overwrites another person's work without knowing, the screen asks you before changing a mark that someone else made.$s$, NULL, NULL),
    ('ADMIN_ATT_CONFLICTS', 2, $s$Question 1, when you press P, A or E on a member that another person has already marked with a different mark. A box titled "Marked by someone else" says, for example, "Marked Present by Asha Devi at 10:32 — change it?" Press "Change it" to change the mark on your screen, or "Keep their mark" to leave it. Your own earlier marks never cause a question.$s$, NULL, NULL),
    ('ADMIN_ATT_CONFLICTS', 3, $s$Question 2, when you use "Mark all shown:" and some of the members shown were marked by someone else. The box, also titled "Marked by someone else", says, for example, "2 members were marked by someone else. Change those marks to Present too?" ("1 member was marked by someone else. Change that mark to Present too?"). Press "Change all 2" (or "Change it") to change them as well, or "Skip them" to change everyone else but leave those. Members who were not marked by someone else are changed in either case.$s$, NULL, NULL),
    ('ADMIN_ATT_CONFLICTS', 4, $s$Question 3, when you press Save and someone else changed a member after you last saw them. A box titled "Changed by someone else" says "Someone else changed this member since you last saw them" (or "these members") and lists each one, for example "Asha Devi (SS12): marked Present by Ravi at 10:32 — you chose Absent", then asks "Overwrite with your choice, or keep theirs?"$s$, NULL, NULL),
    ('ADMIN_ATT_CONFLICTS', 5, $s$Press "Overwrite these" to save your choice for those members, or "Keep theirs" to drop your change for them. Nothing is lost for the other members: your other changes are saved either way.$s$, NULL, NULL),
    ('ADMIN_ATT_CONFLICTS', 6, $s$While you are working, a row you have changed that someone else has since changed to something different is shaded and shows a line such as "Asha Devi marked Present at 10:32" (or "removed the mark"). Save will then ask Question 3.$s$, NULL, NULL),
    ('ADMIN_ATT_CONFLICTS', 7, $s$If the same person changes the same mark again, the screen does not ask. Only a mark made by a different person is protected in this way.$s$, NULL, NULL),

    -- ===== ADMIN: exception =====
    ('ADMIN_ATT_EXCEPTION', 1, $s$An attendance exception records that a member is excused for a period. An Absent mark that falls inside the dates of an approved exception is not counted as an ordinary absence: it does not count towards three absences in a row, and it does not appear on the Watch List.$s$, NULL, NULL),
    ('ADMIN_ATT_EXCEPTION', 2, $s$Open Weekly Sangha Puja, go to the last card, Approve an Attendance Exception, and press "+ New Exception". Anyone who can view attendance sees this form, but only the Secretary or President of the member's Sakha can approve (the NSS ERP Administrator may also do it).$s$, NULL, NULL),
    ('ADMIN_ATT_EXCEPTION', 3, $s$In Member, type at least two characters of the member's name or Sangha Sevi ID. A list of people appears under the box. Press the right person: the box then shows the name and the Sangha Sevi ID in brackets. If you type in the box again, the choice is cleared and you must pick again.$s$, NULL, NULL),
    ('ADMIN_ATT_EXCEPTION', 4, $s$Choose the Exception Type: Medical, Travel, Family Emergency or Other. Medical is chosen at first.$s$, NULL, NULL),
    ('ADMIN_ATT_EXCEPTION', 5, $s$Choose the From Date. Choose a To Date if the exception ends on a date. If you leave To Date (optional) empty, the exception has no end date. You may type Remarks.$s$, NULL, NULL),
    ('ADMIN_ATT_EXCEPTION', 6, $s$Press Approve Exception. The button stays grey until a member and a From Date are chosen. When it succeeds the form closes and clears. No green message is shown.$s$, NULL, NULL),
    ('ADMIN_ATT_EXCEPTION', 7, $s$If it fails, a red message appears above the fields. "Only the Sakha's Secretary or President may approve an attendance exception." means you do not hold that seat in the member's Sakha. "Member not found." means the member could not be found. "Only a seated Secretary/President (with their own Sangha Sevi ID) may approve an exception." means your login has no Sangha Sevi ID of its own.$s$, NULL, NULL),

    -- ===== ADMIN: reviews tour =====
    ('ADMIN_ATT_REVIEWS_TOUR', 1, $s$Open Attendance Reviews in the Attendance group of the left menu. A review is opened automatically for a member who has been marked Absent at three Weekly Sangha Pujas in a row, unless that member already has a review that is not Closed. The screen is one card titled Attendance Reviews.$s$, 'admin-screen-attReviews.png', 'The Attendance Reviews screen'),
    ('ADMIN_ATT_REVIEWS_TOUR', 2, $s$At the top right of the card is a list of statuses: All statuses, Open, Deferred, Closed, Escalated to President and Escalated to Parichalak. Choose one to show only reviews in that status. The list changes as soon as you choose.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEWS_TOUR', 3, $s$The table has these columns: Member (the name and the Sangha Sevi ID in brackets); Sakha (the member's home Sakha); Trigger Date (the date of the puja that made it the third absence); Status (a coloured tag with the status name); Assigned To (the office the review is waiting for; a new review shows SECRETARY); Actions.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEWS_TOUR', 4, $s$Actions holds the buttons that fit the status: Close, Defer, Revisit, Escalate to President, Escalate to Parichalak and Reopen. They are shown to everyone who can view attendance, but only the right office-holder can use them. See "Acting on an Attendance Review".$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEWS_TOUR', 5, $s$A red message in the Actions column tells you why an action was refused. The buttons are greyed while an action is being carried out.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEWS_TOUR', 6, $s$If no review fits the filter, the card says "No Attendance Reviews match this filter." If the list cannot be loaded, a red message says "Failed to load Attendance Reviews."$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEWS_TOUR', 7, $s$Under the table a grey note says: "Only the member's Sakha Secretary or President may act (NSS admin retains global oversight). A 403 here means you are not the currently-seated office-holder for this Sakha."$s$, NULL, NULL),

    -- ===== ADMIN: review actions =====
    ('ADMIN_ATT_REVIEW_ACTIONS', 1, $s$Who may act: the Secretary or the President of the member's own Sakha, as shown in Governance today. Holding an admin role does not give this right, and a seat that is vacant gives it to nobody. The NSS ERP Administrator may act on any review.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 2, $s$A review that is Open can be closed, deferred or escalated. Press Close if the matter is settled (Secretary or President). Press Defer to put it aside for now (Secretary or President). Press Escalate to President to pass it up (Secretary or President).$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 3, $s$A review that is Deferred has one button, Revisit. It makes the review Open again (Secretary or President).$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 4, $s$A review that is Escalated to President has two buttons, Close and Escalate to Parichalak. Only the President may press either of them.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 5, $s$A review that is Closed has one button, Reopen. Only the President may use it. A Secretary cannot reopen a review.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 6, $s$A review that is Escalated to Parichalak has no buttons.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 7, $s$There is no confirmation box and no place to type remarks. Press the button once. The list is reloaded and the Status tag changes. If the list is filtered by status, the review may leave the list because it no longer matches.$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 8, $s$If you are not the right office-holder, a red message appears in the Actions column of that row. It reads "Only the Sakha's Secretary or President may" followed by what you tried: "close this review", "defer this review", "revisit this review", "escalate this review to the President". For the actions that only the President may do it reads "Only the Sakha's President may" followed by "close this review" (when it is Escalated to President), "escalate this review to the Parichalak" or "reopen this review".$s$, NULL, NULL),
    ('ADMIN_ATT_REVIEW_ACTIONS', 9, $s$If someone else has already changed the review, the message says "Cannot" and the action, followed by "a review in" and the status in capital letters, for example "Cannot defer a review in CLOSED status." Reload the screen to see the present status.$s$, NULL, NULL),

    -- ===== ADMIN: watch list tour =====
    ('ADMIN_ATT_WATCH_TOUR', 1, $s$Open Watch List & Stats in the Attendance group of the left menu. It has three cards: Consecutive-Absence Watch List, Attendance Percentage — by Sakha and Attendance Percentage — by Member.$s$, 'admin-screen-attWatchList.png', 'The Watch List & Stats screen'),
    ('ADMIN_ATT_WATCH_TOUR', 2, $s$Consecutive-Absence Watch List: members who have been absent at their last two Weekly Sangha Pujas in a row, newest first, within your reach. The columns are Member (name and Sangha Sevi ID in brackets), Sakha, Consecutive Absences (a tag with the number, always 2 here) and Last Puja (the date of the latest of those absences).$s$, NULL, NULL),
    ('ADMIN_ATT_WATCH_TOUR', 3, $s$An absence inside an approved exception is not counted. A member who already has an Attendance Review that is not Closed is not listed here, because the review follows them instead. If nobody qualifies the card says "No members currently on the watch list." If it cannot be loaded, a red message says "Failed to load the Attendance watch list."$s$, NULL, NULL),
    ('ADMIN_ATT_WATCH_TOUR', 4, $s$Attendance Percentage — by Sakha: if your reach covers one Sakha its name is shown as a tag, otherwise choose a Sakha from "Select a Sakha…". Five figures appear: Attendance (the percentage, or a dash), Puja Events (how many pujas have marks), Present, Absent and Excused.$s$, NULL, NULL),
    ('ADMIN_ATT_WATCH_TOUR', 5, $s$This percentage is the number Present divided by the number Present plus the number Absent, shown to one decimal place. Excused marks are left out of it. Note that the register in the Weekly Sangha Puja screen counts differently (see "Marking attendance in the register").$s$, NULL, NULL),
    ('ADMIN_ATT_WATCH_TOUR', 6, $s$Attendance Percentage — by Member: type at least two characters of a name or Sangha Sevi ID in the box "Search name or Sangha Sevi ID…" and press the person in the list. Five figures appear: Attendance, Present, Absent, Excused and Current Streak (absences in a row up to today, not counting those inside an approved exception).$s$, NULL, NULL),
    ('ADMIN_ATT_WATCH_TOUR', 7, $s$A red message appears if the figures cannot be shown, for example "You can only view this Sakha's attendance statistics within your admin scope." or "Failed to load attendance statistics." or "Failed to load member attendance statistics."$s$, NULL, NULL),

    -- ===== MEMBER: own attendance tour =====
    ('MEMBER_ATT_TOUR', 1, $s$Press Attendance in the left menu. This screen shows your own Weekly Sangha Puja attendance. Every member has it. It has two cards: My Attendance and Puja History. If you belong to a family group with other members, a third card, My Family's Attendance, follows.$s$, 'member-screen-attendance.png', 'The Attendance screen'),
    ('MEMBER_ATT_TOUR', 2, $s$If you do not yet hold an active Sangha Sevi membership, the screen says "Attendance Records" and "Attendance history is available once you hold an active Sangha Sevi membership."$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 3, $s$My Attendance, with the line "Your Weekly Sangha Puja attendance history." shows five boxes: Attendance (your percentage, or a dash when you have no marks yet), Present, Absent, Excused, and Current streak with the words "consecutive absences". A bar under the boxes shows the percentage.$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 4, $s$Your percentage is the number of times you were Present divided by the number of times you were Present plus Absent, shown to one decimal place. Times you were Excused are not counted in it. Current streak is the number of pujas you have been absent in a row, counting back from the latest. An absence that falls inside an exception approved for you does not count towards it.$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 5, $s$Puja History, with the count "N recorded", is a table of every puja at which you were marked. The columns are Puja Date, Status (Present, Absent or Excused Absence), Sakha Attended and Darshak. The tag "Darshak" appears when your home Sakha is not the Sakha where you attended.$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 6, $s$Until a mark is made for you, the card says "No attendance recorded yet. Your Puja attendance will appear here once it is marked." The history shows up to 200 pujas.$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 7, $s$If something cannot be loaded, a red message says "Failed to load your attendance history." or "Failed to load your attendance statistics."$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 8, $s$You cannot change your own attendance. If a mark looks wrong, tell the person who marks attendance in your Sakha.$s$, NULL, NULL),
    ('MEMBER_ATT_TOUR', 9, $s$My Family's Attendance, with the line "Weekly Sangha Puja attendance of the other members of your family group who hold a Sangha Sevi ID.", lists each of them: name and Sangha Sevi ID, the percentage, "Present", "Absent" and "Excused" counts, a bar, and small tags with the date and status of their latest pujas (newest first, up to eight). A person with no marks yet shows "No attendance recorded yet." The card is read-only and does not appear when you have no such family members. It never shows notes written by the person who marks attendance. If it cannot be loaded, a red message says "Failed to load your family's attendance."$s$, 'member-attendance-family-1.png', 'The My Family''s Attendance card (invented sample figures)'),

    -- ===== MEMBER: register tour =====
    ('MEMBER_ATT_REGISTER_TOUR', 1, $s$Attendance Register appears in the left menu only if you have been given the task of marking attendance. It is headed "Attendance Register" with the line "Record Weekly Sangha Puja attendance for your Sakha." You do not need any other administrator access.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 2, $s$If no Sakha can be found for you, a red message says "No Sakha found for your Attendance Register access — contact an administrator."$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 3, $s$If you may mark for only one Sakha, its name is shown as a line of text. If you may mark for several, a list labelled Sakha shows "Select a Sakha…" and the Sakhas: choose one.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 4, $s$The card Weekly Sangha Puja lists the pujas of that Sakha, newest first. Its top right button is "+ New Puja" (Cancel once open). The columns are Puja Date; Status (SCHEDULED while the date is today or later, CONDUCTED once it has passed); Marked; Present; Absent; Excused; and a last column with a button Mark Attendance, which reads Edit Attendance once someone has marked at least one member.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 5, $s$If there is no puja yet, the card says "No Weekly Sangha Puja recorded yet — use “+ New Puja” to add one." If the list cannot be loaded, a red message says "Failed to load Weekly Sangha Puja events."$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 6, $s$"+ New Puja" opens a form with Puja date, Remarks (optional) and the button "Create & Mark" (it reads "Creating…" for a moment). See "Adding a puja in the Attendance Register".$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 7, $s$After you press Mark Attendance or Edit Attendance, the list is replaced by the marking register, titled "Weekly Sangha Puja — " and the date, with the button Done at its top right. Done closes the register and brings back the list.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 8, $s$At the top of the register are Present, Absent, Excused and Total, and on the right the attendance percentage with a bar (a dash when it cannot be worked out). Below it a line such as "12 of 40 marked" with a bar, and, when they apply, "3 unsaved", a green note after saving and "Reconnecting…".$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 9, $s$Then five filter tags: All, Not marked, Present, Absent and Excused, each with a number. After "Mark all shown:" are the buttons P, A and E, which set every member now shown to Present, Absent or Excused.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 10, $s$The search box says "Add a member — search name, Sangha Sevi ID, or local Sakha number…". It adds someone who is not on the list, for example a visitor from another Sakha. The × button clears it.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 11, $s$The member table has the columns Sangha Sevi ID, Local Sakha No., Name and Status. Status holds the buttons P (Present), A (Absent) and E (Excused). A small grey line under each name tells who last marked the member and when, or says "Not marked", or "Unsaved change".$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 12, $s$Visitors from other Sakhas appear in a block headed "Darshak (Visitors)" with a count. Its columns are Sangha Sevi ID, Name, Home Sakha and Status (P, A, E).$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 13, $s$The Save button is at the bottom right. It is grey until you change something, then reads "Save 1 change" or "Save 5 changes", and "Saving…" while it works.$s$, NULL, NULL),
    ('MEMBER_ATT_REGISTER_TOUR', 14, $s$If the Sakha has no members who can attend, the register says "No active members found for this Sakha." If the members cannot be loaded a red message says "Failed to load this Sakha's member roster."$s$, NULL, NULL),

    -- ===== MEMBER: create puja =====
    ('MEMBER_ATT_REG_CREATE', 1, $s$A Weekly Sangha Puja is the puja of one Sakha on one date. It must exist before attendance can be marked. There can be only one for a Sakha on a date.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CREATE', 2, $s$Open Attendance Register and, if you have several Sakhas, choose the Sakha. Press "+ New Puja". A form opens and the button reads Cancel. Press Cancel to close the form without saving.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CREATE', 3, $s$Choose the Puja date. You may type Remarks (optional).$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CREATE', 4, $s$Press "Create & Mark". The button stays grey until a date is chosen. The puja is created, the list is refreshed and the marking register for that puja opens straight away.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CREATE', 5, $s$If the puja cannot be created, a red message appears in the form. "A Weekly Sangha Puja event already exists for this Sakha on this date." means it was already created: find it in the list and press Mark Attendance or Edit Attendance. "You can only create a Weekly Sangha Puja event within your admin scope." means the Sakha is outside what you may mark.$s$, NULL, NULL),

    -- ===== MEMBER: mark attendance =====
    ('MEMBER_ATT_REG_MARK', 1, $s$In the list of pujas, press Mark Attendance (or Edit Attendance if some marks exist) on the puja. Attendance cannot be marked before the puja date. For a puja dated in the future, saving is refused with "Attendance cannot be marked before the puja date (the event is still SCHEDULED)."$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 2, $s$The register opens with every member of the Sakha who can attend. A member whose Membership Status is Suspended, Expelled or Deceased is not listed. Everyone starts as Not marked, or with the mark already saved for this puja.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 3, $s$For each member press P for Present, A for Absent or E for Excused. The chosen button is coloured. To change a mark, press another button.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 4, $s$To mark many members at once, use "Mark all shown:" with P, A or E. It changes only the members now shown. To change only some, first press a filter tag such as Not marked, then press P, A or E. Marking all Present first and then correcting the few who were absent saves many presses.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 5, $s$To add someone who is not on the list, such as a visitor from another Sakha, type at least two characters of the name, Sangha Sevi ID or local Sakha number in the search box. With one character it says "Keep typing — at least 2 characters." If no one matches, or everyone matching is already on the list, it says "No one found, or everyone matching is already listed below."$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 6, $s$Press the person in the results, or its "+ Add" button. A person from another Sakha joins the block "Darshak (Visitors)"; the result showed "· Darshak from" and their home Sakha. Mark them with P, A or E.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 7, $s$The percentage at the top is the number Present divided by everyone on the list except those marked Excused. Members not yet marked stay in the list, so the percentage rises as you mark people Present.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 8, $s$Nothing is saved until you press Save. The banner shows how many changes wait, for example "3 unsaved". Only the members you changed are saved.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 9, $s$Press Save (for example "Save 3 changes"). A green note says "Saved 3 changes." or "Saved 1 change." The register stays open so you can keep marking.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 10, $s$If you have answered "Keep theirs" to every question, the note says "No changes were saved."$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 11, $s$The register keeps itself up to date. When another person marks the same puja, their marks appear on your screen within a few seconds and the row flashes briefly. If it cannot reach the server it shows "Reconnecting…" and tries again.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 12, $s$A save can be refused. A red message above the register says why. "These members cannot be marked: " followed by Sangha Sevi IDs with Suspended or Expelled means those members may not attend Sangha Puja, and nothing was saved. "You can only mark attendance for this Sakha within your admin scope." means the Sakha is outside what you may mark. "Failed to save attendance." means the save did not reach the server: press Save again.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 13, $s$Changing a member who is already marked Excused to Present or Absent takes away an approval, so it needs the Secretary or President of the member's Sakha. For anyone else the save is refused with "Only the Sakha's Secretary or President may approve or revoke an Excused Absence."$s$, NULL, NULL),
    ('MEMBER_ATT_REG_MARK', 14, $s$When you have finished, press Save and then Done at the top right. Done closes the register without asking about unsaved changes.$s$, NULL, NULL),

    -- ===== MEMBER: conflicts =====
    ('MEMBER_ATT_REG_CONFLICTS', 1, $s$Several people may mark the same puja at the same time. So that nobody overwrites another person's work without knowing, the screen asks you before changing a mark that someone else made.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CONFLICTS', 2, $s$Question 1, when you press P, A or E on a member that another person has already marked with a different mark. A box titled "Marked by someone else" says, for example, "Marked Present by Asha Devi at 10:32 — change it?" Press "Change it" to change the mark on your screen, or "Keep their mark" to leave it. Your own earlier marks never cause a question.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CONFLICTS', 3, $s$Question 2, when you use "Mark all shown:" and some of the members shown were marked by someone else. The box, also titled "Marked by someone else", says, for example, "2 members were marked by someone else. Change those marks to Present too?" ("1 member was marked by someone else. Change that mark to Present too?"). Press "Change all 2" (or "Change it") to change them as well, or "Skip them" to change everyone else but leave those.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CONFLICTS', 4, $s$Question 3, when you press Save and someone else changed a member after you last saw them. A box titled "Changed by someone else" says "Someone else changed this member since you last saw them" (or "these members") and lists each one, for example "Asha Devi (SS12): marked Present by Ravi at 10:32 — you chose Absent", then asks "Overwrite with your choice, or keep theirs?"$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CONFLICTS', 5, $s$Press "Overwrite these" to save your choice for those members, or "Keep theirs" to drop your change for them. Your other changes are saved either way.$s$, NULL, NULL),
    ('MEMBER_ATT_REG_CONFLICTS', 6, $s$While you are working, a row you have changed that someone else has since changed to something different is shaded and shows a line such as "Asha Devi marked Present at 10:32" (or "removed the mark"). Save will then ask Question 3.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_ATT_NO_MARK_BUTTON', 'ADMIN', 'ATTENDANCE_VIEW',
     $q$Why do I not see "+ New Weekly Sangha Puja" or "Mark Attendance"?$q$,
     $a$Those buttons are shown only to an administrator who may mark attendance. A role that may only view attendance sees the lists, the Attendance Reviews and the Watch List & Stats, but cannot create a puja or mark anyone.$a$, 'en', 730),
    ('ADMIN_FAQ_ATT_PERCENT', 'ADMIN', 'ATTENDANCE_VIEW',
     $q$Why does the percentage in the register differ from the one in Watch List & Stats?$q$,
     $a$They are worked out differently. In the marking register, the percentage is the number Present divided by everyone on the list except those marked Excused, so members you have not marked yet are counted. In Watch List & Stats, the percentage is the number Present divided by Present plus Absent over all the pujas marked so far, and Excused marks are left out.$a$, 'en', 731),
    ('ADMIN_FAQ_ATT_REVIEW_REFUSED', 'ADMIN', 'ATTENDANCE_VIEW',
     $q$I pressed Close, Defer or Escalate on a review and a red message refused it. Why?$q$,
     $a$Reviews can be acted on only by the Secretary or the President of the member's own Sakha, as seated in Governance today. Some steps are for the President alone: closing a review that is Escalated to President, Escalate to Parichalak, and Reopen. Having an admin role does not give this right. Check in Governance who holds the seats, or ask them to act. The NSS ERP Administrator may act on any review.$a$, 'en', 732),
    ('ADMIN_FAQ_ATT_SOMEONE_ELSE', 'ADMIN', 'ATTENDANCE_MANAGE',
     $q$Why does a box say "Marked by someone else" or "Changed by someone else"?$q$,
     $a$Another person has marked the same member for the same puja. The screen asks before replacing their mark so that nobody's work is lost without being noticed. Choose "Change it" or "Overwrite these" to use your mark, or "Keep their mark" or "Keep theirs" to leave theirs. See "When someone else has already marked a member".$a$, 'en', 733),
    ('ADMIN_FAQ_ATT_NOT_ON_WATCH', 'ADMIN', 'ATTENDANCE_VIEW',
     $q$A member has been absent several times but is not on the Watch List. Why?$q$,
     $a$The Watch List shows members whose last two pujas were both ordinary absences. An absence that falls inside an approved exception does not count. A member who already has an Attendance Review that is not Closed is also left out, because the review follows them. Look in Attendance Reviews.$a$, 'en', 734),
    ('ADMIN_FAQ_ATT_CANNOT_MARK_MEMBER', 'ADMIN', 'ATTENDANCE_MANAGE',
     $q$A save was refused with "These members cannot be marked". What does it mean?$q$,
     $a$The message names members, with Suspended or Expelled in brackets, who are not allowed to attend Sangha Puja because of their Membership Status. Nothing was saved. Take them out of your changes, or have their Membership Status corrected, and press Save again.$a$, 'en', 735),
    ('MEMBER_FAQ_ATT_PERCENT', 'MEMBER', NULL,
     $q$How is my attendance percentage worked out?$q$,
     $a$It is the number of pujas at which you were Present divided by the number at which you were Present or Absent. Pujas for which you were marked Excused are not counted in it. You can see the numbers in the boxes on the Attendance screen.$a$, 'en', 1230),
    ('MEMBER_FAQ_ATT_NO_REGISTER', 'MEMBER', NULL,
     $q$Why do I not see Attendance Register in my menu?$q$,
     $a$Attendance Register is shown only to people who have been given the task of marking attendance for a Sakha. Every member sees Attendance, which shows their own history. If you should be marking attendance, ask an administrator to give you that access.$a$, 'en', 1231),
    ('MEMBER_FAQ_ATT_NOT_SHOWN', 'MEMBER', NULL,
     $q$I was at the puja but my Attendance screen shows nothing for it. Why?$q$,
     $a$A puja appears in your Puja History only after someone has marked you at it. Until then the screen says "No attendance recorded yet. Your Puja attendance will appear here once it is marked." Ask the person who marks attendance in your Sakha. You cannot mark or change your own attendance.$a$, 'en', 1232),
    ('MEMBER_FAQ_ATT_DARSHAK_TAG', 'MEMBER', NULL,
     $q$What does the tag "Darshak" mean in my Puja History?$q$,
     $a$It means you attended a puja at a Sakha other than your own home Sakha. The column Sakha Attended names the Sakha where you were marked.$a$, 'en', 1233),
    ('MEMBER_FAQ_ATT_SOMEONE_ELSE', 'MEMBER', NULL,
     $q$In the Attendance Register, why does a box say "Marked by someone else"?$q$,
     $a$Another person has marked the same member for the same puja. The screen asks before replacing their mark so that nobody's work is lost without being noticed. Choose "Change it" or "Overwrite these" to use your mark, or "Keep their mark" or "Keep theirs" to leave theirs.$a$, 'en', 1234),
    ('MEMBER_FAQ_ATT_FAMILY', 'MEMBER', NULL,
     $q$Can I see my family's attendance? Can I see anyone else's?$q$,
     $a$You can see the attendance of the other members of your own family group who hold a Sangha Sevi ID. It is under your own Puja History, in the card "My Family's Attendance". For each person it shows the percentage, how many times they were Present, Absent and Excused, and the date and status of their latest pujas. Notes written by the person who marks attendance are not shown. You cannot see anyone outside your family group, and you cannot see the attendance of a whole Sakha.$a$, 'en', 1235)
ON CONFLICT (faq_code, language_code) DO NOTHING;
