-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Admin "Audit and diagnostics" (System Event Log, Live Change Markers)
-- File: 16_guide_content_en_audit.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read from frontend/admin.html (tabs auditEvents and liveMarkers),
-- frontend/assets/js/audit-diagnostics.js and api/routers/audit.py on 2026-12-05.
-- Who sees what in the app: AUDIT_VIEW for both screens. Both are read only.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('ADMIN_AUDIT_EVENTS', 'ADMIN', 'Audit and diagnostics', 'System Event Log section by section',
     $t$Every part of the System Event Log: the filters, the list of events and one event in full.$t$,
     'AUDIT_VIEW', 'en', 1100),
    ('ADMIN_AUDIT_FILTER', 'ADMIN', 'Audit and diagnostics', 'Finding events in the System Event Log',
     $t$Make the list shorter. Pick a table, an action, a module, a person, a record, a result, dates or words.$t$,
     'AUDIT_VIEW', 'en', 1101),
    ('ADMIN_AUDIT_EVENT_DETAIL', 'ADMIN', 'Audit and diagnostics', 'Opening one event and seeing what changed',
     $t$See who did something, when, and what changed from what to what.$t$,
     'AUDIT_VIEW', 'en', 1102),
    ('ADMIN_AUDIT_AUTOREFRESH', 'ADMIN', 'Audit and diagnostics', 'Keeping the System Event Log up to date',
     $t$Load the list again by hand, or switch on automatic loading.$t$,
     'AUDIT_VIEW', 'en', 1103),
    ('ADMIN_AUDIT_EXPORT', 'ADMIN', 'Audit and diagnostics', 'Saving the events on screen as a CSV file',
     $t$Save the rows of the page you are looking at.$t$,
     'AUDIT_VIEW', 'en', 1104),
    ('ADMIN_AUDIT_MARKERS', 'ADMIN', 'Audit and diagnostics', 'Live Change Markers section by section',
     $t$Every part of the Live Change Markers page and what it tells you.$t$,
     'AUDIT_VIEW', 'en', 1110),
    ('ADMIN_AUDIT_MARKERS_USE', 'ADMIN', 'Audit and diagnostics', 'Checking whether the screens are being told about changes',
     $t$Check that changes are noticed. Find one table or screen.$t$,
     'AUDIT_VIEW', 'en', 1111)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    ('ADMIN_AUDIT_EVENTS', 1, $s$The System Event Log is a diary. The system writes it by itself. Each time someone signs in, makes, changes, approves or deletes something, the system writes one line. The line says what happened. It says which record it was. It says when, and who did it. This page lets you read the diary. You can only read. Nothing you do here changes anything. Look in the left menu under "Audit & Diagnostics". Press "System Event Log". Only an administrator who was given the right to view audit records sees this group and these pages.$s$, 'admin-screen-auditEvents.png', 'The System Event Log'),
    ('ADMIN_AUDIT_EVENTS', 2, $s$The title bar says System Event Log. Beside it, a grey tag shows how many events fit your filters, for example "37 events". More than 10,000 can fit. Then the tag says "10,000+ events". A line under the filters says "More than 10,000 events match: narrow the date range or add a filter."$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 3, $s$The title bar also has a tick box "Auto-refresh (15 s)". It has two buttons, Refresh and Export page (CSV). Read "Keeping the System Event Log up to date" and "Saving the events on screen as a CSV file" to learn more.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 4, $s$Table is a list of the kinds of record the system keeps. It starts with "All tables". It holds only the kinds that appear in the events of the last 30 days. Pick one. The list gets shorter at once.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 5, $s$Action tells what was done. It starts with "All actions". It holds the actions of the last 30 days. Three examples are CREATE, APPROVE and LOGIN. Pick one. The list gets shorter at once.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 6, $s$Module tells which part of the application the event belongs to. It starts with "All modules". It holds the modules of the last 30 days. Pick one. The list gets shorter at once.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 7, $s$Actor (Sangha Sevi ID): type the ID of the person who did it, for example SS12. Capital or small letters both work. Press Enter or Search.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 8, $s$Record reference number is the long number of one record. The box says "Record reference number (no date limit when set)". Fill it in. The list then shows every event of that record, from any date. Press Enter or Search.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 9, $s$Result has three choices: Any, Success or Failed. Pick one. The list gets shorter at once.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 10, $s$From and To are the start and the end, a date and a time. From is filled in for you. It is the time 24 hours ago. So the page opens on the last day. Change From or To. The list gets shorter at once. Leave To empty to mean "up to now".$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 11, $s$Search summary: type words to look for. The words are looked for in the summary, module, table and action of each event. Press Enter or Search.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 12, $s$Press Search to use everything you typed. Press Reset (last 24 h) to clear every filter. It also puts From back to 24 hours ago.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 13, $s$From can be empty while no Record ID is given. Then a line says "No start time given: showing events since" and shows a date and time "(last 24 hours)." The page never reads the whole history without a start time or a Record ID.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 14, $s$The list has six columns. When shows the date and time. Press the name When to turn the order round. You see newest first or oldest first. Action is a small tag that says what was done. Table is the kind of record. Summary is a short sentence about what happened. Actor is the person, written as "Name (Sangha Sevi ID)". It says "System / unattributed" when no person is recorded. Result is a green tag "OK" or a red tag "Failed". Some events show no tag, because success or failure does not fit them.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 15, $s$A spinner turns while the list loads. A red message shows if the list could not load. If nothing fits, the page says "No events match these filters."$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 16, $s$The page shows fifty events at a time. When there are more, a bar at the bottom says "Page 1 of 3". It has the buttons Prev and Next. Prev is grey on the first page. Next is grey on the last page.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 17, $s$Press any row to open that event. Read "Opening one event and seeing what changed" to learn more.$s$, NULL, NULL),

    ('ADMIN_AUDIT_FILTER', 1, $s$Open System Event Log from the left menu, under "Audit & Diagnostics". The list opens on the last 24 hours. The newest event is first.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 2, $s$To see one kind of record, one action, one module or only failures, pick it in Table, Action, Module or Result. The list changes at once. You can use more than one together.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 3, $s$To see what one person did, type their Sangha Sevi ID in "Actor (Sangha Sevi ID)". An example is SS12. Press Enter or Search.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 4, $s$To look further back than yesterday, change From. You can change To too. Pick a date and a time in the box. The list changes at once.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 5, $s$To look for words, type them in Search summary. Press Enter or Search. The words are looked for in the summary, the module, the table name and the action.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 6, $s$To see the whole story of one record, paste its reference number into "Record reference number". Press Enter or Search. Every date is then included. There is an easier way. Open one of its events. Press "All events for this record".$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 7, $s$A grey tag in the title bar shows how many events fit. If it says "10,000+ events", add a filter. Or make the dates closer together.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 8, $s$Press the name When to switch between newest first and oldest first. Press Prev and Next to move between pages. Each page has fifty events.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 9, $s$To start again, press Reset (last 24 h). Every filter is cleared. The list goes back to the last 24 hours.$s$, NULL, NULL),

    ('ADMIN_AUDIT_EVENT_DETAIL', 1, $s$Press the row of the event you want. The list goes away. The page of that event opens. At the top left you see "← Back to list".$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENT_DETAIL', 2, $s$The title looks like "UPDATE on person". The date and time are under it. At the top right is the button "All events for this record". Press it to see every event of the same record, from any date, newest first. It also takes you back to the list.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENT_DETAIL', 3, $s$Six facts are shown. Summary says in one sentence what happened. Module is the part of the application. Actor is who did it, written as "Name (Sangha Sevi ID)", or "System / unattributed". Record reference number is the number of the record. Event ID is the number of this line of the diary. Result is Success, Failed or Not applicable. A dash means nothing was recorded.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENT_DETAIL', 4, $s$"Details kept for this event (values before and after, and where the request came from)" shows the technical note the system kept. It is written as plain text. A spinner turns while it loads. If there is no note, the page says "This event carries no extra details."$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENT_DETAIL', 5, $s$"Field-level changes in the same transaction" is a table. Its columns are Field, Old value, New value and Reason. Each row is one piece of information that one action changed on the same record. Read a row like this: the field was this, and now it is that. A dash means empty. Reason shows why it was changed, if a reason was given.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENT_DETAIL', 6, $s$There can be no rows. Then the page says: "No field-level rows were recorded with this event (explicit application events, excluded columns and excluded tables have none)." This is not a mistake.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENT_DETAIL', 7, $s$The event might not load. Then a red message says why. Press "← Back to list". Your filters and your page stay as they were.$s$, NULL, NULL),

    ('ADMIN_AUDIT_AUTOREFRESH', 1, $s$When you open the page, the list does not change by itself. Press Refresh in the title bar. The list loads again with the same filters.$s$, NULL, NULL),
    ('ADMIN_AUDIT_AUTOREFRESH', 2, $s$To make the page load by itself, tick "Auto-refresh (15 s)". The box has no tick when you open the page. After you tick it, the list loads again every 15 seconds. It does this quietly. The spinner does not show.$s$, NULL, NULL),
    ('ADMIN_AUDIT_AUTOREFRESH', 3, $s$The page does not load again while you look at one event. So the page does not change under you. It also waits while the browser tab is hidden. It waits while another page of the console is open.$s$, NULL, NULL),
    ('ADMIN_AUDIT_AUTOREFRESH', 4, $s$The normal automatic screen updates used in the rest of the application do not tell this list about new events. Press Refresh or tick this box to see new events.$s$, NULL, NULL),
    ('ADMIN_AUDIT_AUTOREFRESH', 5, $s$Take the tick away to stop.$s$, NULL, NULL),

    ('ADMIN_AUDIT_EXPORT', 1, $s$Set the filters. Go to the page you want to keep.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EXPORT', 2, $s$Press "Export page (CSV)" in the title bar. The button is grey when the list is empty.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EXPORT', 3, $s$Your browser saves a file. Its name is system_event_log_page.csv. A spreadsheet program can open it.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EXPORT', 4, $s$The file holds only the rows of the page you see. That is up to fifty rows. It does not hold all the events that fit. For each event it has the date and time, action, table, record reference, module, summary, result, actor ID and actor name. To save more, go to the next page. Press the button again.$s$, NULL, NULL),

    ('ADMIN_AUDIT_MARKERS', 1, $s$Look in the left menu under "Audit & Diagnostics". Press Live Change Markers. The application keeps open screens up to date by itself. Each important kind of record has a change number. The number goes up each time something is saved to that kind of record. Each open page keeps asking for these numbers. A page loads a screen again only when the number behind that screen has gone up. This page shows the numbers. Use it to find out if this works. You can only read here. Nothing you do changes anything. Only an administrator who was given the right to view audit records sees this page.$s$, 'admin-screen-liveMarkers.png', 'The Live Change Markers page'),
    ('ADMIN_AUDIT_MARKERS', 2, $s$In the title bar, small grey text says "Updated". It shows a time and "(every 5 s)". The page asks for fresh numbers every 5 seconds. It does this while you look at it and the browser tab is visible. Press Refresh to ask at once.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 3, $s$A paragraph under the title explains the page. It says: "One row per watched table. A database trigger bumps the table's change number (change_seq, taken from one global sequence) whenever a write to it commits. Every open page polls /live/changes, compares the numbers with the ones it saw before, and reloads only the screens fed by a table whose number grew. Rows highlighted in yellow changed since the previous poll."$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 4, $s$Four boxes give totals. Watched tables is how many rows are in the list. On the live whitelist is how many tables the system may announce to open pages. Latest change number is the biggest change number so far. Most recently changed is the name of the table that changed last. A dash shows while nothing is loaded.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 5, $s$A table can be allowed to be announced and still have no row yet. Then a line says "Whitelisted but no marker row yet:" and lists the table names.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 6, $s$Filter: type part of a table name or a screen name. Only the rows that fit are shown. The box says "Table or screen name…".$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 7, $s$The table has five columns. The table that changed last is at the top. Table is the name of the kind of record. Change # is its change number. Changed tells how long ago it last changed, for example "5 s ago", "3 min ago", "2 h ago" or "4 d ago". The exact date and time are under it. Drives (admin tabs) lists the screens of this console that load again when the table changes. It shows a dash when no screen does. Live whitelist shows a green "Yes" if open pages are told when this table changes. It shows a red "No" if they are not told.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 8, $s$A row turns yellow when its change number went up since the last check. That means something was just saved to that table. The yellow goes away at the next check.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 9, $s$The numbers might not load. Then a red message says why. If there is nothing to show, the page says "No markers to show."$s$, NULL, NULL),

    ('ADMIN_AUDIT_MARKERS_USE', 1, $s$Look in the left menu under "Audit & Diagnostics". Press Live Change Markers.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS_USE', 2, $s$To check that a change is noticed, save a change on another screen. Or ask someone to do it. In about 5 seconds, the row of the matching table jumps to the top. It turns yellow. Its Change # goes up. "Latest change number" and "Most recently changed" at the top change too.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS_USE', 3, $s$To find one table or screen, type part of its name in Filter. Look at "Drives (admin tabs)" for a screen name. Type that name. The tables that feed that screen show up. Clear the box to see every row again.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS_USE', 4, $s$A "No" under "Live whitelist" does not mean something is broken. It means open pages are not told about that table. So no screen loads again by itself because of it.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS_USE', 5, $s$Press Refresh to check at once. You do not have to wait for the next 5 seconds. When you leave the page, the checking stops. When you come back, it starts again.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_AUDIT_READ_ONLY', 'ADMIN', 'AUDIT_VIEW',
     $q$Can I change or delete an event in the System Event Log?$q$,
     $a$No. Both pages under "Audit & Diagnostics" are only for reading. The system writes the diary by itself when things are saved. It has no button to change or remove a line.$a$, 'en', 1100),
    ('ADMIN_FAQ_AUDIT_NO_ACCESS', 'ADMIN', 'AUDIT_VIEW',
     $q$Why do I not see "Audit & Diagnostics" in the menu?$q$,
     $a$Only an administrator who was given the right to view audit records sees it. If you need it, ask the person who gives out roles in your organisation.$a$, 'en', 1101),
    ('ADMIN_FAQ_AUDIT_ONLY_24H', 'ADMIN', 'AUDIT_VIEW',
     $q$Why do I see only yesterday and today in the System Event Log?$q$,
     $a$The page opens on the last 24 hours. To go further back, change the From date and time. To see everything about one record from any date, fill in Record reference number. Or open one of its events and press "All events for this record".$a$, 'en', 1102),
    ('ADMIN_FAQ_AUDIT_FAILED', 'ADMIN', 'AUDIT_VIEW',
     $q$What does Failed mean in the Result column?$q$,
     $a$The system wrote down that the action did not work. To see only these, pick Failed in Result. Some events show no tag in Result, because success or failure does not fit them.$a$, 'en', 1103),
    ('ADMIN_FAQ_AUDIT_UNATTRIBUTED', 'ADMIN', 'AUDIT_VIEW',
     $q$What does "System / unattributed" mean under Actor?$q$,
     $a$No person was written down for that event. So the page cannot show a name.$a$, 'en', 1104),
    ('ADMIN_FAQ_AUDIT_MARKERS_NO', 'ADMIN', 'AUDIT_VIEW',
     $q$What does "No" under "Live whitelist" mean on the Live Change Markers page?$q$,
     $a$The table is watched. But open pages are not told about it. So no screen loads again by itself because of it.$a$, 'en', 1105)
ON CONFLICT (faq_code, language_code) DO NOTHING;
