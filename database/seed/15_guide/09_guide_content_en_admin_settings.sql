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
     $t$See the lists of choices that the whole application uses. See the list of documents too.$t$,
     'FOUNDATION_VIEW', 'en', 400),
    ('ADMIN_SETTINGS_REFDATA_ADD', 'ADMIN', 'Reference data and settings', 'Adding a value to a category',
     $t$Add a new choice to a list. For example, add a new type of document.$t$,
     'FOUNDATION_MANAGE', 'en', 401),
    ('ADMIN_SETTINGS_REFDATA_SWITCH', 'ADMIN', 'Reference data and settings', 'Switching a value off or on',
     $t$Hide a choice from the lists without deleting it. Bring it back when you want.$t$,
     'FOUNDATION_MANAGE', 'en', 403),
    ('ADMIN_SETTINGS_REFDATA_EDIT', 'ADMIN', 'Reference data and settings', 'Changing a value in a category',
     $t$Fix the name, the description or the place of a choice that is already there.$t$,
     'FOUNDATION_MANAGE', 'en', 402),

    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 'ADMIN', 'Reference data and settings', 'Geography section by section',
     $t$Look at countries, states, districts, cities, villages, PIN codes, post offices and Sakha branches.$t$,
     'FOUNDATION_VIEW', 'en', 410),
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 'ADMIN', 'Reference data and settings', 'Finding a PIN, its post offices and the Sakha branches near it',
     $t$Make the three lists smaller, one step at a time. Or start from a city or a PIN.$t$,
     'FOUNDATION_VIEW', 'en', 411),

    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 'ADMIN', 'Reference data and settings', 'Location Approvals section by section',
     $t$See the places that members added when they signed up. They wait for you to check them.$t$,
     'GEO_ENTRY_APPROVE', 'en', 420),
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 'ADMIN', 'Reference data and settings', 'Approving a place a member proposed',
     $t$Accept the place just as the member typed it.$t$,
     'GEO_ENTRY_APPROVE', 'en', 421),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 'ADMIN', 'Reference data and settings', 'Correcting a place a member proposed',
     $t$Put the right spelling in place of a wrong one. Say why you did it.$t$,
     'GEO_ENTRY_APPROVE', 'en', 422),

    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 'ADMIN', 'Reference data and settings', 'System Settings section by section',
     $t$See the list of settings and the list of ID sequences.$t$,
     'FOUNDATION_VIEW', 'en', 430),
    ('ADMIN_SETTINGS_SETTING_ADD', 'ADMIN', 'Reference data and settings', 'Adding a setting',
     $t$Make a new setting. Pick what kind of value it holds.$t$,
     'FOUNDATION_MANAGE', 'en', 431),
    ('ADMIN_SETTINGS_SETTING_EDIT', 'ADMIN', 'Reference data and settings', 'Changing a setting',
     $t$Change the value or the description of a setting that is already there.$t$,
     'FOUNDATION_MANAGE', 'en', 432),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 'ADMIN', 'Reference data and settings', 'Adding an ID sequence',
     $t$Make a new numbered series of IDs.$t$,
     'FOUNDATION_MANAGE', 'en', 433),
    ('ADMIN_SETTINGS_SEQUENCE_EDIT', 'ADMIN', 'Reference data and settings', 'Changing an ID sequence',
     $t$Change the name, the prefix, the padding or the description of a series.$t$,
     'FOUNDATION_MANAGE', 'en', 434),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 'ADMIN', 'Reference data and settings', 'Festival Calendar section by section',
     $t$See the dates on which festivals were kept, year by year.$t$,
     'FOUNDATION_VIEW', 'en', 435),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 'ADMIN', 'Reference data and settings', 'Recording a festival date',
     $t$Write down the date a festival was kept in one year.$t$,
     'FOUNDATION_CALENDAR_MANAGE', 'en', 436),
    ('ADMIN_SETTINGS_FESTIVAL_EDIT', 'ADMIN', 'Reference data and settings', 'Changing a festival date',
     $t$Fix a date that was written down. Fix its source or its remarks too.$t$,
     'FOUNDATION_CALENDAR_MANAGE', 'en', 437),
    ('ADMIN_SETTINGS_FESTIVAL_CONFIRM', 'ADMIN', 'Reference data and settings', 'Confirming a provisional festival date',
     $t$Mark a date as confirmed with one button.$t$,
     'FOUNDATION_CALENDAR_MANAGE', 'en', 438)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ---------------------------------------------------------------- Reference Data: tour
    ('ADMIN_SETTINGS_REFDATA_TOUR', 1, $s$Press Reference Data in the Settings group of the menu. The page is called Reference Data. It holds lists of choices that the whole application uses. One example is the list of document types. It also holds a list of documents. Every administrator who may view foundation data can read it. Only an administrator who may manage foundation data sees the buttons that add or change a value.$s$, 'admin-screen-refData.png', 'The Reference Data screen'),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 2, $s$Look at the top right of the card. There are three buttons: "+ Add Value", "Master Data" and "Documents". The button for the part you are in has a strong colour. "+ Add Value" shows only while Master Data is open. Only an administrator who may manage foundation data sees it.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 3, $s$While the page loads, a round spinner turns. If you may not view the data, a red message says "You do not have permission to view reference data."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 4, $s$Master Data comes first. Choose a Category from the list. The list starts with "Select a category…". Each category shows its name and then its code in brackets. No values show until you choose a category.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 5, $s$After you choose a category, a bar called "Sort by" appears. It has three headings: Code, Name and Active. Press a heading to sort by it. Press it again to turn the order around. An arrow shows the direction (↑ or ↓). The sign ↕ means the list is not sorted by that heading. Empty cells always come last. Before you press anything, the values follow their own display order. Then they follow their names.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 6, $s$Each value is one row. Its Code is on the left. Its name is on the right. Its description is under the name in small grey letters. A value that is switched off has a grey tag "Inactive" beside its name. An administrator who may manage foundation data sees two buttons on every row. They are Edit and Switch off or Switch on. Edit does not work while the value is switched off. Read "Changing a value in a category" and "Switching a value off or on" to learn more.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 7, $s$A category can have no values. Then the page says "No values in this category."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 8, $s$Now press the Documents button. A list of documents on file appears. The bar "Sort by" has four headings: Name, Type, Number and Version. Each row shows the document name. Under it are the type and the number, with a dot between them. On the right you see the file type, if it is known. You also see the version, for example "v1". If there are no documents, the page says "No documents found." You can only read this list. It has no Add button and no Edit button.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_TOUR', 9, $s$Press Master Data to go back to the categories. The page reads the lists again each time you open it. It also updates by itself when someone else changes a value.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Reference Data: add
    ('ADMIN_SETTINGS_REFDATA_ADD', 1, $s$Open Reference Data and stay on Master Data. You may choose the Category you want to add to. Then press "+ Add Value" at the top right. Only an administrator who may manage foundation data sees this button.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_ADD', 2, $s$A window opens. Its title is Add Master Data Value. The Category list already shows the category you were looking at. To pick another one, choose it from "Select a category…". When a category is chosen, a grey line shows up to three values that it already has. For example: "Existing values: CODE — Name". Copy their style.$s$, 'admin-refdata-add-1.png', 'The Add Master Data Value window'),
    ('ADMIN_SETTINGS_REFDATA_ADD', 3, $s$Type the Value Code. The computer turns it into capital letters. A note under the box says: "Stored in upper case. Immutable after creation — referenced by other records." This means you can never change the code later.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_ADD', 4, $s$Type the Value Name. This is the word people will read on the screen.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_ADD', 5, $s$Description is optional. Write what the value means. Display Order is a whole number, 0 or more. It decides where the value sits in the list. Smaller numbers come first. The box starts at 0.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_ADD', 6, $s$Press Add. The button stays grey until you fill in a category, a code and a name. Then the window closes. The list shows the category you added to. A green message says "Value added."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_ADD', 7, $s$Sometimes something is wrong. Then a red message appears inside the window, and nothing is saved. For example, "Value 'CODE' already exists in category 'CATEGORY'." means that code is already used in that category. Fix it and press Add again. Press Cancel to close the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Reference Data: edit
    ('ADMIN_SETTINGS_REFDATA_EDIT', 1, $s$Open Reference Data. Choose the Category. Press Edit on the row of the value. Only an administrator who may manage foundation data sees Edit.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_EDIT', 2, $s$A window opens. Its title is Edit Master Data Value. Under the title you see the category code and the value code with a dot between them. You cannot change these two.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_EDIT', 3, $s$You can change three things. They are the Value Name, the Description (optional) and the Display Order. The Display Order is a whole number, 0 or more.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_EDIT', 4, $s$Press Save. The button stays grey while the Value Name is empty. The window closes and the list is read again. A green message says "Value updated." If the change is refused, a red message appears inside the window. Press Cancel to close the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Reference data: switch a value off or on
    ('ADMIN_SETTINGS_REFDATA_SWITCH', 1, $s$Switching a value off hides it from lists and choices. Nothing is deleted. Records that already use the value keep it. You can switch the value on again at any time. Only an administrator who may manage foundation data sees the buttons.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_SWITCH', 2, $s$Open Reference Data. Choose the Category. Press "Switch off" on the row of the value. A question asks you to confirm. Confirm to go on.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_SWITCH', 3, $s$A green message says "Value switched off." The row gets a grey "Inactive" tag. Its button now says "Switch on". The Edit button of that row turns grey until you switch the value on again.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_REFDATA_SWITCH', 4, $s$To bring the value back, press "Switch on" on its row. A green message says "Value switched on." The tag goes away.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 1, $s$Press Geography in the Settings group of the menu. The page is called Geography. You use it to look things up. It has no button to add or change a place. Members propose new places when they sign up. An administrator checks them in Location Approvals.$s$, 'admin-screen-geography.png', 'The Geography screen'),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 2, $s$While the page loads, a spinner turns. If you may not view the data, a red message says "You do not have permission to view geography data." If the list cannot be read, a red message says "Failed to load countries."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 3, $s$At the top are up to four lists. Each list is the next level down. Country always shows. It starts at "Select…". State shows once the country has states. District shows once the state has districts. City / Village shows once there are cities or villages to pick. It starts at "All…". State and District are grey until you choose the level above.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 4, $s$Choose a country. A line called "Showing" appears under the lists. It lists your choices with a › between them. They are the country, the state and the district. If you chose a PIN, it shows "PIN" and the number and a "clear" link. Press "clear" to leave the PIN.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 5, $s$Small hints under the lists tell you what to do next. Before you pick a country, the hint says "Select a country to begin." After a country, it says "Select a state to see its districts and postal codes." If a state has none, it says "No districts or postal codes found for this state."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 6, $s$Cities / Villages is the left panel. It shows when there are cities or villages, or when a PIN is chosen. It has a search box "Search by name…". The box hides while a PIN is chosen. It has a bar "Sort by" with Name. It has a count such as "12 of 340". A line says "Click a city/village to show its PIN & post offices." Press a name to show that city's PIN. Press it again to leave. If no PIN is linked to it, a red message says "No PIN is mapped to this city/village yet." If a search finds nothing, you see "No cities / villages match your search."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 7, $s$Now choose a PIN. The Cities / Villages panel changes. Its line says "Names under PIN" and the number. Then it says how many unique names there are. It has a "Clear PIN" link. It lists every different place name under that PIN. City names, village names and post office names are all there, each with a dot. While it loads, it says "Loading…". If there are no names, it says "No names recorded for this PIN yet."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 8, $s$Sometimes no city or village is saved for the exact PIN. Then a blue notice says: "No city/village record is anchored to this exact PIN (common for a locality that spans several post offices) — showing all cities/villages in the selected district instead."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 9, $s$Postal Codes is the middle panel. It shows when there are PINs. The box "Search any PIN…" has the hint "Matches the PIN digits." Type at least two digits to search. With fewer digits, you see the full list of the chosen level. The bar "Sort by" has Code and State. A count tells you the result. For example, it says "5 PINs matched". While it works, it says "searching…".$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 10, $s$Each row is one PIN, with its state and a small arrow. Press a row to choose that PIN. The other panels get smaller to match it. The line "Narrowing Cities/Villages & Sakha Branches to this PIN." appears with a "Clear" link. Under the row, a count such as "2 post offices" opens, with the name of each one. Before you choose a PIN, the hint says "Click a PIN to narrow the other panels." While the offices load, it says "Loading post offices…". If there are none, it says "No approved post offices recorded for this PIN yet." If a search finds nothing, it says "No postal codes match your search."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_TOUR', 11, $s$Sakha Branches (by PIN) is the right panel. It shows when there are branches. A Sakha is a local branch of NSS. The panel has a search box "Search by branch, code or PIN…". It has a bar "Sort by" with Branch and PIN. It has a count such as "3 of 9". Each row shows the name of the branch. On the right it shows the PIN and the state. If a search finds nothing, it says "No Sakha branches match your search."$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Geography: browse
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 1, $s$Open Geography. Choose the Country. The State list appears.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 2, $s$Choose the State. The District list appears. The panels Postal Codes and Sakha Branches (by PIN) fill up with everything in that state.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 3, $s$Choose a District. All three panels get smaller to match that district. The City / Village list appears. To go back one level, choose "Select…" in a list again. The choices below it are cleared.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 4, $s$To find one PIN, type its digits in "Search any PIN…". To start from a place, pick it in the City / Village list. Or press its name in the Cities / Villages panel. The page then picks the PIN of that place for you.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 5, $s$Now a PIN is chosen. Read its post offices under the PIN row. Read the names under that PIN in the left panel. Read the Sakha branches of that PIN in the right panel.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOGRAPHY_BROWSE', 6, $s$To leave the PIN, press "clear", "Clear PIN" or "Clear". You can also press the same PIN or city again.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Location Approvals: tour
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 1, $s$Press Location Approvals in the Settings group of the menu. A number shows on the menu item when places are waiting. Only some administrators see this item. They are those who may approve geography entries or manage foundation data. The page is called Location Approvals. It says: "Review and correct geographic entries that members added while registering."$s$, 'admin-screen-geoApprovals.png', 'The Location Approvals screen'),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 2, $s$First comes Type. Four buttons pick the kind of place to check. They are Post Offices, Cities / Villages, PIN Codes and Districts. Post Offices is chosen when the page opens. The chosen button has a strong colour.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 3, $s$Next comes Status. Three buttons pick which entries to list. They are Pending, Approved and Corrected. Pending is chosen when the page opens.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 4, $s$A spinner turns while the list loads. If you may not check places, a red message says "You do not have permission to review location entries." If the list cannot be read, a red message says "Failed to load location entries." If the list is empty, the page says something like "No pending entries of this type."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 5, $s$The table has four columns. Value is the place, just as the member typed it. Proposed by is the organization of the member who added it. It shows "—" if that is not known. Submitted is the day it was added. Actions holds the buttons.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 6, $s$A Pending row shows two buttons in Actions. They are Approve and Correct. While an approval is saving, the button says "Approving…" and turns grey. An Approved or Corrected row shows only a tag with its status.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 7, $s$Press Correct. A card called "Correct entry" opens under the table. It has the boxes "Corrected value" and "Reason (required)". It has the buttons Cancel and Save correction. Read "Correcting a place a member proposed" to learn more.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_TOUR', 8, $s$A scoped administrator sees only places from members inside their own area. An administrator whose reach is the whole of NSS sees all places. The list and the number on the menu update by themselves when something changes.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Location Approvals: approve
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 1, $s$Open Location Approvals. Choose the Type. Leave Status on Pending.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 2, $s$Read the Value. If it is right as typed, press Approve on that row. The button says "Approving…" for a moment.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 3, $s$A green message says "Location approved." The row leaves the Pending list. You can find it under Approved. The number on the menu item goes down.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 4, $s$Only a Pending entry can be approved. If someone already dealt with it, a red message says "Only a PENDING entry can be approved; this one is" and then its status.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 5, $s$Sometimes another approved entry has exactly the same value. Then a red message starts with "Cannot approve: another APPROVED". It names the kind of place. It says "entry already has this exact value". It tells you to use the correction instead. Press Correct and type the same value. The member's entry is then joined to the one that already exists.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_APPROVE', 6, $s$A place outside your area is refused. The message says "You can only review geographic entries submitted within your admin scope." If your account has no active Sangha Sevi record, it is refused too. The message says "Your account has no active Sangha Sevi record, so it cannot be recorded as the reviewer of this entry." A Sangha Sevi is a member of NSS.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Location Approvals: correct
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 1, $s$Open Location Approvals. Choose the Type. Keep Status on Pending. Press Correct on the row. While the card is open, the Approve and Correct buttons of that row go away.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 2, $s$A card called "Correct entry" opens under the table. The box "Corrected value" already holds what the member typed. Change it to the right spelling or name ("Correct spelling / name").$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 3, $s$Write your reason in "Reason (required)" ("Why is this being corrected?"). The correction is not saved without it.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 4, $s$Press Save correction. The button says "Saving…" for a moment. A green message says "Location corrected." The card closes. Press Cancel to close the card and change nothing.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 5, $s$Here is what happens next. If the corrected value already exists as an approved entry, the member's entry is joined to it. If it does not exist, it is made as a new approved entry. The member's first entry is marked Corrected. Every address that used it now uses the right one. For Districts, no addresses change. This is because an address is not linked to a district directly. For Cities / Villages, the first kind (city, town or village) stays.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 6, $s$If a box is empty, a red message in the card says "Both the corrected value and a reason are required." For PIN Codes, a refusal says the PIN must be a 6-digit PIN. Any other refusal shows in red in the card too. Nothing is saved.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_GEOAPPROVALS_CORRECT', 7, $s$Only a Pending entry can be corrected. Otherwise a red message says "Only a PENDING entry can be corrected; this one is" and then its status.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- System Settings: tour
    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 1, $s$Press System Settings in the Settings group of the menu. The first card is called System Settings. A second card, Festival Calendar, is below it. Read "Festival Calendar section by section" to learn more. Every administrator who may view foundation data can read both cards.$s$, 'admin-screen-sysSettings.png', 'The System Settings screen'),
    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 2, $s$Look at the top right of the card. There is a button "+ Add Setting". Only an administrator who may manage foundation data sees it.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 3, $s$While the page loads, a spinner turns. If you may not view the settings, a red message says "You do not have permission to view system settings." If they cannot be read, a red message says "Failed to load system settings."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 4, $s$Each setting is one row. On the left is its key in capital letters. Under the key, in small grey letters, is its description. On the right is its value. Next to it is a small tag with its data type. The type is STRING, INTEGER, BOOLEAN, DATE or JSON. An administrator who may manage foundation data also sees an Edit button. If there are no settings, the page says "No settings found."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 5, $s$Under the settings is a heading called Sequences. It has its own "+ Add Sequence" button. The same administrators see it. A sequence is a numbered series of IDs. New records get their numbers from it. Each row shows the sequence name. Under it, in small letters, is its code. On the right you see "prefix:" and the prefix. Then you see "· pad:" and the padding length. An administrator who may manage foundation data also sees an Edit button. If there are no sequences, the page says "No sequences found."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SYSSETTINGS_TOUR', 6, $s$The page reads the lists again each time you open it. It updates by itself when a setting changes. The counters of the sequences are not shown.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Setting: add
    ('ADMIN_SETTINGS_SETTING_ADD', 1, $s$Open System Settings. Press "+ Add Setting" at the top right. Only an administrator who may manage foundation data sees this button.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_ADD', 2, $s$A window opens. Its title is Add Setting. Type the Key. An example is CURRENT_MEMBERSHIP_YEAR. A note says: "Stored in upper case. Consumed by code using this exact key." You can never change the key later.$s$, 'admin-setting-add-1.png', 'The Add Setting window'),
    ('ADMIN_SETTINGS_SETTING_ADD', 3, $s$Choose the Data Type. STRING is any text. INTEGER is a whole number. BOOLEAN is true or false. The other two are DATE and JSON. The box starts as STRING. You can never change the data type later.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_ADD', 4, $s$Type the Value. A hint inside the box depends on the data type. It says "true or false" for BOOLEAN. It says "DD/MM/YYYY" for DATE. It says "whole number" for INTEGER. It says "value" for the others.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_ADD', 5, $s$Description is optional. Say what the setting controls.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_ADD', 6, $s$Press Add. The button stays grey until you fill in the Key and the Value. Then the window closes and the list is read again. A green message says "Setting added."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_ADD', 7, $s$The computer checks the value against the data type. If it does not fit, a red message appears inside the window. The messages are: "Value must be a whole number for an INTEGER setting.", "Value must be true or false for a BOOLEAN setting.", "Value must be a valid date (DD/MM/YYYY) for a DATE setting." and "Value must be valid JSON for a JSON setting." For BOOLEAN, yes and no are also accepted. So are 1 and 0. They are kept as true and false. For DATE, a date written as year-month-day is also accepted.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_ADD', 8, $s$If the key is already used, a red message says "A setting with key 'KEY' already exists." Choose another key. Press Cancel to close the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Setting: edit
    ('ADMIN_SETTINGS_SETTING_EDIT', 1, $s$In System Settings, press Edit on the row of the setting. Only an administrator who may manage foundation data sees Edit.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_EDIT', 2, $s$A window opens. Its title is Edit Setting. It shows "Editing" and the key. You cannot change the key or the data type. The data type shows as a tag next to the word Value.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_EDIT', 3, $s$Change the Value. Change the Description too, if you want. The new value must fit the data type. Read "Adding a setting" to learn more.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SETTING_EDIT', 4, $s$Press Save. The button stays grey while the Value is empty. The window closes. A green message says "Setting updated." If the value is refused, a red message appears inside the window, and nothing is saved. Press Cancel to close the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Sequence: add
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 1, $s$In System Settings, press "+ Add Sequence". It is next to the heading Sequences. Only an administrator who may manage foundation data sees it.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 2, $s$A window opens. Its title is Add Sequence. Type the Sequence Code. An example is SAKHA. A note says: "Stored in upper case. Immutable after creation — consumed by code using this exact code." You can never change the code later.$s$, 'admin-sequence-add-1.png', 'The Add Sequence window'),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 3, $s$Type the Sequence Name. An example is "Sakha Code". Type the Prefix. An example is SKH. A note says: "Stored in upper case. Prepended to every generated identifier."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 4, $s$Set the Padding Length. It is a whole number from 0 to 12. It starts as 8. A note below it says: "Zero-pad width for the numeric part (0–12). Next ID would look like". After it, you see an example made from your prefix.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 5, $s$Description is optional. Say what the sequence names.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 6, $s$Press Add. The button stays grey until you fill in the code, the name and the prefix. Then the window closes and the list is read again. A green message says "Sequence added."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_ADD', 7, $s$If something is wrong, a red message appears inside the window. The messages are: "Padding must be a whole number between 0 and 12.", "A sequence with code 'CODE' already exists." and "A sequence with name 'NAME' already exists." Press Cancel to close the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Sequence: edit
    ('ADMIN_SETTINGS_SEQUENCE_EDIT', 1, $s$In System Settings, press Edit on the row of the sequence. Only an administrator who may manage foundation data sees Edit.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_EDIT', 2, $s$A window opens. Its title is Edit Sequence. It shows "Editing" and the code. You cannot change the code. You can change the Sequence Name, the Prefix, the Padding Length (0 to 12) and the Description.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_EDIT', 3, $s$A yellow note at the bottom says: "Prefix and padding changes apply only to identifiers minted from now on. Already-issued IDs are unchanged."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_SEQUENCE_EDIT', 4, $s$Press Save. The button stays grey while the name or the prefix is empty. The window closes. A green message says "Sequence updated." Maybe another sequence already has that name. Then a red message in the window says "Another sequence already uses that name." Press Cancel to close the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Festival Calendar: tour
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 1, $s$The Festival Calendar is the second card on System Settings. It is under the Sequences. Its title is Festival Calendar. Every administrator who may view foundation data can read it.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 2, $s$At the top right is "+ Add Date". Only an administrator who may manage the festival calendar sees it. Of the standard roles, only the NSS ERP Administrator does.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 3, $s$The card says: "Authoritative observed dates for festivals that drive membership-credential validity windows and renewal deadlines (e.g. Dola Purnima — MBR-011A, MBR-029). A credential cannot be issued for a year with no confirmed date on file." So a year with no confirmed date stops a membership card for that year.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 4, $s$A spinner turns while the card loads. If you may not view it, a red message says "You do not have permission to view the festival calendar." If it cannot be read, a red message says "Failed to load the festival calendar."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 5, $s$The box "Filter year" takes a year. Type a year to see only that year. If nothing matches, the card says "No festival dates on file for" and then the year. If the box is empty, it says "No festival dates on file."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 6, $s$Each date is one row. It shows the festival name. Under the name, in small letters, is the year. On the right are the date the festival was kept and a tag. The tag is Confirmed (green) or Provisional (grey). The newest year comes first.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_TOUR', 7, $s$An administrator who may manage the festival calendar sees more buttons. A Provisional row has a Confirm button. Every row has an Edit button. Read "Confirming a provisional festival date" and "Changing a festival date" to learn more.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Festival: add
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 1, $s$In the Festival Calendar card, press "+ Add Date". Only an administrator who may manage the festival calendar sees it.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 2, $s$A window opens. Its title is Add Festival Date. Choose the Festival from the list. It starts as Dola Purnima. Type the Calendar Year. It is a number from 1900 to 2200. It starts as the current year.$s$, 'admin-festival-add-1.png', 'The Add Festival Date window'),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 3, $s$Choose the Observed Date with the date picker. The date must fall inside the Calendar Year.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 4, $s$Tick "Confirmed by Kendra Sangha" only if you already have a confirmed source. If you leave the box empty, the date is saved as Provisional. You can confirm it later.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 5, $s$Source Reference is optional. Say where the date comes from. For example: "Panchang 2026, Kendra Sangha circular dated ...". Remarks is optional too.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 6, $s$Press Add. The button stays grey until you choose the Observed Date. Then the window closes and the list is read again. A green message says "Festival date recorded."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_ADD', 7, $s$If something is wrong, a red message appears inside the window. The messages are: "Observed date is required." and "Calendar year must be between 1900 and 2200." Another message says the observed date must fall within the calendar year. Another says a date for that festival and year "is already on file". A festival can have only one date per year. Change the old one instead. Press Cancel to close the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Festival: edit
    ('ADMIN_SETTINGS_FESTIVAL_EDIT', 1, $s$In the Festival Calendar card, press Edit on the row of the date. Only an administrator who may manage the festival calendar sees Edit.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_EDIT', 2, $s$A window opens. Its title is Edit Festival Date. Under the title you see the festival code and the year. You cannot change these.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_EDIT', 3, $s$You can change the Observed Date. It must stay inside that year. You can tick or untick "Confirmed by Kendra Sangha". You can change the Source Reference and the Remarks.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_EDIT', 4, $s$Press Save. The window closes. A green message says "Festival date updated." If the change is refused, a red message appears inside the window, and nothing is saved. Press Cancel to close the window without saving.$s$, NULL, NULL),

    -- ---------------------------------------------------------------- Festival: confirm
    ('ADMIN_SETTINGS_FESTIVAL_CONFIRM', 1, $s$First check the date against your source. A source can be the almanac or the Kendra Sangha circular.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_CONFIRM', 2, $s$In the Festival Calendar card, press Confirm on the Provisional row. Only Provisional rows have this button. Only an administrator who may manage the festival calendar sees it.$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_CONFIRM', 3, $s$No window opens. A green message says "Festival date confirmed." The tag on that row changes to Confirmed. If it fails, a red message tells you why. Or it says "Failed to confirm festival date."$s$, NULL, NULL),
    ('ADMIN_SETTINGS_FESTIVAL_CONFIRM', 4, $s$A confirmed date lets a membership card be issued for that year. To change a date later, press Edit.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_SETTINGS_NO_ADD_BUTTON', 'ADMIN', 'FOUNDATION_VIEW',
     $q$I can open Reference Data or System Settings, but I do not see "+ Add Value", "+ Add Setting", "+ Add Sequence" or the Edit buttons. Why?$q$,
     $a$Only an administrator who may manage foundation data sees those buttons. If you may only view, you can read the lists but not change them. The festival date buttons need a different right. That right is to manage the festival calendar.$a$, 'en', 400),
    ('ADMIN_FAQ_SETTINGS_CANNOT_CHANGE_CODE', 'ADMIN', 'FOUNDATION_MANAGE',
     $q$Why can I not change the code of a value, the key of a setting or the code of a sequence?$q$,
     $a$Other parts of the application find them by that exact code. So the code is fixed when you make it. The window says this under the box. You can change some other things. For a value, you can change the name, the description and the display order. For a setting, you can change the value and the description. For a sequence, you can change the name, the prefix, the padding and the description. If a code is wrong, add a new one.$a$, 'en', 410),
    ('ADMIN_FAQ_SETTINGS_REMOVE_VALUE', 'ADMIN', 'FOUNDATION_MANAGE',
     $q$How do I remove or switch off a value in Reference Data?$q$,
     $a$Nothing is deleted. Open the category. Press "Switch off" on the row of the value. Then confirm. The value gets a grey "Inactive" tag. Lists no longer offer it. Records that already use it keep it. Press "Switch on" on the same row to bring it back. Only an administrator who may manage foundation data sees these buttons.$a$, 'en', 420),
    ('ADMIN_FAQ_SETTINGS_VALUE_ORDER', 'ADMIN', 'FOUNDATION_VIEW',
     $q$How do I change the order in which values are listed?$q$,
     $a$Press Edit on the value. Change its Display Order. Smaller numbers come first. Values with the same number are listed by name. The Sort by headings above the list change only what you see on this screen. They do not change the saved Display Order.$a$, 'en', 430),
    ('ADMIN_FAQ_SETTINGS_GEOGRAPHY_ADD', 'ADMIN', 'FOUNDATION_VIEW',
     $q$How do I add a new district, city, village, PIN or post office?$q$,
     $a$The Geography screen is only for reading. New places come from members. They propose them when they sign up. The places wait in Location Approvals. There an administrator approves them as typed, or corrects them.$a$, 'en', 440),
    ('ADMIN_FAQ_SETTINGS_PIN_FALLBACK', 'ADMIN', 'FOUNDATION_VIEW',
     $q$I chose a PIN and the Cities / Villages panel shows a blue notice. Is something wrong?$q$,
     $a$No. The notice means no city or village is saved for that exact PIN. This is common when a place has several post offices. So the panel shows all cities and villages of the chosen district instead.$a$, 'en', 450),
    ('ADMIN_FAQ_SETTINGS_CORRECT_VS_APPROVE', 'ADMIN', 'GEO_ENTRY_APPROVE',
     $q$What is the difference between Approve and Correct in Location Approvals?$q$,
     $a$Approve accepts the place just as the member typed it. Correct is for a wrong spelling or name. You type the right value and a reason. The member's entry is marked Corrected and joined to the right one. Every address that used it follows. You cannot simply reject a place. You always correct it into a right value.$a$, 'en', 460),
    ('ADMIN_FAQ_SETTINGS_APPROVALS_EMPTY', 'ADMIN', 'GEO_ENTRY_APPROVE',
     $q$A member says they added a place but I do not see it in Location Approvals. Why?$q$,
     $a$Look at the Type and Status buttons. The list shows one kind of place and one status at a time. It opens on Post Offices and Pending. Also, an administrator limited to one area sees only places from members inside that area. A place from outside that area does not show.$a$, 'en', 470),
    ('ADMIN_FAQ_SETTINGS_SETTING_VALUE_REFUSED', 'ADMIN', 'FOUNDATION_MANAGE',
     $q$A setting value is refused with a message about a whole number, true or false, a date or JSON. What do I do?$q$,
     $a$Each setting has a data type. It shows as a tag on its row. The value must fit the type. INTEGER needs a whole number. BOOLEAN needs true or false. DATE needs a date written as day/month/year. JSON needs valid JSON. STRING accepts any text. You can never change the data type of a setting.$a$, 'en', 480),
    ('ADMIN_FAQ_SETTINGS_SEQUENCE_CHANGE', 'ADMIN', 'FOUNDATION_MANAGE',
     $q$If I change the prefix or padding of a sequence, do the existing identifiers change?$q$,
     $a$No. The change works only for IDs made from then on. IDs that were already given stay the same.$a$, 'en', 490),
    ('ADMIN_FAQ_SETTINGS_CARD_BLOCKED', 'ADMIN', 'FOUNDATION_VIEW',
     $q$Why is a membership card not issued for a certain year?$q$,
     $a$The Festival Calendar card says a credential cannot be issued for a year with no confirmed date on file. Look for that year in the Festival Calendar. If the date is missing, an administrator who may manage the festival calendar adds it. If the date is Provisional, that administrator confirms it.$a$, 'en', 495)
ON CONFLICT (faq_code, language_code) DO NOTHING;
