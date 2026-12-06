-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Admin "Reference data and settings" screens
--         (Reference Data, Geography, Location Approvals, System Settings with the Festival Calendar)
-- File: 09_guide_content_en_admin_settings.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read from frontend/admin.html (tabs refData, geography, geoApprovals,
-- sysSettings and the Master Data Value, Setting, Sequence and Festival Date windows), frontend/assets/js/admin.js,
-- api/routers/foundation.py and api/routers/geo_approval.py on 2026-12-05.
-- Who sees what in the app: FOUNDATION_VIEW for the lists, FOUNDATION_MANAGE for the Add / Edit buttons of values,
-- settings and sequences, FOUNDATION_CALENDAR_MANAGE for the festival date buttons, GEO_ENTRY_APPROVE or
-- FOUNDATION_MANAGE for Location Approvals. All of these screens sit in the "Settings" group of the menu.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('ADMIN_SETTINGS_REFDATA_TOUR', 'ADMIN', 'Reference data and settings', 'Reference Data section by section',
     $t$The lists of choices the whole application uses, and the document list.$t$,
     'FOUNDATION_VIEW', 'en', 400),
    ('ADMIN_SETTINGS_REFDATA_ADD', 'ADMIN', 'Reference data and settings', 'Adding a value to a category',
     $t$Add a new choice to one of the lists, for example a new document type.$t$,
     'FOUNDATION_MANAGE', 'en', 401),
    ('ADMIN_SETTINGS_REFDATA_SWITCH', 'ADMIN', 'Reference data and settings', 'Switching a value off or on',
     $t$Stop offering a choice in lists without deleting it, or bring it back.$t$,
     'FOUNDATION_MANAGE', 'en', 403),
    ('ADMIN_SETTINGS_REFDATA_EDIT', 'ADMIN', 'Reference data and settings', 'Changing a value in a category',
     $t$Correct the name, the description or the position of an existing choice.$t$,
     'FOUNDATION_MANAGE', 'en', 402),

    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 'ADMIN', 'Reference data and settings', 'Geography section by section',
     $t$Browse countries, states, districts, cities and villages, PIN codes, post offices and Sakha branches.$t$,
     'FOUNDATION_VIEW', 'en', 410),
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 'ADMIN', 'Reference data and settings', 'Finding a PIN, its post offices and the Sakha branches near it',
     $t$Narrow the three lists step by step, or start from a city or a PIN.$t$,
     'FOUNDATION_VIEW', 'en', 411),

    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 'ADMIN', 'Reference data and settings', 'Location Approvals section by section',
     $t$Places that members added while registering, waiting for a check.$t$,
     'GEO_ENTRY_APPROVE', 'en', 420),
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 'ADMIN', 'Reference data and settings', 'Approving a place a member proposed',
     $t$Accept the place exactly as the member typed it.$t$,
     'GEO_ENTRY_APPROVE', 'en', 421),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 'ADMIN', 'Reference data and settings', 'Correcting a place a member proposed',
     $t$Replace a wrongly spelt place by the right one and say why.$t$,
     'GEO_ENTRY_APPROVE', 'en', 422),

    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 'ADMIN', 'Reference data and settings', 'System Settings section by section',
     $t$The list of settings and the list of ID sequences.$t$,
     'FOUNDATION_VIEW', 'en', 430),
    ('ADMIN_SETTINGS_SETTING_ADD', 'ADMIN', 'Reference data and settings', 'Adding a setting',
     $t$Create a new setting with its data type.$t$,
     'FOUNDATION_MANAGE', 'en', 431),
    ('ADMIN_SETTINGS_SETTING_EDIT', 'ADMIN', 'Reference data and settings', 'Changing a setting',
     $t$Change the value or the description of an existing setting.$t$,
     'FOUNDATION_MANAGE', 'en', 432),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 'ADMIN', 'Reference data and settings', 'Adding an ID sequence',
     $t$Create a new numbered series of identifiers.$t$,
     'FOUNDATION_MANAGE', 'en', 433),
    ('ADMIN_SETTINGS_SEQUENCE_EDIT', 'ADMIN', 'Reference data and settings', 'Changing an ID sequence',
     $t$Change the name, prefix, padding or description of a series.$t$,
     'FOUNDATION_MANAGE', 'en', 434),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 'ADMIN', 'Reference data and settings', 'Festival Calendar section by section',
     $t$The dates on which festivals were observed, year by year.$t$,
     'FOUNDATION_VIEW', 'en', 435),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 'ADMIN', 'Reference data and settings', 'Recording a festival date',
     $t$Enter the observed date of a festival for one year.$t$,
     'FOUNDATION_CALENDAR_MANAGE', 'en', 436),
    ('ADMIN_SETTINGS_FESTIVAL_EDIT', 'ADMIN', 'Reference data and settings', 'Changing a festival date',
     $t$Correct a recorded date, its source or its remarks.$t$,
     'FOUNDATION_CALENDAR_MANAGE', 'en', 437),
    ('ADMIN_SETTINGS_FESTIVAL_CONFIRM', 'ADMIN', 'Reference data and settings', 'Confirming a provisional festival date',
     $t$Mark a recorded date as confirmed with one button.$t$,
     'FOUNDATION_CALENDAR_MANAGE', 'en', 438)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ---------------------------------------------------------------- Reference Data: tour
    ('ADMIN_SETTINGS_REFDATA_TOUR', 1, $s$Open Reference Data in the Settings group of the menu. The page is titled Reference Data. It holds the lists of choices used all over the application (for example document types) and a list of documents. Every administrator who may view foundation data can read it. Only an administrator who may manage foundation data sees the buttons that add or change a value.$s$, 'admin-screen-refData.png', 'The Reference Data screen'),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 2, $s$Top right of the card are the buttons "+ Add Value", "Master Data" and "Documents". "+ Add Value" shows only while Master Data is open and only for an administrator who may manage foundation data. The button of the part you are in is shown in the strong colour.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 3, $s$While the page loads, a round spinner turns. If you may not view the data, a red message says "You do not have permission to view reference data."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 4, $s$Master Data: choose a Category from the list that starts with "Select a category…". Each category is shown as its name followed by its code in brackets. Until you choose one, no values are shown.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 5, $s$After you choose a category, a bar "Sort by" offers three headings: Code, Name and Active. Press a heading to sort by it. Press it again to reverse the order. The arrow beside it shows the direction (↑ or ↓); ↕ means that list is not sorted by that heading. Rows with nothing in that column always come last. Before you press anything, the values are in their own display order and then by name.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 6, $s$Each value is one row: its Code on the left, and on the right its name, with its description in small grey letters below. A grey tag "Inactive" shows beside the name of a value that is switched off. An administrator who may manage foundation data also sees two buttons on every row: Edit (not available while the value is switched off) and Switch off or Switch on. See "Changing a value in a category" and "Switching a value off or on".$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 7, $s$If the category has no values, the page says "No values in this category."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 8, $s$Documents: press the Documents button. A list of documents on file appears. The bar "Sort by" offers Name, Type, Number and Version. Each row shows the document name, and below it the type and the number joined by a dot. On the right it shows the file type (if known) and the version, for example "v1". If there are none, the page says "No documents found." This list is for reading only: it has no Add or Edit button.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 9, $s$Press Master Data to go back to the categories. The page reads the lists again each time you open it, and refreshes by itself when someone else changes a value.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Reference Data: add
    ('ADMIN_SETTINGS_REFDATA_ADD', 1, $s$Open Reference Data and keep Master Data on screen. If you want, first choose the Category you will add to. Then press "+ Add Value" at the top right. Only an administrator who may manage foundation data sees this button.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_ADD', 2, $s$A window opens, titled Add Master Data Value. The Category list is already set to the category you were looking at; choose another from "Select a category…" if needed. When a category is chosen, a grey line lists up to three values it already has, for example "Existing values: CODE — Name". Use them as a pattern.$s$, 'admin-refdata-add-1.png', 'The Add Master Data Value window'),
    ('ADMIN_SETTINGS_REFDATA_ADD', 3, $s$Type the Value Code. It is stored in capital letters. The note under the box says: "Stored in upper case. Immutable after creation — referenced by other records." That means the code can never be changed afterwards.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_ADD', 4, $s$Type the Value Name, which is what people will read on screen.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_ADD', 5, $s$Description is optional: write what the value stands for. Display Order is a whole number, 0 or more, that decides where the value comes in the list (smaller numbers first). It starts as 0.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_ADD', 6, $s$Press Add. The button stays grey until a category, a code and a name are filled in. The window closes, the list shows the category you added to, and a green message says "Value added."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_ADD', 7, $s$If something is wrong, a red message appears inside the window and nothing is saved. For example, "Value 'CODE' already exists in category 'CATEGORY'." means that code is already used in that category. Fix it and press Add again. Cancel closes the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Reference Data: edit
    ('ADMIN_SETTINGS_REFDATA_EDIT', 1, $s$Open Reference Data, choose the Category, and press Edit on the row of the value. Only an administrator who may manage foundation data sees Edit.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_EDIT', 2, $s$A window opens, titled Edit Master Data Value. Under the title it shows the category code and the value code, joined by a dot. These two cannot be changed.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_EDIT', 3, $s$You can change the Value Name, the Description (optional) and the Display Order (a whole number, 0 or more).$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_EDIT', 4, $s$Press Save. The button stays grey while the Value Name is empty. The window closes, the list is read again and a green message says "Value updated." If the change is refused, a red message appears inside the window. Cancel closes the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Reference data: switch a value off or on
    ('ADMIN_SETTINGS_REFDATA_SWITCH', 1, $s$Switching a value off stops it being offered in lists and choices. Nothing is deleted: records that already use the value keep it, and the value can be switched on again at any time. Only an administrator who may manage foundation data sees the buttons.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_SWITCH', 2, $s$Open Reference Data, choose the Category, and press "Switch off" on the row of the value. A question asks you to confirm. Confirm to go on.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_SWITCH', 3, $s$A green message says "Value switched off." The row gets a grey "Inactive" tag and its button now says "Switch on". The Edit button of that row is greyed out until the value is switched on again.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_SWITCH', 4, $s$To bring the value back, press "Switch on" on its row. A green message says "Value switched on." and the tag goes away.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 1, $s$Open Geography in the Settings group of the menu. The page is titled Geography. It is for looking things up: it has no button to add or change a place. Members propose new places while they register, and an administrator checks them in Location Approvals.$s$, 'admin-screen-geography.png', 'The Geography screen'),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 2, $s$While the page loads, a spinner turns. A red message says "You do not have permission to view geography data." if you may not view it, or "Failed to load countries." if the list could not be read.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 3, $s$At the top are up to four lists, each starting at the next level down. Country is always shown and starts at "Select…". State appears once the country has states. District appears once the state has districts. City / Village appears once there are cities or villages to choose from, and starts at "All…". State and District are greyed out until the level above is chosen.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 4, $s$Under the lists, once a country is chosen, a line "Showing" gives the choices you made, joined by ›: country, state, district and, if you chose one, "PIN" with the number and a "clear" link. Press "clear" to leave the PIN.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 5, $s$Hints under the lists tell you what to do next: "Select a country to begin." before a country is chosen, "Select a state to see its districts and postal codes." after a country, and "No districts or postal codes found for this state." when the state has none.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 6, $s$Cities / Villages (the left panel; shown when there are cities or villages, or when a PIN is chosen). It has a search box "Search by name…" (hidden while a PIN is chosen), a bar "Sort by" with Name, and a count such as "12 of 340". The line "Click a city/village to show its PIN & post offices." says how to use it. Press a name to focus the page on that city's PIN; press it again to leave. If no PIN is linked to it, a red message says "No PIN is mapped to this city/village yet." A search that finds nothing says "No cities / villages match your search."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 7, $s$When you choose a PIN, the Cities / Villages panel changes: its line says "Names under PIN" and the number, then how many unique names there are, with a "Clear PIN" link. It lists every distinct place name under that PIN, city and village names and post office names together, each with a dot. While it loads it says "Loading…". If there are none it says "No names recorded for this PIN yet."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 8, $s$If no city or village is recorded against the exact PIN, a blue notice says: "No city/village record is anchored to this exact PIN (common for a locality that spans several post offices) — showing all cities/villages in the selected district instead."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 9, $s$Postal Codes (the middle panel; shown when there are PINs). The box "Search any PIN…" has the hint "Matches the PIN digits." Type at least two digits to search; with fewer, the full list of the chosen level is shown. The bar "Sort by" offers Code and State, and a count says for example "5 PINs matched", or "searching…" while it works.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 10, $s$Each row is a PIN with its state and a small arrow. Press a row to choose that PIN: the other panels narrow to it, the line "Narrowing Cities/Villages & Sakha Branches to this PIN." appears with a "Clear" link, and under the row opens a count such as "2 post offices" with the name of each one. Before a PIN is chosen the hint says "Click a PIN to narrow the other panels." While the offices load it says "Loading post offices…"; if there are none, "No approved post offices recorded for this PIN yet." A search with no result says "No postal codes match your search."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 11, $s$Sakha Branches (by PIN) (the right panel; shown when there are branches). It has a search box "Search by branch, code or PIN…", a bar "Sort by" with Branch and PIN, and a count such as "3 of 9". Each row shows the Sakha branch name, and on the right its PIN and state. A search with no result says "No Sakha branches match your search."$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Geography: browse
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 1, $s$Open Geography. Choose the Country. The State list appears.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 2, $s$Choose the State. The District list appears, and the panels Postal Codes and Sakha Branches (by PIN) fill with everything in that state.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 3, $s$Choose a District. All three panels narrow to that district, and the City / Village list appears. Choosing "Select…" again in a list goes back one level and clears the choices below it.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 4, $s$To find one PIN, type its digits in "Search any PIN…". To start from a place instead, pick it in the City / Village list, or press its name in the Cities / Villages panel. The page then chooses that place's PIN for you.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 5, $s$With a PIN chosen, read its post offices under the PIN row, the names under that PIN in the left panel, and the Sakha branches linked to that PIN in the right panel.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 6, $s$To leave the PIN, press "clear", "Clear PIN" or "Clear", or press the same PIN or city again.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Location Approvals: tour
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 1, $s$Open Location Approvals in the Settings group of the menu. The menu item shows a number when places are waiting. It is shown only to an administrator who may approve geography entries, or who may manage foundation data. The page is titled Location Approvals and says: "Review and correct geographic entries that members added while registering."$s$, 'admin-screen-geoApprovals.png', 'The Location Approvals screen'),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 2, $s$Type: four buttons choose what kind of place to review: Post Offices (the one chosen when the page opens), Cities / Villages, PIN Codes and Districts. The chosen one is shown in the strong colour.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 3, $s$Status: three buttons choose which entries to list: Pending (chosen when the page opens), Approved and Corrected.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 4, $s$A spinner turns while the list loads. A red message says "You do not have permission to review location entries." if you may not, or "Failed to load location entries." if the list could not be read. If there is nothing, the page says for example "No pending entries of this type."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 5, $s$The table has four columns. Value is the place as the member typed it. Proposed by is the organization of the member who added it, or "—" if none is known. Submitted is the date it was added. Actions holds the buttons.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 6, $s$On a Pending row the Actions column shows Approve and Correct. While an approval is being saved the button says "Approving…" and is grey. On an Approved or Corrected row it shows only a tag with that status.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 7, $s$Press Correct and a card titled "Correct entry" opens below the table, with the boxes "Corrected value" and "Reason (required)", and the buttons Cancel and Save correction. See "Correcting a place a member proposed".$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 8, $s$A scoped administrator sees only the places proposed by members inside their own area. An administrator whose reach is the whole of NSS sees all. The list and the menu number refresh by themselves when something changes.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Location Approvals: approve
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 1, $s$Open Location Approvals. Choose the Type, and leave Status on Pending.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 2, $s$Read the Value. If it is right as typed, press Approve on that row. The button says "Approving…" for a moment.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 3, $s$A green message says "Location approved." The row leaves the Pending list, you can find it under Approved, and the number on the menu item goes down.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 4, $s$Only a Pending entry can be approved. If it was already dealt with, a red message says "Only a PENDING entry can be approved; this one is" followed by its status.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 5, $s$If another approved entry already has exactly the same value, a red message begins "Cannot approve: another APPROVED" and the kind of place, "entry already has this exact value", and tells you to use the correction instead. Press Correct and enter the same value; the member's entry is then joined to the one that already exists.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 6, $s$A place outside your area is refused with "You can only review geographic entries submitted within your admin scope." If your account has no active Sangha Sevi record, it is refused with "Your account has no active Sangha Sevi record, so it cannot be recorded as the reviewer of this entry."$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Location Approvals: correct
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 1, $s$Open Location Approvals, choose the Type and keep Status on Pending. Press Correct on the row. That row's Approve and Correct buttons disappear while the card is open.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 2, $s$A card titled "Correct entry" opens below the table. "Corrected value" already holds what the member typed; change it to the right spelling or name ("Correct spelling / name").$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 3, $s$Write the reason in "Reason (required)" ("Why is this being corrected?"). Without it the correction is not saved.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 4, $s$Press Save correction. The button says "Saving…" for a moment. A green message says "Location corrected." and the card closes. Cancel closes the card and changes nothing.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 5, $s$What happens: if the corrected value already exists as an approved entry, the member's entry is joined to it. If it does not, it is created as an approved entry. The member's original entry is marked Corrected, and every address that used it now uses the right one. For Districts no addresses are changed, because an address is not linked to a district directly. For Cities / Villages the original kind (city, town or village) is kept.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 6, $s$If a box is empty, a red message in the card says "Both the corrected value and a reason are required." For PIN Codes a refusal says the PIN must be a 6-digit PIN. A refusal for any other reason is shown in red in the card, and nothing is saved.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 7, $s$Only a Pending entry can be corrected. Otherwise a red message says "Only a PENDING entry can be corrected; this one is" followed by its status.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- System Settings: tour
    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 1, $s$Open System Settings in the Settings group of the menu. The first card is titled System Settings. Below it is a second card, Festival Calendar, described in "Festival Calendar section by section". Every administrator who may view foundation data can read both.$s$, 'admin-screen-sysSettings.png', 'The System Settings screen'),
    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 2, $s$At the top right of the card is "+ Add Setting". Only an administrator who may manage foundation data sees it.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 3, $s$While loading, a spinner turns. A red message says "You do not have permission to view system settings." if you may not view them, or "Failed to load system settings." if they could not be read.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 4, $s$Settings: each setting is one row. On the left is its key (in capital letters) and, in small grey letters, its description. On the right is its value, a small tag with its data type (STRING, INTEGER, BOOLEAN, DATE or JSON) and, for an administrator who may manage foundation data, an Edit button. If there are none, it says "No settings found."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 5, $s$Sequences: below the settings is a heading Sequences with its own "+ Add Sequence" button (same administrators). A sequence is a numbered series of identifiers, such as the numbers given to new records. Each row shows the sequence name, its code in small letters, and on the right "prefix:" with the prefix and "· pad:" with its padding length, then an Edit button for an administrator who may manage foundation data. If there are none, it says "No sequences found."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 6, $s$The page is read again each time you open it, and refreshes by itself when a setting changes. The counters of the sequences are not shown.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Setting: add
    ('ADMIN_SETTINGS_SETTING_ADD', 1, $s$Open System Settings and press "+ Add Setting" at the top right. Only an administrator who may manage foundation data sees this button.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_ADD', 2, $s$A window opens, titled Add Setting. Type the Key, for example CURRENT_MEMBERSHIP_YEAR. The note says: "Stored in upper case. Consumed by code using this exact key." The key can never be changed afterwards.$s$, 'admin-setting-add-1.png', 'The Add Setting window'),
    ('ADMIN_SETTINGS_SETTING_ADD', 3, $s$Choose the Data Type: STRING (any text), INTEGER (a whole number), BOOLEAN (true or false), DATE or JSON. It starts as STRING and can never be changed afterwards.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_ADD', 4, $s$Type the Value. The hint inside the box follows the data type: "true or false" for BOOLEAN, "DD/MM/YYYY" for DATE, "whole number" for INTEGER and "value" for the others.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_ADD', 5, $s$Description is optional: say what the setting controls.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_ADD', 6, $s$Press Add. The button stays grey until the Key and the Value are filled in. The window closes, the list is read again and a green message says "Setting added."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_ADD', 7, $s$The value is checked against the data type. A red message appears inside the window if it does not fit: "Value must be a whole number for an INTEGER setting.", "Value must be true or false for a BOOLEAN setting.", "Value must be a valid date (DD/MM/YYYY) for a DATE setting." or "Value must be valid JSON for a JSON setting." For BOOLEAN, yes and no, and 1 and 0, are also accepted and kept as true and false. For DATE, a date written year-month-day is also accepted.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_ADD', 8, $s$If the key is already used, a red message says "A setting with key 'KEY' already exists." Choose another key. Cancel closes the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Setting: edit
    ('ADMIN_SETTINGS_SETTING_EDIT', 1, $s$In System Settings, press Edit on the row of the setting. Only an administrator who may manage foundation data sees Edit.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_EDIT', 2, $s$A window opens, titled Edit Setting, with "Editing" and the key. The key and the data type cannot be changed; the data type is shown as a tag beside the word Value.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_EDIT', 3, $s$Change the Value, and the Description if you wish. The new value must fit the data type, as described in "Adding a setting".$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_EDIT', 4, $s$Press Save. The button stays grey while the Value is empty. The window closes and a green message says "Setting updated." If the value is refused, a red message appears inside the window and nothing is saved. Cancel closes the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Sequence: add
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 1, $s$In System Settings, press "+ Add Sequence" next to the heading Sequences. Only an administrator who may manage foundation data sees it.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 2, $s$A window opens, titled Add Sequence. Type the Sequence Code, for example SAKHA. The note says: "Stored in upper case. Immutable after creation — consumed by code using this exact code." It can never be changed afterwards.$s$, 'admin-sequence-add-1.png', 'The Add Sequence window'),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 3, $s$Type the Sequence Name, for example "Sakha Code". Type the Prefix, for example SKH. The note says: "Stored in upper case. Prepended to every generated identifier."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 4, $s$Set the Padding Length, a whole number from 0 to 12 (it starts as 8). The note below it says: "Zero-pad width for the numeric part (0–12). Next ID would look like" followed by an example made from your prefix.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 5, $s$Description is optional: say what the sequence identifies.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 6, $s$Press Add. The button stays grey until the code, name and prefix are filled in. The window closes, the list is read again and a green message says "Sequence added."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 7, $s$A red message appears inside the window if something is wrong: "Padding must be a whole number between 0 and 12.", "A sequence with code 'CODE' already exists." or "A sequence with name 'NAME' already exists." Cancel closes the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Sequence: edit
    ('ADMIN_SETTINGS_SEQUENCE_EDIT', 1, $s$In System Settings, press Edit on the row of the sequence. Only an administrator who may manage foundation data sees Edit.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_EDIT', 2, $s$A window opens, titled Edit Sequence, with "Editing" and the code. The code cannot be changed. You can change the Sequence Name, the Prefix, the Padding Length (0 to 12) and the Description.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_EDIT', 3, $s$A yellow note at the bottom says: "Prefix and padding changes apply only to identifiers minted from now on. Already-issued IDs are unchanged."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_EDIT', 4, $s$Press Save. The button stays grey while the name or the prefix is empty. The window closes and a green message says "Sequence updated." If another sequence already has that name, a red message in the window says "Another sequence already uses that name." Cancel closes the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Festival Calendar: tour
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 1, $s$The Festival Calendar is the second card on System Settings, under the Sequences. It is titled Festival Calendar. Every administrator who may view foundation data can read it.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 2, $s$At the top right is "+ Add Date". It is shown only to an administrator who may manage the festival calendar; of the standard roles, only the NSS ERP Administrator.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 3, $s$The card says: "Authoritative observed dates for festivals that drive membership-credential validity windows and renewal deadlines (e.g. Dola Purnima — MBR-011A, MBR-029). A credential cannot be issued for a year with no confirmed date on file." So a missing or unconfirmed year stops a membership card from being issued for that year.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 4, $s$A spinner turns while it loads. A red message says "You do not have permission to view the festival calendar." or "Failed to load the festival calendar."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 5, $s$The box "Filter year" takes a year. Type one to see only that year. If nothing matches it says "No festival dates on file for" and the year; with the box empty it says "No festival dates on file."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 6, $s$Each date is one row: the festival name and, under it in small letters, the year. On the right are the observed date and a tag, either Confirmed (green) or Provisional (grey). The newest year comes first.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 7, $s$For an administrator who may manage the festival calendar, a Provisional row also has a Confirm button, and every row has an Edit button. See "Confirming a provisional festival date" and "Changing a festival date".$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Festival: add
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 1, $s$In the Festival Calendar card press "+ Add Date". Only an administrator who may manage the festival calendar sees it.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 2, $s$A window opens, titled Add Festival Date. Choose the Festival from the list (it starts as Dola Purnima). Type the Calendar Year, a number from 1900 to 2200; it starts as the current year.$s$, 'admin-festival-add-1.png', 'The Add Festival Date window'),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 3, $s$Choose the Observed Date with the date picker. It must fall inside the Calendar Year.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 4, $s$Tick "Confirmed by Kendra Sangha" only if you already have a confirmed source. If you leave it empty, the date is saved as Provisional and you can confirm it later.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 5, $s$Source Reference is optional: say where the date comes from, for example "Panchang 2026, Kendra Sangha circular dated ...". Remarks is optional.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 6, $s$Press Add. The button stays grey until the Observed Date is chosen. The window closes, the list is read again and a green message says "Festival date recorded."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 7, $s$A red message appears inside the window if something is wrong: "Observed date is required.", "Calendar year must be between 1900 and 2200.", a message that the observed date must fall within the calendar year, or a message saying a date for that festival and year "is already on file". A festival can have only one date per year, so change the existing one instead. Cancel closes the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Festival: edit
    ('ADMIN_SETTINGS_FESTIVAL_EDIT', 1, $s$In the Festival Calendar card press Edit on the row of the date. Only an administrator who may manage the festival calendar sees Edit.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_EDIT', 2, $s$A window opens, titled Edit Festival Date. Under the title it shows the festival code and the year. These cannot be changed.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_EDIT', 3, $s$You can change the Observed Date (it must stay inside that year), tick or untick "Confirmed by Kendra Sangha", and change the Source Reference and Remarks.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_EDIT', 4, $s$Press Save. The window closes and a green message says "Festival date updated." If the change is refused, a red message appears inside the window and nothing is saved. Cancel closes the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Festival: confirm
    ('ADMIN_SETTINGS_FESTIVAL_CONFIRM', 1, $s$Check the date against your source first, for example the almanac or the Kendra Sangha circular.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_CONFIRM', 2, $s$In the Festival Calendar card press Confirm on the Provisional row. The button is on Provisional rows only, and only for an administrator who may manage the festival calendar.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_CONFIRM', 3, $s$No window opens. A green message says "Festival date confirmed." and the tag on that row changes to Confirmed. If it fails, a red message says why, or "Failed to confirm festival date."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_CONFIRM', 4, $s$A confirmed date is what allows a membership card to be issued for that year. To change a date later, use Edit.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_SETTINGS_NO_ADD_BUTTON', 'ADMIN', 'FOUNDATION_VIEW',
     $q$I can open Reference Data or System Settings, but I do not see "+ Add Value", "+ Add Setting", "+ Add Sequence" or the Edit buttons. Why?$q$,
     $a$Those buttons are shown only to an administrator who may manage foundation data. With view rights alone you can read the lists but not change them. The festival date buttons need a separate right, to manage the festival calendar.$a$, 'en', 400),
    ('ADMIN_FAQ_SETTINGS_CANNOT_CHANGE_CODE', 'ADMIN', 'FOUNDATION_MANAGE',
     $q$Why can I not change the code of a value, the key of a setting or the code of a sequence?$q$,
     $a$Other parts of the application refer to them by that exact code, so it is fixed when it is created. The window says so under the box. You can change the name, description and display order of a value, the value and description of a setting, and the name, prefix, padding and description of a sequence. If a code is wrong, add a new one.$a$, 'en', 410),
    ('ADMIN_FAQ_SETTINGS_REMOVE_VALUE', 'ADMIN', 'FOUNDATION_MANAGE',
     $q$How do I remove or switch off a value in Reference Data?$q$,
     $a$Nothing is deleted. Open the category and press "Switch off" on the row of the value, then confirm. The value gets a grey "Inactive" tag and is no longer offered in lists. Records that already use it keep it. Press "Switch on" on the same row to bring it back. Only an administrator who may manage foundation data sees these buttons.$a$, 'en', 420),
    ('ADMIN_FAQ_SETTINGS_VALUE_ORDER', 'ADMIN', 'FOUNDATION_VIEW',
     $q$How do I change the order in which values are listed?$q$,
     $a$Press Edit on the value and change its Display Order: smaller numbers come first, and values with the same number are listed by name. The Sort by headings above the list only change the order you see on this screen; they do not change the saved Display Order.$a$, 'en', 430),
    ('ADMIN_FAQ_SETTINGS_GEOGRAPHY_ADD', 'ADMIN', 'FOUNDATION_VIEW',
     $q$How do I add a new district, city, village, PIN or post office?$q$,
     $a$The Geography screen is for reading only. New places come from members, who propose them while registering. They wait in Location Approvals, where an administrator approves them as typed or corrects them.$a$, 'en', 440),
    ('ADMIN_FAQ_SETTINGS_PIN_FALLBACK', 'ADMIN', 'FOUNDATION_VIEW',
     $q$I chose a PIN and the Cities / Villages panel shows a blue notice. Is something wrong?$q$,
     $a$No. It says that no city or village is recorded against that exact PIN, which is common for a locality with several post offices, so the panel shows all cities and villages of the selected district instead.$a$, 'en', 450),
    ('ADMIN_FAQ_SETTINGS_CORRECT_VS_APPROVE', 'ADMIN', 'GEO_ENTRY_APPROVE',
     $q$What is the difference between Approve and Correct in Location Approvals?$q$,
     $a$Approve accepts the place exactly as the member typed it. Correct is for a wrong spelling or name: you enter the right value and a reason, the member's entry is marked Corrected and joined to the right one, and every address that used it follows. A place cannot simply be rejected; it is always corrected into a right value.$a$, 'en', 460),
    ('ADMIN_FAQ_SETTINGS_APPROVALS_EMPTY', 'ADMIN', 'GEO_ENTRY_APPROVE',
     $q$A member says they added a place but I do not see it in Location Approvals. Why?$q$,
     $a$Check the Type and the Status buttons: the list shows one kind of place and one status at a time, and opens on Post Offices and Pending. Also, an administrator limited to one area sees only the places proposed by members inside that area; one outside it is not shown.$a$, 'en', 470),
    ('ADMIN_FAQ_SETTINGS_SETTING_VALUE_REFUSED', 'ADMIN', 'FOUNDATION_MANAGE',
     $q$A setting value is refused with a message about a whole number, true or false, a date or JSON. What do I do?$q$,
     $a$Each setting has a data type, shown as a tag on its row, and the value must fit it: a whole number for INTEGER, true or false for BOOLEAN, a date for DATE (day/month/year), valid JSON for JSON. Any text is accepted for STRING. The data type of a setting cannot be changed once it is created.$a$, 'en', 480),
    ('ADMIN_FAQ_SETTINGS_SEQUENCE_CHANGE', 'ADMIN', 'FOUNDATION_MANAGE',
     $q$If I change the prefix or padding of a sequence, do the existing identifiers change?$q$,
     $a$No. The change applies only to identifiers created from then on. Identifiers already issued stay as they are.$a$, 'en', 490),
    ('ADMIN_FAQ_SETTINGS_CARD_BLOCKED', 'ADMIN', 'FOUNDATION_VIEW',
     $q$Why is a membership card not issued for a certain year?$q$,
     $a$The Festival Calendar card says that a credential cannot be issued for a year with no confirmed date on file. Look for that year in the Festival Calendar. If the date is missing, an administrator who may manage the festival calendar adds it. If it is Provisional, that administrator confirms it.$a$, 'en', 495)
ON CONFLICT (faq_code, language_code) DO NOTHING;
