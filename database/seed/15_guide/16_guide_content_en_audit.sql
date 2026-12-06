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
     $t$Every part of the System Event Log: the filters, the list of events and the details of one event.$t$,
     'AUDIT_VIEW', 'en', 1100),
    ('ADMIN_AUDIT_FILTER', 'ADMIN', 'Audit and diagnostics', 'Finding events in the System Event Log',
     $t$Narrow the list by table, action, module, person, record, result, dates or words.$t$,
     'AUDIT_VIEW', 'en', 1101),
    ('ADMIN_AUDIT_EVENT_DETAIL', 'ADMIN', 'Audit and diagnostics', 'Opening one event and seeing what changed',
     $t$See who did something, when, and which fields were changed from what to what.$t$,
     'AUDIT_VIEW', 'en', 1102),
    ('ADMIN_AUDIT_AUTOREFRESH', 'ADMIN', 'Audit and diagnostics', 'Keeping the System Event Log up to date',
     $t$Refresh the list by hand or switch on automatic refresh.$t$,
     'AUDIT_VIEW', 'en', 1103),
    ('ADMIN_AUDIT_EXPORT', 'ADMIN', 'Audit and diagnostics', 'Saving the events on screen as a CSV file',
     $t$Download the rows of the current page.$t$,
     'AUDIT_VIEW', 'en', 1104),
    ('ADMIN_AUDIT_MARKERS', 'ADMIN', 'Audit and diagnostics', 'Live Change Markers section by section',
     $t$Every part of the Live Change Markers page and what it tells you.$t$,
     'AUDIT_VIEW', 'en', 1110),
    ('ADMIN_AUDIT_MARKERS_USE', 'ADMIN', 'Audit and diagnostics', 'Checking whether the screens are being told about changes',
     $t$Use the page to see that changes are being noticed, and find one table or screen.$t$,
     'AUDIT_VIEW', 'en', 1111)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    ('ADMIN_AUDIT_EVENTS', 1, $s$The System Event Log is a diary kept by the system. Each time someone signs in, creates, changes, approves or deletes something, the system writes one line saying what happened, to which record, when, and who did it. This page lets you read that diary. It is for reading only: nothing you do here changes any data. Open it from the left menu, under "Audit & Diagnostics", by pressing "System Event Log". Only an administrator who has been given the right to view audit records sees this menu group and these pages.$s$, 'admin-screen-auditEvents.png', 'The System Event Log'),
    ('ADMIN_AUDIT_EVENTS', 2, $s$The title bar says System Event Log. Next to it a grey tag shows how many events match your filters, for example "37 events". If more than 10,000 match, it shows "10,000+ events" and a line under the filters says "More than 10,000 events match: narrow the date range or add a filter."$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 3, $s$In the title bar there is also a tick box "Auto-refresh (15 s)" and two buttons: Refresh and Export page (CSV). See "Keeping the System Event Log up to date" and "Saving the events on screen as a CSV file".$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 4, $s$Table: a list of the kinds of record the system keeps, starting with "All tables". The list holds only those that appear in the events of the last 30 days. Choosing one narrows the list at once.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 5, $s$Action: what was done, starting with "All actions". The list holds the actions seen in the last 30 days. Examples are CREATE, APPROVE and LOGIN. Choosing one narrows the list at once.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 6, $s$Module: the part of the application the event belongs to, starting with "All modules". The list holds the modules seen in the last 30 days. Choosing one narrows the list at once.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 7, $s$Actor (Sangha Sevi ID): type the ID of the person who did it, for example SS12. Capital or small letters both work. Press Enter or Search to apply it.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 8, $s$Record reference number: the long reference number of one record (the box says "Record reference number (no date limit when set)"). When it is filled in, the list shows every event of that record whatever the date. Press Enter or Search to apply it.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 9, $s$Result: Any, Success or Failed. Choosing one narrows the list at once.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 10, $s$From and To: the start and end date and time. From is filled in for you with the moment 24 hours ago, so the page opens on the last day. Changing either one narrows the list at once. Leave To empty for "up to now".$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 11, $s$Search summary: type words to look for in the summary, module, table or action of an event. Press Enter or Search to apply it.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 12, $s$Search applies everything you have typed. Reset (last 24 h) clears every filter and puts From back to 24 hours ago.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 13, $s$If From is empty and no Record ID is given, a line says "No start time given: showing events since" a date and time "(last 24 hours)." The page never searches the whole history without a start time or a Record ID.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 14, $s$The list has six columns. When: the date and time. Press the heading When to turn the order round: newest first or oldest first. Action: a small tag with what was done. Table: the kind of record. Summary: a short sentence saying what happened. Actor: the person, as "Name (Sangha Sevi ID)". It says "System / unattributed" when no person is recorded. Result: a green tag "OK" or a red tag "Failed". Some events show no tag because success or failure does not apply to them.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 15, $s$A spinner shows while the list loads. A red message shows if it could not be loaded. If nothing matches, the page says "No events match these filters."$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 16, $s$Fifty events are shown at a time. When there are more, a bar at the bottom says "Page 1 of 3" and has the buttons Prev and Next. Prev is grey on the first page and Next is grey on the last page.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENTS', 17, $s$Press any row to open that event. See "Opening one event and seeing what changed".$s$, NULL, NULL),

    ('ADMIN_AUDIT_FILTER', 1, $s$Open System Event Log from the left menu, under "Audit & Diagnostics". The list opens on the last 24 hours, newest first.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 2, $s$To look at one kind of record, one action, one module or only failures, choose it in Table, Action, Module or Result. The list changes at once. You can combine them.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 3, $s$To see what one person did, type their Sangha Sevi ID (for example SS12) in "Actor (Sangha Sevi ID)" and press Enter or Search.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 4, $s$To look further back than yesterday, change From (and, if you wish, To). A date and time must be chosen in the box. The list changes at once.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 5, $s$To look for words, type them in Search summary and press Enter or Search. The words are looked for in the summary, the module, the table name and the action.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 6, $s$To see the whole history of one record, paste its reference number into "Record reference number" and press Enter or Search. Any date is then included. The easier way is to open one of its events and press "All events for this record".$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 7, $s$The grey tag in the title bar shows how many events match. If it says "10,000+ events", add a filter or shorten the dates.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 8, $s$Press the heading When to switch between newest first and oldest first. Press Prev and Next to move between pages of fifty.$s$, NULL, NULL),
    ('ADMIN_AUDIT_FILTER', 9, $s$To start again, press Reset (last 24 h). Every filter is cleared and the list goes back to the last 24 hours.$s$, NULL, NULL),

    ('ADMIN_AUDIT_EVENT_DETAIL', 1, $s$In the list, press the row of the event you want. The list is replaced by that event's page, with "← Back to list" at the top left.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENT_DETAIL', 2, $s$The title reads like "UPDATE on person", with the date and time under it. At the top right, "All events for this record" shows every event of the same record, of any date, newest first, and goes back to the list.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENT_DETAIL', 3, $s$Six facts are shown. Summary: what happened in a sentence. Module: the part of the application. Actor: who did it, as "Name (Sangha Sevi ID)", or "System / unattributed". Record reference number: the reference number of the record. Event ID: the reference number of this line of the diary. Result: Success, Failed or Not applicable. A dash means nothing was recorded.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENT_DETAIL', 4, $s$"Details kept for this event (values before and after, and where the request came from)" shows the technical record the system kept for the event, as written text. A spinner shows while it loads. If there is none, it says "This event carries no extra details."$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENT_DETAIL', 5, $s$"Field-level changes in the same transaction" is a table with Field, Old value, New value and Reason. It has one row for each piece of information that was changed by the same action on the same record. Read it as: this field was this, and became that. A dash means empty. Reason shows the reason given for the change, if any.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENT_DETAIL', 6, $s$If there are no rows, it says: "No field-level rows were recorded with this event (explicit application events, excluded columns and excluded tables have none)." The page does not treat this as an error.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EVENT_DETAIL', 7, $s$If the event cannot be loaded, a red message says why. Press "← Back to list" to return. Your filters and page are kept.$s$, NULL, NULL),

    ('ADMIN_AUDIT_AUTOREFRESH', 1, $s$The list does not update by itself when you open the page. Press Refresh in the title bar to load it again with the same filters.$s$, NULL, NULL),
    ('ADMIN_AUDIT_AUTOREFRESH', 2, $s$To have the page refresh by itself, tick "Auto-refresh (15 s)". It is not ticked when you open the page. Every 15 seconds the list is loaded again, quietly, without the spinner.$s$, NULL, NULL),
    ('ADMIN_AUDIT_AUTOREFRESH', 3, $s$It does not refresh while you are looking at one event, so the page does not change under you. It also waits while the browser tab is hidden or while another page of the console is open.$s$, NULL, NULL),
    ('ADMIN_AUDIT_AUTOREFRESH', 4, $s$The list is not told about new events by the normal automatic screen updates used elsewhere in the application. Use Refresh or this tick box to see new events.$s$, NULL, NULL),
    ('ADMIN_AUDIT_AUTOREFRESH', 5, $s$Untick the box to stop.$s$, NULL, NULL),

    ('ADMIN_AUDIT_EXPORT', 1, $s$Set the filters and the page you want to keep.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EXPORT', 2, $s$Press "Export page (CSV)" in the title bar. The button is grey when the list is empty.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EXPORT', 3, $s$Your browser saves a file called system_event_log_page.csv. It can be opened in a spreadsheet program.$s$, NULL, NULL),
    ('ADMIN_AUDIT_EXPORT', 4, $s$The file holds only the rows on the page you are looking at (up to fifty), not all matching events. For each event it has the date and time, action, table, record reference, module, summary, result, actor ID and actor name. To save more, go to the next page and press the button again.$s$, NULL, NULL),

    ('ADMIN_AUDIT_MARKERS', 1, $s$Open Live Change Markers from the left menu, under "Audit & Diagnostics". The application keeps open screens up to date by itself. For this, every important kind of record has a change number that goes up each time something is saved to it. Each open page keeps asking for these numbers and reloads a screen only when the number behind it has gone up. This page shows those numbers. It is for finding out whether that is working. It is for reading only and changes nothing. Only an administrator who has been given the right to view audit records sees it.$s$, 'admin-screen-liveMarkers.png', 'The Live Change Markers page'),
    ('ADMIN_AUDIT_MARKERS', 2, $s$In the title bar, a small grey text says "Updated" with the time and "(every 5 s)". The page asks for fresh numbers every 5 seconds while you are looking at it and the browser tab is visible. Refresh asks at once.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 3, $s$Under the title, a paragraph explains the page: "One row per watched table. A database trigger bumps the table's change number (change_seq, taken from one global sequence) whenever a write to it commits. Every open page polls /live/changes, compares the numbers with the ones it saw before, and reloads only the screens fed by a table whose number grew. Rows highlighted in yellow changed since the previous poll."$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 4, $s$Four boxes give the totals. Watched tables: how many rows are in the list. On the live whitelist: how many tables the system is allowed to announce to open pages. Latest change number: the highest change number so far. Most recently changed: the name of the table that changed last. A dash is shown while nothing is loaded.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 5, $s$If some table is allowed to be announced but has no row yet, a line says "Whitelisted but no marker row yet:" followed by the table names.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 6, $s$Filter: type part of a table name or a screen name to show only the matching rows. The box says "Table or screen name…".$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 7, $s$The table has five columns, with the most recently changed first. Table: the name of the kind of record. Change #: its change number. Changed: how long ago it last changed (for example "5 s ago", "3 min ago", "2 h ago" or "4 d ago") with the exact date and time under it. Drives (admin tabs): the screens of this console that reload when the table changes, or a dash when none does. Live whitelist: a green "Yes" if open pages are told when this table changes, a red "No" if they are not.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 8, $s$A row is highlighted in yellow when its change number went up since the previous check, which means something was just saved to that table. The highlight goes at the next check.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS', 9, $s$If the numbers cannot be loaded, a red message says why. If there is nothing to show, the page says "No markers to show."$s$, NULL, NULL),

    ('ADMIN_AUDIT_MARKERS_USE', 1, $s$Open Live Change Markers from the left menu, under "Audit & Diagnostics".$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS_USE', 2, $s$To check that a change is being noticed, save a change on another screen (or ask someone to). Within about 5 seconds the row for the matching table moves to the top, turns yellow and its Change # goes up. "Latest change number" and "Most recently changed" at the top change too.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS_USE', 3, $s$To find one table or screen, type part of its name in Filter. For example, typing the name of a screen listed under "Drives (admin tabs)" shows the tables that feed it. Clear the box to see all rows again.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS_USE', 4, $s$A "No" under "Live whitelist" does not mean something is broken. It means that table is not announced to open pages, so no screen reloads by itself because of it.$s$, NULL, NULL),
    ('ADMIN_AUDIT_MARKERS_USE', 5, $s$Press Refresh to check at once instead of waiting for the next 5 seconds. When you leave the page, the checking stops. When you come back, it starts again.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_AUDIT_READ_ONLY', 'ADMIN', 'AUDIT_VIEW',
     $q$Can I change or delete an event in the System Event Log?$q$,
     $a$No. Both pages under "Audit & Diagnostics" are for reading only. The diary is written by the system itself when things are saved, and it has no button to edit or remove a line.$a$, 'en', 1100),
    ('ADMIN_FAQ_AUDIT_NO_ACCESS', 'ADMIN', 'AUDIT_VIEW',
     $q$Why do I not see "Audit & Diagnostics" in the menu?$q$,
     $a$It is shown only to an administrator who has been given the right to view audit records. If you need it, ask the person who gives out roles in your organisation.$a$, 'en', 1101),
    ('ADMIN_FAQ_AUDIT_ONLY_24H', 'ADMIN', 'AUDIT_VIEW',
     $q$Why do I see only yesterday and today in the System Event Log?$q$,
     $a$The page opens on the last 24 hours. To go further back, change the From date and time. To see everything about one record at any date, fill in Record reference number, or open one of its events and press "All events for this record".$a$, 'en', 1102),
    ('ADMIN_FAQ_AUDIT_FAILED', 'ADMIN', 'AUDIT_VIEW',
     $q$What does Failed mean in the Result column?$q$,
     $a$The system recorded that the action did not succeed. To see only these, choose Failed in Result. Some events show no tag in Result because success or failure does not apply to them.$a$, 'en', 1103),
    ('ADMIN_FAQ_AUDIT_UNATTRIBUTED', 'ADMIN', 'AUDIT_VIEW',
     $q$What does "System / unattributed" mean under Actor?$q$,
     $a$No person is recorded for that event, so the page cannot name one.$a$, 'en', 1104),
    ('ADMIN_FAQ_AUDIT_MARKERS_NO', 'ADMIN', 'AUDIT_VIEW',
     $q$What does "No" under "Live whitelist" mean on the Live Change Markers page?$q$,
     $a$The table is watched, but it is not on the list of tables announced to open pages, so no screen reloads by itself because of it.$a$, 'en', 1105)
ON CONFLICT (faq_code, language_code) DO NOTHING;
