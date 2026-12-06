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
     $t$Every card, number, table and button on a dashboard, for each kind of organization.$t$,
     'ORGANIZATION_VIEW', 'en', 1300),
    ('ADMIN_DASH_OPEN', 'ADMIN', 'Dashboards', 'Opening a dashboard and moving between organizations',
     $t$Use the Dashboards menu, the View Dashboard button, the Viewing list or a row in a table.$t$,
     'ORGANIZATION_VIEW', 'en', 1301),
    ('ADMIN_DASH_SAKHA_NUMBERS', 'ADMIN', 'Dashboards', 'What the numbers on a Sakha dashboard mean',
     $t$Where each tile on the Sakha dashboard comes from.$t$,
     'ORGANIZATION_VIEW', 'en', 1302),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 'ADMIN', 'Dashboards', 'Reading the Darshak card and the attendance figures of a Sakha',
     $t$The Darshak card, the Attendance card, Top Attendance and the letters P, A and L.$t$,
     'ATTENDANCE_VIEW', 'en', 1303),
    ('ADMIN_DASH_FULL_ATTENDANCE', 'ADMIN', 'Dashboards', 'Opening the full attendance list of a Sakha',
     $t$See every member of the Sakha with the last three puja results, and search them.$t$,
     'ATTENDANCE_VIEW', 'en', 1304),
    ('ADMIN_DASH_QUICK_ACTIONS', 'ADMIN', 'Dashboards', 'Using the Quick Actions on a Sakha dashboard',
     $t$Add Member, Renew, Attendance and Transfer.$t$,
     'ORGANIZATION_VIEW', 'en', 1305),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 'ADMIN', 'Dashboards', 'The Anchalika and Zilla dashboards',
     $t$The tiles, the table of Sakhas under the organization, and the insights.$t$,
     'ORGANIZATION_VIEW', 'en', 1306),
    ('ADMIN_DASH_KENDRA', 'ADMIN', 'Dashboards', 'The Kendra dashboard',
     $t$Whole-Sangha totals, the constituent bodies and the membership cards.$t$,
     'ORGANIZATION_VIEW', 'en', 1307),
    ('ADMIN_DASH_PATHA_MAHILA', 'ADMIN', 'Dashboards', 'The Patha Chakra and Mahila Parichalana Mandali dashboards',
     $t$What these two dashboards show and what they do not.$t$,
     'ORGANIZATION_VIEW', 'en', 1308),
    ('ADMIN_DASH_GOVERNANCE', 'ADMIN', 'Dashboards', 'The Governance card on a dashboard',
     $t$Governing bodies, their office bearers, the live election tag and the Show all members window.$t$,
     'GOVERNANCE_VIEW', 'en', 1309),
    ('ADMIN_DASH_CORRESPONDENCE', 'ADMIN', 'Dashboards', 'The Correspondence card on a dashboard',
     $t$The five most recent letters of the organization's register.$t$,
     'CORRESPONDENCE_VIEW', 'en', 1310),
    ('ADMIN_DASH_WHO_SEES', 'ADMIN', 'Dashboards', 'Who can open which dashboard',
     $t$How your administrator scope decides the entries in the Dashboards menu.$t$,
     'ORGANIZATION_VIEW', 'en', 1311),

    ('MEMBER_DASH_TOUR', 'MEMBER', 'Dashboards', 'Organization dashboards section by section',
     $t$Every card, number, table and button on a dashboard opened from your own dashboard page.$t$,
     NULL, 'en', 1260),
    ('MEMBER_DASH_OPEN', 'MEMBER', 'Dashboards', 'Opening an organization dashboard',
     $t$When the Dashboards menu appears, and how to move between organizations.$t$,
     NULL, 'en', 1261),
    ('MEMBER_DASH_NUMBERS', 'MEMBER', 'Dashboards', 'What the numbers on a dashboard mean',
     $t$Where each figure comes from, for a Sakha, an Anchalika or Zilla, and the Kendra.$t$,
     NULL, 'en', 1262),
    ('MEMBER_DASH_ATTENDANCE', 'MEMBER', 'Dashboards', 'Attendance on a Sakha dashboard and the full attendance list',
     $t$The Attendance card, Top Attendance and View Full Attendance.$t$,
     NULL, 'en', 1263),
    ('MEMBER_DASH_GOVERNANCE', 'MEMBER', 'Dashboards', 'Governance and Correspondence on a dashboard',
     $t$Governing bodies, the live election tag, Show all members and the Correspondence list.$t$,
     NULL, 'en', 1264)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== ADMIN: tour =====
    ('ADMIN_DASH_TOUR', 1, $s$A dashboard is a page of figures about one organization. It opens inside the Admin Console, under the "Dashboards" group of the left menu. The title in the top bar names the kind of organization: "Kendra Dashboard", "Anchalika Dashboard", "Zilla Dashboard", "Sakha Dashboard", "Patha Chakra Dashboard" or "Mahila Parichalana Mandali Dashboard". While the figures are loading a round spinner shows. If the page cannot be loaded, a red message shows instead, for example "No organization specified." or the reason the server gave.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 2, $s$Viewing: only when your administrator scope covers more than one organization of the same kind, a list called "Viewing" appears at the top, with a note such as "2 in your scope" beside it. Choose another name in the list to open that organization. Nothing appears if you have only one.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 3, $s$What is drawn below the Viewing list depends on the kind of organization. A Sakha or a Sakha Asana gets the Sakha layout. An Anchalika or a Zilla gets one shared layout. The Kendra, a Patha Chakra and a Mahila Sangha each have their own. The sections below follow the page from top to bottom.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 4, $s$SAKHA LAYOUT. The heading reads "Sakha Dashboard — " and the Sakha's name. Under it, "Anchalika/Zilla: " and the name of the Anchalika or Zilla the Sakha belongs to (blank when it has none).$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 5, $s$Six tiles: Total Members, Parichay Patra Holders, "Darshaks (Probationary + Visiting)", Families, Renewals Due (always a dash with a grey tag "Not tracked yet") and Attendance (a percentage, or a dash with the tag "Not tracked yet" when there is no percentage yet). A dash instead of a number means the figure could not be read; a real zero is shown as 0. See "What the numbers on a Sakha dashboard mean".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 6, $s$Darshak card (blue). The heading is "Darshak" with a grey tag "Total Registered: " and a number on the right. Under it three counts: "Probationary Members:", "Members from other Sakha:" and "New Visitors:", then "Most recent puja: " and a date. When there is a most recent puja with Darshak visitors, a small table follows with the columns Name, Type, From and ID, showing five rows; the button "Show more (" and a number ")" shows the rest and then reads "Show less". When no puja has been recorded the card says "No Weekly Sangha Puja recorded yet." See "Reading the Darshak card and the attendance figures of a Sakha".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 7, $s$Top Attendance: a table of the five members with the highest attendance, with the columns #, ID, Name, Type, Status, Remarks and Attendance. At the top right, the link "View Full Attendance →" opens the full list (see "Opening the full attendance list of a Sakha"). An empty table says "No members found." This card is shown only to an administrator who may view attendance.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 8, $s$Quick Actions: four large buttons, Add Member, Renew, Attendance and Transfer. See "Using the Quick Actions on a Sakha dashboard".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 9, $s$Recent Members: a table with Sangha Sevi ID, Name, Type, Status and Joined. It lists the five members who joined most recently, newest first. It says "No members yet" when there are none.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 10, $s$ANCHALIKA AND ZILLA LAYOUT. The heading reads "Anchalika Dashboard — " or "Zilla Dashboard — " and the name, and under it "Sakhas under jurisdiction: " and a number. Tiles: Sakha Sanghas, Total Members, Total Parichay Patra, Total Darshak, Families, and one more that differs: "Renewals Due" on a Zilla, "Mahila Sanghas" on an Anchalika. A grey note explains that Total Members is Parichay Patra holders plus Darshaks counted at each member's home Sakha, so nobody is counted twice.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 11, $s$A table headed "Sakha Sanghas — " and the organization's name, with the columns Sakha Sangha, Members, Families, Attendance and Renewals Due, and a Total row at the foot. Each Sakha name is a link that opens that Sakha's own dashboard. When there is none the table says "No Sakhas under this organization yet". See "The Anchalika and Zilla dashboards".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 12, $s$Under "Anchalika Insights" or "Zilla Insights" two cards: "Largest Sakha" and "Smallest Sakha", each giving a name and a number of members. Under "Alerts" a blue box says "No alerts yet" and explains that renewal tracking is not built, so no renewal alerts can be made.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 13, $s$KENDRA LAYOUT. The heading is "Kendra Dashboard" and under it the Kendra's name and " — Central Administration". Four tiles: Active Members, Parichay Patra Holders, "Darshaks (Probationary)" and Families. Then the heading "Constituent Bodies" with eight tiles: Anchalika Sanghas, Zilla Sanghas, Sakha Sanghas, Patha Chakras, Paribarik Sanghas, Kumari Sanghas, Mahila Sanghas and Sevak Sanghas. Then "Membership and Renewal" with three cards: Renewal Status, Weekly Attendance and Darshak. See "The Kendra dashboard".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 14, $s$PATHA CHAKRA LAYOUT. The heading reads "Patha Chakra Dashboard — " and the name, with "Kendra: " and the parent's name under it. Three tiles: Organization Code, Status and Type. Then "Membership" with Total Members, Total Parichay Patra and Total Darshak, a grey note, and a card "Study Circle Sessions & Attendance" with the tag "Not implemented". See "The Patha Chakra and Mahila Parichalana Mandali dashboards".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 15, $s$MAHILA LAYOUT. The heading reads "Mahila Parichalana Mandali — " and the name, with "Kendra: " or "Sakha Sangha: " and the parent's name under it. Three tiles: Organization Code, Status and Scope (Central or Local), and a card "Mahila Membership" with the tag "Not implemented".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 16, $s$ATTENDANCE (Sakha only, below Recent Members). A heading "Attendance" and one card with: the percentage and "Attendance (all time)", then Present, Absent, Excused and Puja Events, and a bar showing the percentage. It is shown to an administrator who may view attendance.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 17, $s$GOVERNANCE (every kind of organization). A heading "Governance" with one card per governing body. On a Sakha dashboard a dashed card "Mahila Parichalana Mandali" says "Not yet constituted for this Sakha." when the Sakha has no such body. See "The Governance card on a dashboard".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 18, $s$CORRESPONDENCE (last on the page). A heading "Correspondence" with a grey count such as "3 records", and a table of Reference No., Direction, Date, Subject and Status. See "The Correspondence card on a dashboard".$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 19, $s$The figures refresh by themselves a short time after the records change. If you are in the middle of something on the page, for example the "Show all members" window is open, a dark bar appears at the bottom saying "This view has new updates" with a Refresh button. Press Refresh to read the page again. The attendance cards of a Sakha refresh on their own.$s$, NULL, NULL),
    ('ADMIN_DASH_TOUR', 20, $s$Nothing on a dashboard changes any record. The only buttons that take you elsewhere are the Sakha names in an Anchalika or Zilla table, Add Member and Attendance in Quick Actions, and View Full Attendance.$s$, NULL, NULL),

    -- ===== ADMIN: opening =====
    ('ADMIN_DASH_OPEN', 1, $s$In the left menu, open the group "Dashboards". It has one entry for each kind of organization you may look at: Kendra, Anchalika, Zilla, Sakha, Patha Chakra and Mahila Parichalana Mandali. Press an entry to open the first organization of that kind (names are in alphabetical order).$s$, NULL, NULL),
    ('ADMIN_DASH_OPEN', 2, $s$A small number beside an entry means you may look at that many organizations of that kind. The entry opens the first one. To reach the others use the Viewing list (step 4).$s$, NULL, NULL),
    ('ADMIN_DASH_OPEN', 3, $s$You can also open the dashboard of any organization you can see from the Organizations page: find its card and press View Dashboard.$s$, NULL, NULL),
    ('ADMIN_DASH_OPEN', 4, $s$Once a dashboard is open, the Viewing list at the top (shown only when you may look at more than one organization of this kind) switches to another organization. The number beside it says how many there are, for example "3 in your scope".$s$, NULL, NULL),
    ('ADMIN_DASH_OPEN', 5, $s$On an Anchalika or Zilla dashboard, press a Sakha's name in the table to open that Sakha's dashboard. The top bar then reads "Sakha Dashboard". To go back, press the Anchalika or Zilla entry in the Dashboards menu, or the Viewing list when it shows.$s$, NULL, NULL),
    ('ADMIN_DASH_OPEN', 6, $s$If you open a dashboard that is outside your scope, the page shows a red message such as "You can only view organizations within your admin scope." If your account does not hold the permission to view organizations, the message starts with "Permission required:".$s$, NULL, NULL),
    ('ADMIN_DASH_OPEN', 7, $s$After you press the browser's refresh, the page opens again on the same organization, because its address records the organization.$s$, NULL, NULL),

    -- ===== ADMIN: Sakha numbers =====
    ('ADMIN_DASH_SAKHA_NUMBERS', 1, $s$Total Members: everyone who counts as attending this Sakha. It is the members whose home Sakha this is (Parichay Patra holders and the Sakha's own Darshaka members together) plus visiting Darshaks, who hold their Parichay Patra at another Sakha but attend here with approval.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 2, $s$Parichay Patra Holders: the members whose home Sakha this is, not counting the Darshaka (probationary) ones. Every membership type except Darshaka carries a Parichay Patra.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 3, $s$Darshaks (Probationary + Visiting): the Sakha's own Darshaka members plus the members from other Sakhas who currently attend here.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 4, $s$Families: the number of families that belong to this Sakha. When the number is 500 or more it is shown as "500+", which means "at least 500".$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 5, $s$Renewals Due: always a dash with the tag "Not tracked yet" on a Sakha dashboard.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 6, $s$Attendance: the all-time attendance percentage of this Sakha, worked out as Present divided by Present plus Absent over every Weekly Sangha Puja recorded. Excused absences are left out of the calculation. It shows a dash and "Not tracked yet" when there is no percentage, or when you may not view attendance.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 7, $s$A dash instead of a number means the figure could not be read, for example because your account may not view members or families. It is never a real zero. A real zero is written 0.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_NUMBERS', 8, $s$Recent Members: the five members of this Sakha with the latest joining date, newest first. Type shows Darshaka for a probationary member; Status is the membership's status; Joined is the joining date written like "28 May 1992".$s$, NULL, NULL),

    -- ===== ADMIN: Sakha attendance =====
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 1, $s$The Darshak card, the Attendance card and Top Attendance are filled from the attendance records, so they need an administrator who may view attendance. Without that permission the Darshak card shows zeros and says "No Weekly Sangha Puja recorded yet." even when pujas exist.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 2, $s$The Darshak card looks at the most recent Weekly Sangha Puja of the Sakha, whose date is written after "Most recent puja: ". It sorts the people marked at that puja into three groups.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 3, $s$"Probationary Members:" counts the Sakha's own Darshaka (probationary) members who were marked at that puja. In the small table they carry the tag "Darshak".$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 4, $s$"Members from other Sakha:" counts visitors who have an approved Darshak registration at this Sakha (the member applied for it with Apply for Darshak). They carry the tag "Other Sakha".$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 5, $s$"New Visitors:" counts the other visitors marked as Darshak at that puja who have no such approval. They carry the tag "New Visitor".$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 6, $s$"Total Registered:" at the top right of the card is the sum of the three counts. In the small table, From is the visitor's home organization and ID is the Sangha Sevi ID, a slash and the local Sakha number (a dash when there is none).$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 7, $s$The table shows five rows. When there are more, press "Show more (" and the number of extra rows ")" to see all of them. Press "Show less" to go back to five.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 8, $s$The Attendance card under Recent Members gives the percentage "Attendance (all time)", then Present, Absent, Excused and Puja Events (the number of Weekly Sangha Pujas held). A bar shows the percentage.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 9, $s$Top Attendance lists the five members of the Sakha with the highest percentage, best first; a member who has never been marked comes last. The # column is the rank. ID is the Sangha Sevi ID, a slash and the local Sakha number. Type shows Darshaka for a probationary member and otherwise the type's code in capitals, for example REGULAR.$s$, NULL, NULL),
    ('ADMIN_DASH_SAKHA_ATTENDANCE', 10, $s$Status shows the member's last three puja results, newest first, as small coloured letters: P for Present, A for Absent and L for an excused absence. Point at a letter to see its puja date. A dash means no result for that place. Remarks shows the remark written at the latest puja only. Attendance is the member's own percentage (Present divided by Present plus Absent; excused absences left out), or a dash when never marked.$s$, NULL, NULL),

    -- ===== ADMIN: full attendance =====
    ('ADMIN_DASH_FULL_ATTENDANCE', 1, $s$On a Sakha dashboard press "View Full Attendance →" at the top right of the Top Attendance card. The link shows only when the Sakha has members and you may view attendance.$s$, NULL, NULL),
    ('ADMIN_DASH_FULL_ATTENDANCE', 2, $s$The page changes in place, inside the same Admin Console, to a page headed "Attendance — " and the Sakha's name. Under it a line gives "Weekly Sangha Puja · ", the date of the most recent puja, a dot and the number of members.$s$, NULL, NULL),
    ('ADMIN_DASH_FULL_ATTENDANCE', 3, $s$A search box reads "Search by name, Sangha Sevi ID, or local Sakha number…". Type at least 2 letters or digits to narrow the list; with fewer, everyone is shown. Press the × at the right of the box to clear it.$s$, NULL, NULL),
    ('ADMIN_DASH_FULL_ATTENDANCE', 4, $s$The table has the columns ID, Name, Type, Status, Remarks and Attendance, with the same meaning as in Top Attendance. It lists every member of the Sakha, best percentage first. When nobody matches it says "No members found."$s$, NULL, NULL),
    ('ADMIN_DASH_FULL_ATTENDANCE', 5, $s$Press "← Back" at the top left to return to the dashboard.$s$, NULL, NULL),

    -- ===== ADMIN: quick actions =====
    ('ADMIN_DASH_QUICK_ACTIONS', 1, $s$Quick Actions appear on a Sakha dashboard under Top Attendance, as four large buttons.$s$, NULL, NULL),
    ('ADMIN_DASH_QUICK_ACTIONS', 2, $s$Add Member: opens the Create Person page of the Admin Console. Only an administrator who may manage users can use that page.$s$, NULL, NULL),
    ('ADMIN_DASH_QUICK_ACTIONS', 3, $s$Renew: greyed out. When you point at it, it says "Coming soon". It does nothing.$s$, NULL, NULL),
    ('ADMIN_DASH_QUICK_ACTIONS', 4, $s$Attendance: if you may view attendance, it opens the Weekly Sangha Puja page. If you may not, the button is greyed out and says "Coming soon".$s$, NULL, NULL),
    ('ADMIN_DASH_QUICK_ACTIONS', 5, $s$Transfer: greyed out. When you point at it, it says "Coming soon". It does nothing.$s$, NULL, NULL),

    -- ===== ADMIN: Anchalika / Zilla =====
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 1, $s$The line under the heading, "Sakhas under jurisdiction: ", and the first tile, Sakha Sanghas, both show how many rows the table below has: the organizations directly under this Anchalika or Zilla.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 2, $s$Total Members is Total Parichay Patra plus Total Darshak. Both are counted at each member's home Sakha, over every Sakha anywhere beneath this organization. A member who only visits a Sakha here as a Darshak is counted at the home Sakha, so nobody is counted twice. If those two figures could not be read, Total Members is the sum of the Members column of the table.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 3, $s$Families is the sum of the Families column of the table. A family is counted at the Sakha where most of its members belong.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 4, $s$On a Zilla, Renewals Due is the number of membership renewal requests still waiting for a decision for members of the Sakhas beneath it. On an Anchalika the last tile, Mahila Sanghas, is the number of Mahila Sangha organizations beneath it.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 5, $s$In the table, Members and Families are counted for each Sakha Sangha row including every Sakha beneath it. Attendance is the all-time percentage (Present divided by Present plus Absent) of the Weekly Sangha Pujas of the Sakhas under that row, or a dash when none is recorded. Renewals Due is always a dash in this table. The Total row adds up Members and Families; the other two columns stay as dashes.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 6, $s$Press a name in the first column to open that organization's own dashboard.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 7, $s$"Largest Sakha" and "Smallest Sakha" name the rows with the most and the fewest members, each followed by " — " and the number of members. They show only when the table has rows.$s$, NULL, NULL),
    ('ADMIN_DASH_ANCHALIKA_ZILLA', 8, $s$"Alerts" always says "No alerts yet": "Renewal tracking isn't implemented yet, so no renewal alerts can be generated. Attendance is tracked (see the Attendance column above) but doesn't yet generate its own alerts here."$s$, NULL, NULL),

    -- ===== ADMIN: Kendra =====
    ('ADMIN_DASH_KENDRA', 1, $s$Active Members is Parichay Patra Holders plus Darshaks (Probationary), for every Sakha beneath the Kendra, counted at each member's home Sakha. If those two could not be read, it adds up the member counts of the organizations directly under the Kendra.$s$, NULL, NULL),
    ('ADMIN_DASH_KENDRA', 2, $s$Parichay Patra Holders: members who are not Darshaka. "Darshaks (Probationary)": Darshaka members only. Families: the sum of the family counts of the organizations directly under the Kendra.$s$, NULL, NULL),
    ('ADMIN_DASH_KENDRA', 3, $s$Constituent Bodies: each tile counts the active organizations of that kind in the whole Kendra: Anchalika Sanghas, Zilla Sanghas, Sakha Sanghas (a Sakha Asana counts as a Sakha), Patha Chakras, Paribarik Sanghas, Kumari Sanghas, Mahila Sanghas and Sevak Sanghas. A dash means the number could not be read.$s$, NULL, NULL),
    ('ADMIN_DASH_KENDRA', 4, $s$Renewal Status: says "Not tracked yet" with the tag "Not implemented".$s$, NULL, NULL),
    ('ADMIN_DASH_KENDRA', 5, $s$Weekly Attendance: once any Weekly Sangha Puja has been recorded it says "Attendance: " and a percentage (Present divided by Present plus Absent over all Sakhas), or a dash if there is no percentage yet. Before that it says "Not tracked yet" with the tag "Not implemented".$s$, NULL, NULL),
    ('ADMIN_DASH_KENDRA', 6, $s$Darshak: "Probationary Members: " and the number. A grey note says: "Aggregated across every Sakha in this Kendra. Card-holders visiting another Sakha as Darshaks are counted at their home Sakha only — open that Sakha's dashboard for its visiting-Darshak figure."$s$, NULL, NULL),
    ('ADMIN_DASH_KENDRA', 7, $s$Under these cards the page shows the Governance card with the governing bodies of the whole Sangha (see "The Governance card on a dashboard") and then Correspondence.$s$, NULL, NULL),

    -- ===== ADMIN: Patha Chakra / Mahila =====
    ('ADMIN_DASH_PATHA_MAHILA', 1, $s$Patha Chakra: the tiles Organization Code, Status and Type show the organization's own details. A dash appears where one is missing.$s$, NULL, NULL),
    ('ADMIN_DASH_PATHA_MAHILA', 2, $s$Under "Membership", Total Members, Total Parichay Patra and Total Darshak will normally read 0. The page explains why: a Patha Chakra is a study circle directly under the Kendra with no branch organizations, and members are registered at a Sakha Sangha, never at a Patha Chakra. The zeros are by design, not a sign of missing registrations.$s$, NULL, NULL),
    ('ADMIN_DASH_PATHA_MAHILA', 3, $s$The card "Study Circle Sessions & Attendance" says "Not tracked yet — no session/attendance module exists for Patha Chakra." with the tag "Not implemented".$s$, NULL, NULL),
    ('ADMIN_DASH_PATHA_MAHILA', 4, $s$Mahila Parichalana Mandali: the page is drawn for an organization of the Mahila Sangha kind. The tiles are Organization Code, Status and Scope. Scope says "Central" when the Mahila Sangha sits directly under the Kendra and "Local" when it sits under a Sakha Sangha.$s$, NULL, NULL),
    ('ADMIN_DASH_PATHA_MAHILA', 5, $s$The card "Mahila Membership" says "Not tracked yet — Mahila Sangha membership is not linked in the membership module." with the tag "Not implemented".$s$, NULL, NULL),
    ('ADMIN_DASH_PATHA_MAHILA', 6, $s$The governing body of a local Mahila Sangha shows in the Governance card of that dashboard. The governing body of the central Mahila Sangha belongs to the whole Sangha, so it does not show on the Mahila dashboard; it shows on the Kendra dashboard instead.$s$, NULL, NULL),
    ('ADMIN_DASH_PATHA_MAHILA', 7, $s$An administrator with the Mahila Sangha role sees a "Mahila Parichalana Mandali" entry in the Dashboards menu.$s$, NULL, NULL),

    -- ===== ADMIN: governance card =====
    ('ADMIN_DASH_GOVERNANCE', 1, $s$The Governance card appears under the heading "Governance" only when there is at least one governing body to show. Nothing is drawn when there is none.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 2, $s$On the Kendra dashboard it shows the governing bodies of the whole Sangha, for example the Kendra Governing Body, the Advisory Board and the central Mahila Parichalana Mandali. Any administrator who can open the Kendra dashboard sees them.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 3, $s$On every other dashboard it shows the governing bodies of that organization. This part needs an administrator who may view governance; without it the card is not drawn.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 4, $s$Each body is one coloured card. At the top: the body's name, and a small tag. The tag reads "NSS-wide" for a body of the whole Sangha and "Your Sakha" for a body that belongs to one organization.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 5, $s$Under it: the number of members ("1 member" or "5 members"), a status tag, the body's type and the organization it belongs to.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 6, $s$When voting is open in an election for the body, a tag "Live election: " and the election's name appears.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 7, $s$The table has the columns Position, Name, Sangha Sevi ID, Sakha, Anchalika / Zilla, Since and Term Ends. Since and Term Ends are written as month and year, with a dash when empty. A tag "ex-officio" beside a position means the seat is held because of another office; its Name shows "Vacant" when nobody holds it. When the usual holder is absent and someone is acting, "Absent — Acting: " and that person's name appear under the Name. An empty body says "No current members on record for this body."$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 8, $s$The table lists nine people at most, with President and Secretary always placed first. When a body has more, a button "Show all " and the number " members" appears under the table.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 9, $s$Press that button. A window opens, titled with the body's name, with a line such as "9 of 14 members". Its search box reads "Search name, position, Sangha Sevi ID, Sakha…"; type to narrow the list. It lists Position, Office Bearer and Sakha for everyone; the Office Bearer column also shows the Sangha Sevi ID. If nobody matches it says "No members match that Sakha filter."$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 10, $s$Close the window with the cross at its top right or by pressing the dark area outside it. While the window is open the page does not reload by itself.$s$, NULL, NULL),
    ('ADMIN_DASH_GOVERNANCE', 11, $s$On a Sakha dashboard, below the governing body cards, a dashed card "Mahila Parichalana Mandali" says "Not yet constituted for this Sakha." when the Sakha has no such body, with the note "An NSS admin or this Sakha's admin can create it via Governance → Bodies."$s$, NULL, NULL),

    -- ===== ADMIN: correspondence card =====
    ('ADMIN_DASH_CORRESPONDENCE', 1, $s$The Correspondence card is the last part of a dashboard. It shows only to an administrator who may view or manage correspondence.$s$, NULL, NULL),
    ('ADMIN_DASH_CORRESPONDENCE', 2, $s$It lists the five most recent entries of the viewed organization's own correspondence register, newest date first. The grey count at the top right gives the total number of entries in that register, written "1 record" or "7 records".$s$, NULL, NULL),
    ('ADMIN_DASH_CORRESPONDENCE', 3, $s$The columns are Reference No., Direction, Date, Subject and Status. Direction is INWARD or OUTWARD. Status is shown as stored, for example REGISTERED, PENDING_ACTION, ACTIONED or CLOSED.$s$, NULL, NULL),
    ('ADMIN_DASH_CORRESPONDENCE', 4, $s$When the register has no entries the table says "No correspondence recorded for this organization yet." If the organization is outside your scope the list is simply empty, with no error.$s$, NULL, NULL),
    ('ADMIN_DASH_CORRESPONDENCE', 5, $s$To open or write a letter, use the Correspondence page of the Admin Console. This card is for reading only.$s$, NULL, NULL),

    -- ===== ADMIN: who sees =====
    ('ADMIN_DASH_WHO_SEES', 1, $s$A dashboard needs two things: the permission to view organizations, and the organization lying inside your administrator scope.$s$, NULL, NULL),
    ('ADMIN_DASH_WHO_SEES', 2, $s$An administrator for the whole Sangha, the NSS ERP Administrator and an administrator with the Kendra scope see every kind of dashboard, and in each menu entry every organization of that kind.$s$, NULL, NULL),
    ('ADMIN_DASH_WHO_SEES', 3, $s$An administrator for one Sakha sees only the Sakha entry, with that Sakha. An Anchalika or Zilla administrator sees their own organization and every Sakha beneath it. The menu shows one entry for each kind of organization you have at least one of in your scope.$s$, NULL, NULL),
    ('ADMIN_DASH_WHO_SEES', 4, $s$An administrator with the Mahila Sangha role reaches every Mahila Sangha, local ones included, and sees the "Mahila Parichalana Mandali" entry.$s$, NULL, NULL),
    ('ADMIN_DASH_WHO_SEES', 5, $s$Inside a dashboard, each card needs its own permission. Members and Darshak figures need the permission to view members. Attendance needs the permission to view attendance. The Governance card needs the permission to view governance (except on the Kendra dashboard). The Correspondence card needs the permission to view correspondence. A card you may not use shows a dash, shows zeros or is left out, rather than an error.$s$, NULL, NULL),
    ('ADMIN_DASH_WHO_SEES', 6, $s$The menu of the member dashboard page also has a separate Advisory Board dashboard, for the whole-Sangha administrators and the Advisory Board administrator. It is not one of the dashboards described here.$s$, NULL, NULL),

    -- ===== MEMBER: tour =====
    ('MEMBER_DASH_TOUR', 1, $s$An organization dashboard is a page of figures about one organization, opened from the "Dashboards" group of the left menu of your dashboard page. The title in the top bar names the organization's kind, for example "Sakha Dashboard". While the figures load a round spinner shows. If the page cannot be loaded a red message shows instead.$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 2, $s$Viewing: when you may look at more than one organization of the same kind, a list called "Viewing" appears at the top, with a note such as "2 in your scope". Choose another name to open it.$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 3, $s$SAKHA LAYOUT. The heading reads "Sakha Dashboard — " and the Sakha's name, with "Anchalika/Zilla: " and its parent beneath. Six tiles: Total Members, Parichay Patra Holders, "Darshaks (Probationary + Visiting)", Families, Renewals Due (always a dash with the tag "Not tracked yet") and Attendance (a percentage, or a dash with "Not tracked yet").$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 4, $s$The Darshak card: the heading "Darshak", the tag "Total Registered: " and a number, the counts "Probationary Members:", "Members from other Sakha:" and "New Visitors:", the line "Most recent puja: " and a date, and a small table (Name, Type, From, ID) with "Show more (" and a number ")" / "Show less". It says "No Weekly Sangha Puja recorded yet." when none is recorded.$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 5, $s$Recent Members: Sangha Sevi ID, Name, Type, Status and Joined for the five members who joined most recently. It says "No members yet" when there are none.$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 6, $s$ANCHALIKA AND ZILLA LAYOUT. Heading "Anchalika Dashboard — " or "Zilla Dashboard — " and the name, "Sakhas under jurisdiction: " and a number. Tiles: Sakha Sanghas, Total Members, Total Parichay Patra, Total Darshak, Families and either "Renewals Due" (Zilla) or "Mahila Sanghas" (Anchalika). A table "Sakha Sanghas — " and the name with the columns Sakha Sangha, Members, Families, Attendance and Renewals Due and a Total row; press a Sakha's name to open its dashboard. Then "Anchalika Insights" or "Zilla Insights" with "Largest Sakha" and "Smallest Sakha", and "Alerts" saying "No alerts yet".$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 7, $s$KENDRA LAYOUT. Heading "Kendra Dashboard" and the name with " — Central Administration". Tiles: Active Members, Parichay Patra Holders, "Darshaks (Probationary)" and Families. "Constituent Bodies" with eight tiles: Anchalika Sanghas, Zilla Sanghas, Sakha Sanghas, Patha Chakras, Paribarik Sanghas, Kumari Sanghas, Mahila Sanghas and Sevak Sanghas. "Membership and Renewal" with three cards: Renewal Status, Weekly Attendance and Darshak.$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 8, $s$PATHA CHAKRA LAYOUT. Heading "Patha Chakra Dashboard — " and the name; tiles Organization Code, Status and Type; "Membership" with Total Members, Total Parichay Patra and Total Darshak (normally 0 by design, as the page explains); and a card "Study Circle Sessions & Attendance" tagged "Not implemented".$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 9, $s$MAHILA LAYOUT. Heading "Mahila Parichalana Mandali — " and the name; tiles Organization Code, Status and Scope (Central or Local); and a card "Mahila Membership" tagged "Not implemented".$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 10, $s$ATTENDANCE (Sakha only). If you may view attendance, a heading "Attendance" shows a card with the percentage "Attendance (all time)", Present, Absent, Excused and Puja Events and a bar, and under it a "Top Attendance" table of five members with the link "View Full Attendance →". See "Attendance on a Sakha dashboard and the full attendance list".$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 11, $s$GOVERNANCE and CORRESPONDENCE close the page, as on the Admin Console. See "Governance and Correspondence on a dashboard".$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 12, $s$The figures refresh by themselves a short time after the records change. If something is open on the page, such as the Show all members window, a dark bar saying "This view has new updates" with a Refresh button appears at the bottom. Press Refresh to read the page again.$s$, NULL, NULL),
    ('MEMBER_DASH_TOUR', 13, $s$Nothing on these pages changes any record. The member page has no Quick Actions buttons.$s$, NULL, NULL),

    -- ===== MEMBER: opening =====
    ('MEMBER_DASH_OPEN', 1, $s$The group "Dashboards" in the left menu of your dashboard page appears only for a person who holds an administrator or office role that covers an organization. An ordinary member without such a role does not see it.$s$, NULL, NULL),
    ('MEMBER_DASH_OPEN', 2, $s$It has one entry for each kind of organization your role covers: Kendra, Anchalika, Zilla, Sakha, Patha Chakra or Mahila Parichalana Mandali. A person with a whole-Sangha role gets the Kendra entry. A small number beside an entry shows how many organizations of that kind you cover.$s$, NULL, NULL),
    ('MEMBER_DASH_OPEN', 3, $s$Press an entry to open the first organization of that kind. Use the "Viewing" list to move to another one, or, on an Anchalika or Zilla dashboard, press a Sakha's name in the table.$s$, NULL, NULL),
    ('MEMBER_DASH_OPEN', 4, $s$The figures are read through your role. If the organization is outside the area your role covers, the page shows a red message such as "You can only view organizations within your admin scope." If your role lacks the permission, the message starts with "Permission required:".$s$, NULL, NULL),
    ('MEMBER_DASH_OPEN', 5, $s$After you refresh the browser, the page opens on the same organization again.$s$, NULL, NULL),

    -- ===== MEMBER: numbers =====
    ('MEMBER_DASH_NUMBERS', 1, $s$Sakha dashboard. Total Members: the members whose home Sakha this is plus visiting Darshaks who attend here with approval. Parichay Patra Holders: home members who are not Darshaka. "Darshaks (Probationary + Visiting)": the Sakha's own Darshaka members plus visiting members from other Sakhas. Families: the number of families of the Sakha, shown as "500+" when it is 500 or more.$s$, NULL, NULL),
    ('MEMBER_DASH_NUMBERS', 2, $s$Attendance: Present divided by Present plus Absent over every Weekly Sangha Puja of the Sakha; excused absences are left out. A dash with "Not tracked yet" shows when there is no percentage or you may not view attendance. Renewals Due is always a dash with "Not tracked yet".$s$, NULL, NULL),
    ('MEMBER_DASH_NUMBERS', 3, $s$Anchalika or Zilla dashboard. Total Members is Total Parichay Patra plus Total Darshak, counted at each member's home Sakha across every Sakha beneath, so nobody is counted twice. Families is the sum of the Families column. "Renewals Due" on a Zilla is the number of renewal requests still waiting; "Mahila Sanghas" on an Anchalika is the number of Mahila Sangha organizations beneath it. In the table, Members and Families are counted per row including everything beneath it, and Attendance is the percentage for the Sakhas under that row.$s$, NULL, NULL),
    ('MEMBER_DASH_NUMBERS', 4, $s$Kendra dashboard. Active Members is Parichay Patra Holders plus Darshaks (Probationary). Each tile under Constituent Bodies counts the active organizations of that kind. Weekly Attendance shows "Attendance: " and a percentage once pujas are recorded, otherwise "Not tracked yet". Renewal Status is always "Not tracked yet".$s$, NULL, NULL),
    ('MEMBER_DASH_NUMBERS', 5, $s$A dash instead of a number means the figure could not be read for your role. A real zero is written 0.$s$, NULL, NULL),

    -- ===== MEMBER: attendance =====
    ('MEMBER_DASH_ATTENDANCE', 1, $s$The Attendance card and Top Attendance show only if you may view attendance. Without that, the Darshak card also shows zeros and says "No Weekly Sangha Puja recorded yet."$s$, NULL, NULL),
    ('MEMBER_DASH_ATTENDANCE', 2, $s$The Attendance card shows the percentage "Attendance (all time)", then Present, Absent, Excused and Puja Events, and a bar. Top Attendance lists the five members with the highest percentage, with the columns #, ID, Name, Type, Status, Remarks and Attendance.$s$, NULL, NULL),
    ('MEMBER_DASH_ATTENDANCE', 3, $s$In the Status column the last three puja results show as letters, newest first: P for Present, A for Absent and L for an excused absence. Point at a letter to see its date. A dash means no result. Remarks is the remark of the latest puja only.$s$, NULL, NULL),
    ('MEMBER_DASH_ATTENDANCE', 4, $s$Press "View Full Attendance →" to see everyone. The page changes in place to "Attendance — " and the Sakha's name, with a line "Weekly Sangha Puja · " and the date of the most recent puja and the number of members.$s$, NULL, NULL),
    ('MEMBER_DASH_ATTENDANCE', 5, $s$The search box reads "Search by name, Sangha Sevi ID, or local Sakha number…". Type at least 2 letters or digits to narrow the list; press the × to clear. When nobody matches it says "No members found."$s$, NULL, NULL),
    ('MEMBER_DASH_ATTENDANCE', 6, $s$Press "← Back" to return to the dashboard.$s$, NULL, NULL),
    ('MEMBER_DASH_ATTENDANCE', 7, $s$The Darshak card sorts the people marked at the most recent puja into "Probationary Members:" (the Sakha's own Darshaka members, tag "Darshak"), "Members from other Sakha:" (visitors with an approved Darshak registration here, tag "Other Sakha") and "New Visitors:" (other visitors, tag "New Visitor"). "Total Registered:" is the sum of the three.$s$, NULL, NULL),

    -- ===== MEMBER: governance and correspondence =====
    ('MEMBER_DASH_GOVERNANCE', 1, $s$A heading "Governance" appears when there is a governing body to show, with one card per body: the name, a tag ("NSS-wide" or "Your Sakha"), the number of members, a status tag, the type and the organization. On the Kendra dashboard the bodies are those of the whole Sangha. On other dashboards this needs the permission to view governance.$s$, NULL, NULL),
    ('MEMBER_DASH_GOVERNANCE', 2, $s$A tag "Live election: " and the election's name shows while voting is open for that body.$s$, NULL, NULL),
    ('MEMBER_DASH_GOVERNANCE', 3, $s$The table has Position, Name, Sangha Sevi ID, Sakha, Anchalika / Zilla, Since and Term Ends. "ex-officio" marks a seat held because of another office ("Vacant" when empty). "Absent — Acting: " and a name shows when someone is acting for the usual holder. An empty body says "No current members on record for this body."$s$, NULL, NULL),
    ('MEMBER_DASH_GOVERNANCE', 4, $s$At most nine people are listed, President and Secretary first. When there are more, press "Show all " and the number " members". A window opens with a search box ("Search name, position, Sangha Sevi ID, Sakha…") and the columns Position, Office Bearer and Sakha. Close it with the cross or by pressing outside it.$s$, NULL, NULL),
    ('MEMBER_DASH_GOVERNANCE', 5, $s$On a Sakha dashboard a dashed card "Mahila Parichalana Mandali" says "Not yet constituted for this Sakha." when the Sakha has none.$s$, NULL, NULL),
    ('MEMBER_DASH_GOVERNANCE', 6, $s$The Correspondence list shows only if your role allows viewing correspondence. It lists the five most recent entries of the organization's register (Reference No., Direction, Date, Subject, Status), a grey count such as "3 records", and says "No correspondence recorded for this organization yet." when empty. It is for reading only.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_DASH_DASH_SHOWN', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$Why does a tile show a dash instead of a number?$q$,
     $a$A dash means the figure could not be read, for example because your account may not view members, families or attendance, or the organization has no code. It is never a real zero; a real zero is written 0. A grey tag "Not tracked yet" marks figures the system does not collect, such as Renewals Due on a Sakha dashboard.$a$, 'en', 1300),
    ('ADMIN_FAQ_DASH_MENU_ENTRIES', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$Why do I see only some entries in the Dashboards menu?$q$,
     $a$The menu has one entry for each kind of organization that lies inside your administrator scope. A Sakha administrator sees only Sakha; an Anchalika or Zilla administrator sees their own entry and Sakha; whole-Sangha administrators see every kind.$a$, 'en', 1301),
    ('ADMIN_FAQ_DASH_TOTALS_DIFFER', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$Why is Total Members on a Sakha dashboard larger than on the Anchalika or Zilla row for the same Sakha?$q$,
     $a$A Sakha dashboard adds visiting Darshaks, members of other Sakhas who attend here with approval. The Anchalika, Zilla and Kendra figures count each member once, at the home Sakha, so nobody is counted twice.$a$, 'en', 1302),
    ('ADMIN_FAQ_DASH_PATHA_ZERO', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$Why does a Patha Chakra dashboard show 0 members?$q$,
     $a$By design. A Patha Chakra is a study circle directly under the Kendra and has no branch organizations. Members are registered at a Sakha Sangha, never at a Patha Chakra, so the three membership figures read 0.$a$, 'en', 1303),
    ('ADMIN_FAQ_DASH_NO_CARDS', 'ADMIN', 'ORGANIZATION_VIEW',
     $q$Why is there no Governance, Correspondence or Attendance card on my dashboard?$q$,
     $a$Each card needs its own permission: viewing governance (except on the Kendra dashboard), viewing correspondence and viewing attendance. A card you may not use is left out or shows zeros. The Governance card is also left out when the organization has no governing body on record.$a$, 'en', 1304),
    ('ADMIN_FAQ_DASH_PAL', 'ADMIN', 'ATTENDANCE_VIEW',
     $q$What do the letters P, A and L mean in the Status column?$q$,
     $a$They are the member's last three puja results, newest first: P is Present, A is Absent and L is an excused absence. Point at a letter to see the date. A dash means there is no result for that place.$a$, 'en', 1305),

    ('MEMBER_FAQ_DASH_NO_MENU', 'MEMBER', NULL,
     $q$Why is there no Dashboards group in my menu?$q$,
     $a$The group appears only for a person who holds an administrator or office role covering an organization.$a$, 'en', 1260),
    ('MEMBER_FAQ_DASH_DASH_SHOWN', 'MEMBER', NULL,
     $q$Why does a tile show a dash instead of a number?$q$,
     $a$A dash means the figure could not be read for your role. A real zero is written 0. "Not tracked yet" marks figures the system does not collect, such as Renewals Due on a Sakha dashboard.$a$, 'en', 1261),
    ('MEMBER_FAQ_DASH_FAMILIES_PLUS', 'MEMBER', NULL,
     $q$Why does Families show "500+"?$q$,
     $a$The page counts up to 500 families for a Sakha. When it reaches 500 it shows "500+", which means at least 500.$a$, 'en', 1262),
    ('MEMBER_FAQ_DASH_CHANGE_DATA', 'MEMBER', NULL,
     $q$Can I change anything on a dashboard?$q$,
     $a$No. A dashboard only shows figures and lists. Pressing a Sakha's name or "View Full Attendance →" only opens another view.$a$, 'en', 1263)
ON CONFLICT (faq_code, language_code) DO NOTHING;
