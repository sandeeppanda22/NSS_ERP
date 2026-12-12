-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Dashboards (the organization dashboards)
-- File: 17_guide_content_en_dashboards.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read from frontend/assets/js/org-dashboard.js, frontend/admin.html (tab orgDashboard
-- and the "Dashboards" menu group), frontend/dashboard.html (tab orgDashboard and its "Dashboards" menu group),
-- frontend/assets/js/admin.js and dashboard.js (menu entries, switcher, titles), api/routers/organization.py (the counting
-- queries), api/routers/attendance.py, api/routers/membership.py (Darshak summary), api/routers/governance.py and
-- api/services/rbac_service.py on 2026-12-05. One Alpine component draws the dashboards in two places, so there is an
-- ADMIN set (Admin Console) and a MEMBER set (member dashboard). None has a survey picture: every picture is NULL.
-- Who sees what in the app: ORGANIZATION_VIEW plus the organization being inside the person's admin scope.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('ADMIN_DASH_TOUR', 'ADMIN', 'Dashboards', 'Organization dashboards section by section',
     $t$A walk down a dashboard page. It names every box, number, table and button.$t$,
     'ORGANIZATION_VIEW', 'en', 1300),
    ('ADMIN_DASH_OPEN', 'ADMIN', 'Dashboards', 'Opening a dashboard and moving between organizations',
     $t$Open a dashboard from the menu, from a button, from a list or from a table row.$t$,
     'ORGANIZATION_VIEW', 'en', 1301),
    ('ADMIN_DASH_SAKHA_NUMBERS', 'ADMIN', 'Dashboards', 'What the numbers on a Sakha dashboard mean',
     $t$Where each number on a Sakha dashboard comes from.$t$,
     'ORGANIZATION_VIEW', 'en', 1302),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 'ADMIN', 'Dashboards', 'Reading the Darshak card and the attendance figures of a Sakha',
     $t$How to read the Darshak card, the Attendance card, Top Attendance and the letters P, A and L.$t$,
     'ATTENDANCE_VIEW', 'en', 1303),
    ('ADMIN_DASH_FULL_ATTENDANCE', 'ADMIN', 'Dashboards', 'Opening the full attendance list of a Sakha',
     $t$See every member of the Sakha and their last three puja results. Search the list.$t$,
     'ATTENDANCE_VIEW', 'en', 1304),
    ('ADMIN_DASH_QUICK_ACTIONS', 'ADMIN', 'Dashboards', 'Using the Quick Actions on a Sakha dashboard',
     $t$What the four big buttons do: Add Member, Renew, Attendance and Transfer.$t$,
     'ORGANIZATION_VIEW', 'en', 1305),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 'ADMIN', 'Dashboards', 'The Anchalika and Zilla dashboards',
     $t$The number boxes, the table of Sakhas and the insights.$t$,
     'ORGANIZATION_VIEW', 'en', 1306),
    ('ADMIN_DASH_KENDRA', 'ADMIN', 'Dashboards', 'The Kendra dashboard',
     $t$The totals for the whole Sangha, the groups it is made of and the membership cards.$t$,
     'ORGANIZATION_VIEW', 'en', 1307),
    ('ADMIN_DASH_PATHA_MAHILA', 'ADMIN', 'Dashboards', 'The Patha Chakra and Mahila Parichalana Mandali dashboards',
     $t$What these two dashboards show and what they leave out.$t$,
     'ORGANIZATION_VIEW', 'en', 1308),
    ('ADMIN_DASH_GOVERNANCE', 'ADMIN', 'Dashboards', 'The Governance card on a dashboard',
     $t$The governing groups, their office bearers, the live election tag and the Show all members window.$t$,
     'GOVERNANCE_VIEW', 'en', 1309),
    ('ADMIN_DASH_CORRESPONDENCE', 'ADMIN', 'Dashboards', 'The Correspondence card on a dashboard',
     $t$The five newest letters in the organization's letter book.$t$,
     'CORRESPONDENCE_VIEW', 'en', 1310),
    ('ADMIN_DASH_WHO_SEES', 'ADMIN', 'Dashboards', 'Who can open which dashboard',
     $t$How your admin area decides which dashboards are in your menu.$t$,
     'ORGANIZATION_VIEW', 'en', 1311),

    ('MEMBER_DASH_TOUR', 'MEMBER', 'Dashboards', 'Organization dashboards section by section',
     $t$A walk down a dashboard page opened from your own dashboard. It names every box, number, table and button.$t$,
     NULL, 'en', 1260),
    ('MEMBER_DASH_OPEN', 'MEMBER', 'Dashboards', 'Opening an organization dashboard',
     $t$When the Dashboards menu shows, and how to move from one organization to another.$t$,
     NULL, 'en', 1261),
    ('MEMBER_DASH_NUMBERS', 'MEMBER', 'Dashboards', 'What the numbers on a dashboard mean',
     $t$Where each number comes from, for a Sakha, an Anchalika or Zilla, and the Kendra.$t$,
     NULL, 'en', 1262),
    ('MEMBER_DASH_ATTENDANCE', 'MEMBER', 'Dashboards', 'Attendance on a Sakha dashboard and the full attendance list',
     $t$The Attendance card, Top Attendance and View Full Attendance.$t$,
     NULL, 'en', 1263),
    ('MEMBER_DASH_GOVERNANCE', 'MEMBER', 'Dashboards', 'Governance and Correspondence on a dashboard',
     $t$The governing groups, the live election tag, Show all members and the list of letters.$t$,
     NULL, 'en', 1264)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== ADMIN: tour =====
    ('ADMIN_DASH_TOUR', 1, $s$A dashboard is a page of numbers about one organization. It opens in the Admin Console. Look in the left menu, under the "Dashboards" group. The title at the top names the kind of organization. It reads "Kendra Dashboard", "Anchalika Dashboard", "Zilla Dashboard", "Sakha Dashboard", "Patha Chakra Dashboard" or "Mahila Parichalana Mandali Dashboard". A round spinner shows while the numbers load. If the page cannot load, a red message shows instead. It can read "No organization specified." or give the reason the server sent.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 2, $s$Look at the top of the page for a list called "Viewing". It shows only when you may look at more than one organization of the same kind. A note such as "2 in your scope" sits beside it. Pick another name in the list. That organization opens. If you have only one, the list does not show.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 3, $s$The part under the Viewing list depends on the kind of organization. A Sakha is a local branch. A Sakha or a Sakha Asana gets the Sakha layout. An Anchalika or a Zilla gets one shared layout. The Kendra, a Patha Chakra and a Mahila Sangha each have their own. The next steps go down the page from top to bottom.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 4, $s$SAKHA LAYOUT. The heading reads "Sakha Dashboard — " and then the Sakha's name. Under it you see "Anchalika/Zilla: " and the name of the Anchalika or Zilla the Sakha belongs to. The name is blank when it has none.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 5, $s$You see six boxes with numbers. They are Total Members, Parichay Patra Holders, "Darshaks (Probationary + Visiting)", Families, Renewals Due and Attendance. Renewals Due always shows a dash and a grey tag "Not tracked yet". Attendance shows a percentage. If there is no percentage yet, it shows a dash and the tag "Not tracked yet". A dash means the number could not be read. A real zero shows as 0. See "What the numbers on a Sakha dashboard mean".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 6, $s$Find the blue Darshak card. Its heading is "Darshak". A grey tag "Total Registered: " and a number sit on the right. Under it are three counts. They are "Probationary Members:", "Members from other Sakha:" and "New Visitors:". Then you see "Most recent puja: " and a date. If the latest puja had Darshak visitors, a small table follows. Its columns are Name, Type, From and ID. It shows five rows. Press the button "Show more (" and a number ")" to see the rest. The button then reads "Show less". If no puja is recorded, the card says "No Weekly Sangha Puja recorded yet." See "Reading the Darshak card and the attendance figures of a Sakha".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 7, $s$Find Top Attendance. It is a table of the five members with the best attendance. Its columns are #, ID, Name, Type, Status, Remarks and Attendance. At the top right is the link "View Full Attendance →". Press it to open the full list. See "Opening the full attendance list of a Sakha". An empty table says "No members found." Only an admin who may view attendance sees this card.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 8, $s$Find Quick Actions. It has four big buttons: Add Member, Renew, Attendance and Transfer. See "Using the Quick Actions on a Sakha dashboard".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 9, $s$Find Recent Members. It is a table with Sangha Sevi ID, Name, Type, Status and Joined. It lists the five newest members, newest first. If there are none, it says "No members yet".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 10, $s$ANCHALIKA AND ZILLA LAYOUT. The heading reads "Anchalika Dashboard — " or "Zilla Dashboard — " and then the name. Under it you see "Sakhas under jurisdiction: " and a number. You see six boxes. They are Sakha Sanghas, Total Members, Total Parichay Patra, Total Darshak and Families. The sixth box is different. On a Zilla it is "Renewals Due". On an Anchalika it is "Mahila Sanghas". A grey note tells you how Total Members is counted. It is the Parichay Patra holders plus the Darshaks. Each member is counted at their own home Sakha. So nobody is counted twice.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 11, $s$Find the table headed "Sakha Sanghas — " and then the organization's name. Its columns are Sakha Sangha, Members, Families, Attendance and Renewals Due. A Total row sits at the bottom. Each Sakha name is a link. Press it to open that Sakha's own dashboard. If there are none, the table says "No Sakhas under this organization yet". See "The Anchalika and Zilla dashboards".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 12, $s$Look under "Anchalika Insights" or "Zilla Insights". You see two cards, "Largest Sakha" and "Smallest Sakha". Each card gives a name and a number of members. Look under "Alerts". A blue box says "No alerts yet". It also says that renewals are not tracked yet, so no renewal alerts can be made.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 13, $s$KENDRA LAYOUT. The heading is "Kendra Dashboard". Under it you see the Kendra's name and " — Central Administration". Four boxes follow. They are Active Members, Parichay Patra Holders, "Darshaks (Probationary)" and Families. Next comes the heading "Constituent Bodies" with eight boxes. They are Anchalika Sanghas, Zilla Sanghas, Sakha Sanghas, Patha Chakras, Paribarik Sanghas, Kumari Sanghas, Mahila Sanghas and Sevak Sanghas. Last comes "Membership and Renewal" with three cards. They are Renewal Status, Weekly Attendance and Darshak. See "The Kendra dashboard".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 14, $s$PATHA CHAKRA LAYOUT. The heading reads "Patha Chakra Dashboard — " and then the name. Under it you see "Kendra: " and the parent's name. Three boxes follow: Organization Code, Status and Type. Next comes "Membership" with Total Members, Total Parichay Patra and Total Darshak. A grey note follows. Then you see a card "Study Circle Sessions & Attendance" with the tag "Not implemented". See "The Patha Chakra and Mahila Parichalana Mandali dashboards".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 15, $s$MAHILA LAYOUT. The heading reads "Mahila Parichalana Mandali — " and then the name. Under it you see "Kendra: " or "Sakha Sangha: " and the parent's name. Three boxes follow: Organization Code, Status and Scope. Scope says Central or Local. Last comes a card "Mahila Membership" with the tag "Not implemented".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 16, $s$ATTENDANCE. This is for a Sakha only. It sits below Recent Members. You see the heading "Attendance" and one card. The card shows the percentage and "Attendance (all time)". Then it shows Present, Absent, Excused and Puja Events. A bar shows the percentage. An admin who may view attendance sees this card.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 17, $s$GOVERNANCE. Every kind of organization has it. You see the heading "Governance" and one card for each governing group. A Sakha with no Mahila group shows a dashed card "Mahila Parichalana Mandali". It says "Not yet constituted for this Sakha." See "The Governance card on a dashboard".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 18, $s$CORRESPONDENCE. It is the last part of the page. You see the heading "Correspondence" and a grey count such as "3 records". A table follows. Its columns are Reference No., Direction, Date, Subject and Status. See "The Correspondence card on a dashboard".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 19, $s$The numbers refresh by themselves a little after the records change. Sometimes you are busy on the page. For example, the "Show all members" window may be open. Then a dark bar shows at the bottom. It says "This view has new updates" and has a Refresh button. Press Refresh. The page reads the numbers again. The attendance cards of a Sakha refresh on their own.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 20, $s$Nothing on a dashboard changes any record. Some buttons take you to another page. They are the Sakha names in an Anchalika or Zilla table, Add Member and Attendance in Quick Actions, and View Full Attendance.$s$, NULL, NULL),

    -- ===== ADMIN: opening =====
    ('ADMIN_DASH_OPEN', 1, $s$Look at the left menu. Open the group "Dashboards". It has one entry for each kind of organization you may look at. The kinds are Kendra, Anchalika, Zilla, Sakha, Patha Chakra and Mahila Parichalana Mandali. Press an entry. The first organization of that kind opens. The names are in A to Z order.$s$, NULL, NULL),
    ('ADMIN_DASH_OPEN', 2, $s$Sometimes a small number sits beside an entry. It tells you how many organizations of that kind you may look at. The entry opens the first one. To reach the others, use the Viewing list. Step 4 shows how.$s$, NULL, NULL),
    ('ADMIN_DASH_OPEN', 3, $s$There is another way. Go to the Organizations page. Find the card of the organization you want. Press View Dashboard. Its dashboard opens.$s$, NULL, NULL),
    ('ADMIN_DASH_OPEN', 4, $s$Look at the Viewing list at the top of an open dashboard. It shows only when you may look at more than one organization of this kind. Pick a name in the list. That organization opens. The number beside the list tells you how many there are. It can read "3 in your scope".$s$, NULL, NULL),
    ('ADMIN_DASH_OPEN', 5, $s$Open an Anchalika or Zilla dashboard. Press a Sakha's name in the table. That Sakha's dashboard opens. The top bar reads "Sakha Dashboard". To go back, press the Anchalika or Zilla entry in the Dashboards menu. You can also use the Viewing list when it shows.$s$, NULL, NULL),
    ('ADMIN_DASH_OPEN', 6, $s$Sometimes a dashboard is outside your area. Then the page shows a red message. It can read "You can only view organizations within your admin scope." Sometimes your account may not view organizations. Then the message starts with "Permission required:".$s$, NULL, NULL),
    ('ADMIN_DASH_OPEN', 7, $s$Press the refresh button of your browser. The page opens again on the same organization. The page address remembers the organization.$s$, NULL, NULL),

    -- ===== ADMIN: Sakha numbers =====
    ('ADMIN_DASH_SAKHA_NUMBERS', 1, $s$Total Members counts everyone who attends this Sakha. First come the members whose home Sakha this is. They are the Parichay Patra holders and the Sakha's own Darshaka members. Then come the visiting Darshaks. They hold their Parichay Patra at another Sakha. They attend here with approval.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 2, $s$Parichay Patra Holders counts the members whose home Sakha this is. It leaves out the Darshaka (probationary) members. Every membership type except Darshaka has a Parichay Patra.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 3, $s$Darshaks (Probationary + Visiting) counts two groups. One group is the Sakha's own Darshaka members. The other group is members from other Sakhas who attend here now.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 4, $s$Families counts the families that belong to this Sakha. At 500 or more it shows "500+". That means "at least 500".$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 5, $s$Renewals Due always shows a dash on a Sakha dashboard. The tag "Not tracked yet" sits beside it.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 6, $s$Attendance is the all-time attendance percentage of this Sakha. Take Present. Divide it by Present plus Absent. Use every Weekly Sangha Puja recorded. Excused absences are left out. You may see a dash and "Not tracked yet". That happens when there is no percentage yet. It also happens when you may not view attendance.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 7, $s$A dash instead of a number means the number could not be read. For example, your account may not view members or families. A dash is never a real zero. A real zero is written 0.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 8, $s$Recent Members lists five members of this Sakha. They have the latest joining dates. The newest is first. Type shows Darshaka for a probationary member. Status is the status of the membership. Joined is the joining date. It is written like "15 Jan 2000".$s$, NULL, NULL),

    -- ===== ADMIN: Sakha attendance =====
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 1, $s$The Darshak card, the Attendance card and Top Attendance come from the attendance records. You need to be an admin who may view attendance. Without that, the Darshak card shows zeros. It says "No Weekly Sangha Puja recorded yet." It says this even when pujas exist.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 2, $s$The Darshak card looks at the latest Weekly Sangha Puja of the Sakha. Its date is written after "Most recent puja: ". The card puts the people marked at that puja into three groups.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 3, $s$"Probationary Members:" counts the Sakha's own Darshaka (probationary) members marked at that puja. In the small table they have the tag "Darshak".$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 4, $s$"Members from other Sakha:" counts visitors who have an approved Darshak registration at this Sakha. The member asked for it with Apply for Darshak. These visitors have the tag "Other Sakha".$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 5, $s$"New Visitors:" counts the other visitors marked as Darshak at that puja. They have no approval. They have the tag "New Visitor".$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 6, $s$"Total Registered:" sits at the top right of the card. It is the three counts added together. In the small table, From is the home organization of the visitor. ID shows the Sangha Sevi ID, then a slash, then the local Sakha number. It shows a dash when there is no local number.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 7, $s$The table shows five rows. Sometimes there are more. Press "Show more (" and the number of extra rows ")". All rows show. Press "Show less". You go back to five rows.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 8, $s$Look at the Attendance card under Recent Members. It shows the percentage "Attendance (all time)". Then it shows Present, Absent, Excused and Puja Events. Puja Events is the number of Weekly Sangha Pujas held. A bar shows the percentage.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 9, $s$Top Attendance lists five members of the Sakha. They have the highest percentages. The best is first. A member who was never marked comes last. The # column is the rank. ID shows the Sangha Sevi ID, a slash and the local Sakha number. Type shows Darshaka for a probationary member. For others it shows the type code in capital letters. For example, it shows REGULAR.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 10, $s$Status shows the last three puja results of the member. The newest is first. They show as small coloured letters. P means Present. A means Absent. L means an excused absence. Point at a letter. You see the puja date. A dash means there is no result in that place. Remarks shows the remark from the latest puja only. Attendance is the percentage of that member. Take Present. Divide it by Present plus Absent. Excused absences are left out. A dash means the member was never marked.$s$, NULL, NULL),

    -- ===== ADMIN: full attendance =====
    ('ADMIN_DASH_FULL_ATTENDANCE', 1, $s$Open a Sakha dashboard. Look at the top right of the Top Attendance card. Press "View Full Attendance →". The link shows only when the Sakha has members. It also needs you to be an admin who may view attendance.$s$, NULL, NULL),
    ('ADMIN_DASH_FULL_ATTENDANCE', 2, $s$The page changes in the same Admin Console. A new page opens. Its heading is "Attendance — " and then the Sakha's name. A line under it shows "Weekly Sangha Puja · ". Then it shows the date of the latest puja, a dot and the number of members.$s$, NULL, NULL),
    ('ADMIN_DASH_FULL_ATTENDANCE', 3, $s$Find the search box. It reads "Search by name, Sangha Sevi ID, or local Sakha number…". Type at least 2 letters or digits. The list gets shorter. With fewer than 2, everyone shows. Press the × at the right of the box. The box clears.$s$, NULL, NULL),
    ('ADMIN_DASH_FULL_ATTENDANCE', 4, $s$Look at the table. Its columns are ID, Name, Type, Status, Remarks and Attendance. They mean the same as in Top Attendance. The table lists every member of the Sakha. The best percentage is first. If nobody matches, it says "No members found."$s$, NULL, NULL),
    ('ADMIN_DASH_FULL_ATTENDANCE', 5, $s$Press "← Back" at the top left. You return to the dashboard.$s$, NULL, NULL),

    -- ===== ADMIN: quick actions =====
    ('ADMIN_DASH_QUICK_ACTIONS', 1, $s$Find Quick Actions on a Sakha dashboard. They sit under Top Attendance. You see four big buttons.$s$, NULL, NULL),
    ('ADMIN_DASH_QUICK_ACTIONS', 2, $s$Press Add Member. The Create Person page of the Admin Console opens. Only an admin who may manage users can use that page.$s$, NULL, NULL),
    ('ADMIN_DASH_QUICK_ACTIONS', 3, $s$Renew is grey. Point at it. It says "Coming soon". It does nothing.$s$, NULL, NULL),
    ('ADMIN_DASH_QUICK_ACTIONS', 4, $s$Press Attendance. If you may view attendance, the Weekly Sangha Puja page opens. If you may not, the button is grey and says "Coming soon".$s$, NULL, NULL),
    ('ADMIN_DASH_QUICK_ACTIONS', 5, $s$Transfer is grey. Point at it. It says "Coming soon". It does nothing.$s$, NULL, NULL),

    -- ===== ADMIN: Anchalika / Zilla =====
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 1, $s$Look at the line under the heading, "Sakhas under jurisdiction: ". Look at the first box, Sakha Sanghas. Both show the same number. It is the number of rows in the table below. Those rows are the organizations directly under this Anchalika or Zilla.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 2, $s$Total Members is Total Parichay Patra plus Total Darshak. Each member is counted at their own home Sakha. It counts every Sakha anywhere beneath this organization. A member may visit a Sakha here as a Darshak. That member is still counted at the home Sakha. So nobody is counted twice. Sometimes those two numbers could not be read. Then Total Members is the sum of the Members column of the table.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 3, $s$Families is the sum of the Families column of the table. A family is counted at the Sakha where most of its members belong.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 4, $s$Look at the last box. On a Zilla it is Renewals Due. It is the number of renewal requests still waiting for a decision. They are for members of the Sakhas beneath it. On an Anchalika the last box is Mahila Sanghas. It is the number of Mahila Sangha organizations beneath it.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 5, $s$Look at the table. Members and Families are counted for each Sakha Sangha row. Each count includes every Sakha beneath that row. Attendance is the all-time percentage. Take Present. Divide it by Present plus Absent. It uses the Weekly Sangha Pujas of the Sakhas under that row. It shows a dash when none is recorded. Renewals Due is always a dash in this table. The Total row adds up Members and Families. The other two columns stay as dashes.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 6, $s$Press a name in the first column. That organization's own dashboard opens.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 7, $s$"Largest Sakha" names the row with the most members. "Smallest Sakha" names the row with the fewest. Each one is followed by " — " and the number of members. They show only when the table has rows.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 8, $s$"Alerts" always says "No alerts yet": "Renewal tracking isn't implemented yet, so no renewal alerts can be generated. Attendance is tracked (see the Attendance column above) but doesn't yet generate its own alerts here."$s$, NULL, NULL),

    -- ===== ADMIN: Kendra =====
    ('ADMIN_DASH_KENDRA', 1, $s$Active Members is Parichay Patra Holders plus Darshaks (Probationary). It counts every Sakha beneath the Kendra. Each member is counted at their own home Sakha. Sometimes those two numbers could not be read. Then Active Members adds up the member counts of the organizations directly under the Kendra.$s$, NULL, NULL),
    ('ADMIN_DASH_KENDRA', 2, $s$Parichay Patra Holders counts members who are not Darshaka. "Darshaks (Probationary)" counts Darshaka members only. Families is the sum of the family counts of the organizations directly under the Kendra.$s$, NULL, NULL),
    ('ADMIN_DASH_KENDRA', 3, $s$Look at Constituent Bodies. Each box counts the active organizations of one kind in the whole Kendra. The kinds are Anchalika Sanghas, Zilla Sanghas, Sakha Sanghas, Patha Chakras, Paribarik Sanghas, Kumari Sanghas, Mahila Sanghas and Sevak Sanghas. A Sakha Asana counts as a Sakha. A dash means the number could not be read.$s$, NULL, NULL),
    ('ADMIN_DASH_KENDRA', 4, $s$Renewal Status says "Not tracked yet". It has the tag "Not implemented".$s$, NULL, NULL),
    ('ADMIN_DASH_KENDRA', 5, $s$Weekly Attendance depends on the pujas. Once a Weekly Sangha Puja is recorded, it says "Attendance: " and a percentage. The percentage is Present divided by Present plus Absent over all Sakhas. It shows a dash if there is no percentage yet. Before any puja is recorded, it says "Not tracked yet" with the tag "Not implemented".$s$, NULL, NULL),
    ('ADMIN_DASH_KENDRA', 6, $s$The Darshak card shows "Probationary Members: " and a number. A grey note says: "Aggregated across every Sakha in this Kendra. Card-holders visiting another Sakha as Darshaks are counted at their home Sakha only — open that Sakha's dashboard for its visiting-Darshak figure."$s$, NULL, NULL),
    ('ADMIN_DASH_KENDRA', 7, $s$Look under these cards. You see the Governance card. It shows the governing groups of the whole Sangha. See "The Governance card on a dashboard". Then comes Correspondence.$s$, NULL, NULL),

    -- ===== ADMIN: Patha Chakra / Mahila =====
    ('ADMIN_DASH_PATHA_MAHILA', 1, $s$On a Patha Chakra dashboard, the boxes Organization Code, Status and Type show the details of the organization. A dash shows where one is missing.$s$, NULL, NULL),
    ('ADMIN_DASH_PATHA_MAHILA', 2, $s$Look under "Membership". Total Members, Total Parichay Patra and Total Darshak normally read 0. The page tells you why. A Patha Chakra is a study circle. It sits directly under the Kendra. It has no branch organizations. Members are registered at a Sakha Sangha, never at a Patha Chakra. The zeros are made on purpose. They do not mean registrations are missing.$s$, NULL, NULL),
    ('ADMIN_DASH_PATHA_MAHILA', 3, $s$The card "Study Circle Sessions & Attendance" says "Not tracked yet — no session/attendance module exists for Patha Chakra." It has the tag "Not implemented".$s$, NULL, NULL),
    ('ADMIN_DASH_PATHA_MAHILA', 4, $s$The Mahila Parichalana Mandali page is for a Mahila Sangha organization. Its boxes are Organization Code, Status and Scope. Scope says "Central" when the Mahila Sangha sits directly under the Kendra. Scope says "Local" when it sits under a Sakha Sangha.$s$, NULL, NULL),
    ('ADMIN_DASH_PATHA_MAHILA', 5, $s$The card "Mahila Membership" says "Not tracked yet — Mahila Sangha membership is not linked in the membership module." It has the tag "Not implemented".$s$, NULL, NULL),
    ('ADMIN_DASH_PATHA_MAHILA', 6, $s$A local Mahila Sangha has a governing group. It shows in the Governance card of that dashboard. The central Mahila Sangha has a governing group too. It belongs to the whole Sangha. So it does not show on the Mahila dashboard. It shows on the Kendra dashboard.$s$, NULL, NULL),
    ('ADMIN_DASH_PATHA_MAHILA', 7, $s$An admin with the Mahila Sangha role sees an entry "Mahila Parichalana Mandali" in the Dashboards menu.$s$, NULL, NULL),

    -- ===== ADMIN: governance card =====
    ('ADMIN_DASH_GOVERNANCE', 1, $s$The Governance card shows under the heading "Governance". It shows only when there is at least one governing group to show. If there is none, nothing is drawn.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 2, $s$On the Kendra dashboard the card shows the governing groups of the whole Sangha. Examples are the Kendra Governing Body, the Advisory Board and the central Mahila Parichalana Mandali. Any admin who can open the Kendra dashboard sees them.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 3, $s$On every other dashboard the card shows the governing groups of that organization. You need to be an admin who may view governance. Without that, the card is not drawn.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 4, $s$Each group is one coloured card. At the top you see the name of the group and a small tag. The tag reads "NSS-wide" for a group of the whole Sangha. It reads "Your Sakha" for a group that belongs to one organization.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 5, $s$Look under the name. You see the number of members, such as "1 member" or "5 members". You also see a status tag, the type of the group and the organization it belongs to.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 6, $s$Sometimes voting is open in an election for the group. Then a tag shows. It reads "Live election: " and the name of the election.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 7, $s$Look at the table. Its columns are Position, Name, Sangha Sevi ID, Sakha, Anchalika / Zilla, Since and Term Ends. Since and Term Ends show a month and a year. They show a dash when empty. A tag "ex-officio" beside a position means the seat is held because of another office. If nobody holds that seat, its Name shows "Vacant". Sometimes the usual holder is away and someone acts in their place. Then "Absent — Acting: " and that person's name show under the Name. An empty group says "No current members on record for this body."$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 8, $s$The table lists at most nine people. President and Secretary are always first. A group may have more people. Then a button shows under the table. It reads "Show all " and the number " members".$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 9, $s$Press that button. A window opens. Its title is the name of the group. A line shows such as "9 of 14 members". Find the search box. It reads "Search name, position, Sangha Sevi ID, Sakha…". Type there. The list gets shorter. The window lists Position, Office Bearer and Sakha for everyone. The Office Bearer column also shows the Sangha Sevi ID. If nobody matches, it says "No members match that Sakha filter."$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 10, $s$Press the cross at the top right of the window. The window closes. You can also press the dark area outside it. While the window is open, the page does not reload by itself.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 11, $s$Look below the governing group cards on a Sakha dashboard. A Sakha may have no Mahila group. Then a dashed card "Mahila Parichalana Mandali" shows. It says "Not yet constituted for this Sakha." It also gives the note "An NSS admin or this Sakha's admin can create it via Governance → Bodies."$s$, NULL, NULL),

    -- ===== ADMIN: correspondence card =====
    ('ADMIN_DASH_CORRESPONDENCE', 1, $s$The Correspondence card is the last part of a dashboard. Only an admin who may view or manage correspondence sees it.$s$, NULL, NULL),
    ('ADMIN_DASH_CORRESPONDENCE', 2, $s$The card lists five entries. They are the newest entries in the letter book of the organization you are viewing. The newest date is first. A grey count sits at the top right. It is the total number of entries in that letter book. It reads "1 record" or "7 records".$s$, NULL, NULL),
    ('ADMIN_DASH_CORRESPONDENCE', 3, $s$The columns are Reference No., Direction, Date, Subject and Status. Direction is INWARD or OUTWARD. Status shows as saved. Examples are REGISTERED, PENDING_ACTION, ACTIONED and CLOSED.$s$, NULL, NULL),
    ('ADMIN_DASH_CORRESPONDENCE', 4, $s$If the letter book has no entries, the table says "No correspondence recorded for this organization yet." Sometimes the organization is outside your area. Then the list is empty. No error shows.$s$, NULL, NULL),
    ('ADMIN_DASH_CORRESPONDENCE', 5, $s$To open or write a letter, use the Correspondence page of the Admin Console. This card is only for reading.$s$, NULL, NULL),

    -- ===== ADMIN: who sees =====
    ('ADMIN_DASH_WHO_SEES', 1, $s$A dashboard needs two things. You need the permission to view organizations. The organization must also be inside your admin area.$s$, NULL, NULL),
    ('ADMIN_DASH_WHO_SEES', 2, $s$Some admins see every kind of dashboard. They are the admin for the whole Sangha, the NSS ERP Administrator and an admin with the Kendra scope. In each menu entry they see every organization of that kind.$s$, NULL, NULL),
    ('ADMIN_DASH_WHO_SEES', 3, $s$An admin for one Sakha sees only the Sakha entry. It holds that Sakha. An Anchalika or Zilla admin sees their own organization. They also see every Sakha beneath it. The menu has one entry for each kind of organization that you have at least one of in your area.$s$, NULL, NULL),
    ('ADMIN_DASH_WHO_SEES', 4, $s$An admin with the Mahila Sangha role reaches every Mahila Sangha. Local ones are included. That admin sees the entry "Mahila Parichalana Mandali".$s$, NULL, NULL),
    ('ADMIN_DASH_WHO_SEES', 5, $s$Inside a dashboard, each card needs its own permission. The Members and Darshak numbers need the permission to view members. Attendance needs the permission to view attendance. The Governance card needs the permission to view governance. The Kendra dashboard is the one exception. The Correspondence card needs the permission to view correspondence. A card you may not use shows a dash, shows zeros or is left out. No error shows.$s$, NULL, NULL),
    ('ADMIN_DASH_WHO_SEES', 6, $s$The menu of the member dashboard page also has an Advisory Board dashboard. It is for the admins of the whole Sangha and the Advisory Board admin. It is not one of the dashboards in this guide.$s$, NULL, NULL),

    -- ===== MEMBER: tour =====
    ('MEMBER_DASH_TOUR', 1, $s$An organization dashboard is a page of numbers about one organization. Open it from your own dashboard page. Look in the left menu, under the "Dashboards" group. The title at the top names the kind of organization. For example, it reads "Sakha Dashboard". A Sakha is a local branch. A round spinner shows while the numbers load. If the page cannot load, a red message shows instead.$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 2, $s$Look at the top of the page for a list called "Viewing". It shows only when you may look at more than one organization of the same kind. A note such as "2 in your scope" sits beside it. Pick another name. That organization opens.$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 3, $s$SAKHA LAYOUT. The heading reads "Sakha Dashboard — " and then the Sakha's name. Under it you see "Anchalika/Zilla: " and its parent. You see six boxes. They are Total Members, Parichay Patra Holders, "Darshaks (Probationary + Visiting)", Families, Renewals Due and Attendance. Renewals Due always shows a dash with the tag "Not tracked yet". Attendance shows a percentage. If there is none, it shows a dash with "Not tracked yet".$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 4, $s$Find the Darshak card. Its heading is "Darshak". It has the tag "Total Registered: " and a number. It shows three counts: "Probationary Members:", "Members from other Sakha:" and "New Visitors:". It shows the line "Most recent puja: " and a date. A small table follows. Its columns are Name, Type, From and ID. Use "Show more (" and a number ")" to see more rows. Use "Show less" to see fewer. If no puja is recorded, the card says "No Weekly Sangha Puja recorded yet."$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 5, $s$Find Recent Members. It shows Sangha Sevi ID, Name, Type, Status and Joined for the five newest members. If there are none, it says "No members yet".$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 6, $s$ANCHALIKA AND ZILLA LAYOUT. The heading reads "Anchalika Dashboard — " or "Zilla Dashboard — " and then the name. You also see "Sakhas under jurisdiction: " and a number. The boxes are Sakha Sanghas, Total Members, Total Parichay Patra, Total Darshak, Families, and one more. The last box is "Renewals Due" on a Zilla. It is "Mahila Sanghas" on an Anchalika. A table follows. Its title is "Sakha Sanghas — " and then the name. Its columns are Sakha Sangha, Members, Families, Attendance and Renewals Due. It has a Total row. Press a Sakha's name. Its dashboard opens. Then you see "Anchalika Insights" or "Zilla Insights" with "Largest Sakha" and "Smallest Sakha". Then you see "Alerts", which says "No alerts yet".$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 7, $s$KENDRA LAYOUT. The heading is "Kendra Dashboard", then the name and " — Central Administration". The boxes are Active Members, Parichay Patra Holders, "Darshaks (Probationary)" and Families. Next comes "Constituent Bodies" with eight boxes. They are Anchalika Sanghas, Zilla Sanghas, Sakha Sanghas, Patha Chakras, Paribarik Sanghas, Kumari Sanghas, Mahila Sanghas and Sevak Sanghas. Last comes "Membership and Renewal" with three cards. They are Renewal Status, Weekly Attendance and Darshak.$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 8, $s$PATHA CHAKRA LAYOUT. The heading is "Patha Chakra Dashboard — " and then the name. The boxes are Organization Code, Status and Type. Then comes "Membership" with Total Members, Total Parichay Patra and Total Darshak. They normally read 0. The page explains why. Last is a card "Study Circle Sessions & Attendance" with the tag "Not implemented".$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 9, $s$MAHILA LAYOUT. The heading is "Mahila Parichalana Mandali — " and then the name. The boxes are Organization Code, Status and Scope. Scope says Central or Local. Last is a card "Mahila Membership" with the tag "Not implemented".$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 10, $s$ATTENDANCE. This is for a Sakha only. You need to be someone who may view attendance. Then you see the heading "Attendance" and a card. The card shows the percentage "Attendance (all time)". It shows Present, Absent, Excused and Puja Events, and a bar. Under it is a "Top Attendance" table of five members. It has the link "View Full Attendance →". See "Attendance on a Sakha dashboard and the full attendance list".$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 11, $s$GOVERNANCE and CORRESPONDENCE close the page. They look the same as in the Admin Console. See "Governance and Correspondence on a dashboard".$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 12, $s$The numbers refresh by themselves a little after the records change. Sometimes something is open on the page. For example, the Show all members window may be open. Then a dark bar shows at the bottom. It says "This view has new updates" and has a Refresh button. Press Refresh. The page reads the numbers again.$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 13, $s$Nothing on these pages changes any record. The member page has no Quick Actions buttons.$s$, NULL, NULL),

    -- ===== MEMBER: opening =====
    ('MEMBER_DASH_OPEN', 1, $s$Look at the left menu of your dashboard page. The group "Dashboards" shows only for a person with an admin or office role. That role must cover an organization. An ordinary member without such a role does not see it.$s$, NULL, NULL),
    ('MEMBER_DASH_OPEN', 2, $s$The group has one entry for each kind of organization your role covers. The kinds are Kendra, Anchalika, Zilla, Sakha, Patha Chakra and Mahila Parichalana Mandali. A person with a whole-Sangha role gets the Kendra entry. A small number beside an entry tells you how many organizations of that kind you cover.$s$, NULL, NULL),
    ('MEMBER_DASH_OPEN', 3, $s$Press an entry. The first organization of that kind opens. To move to another one, use the "Viewing" list. On an Anchalika or Zilla dashboard, you can also press a Sakha's name in the table.$s$, NULL, NULL),
    ('MEMBER_DASH_OPEN', 4, $s$The numbers are read through your role. Sometimes the organization is outside the area your role covers. Then the page shows a red message. It can read "You can only view organizations within your admin scope." Sometimes your role lacks the permission. Then the message starts with "Permission required:".$s$, NULL, NULL),
    ('MEMBER_DASH_OPEN', 5, $s$Press the refresh button of your browser. The page opens again on the same organization.$s$, NULL, NULL),

    -- ===== MEMBER: numbers =====
    ('MEMBER_DASH_NUMBERS', 1, $s$Look at a Sakha dashboard. Total Members counts the members whose home Sakha this is. It also counts visiting Darshaks who attend here with approval. Parichay Patra Holders counts home members who are not Darshaka. "Darshaks (Probationary + Visiting)" counts the Sakha's own Darshaka members and visiting members from other Sakhas. Families counts the families of the Sakha. It shows "500+" at 500 or more.$s$, NULL, NULL),
    ('MEMBER_DASH_NUMBERS', 2, $s$Attendance is Present divided by Present plus Absent. It uses every Weekly Sangha Puja of the Sakha. Excused absences are left out. You may see a dash with "Not tracked yet". That happens when there is no percentage. It also happens when you may not view attendance. Renewals Due always shows a dash with "Not tracked yet".$s$, NULL, NULL),
    ('MEMBER_DASH_NUMBERS', 3, $s$Look at an Anchalika or Zilla dashboard. Total Members is Total Parichay Patra plus Total Darshak. Each member is counted at their own home Sakha. It counts every Sakha beneath. So nobody is counted twice. Families is the sum of the Families column. "Renewals Due" on a Zilla is the number of renewal requests still waiting. "Mahila Sanghas" on an Anchalika is the number of Mahila Sangha organizations beneath it. In the table, Members and Families are counted for each row. Each count includes everything beneath that row. Attendance is the percentage for the Sakhas under that row.$s$, NULL, NULL),
    ('MEMBER_DASH_NUMBERS', 4, $s$Look at the Kendra dashboard. Active Members is Parichay Patra Holders plus Darshaks (Probationary). Each box under Constituent Bodies counts the active organizations of one kind. Weekly Attendance shows "Attendance: " and a percentage once pujas are recorded. Before that it shows "Not tracked yet". Renewal Status always shows "Not tracked yet".$s$, NULL, NULL),
    ('MEMBER_DASH_NUMBERS', 5, $s$A dash instead of a number means the number could not be read for your role. A real zero is written 0.$s$, NULL, NULL),

    -- ===== MEMBER: attendance =====
    ('MEMBER_DASH_ATTENDANCE', 1, $s$The Attendance card and Top Attendance show only if you may view attendance. Without that, the Darshak card shows zeros. It also says "No Weekly Sangha Puja recorded yet."$s$, NULL, NULL),
    ('MEMBER_DASH_ATTENDANCE', 2, $s$The Attendance card shows the percentage "Attendance (all time)". It shows Present, Absent, Excused and Puja Events, and a bar. Top Attendance lists the five members with the highest percentages. Its columns are #, ID, Name, Type, Status, Remarks and Attendance.$s$, NULL, NULL),
    ('MEMBER_DASH_ATTENDANCE', 3, $s$The Status column shows the last three puja results as letters. The newest is first. P means Present. A means Absent. L means an excused absence. Point at a letter. You see its date. A dash means there is no result. Remarks is the remark from the latest puja only.$s$, NULL, NULL),
    ('MEMBER_DASH_ATTENDANCE', 4, $s$Press "View Full Attendance →". You see everyone. The page changes in the same place. Its heading is "Attendance — " and then the Sakha's name. A line shows "Weekly Sangha Puja · ". Then it shows the date of the latest puja and the number of members.$s$, NULL, NULL),
    ('MEMBER_DASH_ATTENDANCE', 5, $s$Find the search box. It reads "Search by name, Sangha Sevi ID, or local Sakha number…". Type at least 2 letters or digits. The list gets shorter. Press the × to clear the box. If nobody matches, it says "No members found."$s$, NULL, NULL),
    ('MEMBER_DASH_ATTENDANCE', 6, $s$Press "← Back". You return to the dashboard.$s$, NULL, NULL),
    ('MEMBER_DASH_ATTENDANCE', 7, $s$The Darshak card looks at the latest puja. It puts the people marked there into three groups. "Probationary Members:" are the Sakha's own Darshaka members. They have the tag "Darshak". "Members from other Sakha:" are visitors with an approved Darshak registration here. They have the tag "Other Sakha". "New Visitors:" are the other visitors. They have the tag "New Visitor". "Total Registered:" is the three counts added together.$s$, NULL, NULL),

    -- ===== MEMBER: governance and correspondence =====
    ('MEMBER_DASH_GOVERNANCE', 1, $s$The heading "Governance" shows when there is a governing group to show. You see one card for each group. A card shows the name, a tag ("NSS-wide" or "Your Sakha"), the number of members, a status tag, the type and the organization. On the Kendra dashboard the groups are those of the whole Sangha. On other dashboards you need the permission to view governance.$s$, NULL, NULL),
    ('MEMBER_DASH_GOVERNANCE', 2, $s$A tag shows while voting is open for that group. It reads "Live election: " and the name of the election.$s$, NULL, NULL),
    ('MEMBER_DASH_GOVERNANCE', 3, $s$The table has Position, Name, Sangha Sevi ID, Sakha, Anchalika / Zilla, Since and Term Ends. A tag "ex-officio" means the seat is held because of another office. An empty seat shows "Vacant". Sometimes someone acts for the usual holder. Then "Absent — Acting: " and a name show. An empty group says "No current members on record for this body."$s$, NULL, NULL),
    ('MEMBER_DASH_GOVERNANCE', 4, $s$At most nine people are listed. President and Secretary are first. If there are more, press "Show all " and the number " members". A window opens. It has a search box ("Search name, position, Sangha Sevi ID, Sakha…"). It has the columns Position, Office Bearer and Sakha. Press the cross to close it. You can also press outside the window.$s$, NULL, NULL),
    ('MEMBER_DASH_GOVERNANCE', 5, $s$A Sakha may have no Mahila group. Then its dashboard shows a dashed card "Mahila Parichalana Mandali". It says "Not yet constituted for this Sakha."$s$, NULL, NULL),
    ('MEMBER_DASH_GOVERNANCE', 6, $s$The Correspondence list shows only if your role may view correspondence. It lists the five newest entries of the organization's letter book. The columns are Reference No., Direction, Date, Subject and Status. A grey count shows, such as "3 records". If the list is empty, it says "No correspondence recorded for this organization yet." You can only read it.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_DASH_DASH_SHOWN', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$Why does a tile show a dash instead of a number?$q$,
     $a$A dash means the number could not be read. For example, your account may not view members, families or attendance. Or the organization has no code. A dash is never a real zero. A real zero is written 0. A grey tag "Not tracked yet" marks numbers the system does not collect. Renewals Due on a Sakha dashboard is one.$a$, 'en', 1300),
    ('ADMIN_FAQ_DASH_MENU_ENTRIES', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$Why do I see only some entries in the Dashboards menu?$q$,
     $a$The menu has one entry for each kind of organization inside your admin area. A Sakha admin sees only Sakha. An Anchalika or Zilla admin sees their own entry and Sakha. Admins for the whole Sangha see every kind.$a$, 'en', 1301),
    ('ADMIN_FAQ_DASH_TOTALS_DIFFER', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$Why is Total Members on a Sakha dashboard larger than on the Anchalika or Zilla row for the same Sakha?$q$,
     $a$A Sakha dashboard also adds visiting Darshaks. They are members of other Sakhas who attend here with approval. The Anchalika, Zilla and Kendra numbers count each member once, at the home Sakha. So nobody is counted twice.$a$, 'en', 1302),
    ('ADMIN_FAQ_DASH_PATHA_ZERO', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$Why does a Patha Chakra dashboard show 0 members?$q$,
     $a$It is made that way on purpose. A Patha Chakra is a study circle directly under the Kendra. It has no branch organizations. Members are registered at a Sakha Sangha, never at a Patha Chakra. So the three membership numbers read 0.$a$, 'en', 1303),
    ('ADMIN_FAQ_DASH_NO_CARDS', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$Why is there no Governance, Correspondence or Attendance card on my dashboard?$q$,
     $a$Each card needs its own permission. You need to view governance, view correspondence and view attendance. The Kendra dashboard is the one exception for governance. A card you may not use is left out or shows zeros. The Governance card is also left out when the organization has no governing group on record.$a$, 'en', 1304),
    ('ADMIN_FAQ_DASH_PAL', 'ADMIN', 'ATTENDANCE_VIEW',
     $q$What do the letters P, A and L mean in the Status column?$q$,
     $a$They are the last three puja results of the member. The newest is first. P means Present. A means Absent. L means an excused absence. Point at a letter to see the date. A dash means there is no result in that place.$a$, 'en', 1305),

    ('MEMBER_FAQ_DASH_NO_MENU', 'MEMBER', NULL,
     $q$Why is there no Dashboards group in my menu?$q$,
     $a$The group shows only for a person with an admin or office role. That role must cover an organization.$a$, 'en', 1260),
    ('MEMBER_FAQ_DASH_DASH_SHOWN', 'MEMBER', NULL,
     $q$Why does a tile show a dash instead of a number?$q$,
     $a$A dash means the number could not be read for your role. A real zero is written 0. "Not tracked yet" marks numbers the system does not collect. Renewals Due on a Sakha dashboard is one.$a$, 'en', 1261),
    ('MEMBER_FAQ_DASH_FAMILIES_PLUS', 'MEMBER', NULL,
     $q$Why does Families show "500+"?$q$,
     $a$The page counts up to 500 families for a Sakha. At 500 it shows "500+". That means at least 500.$a$, 'en', 1262),
    ('MEMBER_FAQ_DASH_CHANGE_DATA', 'MEMBER', NULL,
     $q$Can I change anything on a dashboard?$q$,
     $a$No. A dashboard only shows numbers and lists. Press a Sakha's name or "View Full Attendance →". Another view opens. Nothing is changed.$a$, 'en', 1263)
ON CONFLICT (faq_code, language_code) DO NOTHING;
