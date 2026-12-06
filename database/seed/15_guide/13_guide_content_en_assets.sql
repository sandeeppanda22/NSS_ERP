-- =====================================================
-- NSS ERP
-- Module: User Guide — English content, area: Admin "Assets and Property" (Properties and Assets screens)
-- File: 13_guide_content_en_assets.sql
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Idempotent patch (run_sql, every build): ON CONFLICT DO NOTHING, so an admin's later edits are never overwritten.
-- Every label, message and rule below was read from frontend/admin.html (the shared Assets & Property template),
-- frontend/assets/js/assets-property.js, the lifecycle labels in frontend/assets/js/nss-config.js and
-- api/routers/assets_property.py on 2026-12-05.
-- Who sees what in the app: ASSET_VIEW for the screens, ASSET_MANAGE for every button that changes something.
-- =====================================================

INSERT INTO nss.guide_topic
    (topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order)
VALUES
    ('ADMIN_ASSET_PROPERTIES_TOUR', 'ADMIN', 'Assets and Property', 'Properties section by section',
     $t$Look at every part of the Properties list and of one property's page.$t$,
     'ASSET_VIEW', 'en', 800),
    ('ADMIN_ASSET_ASSETS_TOUR', 'ADMIN', 'Assets and Property', 'Assets section by section',
     $t$Look at every part of the Assets list and of one asset's page.$t$,
     'ASSET_VIEW', 'en', 801),
    ('ADMIN_ASSET_ACCESS', 'ADMIN', 'Assets and Property', 'Who can see and who can change properties and assets',
     $t$Learn who can only look, who can also change things, and which records each person can reach.$t$,
     'ASSET_VIEW', 'en', 802),
    ('ADMIN_ASSET_FIND', 'ADMIN', 'Assets and Property', 'Finding records with the filters',
     $t$Find a record by its name, type, status, custodian or "belongs to".$t$,
     'ASSET_VIEW', 'en', 803),
    ('ADMIN_ASSET_CREATE', 'ADMIN', 'Assets and Property', 'Registering a property or an asset',
     $t$Add a new record. You may add its first custodian at the same time.$t$,
     'ASSET_VIEW', 'en', 804),
    ('ADMIN_ASSET_EDIT', 'ADMIN', 'Assets and Property', 'Editing a property or an asset',
     $t$Change the words that describe a record. The custodian and the status change in other places.$t$,
     'ASSET_VIEW', 'en', 805),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 'ADMIN', 'Assets and Property', 'Assigning the first custodian',
     $t$Give a record its first custodian. A custodian is the group that looks after it.$t$,
     'ASSET_VIEW', 'en', 806),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 'ADMIN', 'Assets and Property', 'Transferring custody to another organization',
     $t$Hand a record from its custodian to another group that can hold it.$t$,
     'ASSET_VIEW', 'en', 807),
    ('ADMIN_ASSET_LIFECYCLE', 'ADMIN', 'Assets and Property', 'Changing the status: activate, maintenance, disposal and retirement',
     $t$Move a record to its next status. Disposal and retirement cannot be undone.$t$,
     'ASSET_VIEW', 'en', 808),
    ('ADMIN_ASSET_ARCHIVE', 'ADMIN', 'Assets and Property', 'Archiving a record',
     $t$Take a record off the lists. Its history stays safe.$t$,
     'ASSET_VIEW', 'en', 809),
    ('ADMIN_ASSET_MAINTENANCE', 'ADMIN', 'Assets and Property', 'Recording, correcting and deleting maintenance',
     $t$Write down the repair or care work done on a property or an asset.$t$,
     'ASSET_VIEW', 'en', 810),
    ('ADMIN_ASSET_STATUTORY', 'ADMIN', 'Assets and Property', 'Recording statutory records of a property',
     $t$Write down the legal duties of a property, such as a tax or a licence. Only properties have them.$t$,
     'ASSET_VIEW', 'en', 811),
    ('ADMIN_ASSET_DOCUMENTS', 'ADMIN', 'Assets and Property', 'Attaching and detaching documents',
     $t$Link a document from the document registry to a record, or unlink it.$t$,
     'ASSET_VIEW', 'en', 812)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== Properties tour =====
    ('ADMIN_ASSET_PROPERTIES_TOUR', 1, $s$Look at the left menu. Find the group "Assets & Property". Press Properties. A property is something that cannot be moved, such as land or a building. The page is called Properties. Next to the title a number counts the records, for example "12 total".$s$, 'admin-screen-properties.png', 'The Properties screen'),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 2, $s$At the top right is the button "+ New property". It starts a new record. Only an administrator who may manage assets and property sees it. Read "Registering a property or an asset" to learn more.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 3, $s$Under the title is a bar of boxes. The first is Search ("Name, ID or location…"). Type there and press Enter. The next boxes are Type (it starts at "All types"), Status (it starts at "All statuses") and Acquisition method (it starts at "All methods"). Then come Custodian organization and Belongs to. Read "Finding records with the filters" to learn more.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 4, $s$Under Custodian organization is a small line. It names the groups that may hold property: "Property and assets are held by physical organizations: Sakha, Patha Chakra, Kendra, Nilachala Kutira, Smruti Mandira." A Sakha is a local branch. Pick a group. Then the words "Showing records held by this organization." appear with a Clear link. A tick box also appears. It says "Include sub-organizations (everything held beneath the selected organization)".$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 5, $s$Look under Belongs to. Pick a group there. Then the words "Showing records attributed to this organization." appear with a Clear link.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 6, $s$Press Search to use the filters. Press Reset to empty them all. A small spinner turns while the list loads. A red message appears if the list cannot load. If nothing matches, you read "No properties found."$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 7, $s$The table has five columns. ID is a short code such as PROP12. Name may have a grey line under it, "Belongs to: ...", when the record belongs to another group. Type tells the kind. Custodian is the group that holds it. It says "No custodian" when there is none. Status is a coloured tag. A Disposed property also shows its status tag in the Custodian column. The name there is its last custodian.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 8, $s$A property has four statuses. They are Registered, Active, Under maintenance and Disposed. Read "Changing the status: activate, maintenance, disposal and retirement" to learn more.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 9, $s$Each page holds 20 records. When there are more, a bar under the table says "Page 1 of 3". It has two buttons, Prev and Next. Prev is grey on the first page. Next is grey on the last page.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 10, $s$Press a row to open that property. At the top left you see "← Back to list". Press it to go back to the list.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 11, $s$The top of the page shows the property's name, its ID and its status tag. An administrator who may manage assets also sees the button Edit. The button Archive shows only when the status allows it.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 12, $s$Next come the details. They are Property type, Custodian, Belongs to, Custodian since, Custody ended, Acquisition method, Acquired on, Location, Holding arrangement, Notes and Registered. For a Disposed property, Custodian reads "Last custodian" and shows the status tag. Belongs to shows only when one is set. Custody ended shows only for a Disposed property. Registered is the day the record was made. A dash means nobody typed anything.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 13, $s$Lifecycle is a part only an administrator who may manage assets sees. It has buttons for the next status the property can have. Read "Changing the status: activate, maintenance, disposal and retirement" to learn more.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 14, $s$Custody is the full list of who held the property. Each row shows a tag, Current or Ended. It also shows the group and the dates ("from – to"). While the custody goes on, the dates end with "present". An ended row says "Ended: ..." with the reason. Notes show too. You read "No custodian has been assigned yet." when there is none. The links "Assign custodian" and "Transfer custody" show here when you may use them. Read the two tasks with those names.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 15, $s$Maintenance records tell what care work was done on the property. Each row shows the type, the description, the notes and the date. If no date was typed, it says "Date not recorded". If there are none, you read "No maintenance recorded." Read "Recording, correcting and deleting maintenance" to learn more.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 16, $s$Statutory records are the legal duties of the property. Each row shows the type of duty, its reference number, the description and the notes. If there are none, you read "No statutory records." Only properties have this part. Read "Recording statutory records of a property" to learn more.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 17, $s$Documents are the papers linked to the property. Each row shows the document name and a grey tag for how it relates to the property. It also shows the document type and number, the notes and the day it was attached. If there are none, you read "No documents attached." Read "Attaching and detaching documents" to learn more.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 18, $s$Some administrators may only look. They see all the parts above. They do not see the buttons that change things. These are "+ New property", Edit, Archive, Lifecycle, "Transfer custody", "+ Add record" and Detach.$s$, NULL, NULL),

    -- ===== Assets tour =====
    ('ADMIN_ASSET_ASSETS_TOUR', 1, $s$Look at the left menu. Find the group "Assets & Property". Press Assets. An asset is something that can be moved, such as a chair or a machine. The page is called Assets. A number counts the records, for example "30 total".$s$, 'admin-screen-assets.png', 'The Assets screen'),
    ('ADMIN_ASSET_ASSETS_TOUR', 2, $s$The Assets page works like the Properties page. The last steps tell what is different. At the top right is the button "+ New asset". Only an administrator who may manage assets sees it.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 3, $s$The bar of boxes has Search ("Name, ID or location…"), Type, Status and Acquisition method. It also has Custodian organization and Belongs to. Pick a custodian and a tick box appears: "Include sub-organizations (everything held beneath the selected organization)". At the end are the buttons Search and Reset. Read "Finding records with the filters" to learn more.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 4, $s$The table has these columns: ID (such as AST7), Name, Type, Custodian and Status. Under the name a grey line "Belongs to: ..." shows when it is set. Custodian says "No custodian" when there is none. A Retired asset also shows its status tag there. Prev and Next show when there are more than 20 records. An empty list says "No assets found."$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 5, $s$An asset has four statuses. They are Registered, In custody, Under maintenance and Retired.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 6, $s$Press a row to open an asset. At the top you see its name, its ID and its status tag. You also see the buttons Edit and Archive. Archive shows only when the status allows it.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 7, $s$The details are Asset type, Custodian, Belongs to, Custodian since, Custody ended, Acquisition method, Acquired on, Location, Condition, Notes and Registered. For a Retired asset, Custodian reads "Last custodian". Custody ended shows only for a Retired asset. "Condition" is free text. It has no grades.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 8, $s$Below the details are Lifecycle, Custody, Maintenance records and Documents. Lifecycle is for an administrator who may manage assets. They work as they do for properties. Read "Changing the status: activate, maintenance, disposal and retirement", "Assigning the first custodian", "Transferring custody to another organization", "Recording, correcting and deleting maintenance" and "Attaching and detaching documents".$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 9, $s$An asset lacks two things. It has no "Holding arrangement". It has "Condition" instead. It has no Statutory records part. Only properties have statutory records.$s$, NULL, NULL),

    -- ===== Who can see / change =====
    ('ADMIN_ASSET_ACCESS', 1, $s$The group "Assets & Property" in the left menu shows only for an administrator who may view assets and property. Without that right, the group is not there.$s$, NULL, NULL),
    ('ADMIN_ASSET_ACCESS', 2, $s$These people can open the lists and the pages: the Kendra, Anchalika, Zilla, Sakha and Patha Chakra administrators, the NSS ERP Administrator, the Auditor and the Report Viewer. The Auditor, the Report Viewer and the Anchalika and Zilla administrators can only look. They do not see any button that changes things. If they try to change something, the system says no and shows a message.$s$, NULL, NULL),
    ('ADMIN_ASSET_ACCESS', 3, $s$These people can also change things: the NSS ERP Administrator and the Kendra, Sakha and Patha Chakra administrators. They can register and edit records. They can change a status and transfer custody. They can archive a record. They can add or remove maintenance, statutory records and documents. The Mahila administrator cannot use Assets & Property.$s$, NULL, NULL),
    ('ADMIN_ASSET_ACCESS', 4, $s$You see and change only records whose custodian is inside your own admin scope. Your admin scope is the part of NSS that you look after. A Sakha administrator sees what their own Sakha holds. An NSS-wide administrator sees everything. That includes records with no custodian.$s$, NULL, NULL),
    ('ADMIN_ASSET_ACCESS', 5, $s$For a Disposed property or a Retired asset, the last custodian counts. So the same administrators keep seeing it.$s$, NULL, NULL),
    ('ADMIN_ASSET_ACCESS', 6, $s$Only an NSS-wide administrator can see and change a record that has no custodian. Try something outside your reach and a red message appears. For example it says "You can only view this organization's property records within your admin scope." or "This record has no custodian, so only NSS-wide administrators can ...".$s$, NULL, NULL),
    ('ADMIN_ASSET_ACCESS', 7, $s$A transfer needs your reach over two groups. One is the group that gives up the record. The other is the group that receives it.$s$, NULL, NULL),

    -- ===== Finding records =====
    ('ADMIN_ASSET_FIND', 1, $s$Open Properties or Assets. Type part of a name, an ID or a place in Search. Press Enter, or press Search. The list shows the records whose name, ID or location holds what you typed.$s$, NULL, NULL),
    ('ADMIN_ASSET_FIND', 2, $s$Type, Status and Acquisition method are pick lists. Pick a value and the list changes at once. To remove one filter, pick "All types", "All statuses" or "All methods".$s$, NULL, NULL),
    ('ADMIN_ASSET_FIND', 3, $s$Look at Custodian organization. Type a group's name in the box "Search by organization name…". A list appears. Press the group you want. The records list changes at once. The list offers only groups that may hold property: Sakha, Patha Chakra, Kendra, Nilachala Kutira and Smruti Mandira. It also offers only groups inside your admin scope.$s$, NULL, NULL),
    ('ADMIN_ASSET_FIND', 4, $s$After you pick a custodian, you read "Showing records held by this organization." Press Clear next to it to remove that filter.$s$, NULL, NULL),
    ('ADMIN_ASSET_FIND', 5, $s$After you pick a custodian, a tick box appears. It says "Include sub-organizations (everything held beneath the selected organization)". Tick it. Now the list shows what the group holds and what every group beneath it holds. For example, pick an Anchalika or a Zilla. You see what the Sakhas under it hold. You still see only what is in your own scope. The tick box does nothing until you pick a custodian.$s$, NULL, NULL),
    ('ADMIN_ASSET_FIND', 6, $s$Look at Belongs to. Type a group's name and press the one you want. Any kind of group can be picked. You read "Showing records attributed to this organization." with a Clear link. This filter never shows more than your scope allows.$s$, NULL, NULL),
    ('ADMIN_ASSET_FIND', 7, $s$Press Reset to empty every filter. You go back to page 1. Every search starts on page 1. If nothing matches, you read "No properties found." or "No assets found."$s$, NULL, NULL),

    -- ===== Register =====
    ('ADMIN_ASSET_CREATE', 1, $s$Open Properties or Assets. At the top right press "+ New property" or "+ New asset". Only an administrator who may manage assets and property sees this button.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 2, $s$A form opens. Its title is "New property" or "New asset". Type the Property name or the Asset name. It must have 200 letters or fewer. You must fill it in.$s$, 'admin-property-new-1.png', 'The New property form'),
    ('ADMIN_ASSET_CREATE', 3, $s$Pick the Property type or the Asset type from the list "Select…". You must fill it in. The choices come from the reference data. That is the list of ready-made choices kept by the system.$s$, 'admin-asset-new-1.png', 'The New asset form'),
    ('ADMIN_ASSET_CREATE', 4, $s$These boxes are optional. They are Acquired on (a date), Acquisition method, Location and Notes. Acquisition method starts at "Not recorded" and says "How it was acquired. Informational only." A property also has Holding arrangement. It says "The recorded or legal holder, as free text. This is not the custodian." An asset has Condition instead. It says "Free text. No condition grading is defined." Each text box takes 2000 letters or fewer.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 5, $s$This box is optional: "Belongs to (if different from the holder)". Type a group's name in "Search by organization name…". Press the right one. A line says "This property belongs to ..." with a Clear link. Use it when the record belongs to one group but another group holds it. For example, it belongs to the Mahila Sangha and the Kendra Sangha holds it. You may pick any kind of group. It is only for information. It does not change who can see the record. It does not change who holds it.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 6, $s$Find the heading Custodian. Pick the Custodian organization in the same way. Only groups that can really hold things are offered. They are Sakha, Patha Chakra, Kendra, Nilachala Kutira and Smruti Mandira. A line says "... will hold this property." with a Clear link.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 7, $s$An NSS-wide administrator reads "Optional for NSS-wide administrators. Without a custodian the record stays Registered until one is assigned." Every other administrator reads "Required: choose an organization within your admin scope." They must pick a custodian inside their own scope.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 8, $s$Look at "Custodian since (defaults to today)". Leave it empty to use today. Or pick an earlier day. It cannot be a day in the future.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 9, $s$Press "Register property" or "Register asset". While it saves, the button reads "Saving…". A green message appears, for example "Property PROP12 registered." The new record opens. A record with a custodian starts as Active (property) or In custody (asset). A record with no custodian starts as Registered.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 10, $s$If something is missing, a red message appears in the form. It says "Property name is required." or "Asset name is required." Or it says "Select the property type." or "Select the asset type." Other refusals use the system's own words. Press Cancel to close the form without saving.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 11, $s$Some groups cannot hold property. They are an Anchalika, a Zilla, a wing such as Kumari or Mahila, and the Advisory Board. If you pick one, the system says no. The message says it is not a physical organization. It also names the ones that are. Pick a Sakha or another physical group instead. If the group is outside your scope, the message says "You can only register property records for this organization within your admin scope." For an asset it says "asset records".$s$, NULL, NULL),

    -- ===== Edit =====
    ('ADMIN_ASSET_EDIT', 1, $s$Open the record. Press Edit at the top right. Only an administrator who may manage assets and property sees this button.$s$, NULL, NULL),
    ('ADMIN_ASSET_EDIT', 2, $s$A form opens. Its title is "Edit property" or "Edit asset". It shows the words now saved. You can change the name, the type, Acquired on, Acquisition method and Location. You can change Holding arrangement or Condition, and Notes. You can also change "Belongs to (if different from the holder)". Press Clear next to "Belongs to" to remove it.$s$, NULL, NULL),
    ('ADMIN_ASSET_EDIT', 3, $s$This form has no custodian and no status. Change the custodian in the Custody part. Read "Assigning the first custodian" and "Transferring custody to another organization". Change the status in the Lifecycle part. Read "Changing the status: activate, maintenance, disposal and retirement". The ID never changes.$s$, NULL, NULL),
    ('ADMIN_ASSET_EDIT', 4, $s$Press "Save changes". A green message says "Property updated." or "Asset updated." The form closes.$s$, NULL, NULL),
    ('ADMIN_ASSET_EDIT', 5, $s$If you changed nothing, a red message says "No changes to save." If the name is empty or no type is picked, you see the same messages as when you register. Press Cancel to close the form without saving.$s$, NULL, NULL),

    -- ===== Assign first custodian =====
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 1, $s$A record made with no custodian stays Registered. It cannot be activated until it has a custodian. Only an NSS-wide administrator can give the first custodian. A record with no custodian belongs to no group yet.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 2, $s$Open the record. Look at Lifecycle. A line says "Assign a custodian to bring this property into use." For an asset it says "asset".$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 3, $s$Go to the Custody part. Press "Assign custodian". You see this link only when three things are true. The record has no custodian. It is not Disposed or Retired. You are an NSS-wide administrator who may manage assets.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 4, $s$A small form opens in the Custody part. Choose the Custodian organization. Type its name in "Search by organization name…". Press the right one. Only these groups are offered: Sakha, Patha Chakra, Kendra, Nilachala Kutira and Smruti Mandira.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 5, $s$Look at "Effective from (defaults to today)". Leave it empty to use today. Or pick an earlier day. It cannot be a day in the future. Notes are optional.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 6, $s$Press "Assign custodian". If you picked no group, a red message says "Select the custodian organization." If it works, a green message says "Custodian assigned." The Custody list shows a new row marked Current. A Registered record becomes Active (property) or In custody (asset). Press Cancel to close the form.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 7, $s$The system says no in three cases. The record already has a custodian. Use Transfer custody instead. The record is Disposed or Retired. Its custody can no longer change. The group is not a physical organization. Then the system names the ones that are.$s$, NULL, NULL),

    -- ===== Transfer custody =====
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 1, $s$Open the record. Go to the Custody part. Press "Transfer custody". You see this link only when three things are true. The record has a current custodian. It is not Disposed or Retired. You may manage assets.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 2, $s$A window opens. Its title is "Transfer custody". It says: "The current custodianship is ended and kept in the history. The lifecycle status does not change."$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 3, $s$Type the group's name in "Search by organization name…" under "New custodian organization". Press the right one. Only these groups are offered: Sakha, Patha Chakra, Kendra, Nilachala Kutira and Smruti Mandira.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 4, $s$Pick the Reason from the list. The choices come from the reference data. The list starts at the transfer reason. Two reasons are for disposal and retirement. You cannot use them here. The system says no and tells you to use the lifecycle change.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 5, $s$Look at "Effective from (defaults to today)". Leave it empty to use today. Or pick a day. It cannot be in the future. It cannot be before the day the current custody began.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 6, $s$Look at "New location (optional — leave blank to keep the current one)". Fill it in only when the record moves to a different place. Notes are optional.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 7, $s$Press "Transfer custody". If you picked no group, a red message says "Select the receiving organization." If you did, a box asks: Transfer custody of this property to the organization? It tells you the current custodianship is ended and kept in the history. Press Transfer to say yes. Or press Cancel.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 8, $s$A green message says "Custody transferred." In the Custody list, the old row is now marked Ended. It shows its reason and dates. A new row is marked Current. The status does not change.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 9, $s$You need admin scope over two groups. One gives up the record. One receives it. If the new group is outside your scope, the system says no. The message starts "You can only transfer this property to this organization within your admin scope".$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 10, $s$Sometimes the record goes to a group outside your scope. Then you read "Custody transferred. This property is now held outside your admin scope, so it is no longer listed for you." You go back to the list.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 11, $s$There are two other refusals. One says "That organization is already the current custodian." The other gives a date. It shows when you pick a day before the current custody began. Both show in red inside the window.$s$, NULL, NULL),

    -- ===== Lifecycle =====
    ('ADMIN_ASSET_LIFECYCLE', 1, $s$Open the record. Find the Lifecycle part. It has one button for each status the record can move to next. Only an administrator who may manage assets sees this part.$s$, 'admin-property-detail-1.png', 'The record page of a property, with its Lifecycle part'),
    ('ADMIN_ASSET_LIFECYCLE', 2, $s$A property moves like this. Registered goes to Active, when a custodian is assigned. Active goes to Under maintenance or Disposed. Under maintenance goes to Active or Disposed. An asset moves like this. Registered goes to In custody. In custody goes to Under maintenance or Retired. Under maintenance goes to In custody or Retired.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 3, $s$These are the buttons. Activate is for a property that is Registered. "Take into custody" is for an asset that is Registered. "Mark under maintenance" starts maintenance. "Return to service" goes back from Under maintenance to Active or In custody. "Record disposal" is for a property. "Record retirement" is for an asset. The last two are red.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 4, $s$A Registered record has no move button until it has a custodian. The line "Assign a custodian to bring this property into use." tells you so. Give it the first custodian. Then it moves on by itself. A transfer of custody never changes the status.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 5, $s$Some moves are not a disposal or a retirement. Press the button for the move. A box asks, for example: Activate: change this property to "Active"? Press Confirm. A green message appears, for example "Property is now active." or "Asset is now in custody."$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 6, $s$For a disposal or a retirement, press "Record disposal" or "Record retirement". A window opens with the same title. It says: "This is recorded here, not approved here: the decision belongs to the Governing Body. A disposed property cannot change status again." For an asset it says "A retired asset ...".$s$, 'admin-asset-record-disposal-1.png', 'The Record disposal window'),
    ('ADMIN_ASSET_LIFECYCLE', 7, $s$Look at "Governance decision reference (optional)". The box shows "Governing Body meeting / resolution reference". Type the reference of the Governing Body meeting or decision there. It is kept for the record. The system does not check it. The system does not approve anything itself.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 8, $s$In the window, press the red "Record disposal" or "Record retirement" button. A second box asks: Record this property as disposed? It says this is permanent. A disposed property cannot change status again. Its current custodianship ends today and stays in the history. The custodian stays on the record as the last custodian. Press Record to say yes. Or press Cancel.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 9, $s$A green message says "Property is now disposed." or "Asset is now retired." The custody of the record is closed. In the Custody list the row is marked Ended. The page shows "Last custodian", "Custody ended" and a status tag. The same administrators can still see the record.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 10, $s$Now the Lifecycle part says "This property is disposed and its status can no longer change." For an asset it says "asset is retired". A disposed or retired record cannot be given to anyone. It cannot be transferred.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 11, $s$Refusals show in red inside the window. For the other moves they show in a message box. The system says no to a move the current status does not allow. It says no to moving a record with no custodian out of Registered. It says no to any move of a Disposed or Retired record.$s$, NULL, NULL),

    -- ===== Archive =====
    ('ADMIN_ASSET_ARCHIVE', 1, $s$Archiving takes a record off the lists. Use it for a record typed by mistake. Use it for a record that is already Disposed or Retired. Its history stays safe.$s$, NULL, NULL),
    ('ADMIN_ASSET_ARCHIVE', 2, $s$Open the record. Press Archive at the top right. Only an administrator who may manage assets sees this button. It shows only when the status is Registered, Disposed or Retired.$s$, NULL, NULL),
    ('ADMIN_ASSET_ARCHIVE', 3, $s$A box asks: Archive this property? It says the record disappears from the lists and its history is kept. Press Archive, the red button, to say yes. Or press Cancel.$s$, NULL, NULL),
    ('ADMIN_ASSET_ARCHIVE', 4, $s$You go back to the list. A green message says "Property archived." For an asset it says "Asset archived."$s$, NULL, NULL),
    ('ADMIN_ASSET_ARCHIVE', 5, $s$A record in use cannot be archived. In use means Active, In custody or Under maintenance. First record its disposal or retirement. Then archive it. A message box shows the system's refusal.$s$, NULL, NULL),

    -- ===== Maintenance =====
    ('ADMIN_ASSET_MAINTENANCE', 1, $s$A maintenance record tells what care work was done on a property or an asset. It does not change the status. It does not make anything in Finance. Open the record. Find the part Maintenance records.$s$, NULL, NULL),
    ('ADMIN_ASSET_MAINTENANCE', 2, $s$Press "+ Add record". Only an administrator who may manage assets sees it. A small form opens. The link now reads Cancel.$s$, 'admin-asset-maintenance-form-1.png', 'The maintenance record form'),
    ('ADMIN_ASSET_MAINTENANCE', 3, $s$Pick the Maintenance type from the list "Select…". You must fill it in. These boxes are optional: "Performed on" (a date, not in the future), Description and Notes.$s$, NULL, NULL),
    ('ADMIN_ASSET_MAINTENANCE', 4, $s$Press "Add record". The form closes. The new entry shows in the list. If you picked no type, a red message says "Select the maintenance type."$s$, NULL, NULL),
    ('ADMIN_ASSET_MAINTENANCE', 5, $s$To fix an entry, press Edit on its row. The form opens with the saved words. Change them. Press "Save changes".$s$, NULL, NULL),
    ('ADMIN_ASSET_MAINTENANCE', 6, $s$To remove an entry typed by mistake, press Delete on its row. A box asks: Delete this maintenance record? It says the entry is taken back but kept in the audit trail. The audit trail is the system's log of what happened. Press Delete, the red button, to say yes.$s$, NULL, NULL),
    ('ADMIN_ASSET_MAINTENANCE', 7, $s$An entry with no date says "Date not recorded". If the system says no, a red message or a message box tells you.$s$, NULL, NULL),

    -- ===== Statutory =====
    ('ADMIN_ASSET_STATUTORY', 1, $s$Statutory records tell the legal duties of a property. Only properties have them. Assets do not. The form has no money amount and no date. It only names the duty. Open a property. Find the part Statutory records.$s$, NULL, NULL),
    ('ADMIN_ASSET_STATUTORY', 2, $s$Press "+ Add record". Only an administrator who may manage assets sees it. The link now reads Cancel.$s$, 'admin-asset-statutory-form-1.png', 'The statutory record form'),
    ('ADMIN_ASSET_STATUTORY', 3, $s$Pick the Obligation type from the list "Select…". You must fill it in. These boxes are optional: "Reference number" (100 letters or fewer), Description and Notes.$s$, NULL, NULL),
    ('ADMIN_ASSET_STATUTORY', 4, $s$Press "Add record". The form closes. The entry shows in the list. If you picked no type, a red message says "Select the obligation type."$s$, NULL, NULL),
    ('ADMIN_ASSET_STATUTORY', 5, $s$To fix an entry, press Edit on its row. Change it. Press "Save changes".$s$, NULL, NULL),
    ('ADMIN_ASSET_STATUTORY', 6, $s$To remove an entry typed by mistake, press Delete on its row. A box asks: Delete this statutory record? It says the entry is taken back but kept in the audit trail. Press Delete, the red button, to say yes.$s$, NULL, NULL),

    -- ===== Documents =====
    ('ADMIN_ASSET_DOCUMENTS', 1, $s$This part links a paper that is already in the document registry to the record. You do not upload files here. The form says so: "Only documents already in the registry can be attached; files are not uploaded here."$s$, NULL, NULL),
    ('ADMIN_ASSET_DOCUMENTS', 2, $s$Open the record. Find the part Documents. Press "+ Attach document". Only an administrator who may manage assets sees it. The link now reads Cancel.$s$, 'admin-asset-attach-document-1.png', 'The Attach document form'),
    ('ADMIN_ASSET_DOCUMENTS', 3, $s$Look at the list Document. Choose a paper from it ("Select from the document registry…"). Each entry shows its name and its type. It also shows its number, if it has one. A paper already attached to this record is not offered again. If the registry has nothing to offer, the list says "No documents available".$s$, NULL, NULL),
    ('ADMIN_ASSET_DOCUMENTS', 4, $s$These are optional. Pick a Relationship. The list starts at "None". Type Notes.$s$, NULL, NULL),
    ('ADMIN_ASSET_DOCUMENTS', 5, $s$Press "Attach document". The form closes. The paper shows in the list with the day it was attached. If you picked none, a red message says "Select a document from the registry."$s$, NULL, NULL),
    ('ADMIN_ASSET_DOCUMENTS', 6, $s$You may not be allowed to browse the registry. Then a note says "You do not have permission to browse the document registry." If the paper is already attached, the system says "That document is already attached to this property." For an asset it says "asset". If the paper is not in the registry, it says "Document not found in the document registry."$s$, NULL, NULL),
    ('ADMIN_ASSET_DOCUMENTS', 7, $s$To remove a link, press Detach on the row. A box asks: Detach "the document's name" from this property? The paper stays in the registry. Press Detach, the red button, to say yes. The paper itself is not deleted.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_ASSET_NO_NEW_BUTTON', 'ADMIN', 'ASSET_VIEW',
     $q$Why is there no "+ New property" or "+ New asset" button, and no Edit button?$q$,
     $a$Only an administrator who may manage assets and property sees those buttons. Some administrators may only look. They are the Auditor, the Report Viewer, and the Anchalika and Zilla administrators. They see the lists and the pages. They do not see any button that changes things.$a$, 'en', 800),
    ('ADMIN_FAQ_ASSET_CUSTODIAN_TYPES', 'ADMIN', 'ASSET_VIEW',
     $q$Why can I not choose an Anchalika, a Zilla or a wing as the custodian?$q$,
     $a$Only physical organizations hold property and assets. They are Sakha, Patha Chakra, Kendra, Nilachala Kutira and Smruti Mandira. An Anchalika or Zilla Sangha only groups other branches. A wing such as Kumari or Mahila cannot hold things. The Advisory Board cannot hold things either. The pick lists do not offer them. The system says no if you try. To see everything held beneath an Anchalika or Zilla, use the Custodian organization filter with "Include sub-organizations".$a$, 'en', 801),
    ('ADMIN_FAQ_ASSET_BELONGS_TO', 'ADMIN', 'ASSET_VIEW',
     $q$What is the difference between the Custodian and "Belongs to"?$q$,
     $a$The Custodian is the physical organization that holds the record. It decides who can see and change the record. "Belongs to" is optional information. Use it when the record belongs to another group, for example the Mahila Sangha, but the Kendra Sangha holds it. You can pick any kind of group. It does not change who can see the record.$a$, 'en', 802),
    ('ADMIN_FAQ_ASSET_NO_ASSIGN_BUTTON', 'ADMIN', 'ASSET_VIEW',
     $q$A record has "No custodian" but I cannot see "Assign custodian". Why?$q$,
     $a$Only an NSS-wide administrator can give a record its first custodian. A record with no custodian belongs to no group yet. An administrator with a limited scope must name the custodian when registering the record. The link is also hidden for a Disposed or Retired record. Its custody can no longer change.$a$, 'en', 803),
    ('ADMIN_FAQ_ASSET_CANNOT_CHANGE_STATUS', 'ADMIN', 'ASSET_VIEW',
     $q$Why can a Disposed property or a Retired asset not be changed any more?$q$,
     $a$Disposal and retirement are permanent. The record keeps its history and its last custodian. Its status cannot change again. Its custody cannot be assigned or transferred. You can only archive it. The Governing Body makes the decision. The screen only records it with the reference you give.$a$, 'en', 804),
    ('ADMIN_FAQ_ASSET_NOT_IN_LIST', 'ADMIN', 'ASSET_VIEW',
     $q$A property or an asset is missing from my list. Why?$q$,
     $a$You see only records whose custodian is inside your own admin scope. Press Reset to clear the filters and look again. An archived record does not show any more. Only NSS-wide administrators see a record that has no custodian. After a transfer to a group outside your scope, the record leaves your list.$a$, 'en', 805)
ON CONFLICT (faq_code, language_code) DO NOTHING;
