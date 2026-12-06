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
     $t$Every part of the Properties list and of one property's page.$t$,
     'ASSET_VIEW', 'en', 800),
    ('ADMIN_ASSET_ASSETS_TOUR', 'ADMIN', 'Assets and Property', 'Assets section by section',
     $t$Every part of the Assets list and of one asset's page.$t$,
     'ASSET_VIEW', 'en', 801),
    ('ADMIN_ASSET_ACCESS', 'ADMIN', 'Assets and Property', 'Who can see and who can change properties and assets',
     $t$Which administrators view, which manage, and which records each one reaches.$t$,
     'ASSET_VIEW', 'en', 802),
    ('ADMIN_ASSET_FIND', 'ADMIN', 'Assets and Property', 'Finding records with the filters',
     $t$Search, filter by type, status, custodian and belongs to, and include sub-organizations.$t$,
     'ASSET_VIEW', 'en', 803),
    ('ADMIN_ASSET_CREATE', 'ADMIN', 'Assets and Property', 'Registering a property or an asset',
     $t$Add a new record, with or without its first custodian.$t$,
     'ASSET_VIEW', 'en', 804),
    ('ADMIN_ASSET_EDIT', 'ADMIN', 'Assets and Property', 'Editing a property or an asset',
     $t$Change the description of a record. The custodian and the status are changed elsewhere.$t$,
     'ASSET_VIEW', 'en', 805),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 'ADMIN', 'Assets and Property', 'Assigning the first custodian',
     $t$Give a record that has no custodian its first custodian.$t$,
     'ASSET_VIEW', 'en', 806),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 'ADMIN', 'Assets and Property', 'Transferring custody to another organization',
     $t$Move a record from its current custodian to another physical organization.$t$,
     'ASSET_VIEW', 'en', 807),
    ('ADMIN_ASSET_LIFECYCLE', 'ADMIN', 'Assets and Property', 'Changing the status: activate, maintenance, disposal and retirement',
     $t$Move a record through its life, including the permanent disposal or retirement.$t$,
     'ASSET_VIEW', 'en', 808),
    ('ADMIN_ASSET_ARCHIVE', 'ADMIN', 'Assets and Property', 'Archiving a record',
     $t$Remove a record from the lists while keeping its history.$t$,
     'ASSET_VIEW', 'en', 809),
    ('ADMIN_ASSET_MAINTENANCE', 'ADMIN', 'Assets and Property', 'Recording, correcting and deleting maintenance',
     $t$Note the maintenance that was done on a property or an asset.$t$,
     'ASSET_VIEW', 'en', 810),
    ('ADMIN_ASSET_STATUTORY', 'ADMIN', 'Assets and Property', 'Recording statutory records of a property',
     $t$Note the legal obligations of a property, such as a tax or a licence. Properties only.$t$,
     'ASSET_VIEW', 'en', 811),
    ('ADMIN_ASSET_DOCUMENTS', 'ADMIN', 'Assets and Property', 'Attaching and detaching documents',
     $t$Link a document that is already in the document registry to a record.$t$,
     'ASSET_VIEW', 'en', 812)
ON CONFLICT (topic_code, language_code) DO NOTHING;

INSERT INTO nss.guide_step
    (guide_topic_pk, step_no, step_text, screenshot_file, screenshot_alt)
SELECT t.guide_topic_pk, v.step_no, v.step_text, v.shot, v.alt
FROM (VALUES
    -- ===== Properties tour =====
    ('ADMIN_ASSET_PROPERTIES_TOUR', 1, $s$In the left menu, under the group "Assets & Property", press Properties. A property is something that cannot be moved, such as land or a building. The page is titled Properties and next to the title a number shows how many records there are, for example "12 total".$s$, 'admin-screen-properties.png', 'The Properties screen'),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 2, $s$At the top right, the button "+ New property" starts a new record. Only an administrator who may manage assets and property sees it. See "Registering a property or an asset".$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 3, $s$The filter bar has these boxes: Search ("Name, ID or location…"; press Enter to search), Type (starts at "All types"), Status (starts at "All statuses"), Acquisition method (starts at "All methods"), Custodian organization, and Belongs to. See "Finding records with the filters".$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 4, $s$Under Custodian organization, a small line lists the organizations that may hold property: "Property and assets are held by physical organizations: Sakha, Patha Chakra, Kendra, Nilachala Kutira, Smruti Mandira." Once you pick one, "Showing records held by this organization." appears with a Clear link, and a tick box "Include sub-organizations (everything held beneath the selected organization)".$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 5, $s$Under Belongs to, once you pick an organization, "Showing records attributed to this organization." appears with a Clear link.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 6, $s$Press Search to apply the filters. Press Reset to clear them all. A spinner shows while the list loads. A red message appears if the list cannot be loaded. If nothing matches, it says "No properties found."$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 7, $s$The table has five columns. ID (a short code such as PROP12), Name (a grey line "Belongs to: ..." appears under it when the record belongs to another organization), Type, Custodian (the organization that holds it, or "No custodian") and Status (a coloured tag). For a Disposed property the Custodian column also shows the status tag, because the name shown is its last custodian.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 8, $s$The statuses of a property are Registered, Active, Under maintenance and Disposed. See "Changing the status: activate, maintenance, disposal and retirement".$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 9, $s$When there are more than 20 records, a bar under the table shows "Page 1 of 3" with the buttons Prev and Next. Prev is greyed on the first page and Next on the last.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 10, $s$Press a row to open that property. The page shows "← Back to list" at the top left. Press it to return to the list.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 11, $s$The top of the page shows the property's name, its ID, its status tag, and, for an administrator who may manage assets, the buttons Edit and (only when the status allows it) Archive.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 12, $s$The details are: Property type, Custodian (it reads "Last custodian" for a Disposed property, with the status tag), Belongs to (shown only when one is set), Custodian since, Custody ended (only for a Disposed property), Acquisition method, Acquired on, Location, Holding arrangement, Notes and Registered (the date the record was made). A dash means nothing was entered.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 13, $s$Lifecycle: shown only to an administrator who may manage assets. It offers the buttons for the next status the property may move to. See "Changing the status: activate, maintenance, disposal and retirement".$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 14, $s$Custody: the full history of who held the property. Each row shows a tag (Current or Ended), the organization, the dates ("from – to", or "present" while it is current), the reason it ended ("Ended: ...") and any notes. It says "No custodian has been assigned yet." when there is none. The links "Assign custodian" and "Transfer custody" appear here when allowed. See the two tasks of the same names.$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 15, $s$Maintenance records: what was done to the property. Each row shows the type, the description, the notes and the date, or "Date not recorded". It says "No maintenance recorded." when there are none. See "Recording, correcting and deleting maintenance".$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 16, $s$Statutory records: the legal obligations of the property. Each row shows the obligation type, its reference number, the description and notes. It says "No statutory records." when there are none. This part exists only for properties. See "Recording statutory records of a property".$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 17, $s$Documents: documents linked to the property. Each row shows the document name, a grey tag for the relationship, the document type and number, any notes and the date it was attached. It says "No documents attached." when there are none. See "Attaching and detaching documents".$s$, NULL, NULL),
    ('ADMIN_ASSET_PROPERTIES_TOUR', 18, $s$An administrator who may only view sees every part above but none of the buttons that change something: no "+ New property", Edit, Archive, Lifecycle, "Transfer custody", "+ Add record" or Detach.$s$, NULL, NULL),

    -- ===== Assets tour =====
    ('ADMIN_ASSET_ASSETS_TOUR', 1, $s$In the left menu, under "Assets & Property", press Assets. An asset is something that can be moved, such as furniture or equipment. The page is titled Assets and shows how many records there are, for example "30 total".$s$, 'admin-screen-assets.png', 'The Assets screen'),
    ('ADMIN_ASSET_ASSETS_TOUR', 2, $s$The Assets screen works exactly like Properties. The differences are listed in the last steps. The button at the top right is "+ New asset" (only for an administrator who may manage assets).$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 3, $s$The filter bar has Search ("Name, ID or location…"), Type, Status, Acquisition method, Custodian organization (with "Include sub-organizations (everything held beneath the selected organization)" once one is picked) and Belongs to, then the buttons Search and Reset. See "Finding records with the filters".$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 4, $s$The table columns are ID (such as AST7), Name (with "Belongs to: ..." under it when set), Type, Custodian ("No custodian" when none; a Retired asset also shows its status tag there) and Status. Prev and Next appear when there are more than 20 records. An empty list says "No assets found."$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 5, $s$The statuses of an asset are Registered, In custody, Under maintenance and Retired.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 6, $s$Press a row to open an asset. At the top are its name, ID, status tag and the buttons Edit and Archive (Archive only when the status allows it).$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 7, $s$The details are: Asset type, Custodian (or "Last custodian" for a Retired asset), Belongs to, Custodian since, Custody ended (Retired only), Acquisition method, Acquired on, Location, Condition, Notes and Registered. "Condition" is free text; there is no grading.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 8, $s$Below the details are Lifecycle (for an administrator who may manage assets), Custody, Maintenance records and Documents, which work as described for properties. See "Changing the status: activate, maintenance, disposal and retirement", "Assigning the first custodian", "Transferring custody to another organization", "Recording, correcting and deleting maintenance" and "Attaching and detaching documents".$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSETS_TOUR', 9, $s$What an asset does not have: there is no "Holding arrangement" (it is "Condition" instead) and there is no Statutory records part. Statutory records exist only for properties.$s$, NULL, NULL),

    -- ===== Who can see / change =====
    ('ADMIN_ASSET_ACCESS', 1, $s$The group "Assets & Property" in the left menu appears only to an administrator who has the right to view assets and property. Without it, the menu group is not there.$s$, NULL, NULL),
    ('ADMIN_ASSET_ACCESS', 2, $s$Viewing: the Kendra, Anchalika, Zilla, Sakha and Patha Chakra administrators, the NSS ERP Administrator, the Auditor and the Report Viewer can open the lists and the pages. The Auditor and the Report Viewer, and the Anchalika and Zilla administrators, can only look: every button that changes something is hidden, and the server refuses a change with a message.$s$, NULL, NULL),
    ('ADMIN_ASSET_ACCESS', 3, $s$Managing: the NSS ERP Administrator and the Kendra, Sakha and Patha Chakra administrators can register, edit, change status, transfer custody, archive, and add or remove maintenance, statutory records and documents. The Mahila administrator has no access to Assets & Property.$s$, NULL, NULL),
    ('ADMIN_ASSET_ACCESS', 4, $s$Reach: you see and change only the records whose custodian is inside your own admin scope. A Sakha administrator sees the property and assets held by their own Sakha; an NSS-wide administrator sees everything, including records that have no custodian.$s$, NULL, NULL),
    ('ADMIN_ASSET_ACCESS', 5, $s$For a Disposed property or a Retired asset, the custodian that counts is its last custodian, so the same administrators keep seeing it.$s$, NULL, NULL),
    ('ADMIN_ASSET_ACCESS', 6, $s$A record that has no custodian can be seen and changed only by an NSS-wide administrator. If you try something outside your reach, a red message says, for example, "You can only view this organization's property records within your admin scope." or "This record has no custodian, so only NSS-wide administrators can ...".$s$, NULL, NULL),
    ('ADMIN_ASSET_ACCESS', 7, $s$A transfer needs reach over both the organization giving up the record and the organization receiving it.$s$, NULL, NULL),

    -- ===== Finding records =====
    ('ADMIN_ASSET_FIND', 1, $s$Open Properties or Assets. Type part of a name, an ID or a location in Search and press Enter, or press Search. The list shows records whose name, ID or location contains what you typed.$s$, NULL, NULL),
    ('ADMIN_ASSET_FIND', 2, $s$Type, Status and Acquisition method are lists. Choosing a value in any of them searches at once. Choose "All types", "All statuses" or "All methods" to remove that filter.$s$, NULL, NULL),
    ('ADMIN_ASSET_FIND', 3, $s$Custodian organization: start typing an organization's name in the box "Search by organization name…" and press the one you want in the list that appears. The list searches at once. Only organizations that may hold property are offered (Sakha, Patha Chakra, Kendra, Nilachala Kutira, Smruti Mandira), and only those inside your admin scope.$s$, NULL, NULL),
    ('ADMIN_ASSET_FIND', 4, $s$After you pick a custodian, "Showing records held by this organization." appears. Press Clear next to it to remove the filter.$s$, NULL, NULL),
    ('ADMIN_ASSET_FIND', 5, $s$Also after picking a custodian, a tick box "Include sub-organizations (everything held beneath the selected organization)" appears. Tick it to list everything held by the selected organization and by every organization beneath it. For example, picking an Anchalika or Zilla lists what is held by the Sakhas under it. You still see only what is inside your own scope. The tick box is ignored when no custodian is picked.$s$, NULL, NULL),
    ('ADMIN_ASSET_FIND', 6, $s$Belongs to: start typing an organization's name and press the one you want. Any kind of organization can be picked. "Showing records attributed to this organization." appears with a Clear link. This filter never shows you more than your scope already allows.$s$, NULL, NULL),
    ('ADMIN_ASSET_FIND', 7, $s$Press Reset to empty every filter and return to the first page. Searches always start on page 1. If nothing matches, the list says "No properties found." or "No assets found."$s$, NULL, NULL),

    -- ===== Register =====
    ('ADMIN_ASSET_CREATE', 1, $s$Open Properties or Assets and press "+ New property" or "+ New asset" at the top right. Only an administrator who may manage assets and property sees this button.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 2, $s$A form opens, titled "New property" or "New asset". Type the Property name or Asset name (up to 200 characters). It is required.$s$, 'admin-property-new-1.png', 'The New property form'),
    ('ADMIN_ASSET_CREATE', 3, $s$Choose the Property type or Asset type from the list "Select…". It is required. The values come from the reference data.$s$, 'admin-asset-new-1.png', 'The New asset form'),
    ('ADMIN_ASSET_CREATE', 4, $s$Optional: Acquired on (a date), Acquisition method (starts at "Not recorded"; "How it was acquired. Informational only."), Location, and Holding arrangement (for a property: "The recorded or legal holder, as free text. This is not the custodian.") or Condition (for an asset: "Free text. No condition grading is defined."), and Notes. The text boxes take up to 2000 characters.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 5, $s$Optional: "Belongs to (if different from the holder)". Type an organization's name in "Search by organization name…" and press the right one. A line says "This property belongs to ..." with a Clear link. Use this when the record belongs to one organization (for example the Mahila Sangha) but is held by a physical organization (for example the Kendra Sangha). Any kind of organization may be chosen. It is for information only: it changes nobody's access and has no effect on who holds the record.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 6, $s$Under the heading Custodian, choose the Custodian organization the same way. Only physical organizations are offered: Sakha, Patha Chakra, Kendra, Nilachala Kutira, Smruti Mandira. A line says "... will hold this property." with a Clear link.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 7, $s$An NSS-wide administrator sees "Optional for NSS-wide administrators. Without a custodian the record stays Registered until one is assigned." Every other administrator sees "Required: choose an organization within your admin scope." and must pick a custodian inside their scope.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 8, $s$"Custodian since (defaults to today)": leave it empty for today, or pick an earlier date. It cannot be in the future.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 9, $s$Press "Register property" or "Register asset". While it saves, the button reads "Saving…". A green message says, for example, "Property PROP12 registered." and the new record opens. A record with a custodian starts as Active (property) or In custody (asset); one with no custodian starts as Registered.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 10, $s$If something is missing, a red message appears in the form: "Property name is required." / "Asset name is required." or "Select the property type." / "Select the asset type." Other refusals are shown as the system words them. Cancel closes the form without saving.$s$, NULL, NULL),
    ('ADMIN_ASSET_CREATE', 11, $s$If the organization you chose cannot hold property (for example an Anchalika, a Zilla, a wing such as Kumari or Mahila, or the Advisory Board), the system refuses with a message saying it is not a physical organization and names the ones that are. Choose a Sakha or another physical organization instead. If the organization is outside your scope, the message says "You can only register property records for this organization within your admin scope." (or "asset records" for an asset).$s$, NULL, NULL),

    -- ===== Edit =====
    ('ADMIN_ASSET_EDIT', 1, $s$Open the record and press Edit at the top right. Only an administrator who may manage assets and property sees this button.$s$, NULL, NULL),
    ('ADMIN_ASSET_EDIT', 2, $s$The form opens, titled "Edit property" or "Edit asset", with the current values. You can change the name, the type, Acquired on, Acquisition method, Location, Holding arrangement or Condition, Notes, and "Belongs to (if different from the holder)". Press Clear next to "Belongs to" to remove it.$s$, NULL, NULL),
    ('ADMIN_ASSET_EDIT', 3, $s$The custodian and the status are not on this form. The custodian changes through Custody (see "Assigning the first custodian" and "Transferring custody to another organization"). The status changes through Lifecycle (see "Changing the status: activate, maintenance, disposal and retirement"). The ID never changes.$s$, NULL, NULL),
    ('ADMIN_ASSET_EDIT', 4, $s$Press "Save changes". A green message says "Property updated." or "Asset updated." and the form closes.$s$, NULL, NULL),
    ('ADMIN_ASSET_EDIT', 5, $s$If you changed nothing, a red message says "No changes to save." If the name is empty or the type is not chosen, the same messages as when registering appear. Cancel closes the form without saving.$s$, NULL, NULL),

    -- ===== Assign first custodian =====
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 1, $s$A record that was registered without a custodian stays Registered. It cannot be activated until it has one. Only an NSS-wide administrator can give it its first custodian, because a record with no custodian belongs to no organization yet.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 2, $s$Open the record. Under Lifecycle a line says "Assign a custodian to bring this property into use." (or "asset").$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 3, $s$In the Custody part, press "Assign custodian". This link appears only when the record has no custodian, is not Disposed or Retired, and you are an NSS-wide administrator who may manage assets.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 4, $s$A small form opens in the Custody part. Choose the Custodian organization (type its name in "Search by organization name…" and press the right one). Only physical organizations are offered: Sakha, Patha Chakra, Kendra, Nilachala Kutira, Smruti Mandira.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 5, $s$"Effective from (defaults to today)": leave it empty for today or pick an earlier date. It cannot be in the future. Notes are optional.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 6, $s$Press "Assign custodian". If you chose no organization, a red message says "Select the custodian organization." On success a green message says "Custodian assigned." The Custody history shows the new row as Current, and a Registered record becomes Active (property) or In custody (asset). Cancel closes the form.$s$, NULL, NULL),
    ('ADMIN_ASSET_ASSIGN_CUSTODIAN', 7, $s$If the record already has a custodian, the system refuses: use Transfer custody instead. If it is Disposed or Retired, the system refuses: its custody can no longer change. If the organization is not a physical organization, it refuses and names the ones that are.$s$, NULL, NULL),

    -- ===== Transfer custody =====
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 1, $s$Open the record. In the Custody part press "Transfer custody". This link appears only when the record has a current custodian, is not Disposed or Retired, and you may manage assets.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 2, $s$A window opens, titled "Transfer custody": "The current custodianship is ended and kept in the history. The lifecycle status does not change."$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 3, $s$Type the name of the "New custodian organization" in "Search by organization name…" and press the right one. Only physical organizations are offered: Sakha, Patha Chakra, Kendra, Nilachala Kutira, Smruti Mandira.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 4, $s$Choose the Reason from the list. The list comes from the reference data and starts at the transfer reason. The reasons used for disposal and retirement cannot be used here; the system refuses them and says to use the lifecycle change.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 5, $s$"Effective from (defaults to today)": leave it empty for today or pick a date. It cannot be in the future and cannot be before the date the current custody began.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 6, $s$"New location (optional — leave blank to keep the current one)": fill it in only if the record is moving to a different place. Notes are optional.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 7, $s$Press "Transfer custody". If you chose no organization, a red message says "Select the receiving organization." Otherwise a box asks: Transfer custody of this property to the organization? The current custodianship is ended and kept in the history. Press Transfer to confirm, or Cancel.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 8, $s$A green message says "Custody transferred." The old row in the Custody history becomes Ended with its reason and dates and a new row is Current. The status does not change.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 9, $s$You need admin scope over both organizations: the one giving up the record and the one receiving it. If the new organization is outside your scope, the system refuses with a message that starts "You can only transfer this property to this organization within your admin scope".$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 10, $s$If, after the transfer, the record is held outside your admin scope, you see "Custody transferred. This property is now held outside your admin scope, so it is no longer listed for you." and you return to the list.$s$, NULL, NULL),
    ('ADMIN_ASSET_TRANSFER_CUSTODY', 11, $s$Other refusals: "That organization is already the current custodian." and, for a date earlier than the current custody began, a message giving that date. They appear in red inside the window.$s$, NULL, NULL),

    -- ===== Lifecycle =====
    ('ADMIN_ASSET_LIFECYCLE', 1, $s$Open the record. The Lifecycle part shows one button for each status the record may move to next. Only an administrator who may manage assets sees this part.$s$, 'admin-property-detail-1.png', 'The record page of a property, with its Lifecycle part'),
    ('ADMIN_ASSET_LIFECYCLE', 2, $s$A property moves like this: Registered to Active (when a custodian is assigned); Active to Under maintenance or Disposed; Under maintenance to Active or Disposed. An asset moves like this: Registered to In custody; In custody to Under maintenance or Retired; Under maintenance to In custody or Retired.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 3, $s$The buttons are named: Activate (property from Registered), "Take into custody" (asset from Registered), "Mark under maintenance", "Return to service" (from Under maintenance back to Active or In custody), "Record disposal" (property) and "Record retirement" (asset). The last two are red.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 4, $s$A Registered record has no move button until it has a custodian. The line "Assign a custodian to bring this property into use." says so. Assigning the first custodian moves it on by itself. A transfer of custody never changes the status.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 5, $s$For a move that is not a disposal or retirement, press the button. A box asks, for example: Activate: change this property to "Active"? Press Confirm. A green message says, for example, "Property is now active." or "Asset is now in custody."$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 6, $s$For disposal or retirement, press "Record disposal" or "Record retirement". A window opens with the same title: "This is recorded here, not approved here: the decision belongs to the Governing Body. A disposed property cannot change status again." (For an asset: "A retired asset ...".)$s$, 'admin-asset-record-disposal-1.png', 'The Record disposal window'),
    ('ADMIN_ASSET_LIFECYCLE', 7, $s$Fill in "Governance decision reference (optional)" with the Governing Body meeting or resolution reference (the box shows "Governing Body meeting / resolution reference"). It is kept for the record. The system does not check it and does not approve anything itself.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 8, $s$Press the red "Record disposal" or "Record retirement" button in the window. A second box asks: Record this property as disposed? This is permanent: a disposed property cannot change status again. Its current custodianship will be ended today and kept in the history; the custodian stays on the record as the last custodian. Press Record to confirm, or Cancel.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 9, $s$A green message says "Property is now disposed." or "Asset is now retired." The record's custody is closed: the Custody history shows the row as Ended, and the page shows "Last custodian", "Custody ended" and a status tag. The record stays visible to the same administrators.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 10, $s$Afterwards the Lifecycle part says "This property is disposed and its status can no longer change." (or "asset is retired"). A disposed or retired record cannot be assigned or transferred to anyone.$s$, NULL, NULL),
    ('ADMIN_ASSET_LIFECYCLE', 11, $s$Refusals are shown in red inside the window, or in a message box for the other moves. For example the system refuses a move that is not allowed from the current status, a move of a record that has no custodian out of Registered, and any move of a Disposed or Retired record.$s$, NULL, NULL),

    -- ===== Archive =====
    ('ADMIN_ASSET_ARCHIVE', 1, $s$Archiving takes a record out of the lists. Use it for a record that was entered by mistake, or for one that is already Disposed or Retired. Its history is kept.$s$, NULL, NULL),
    ('ADMIN_ASSET_ARCHIVE', 2, $s$Open the record and press Archive at the top right. The button is shown only to an administrator who may manage assets, and only when the status is Registered, Disposed or Retired.$s$, NULL, NULL),
    ('ADMIN_ASSET_ARCHIVE', 3, $s$A box asks: Archive this property? It disappears from the lists; its history is retained. Press Archive in red to confirm, or Cancel.$s$, NULL, NULL),
    ('ADMIN_ASSET_ARCHIVE', 4, $s$You return to the list and a green message says "Property archived." (or "Asset archived.").$s$, NULL, NULL),
    ('ADMIN_ASSET_ARCHIVE', 5, $s$A record in live use (Active, In custody or Under maintenance) cannot be archived. Record its disposal or retirement first, then archive it. A message box shows the system's refusal.$s$, NULL, NULL),

    -- ===== Maintenance =====
    ('ADMIN_ASSET_MAINTENANCE', 1, $s$Maintenance records note what was done to a property or an asset. They do not change its status and they create nothing in Finance. Open the record and find the part Maintenance records.$s$, NULL, NULL),
    ('ADMIN_ASSET_MAINTENANCE', 2, $s$Press "+ Add record" (only an administrator who may manage assets sees it). A small form opens and the link now reads Cancel.$s$, 'admin-asset-maintenance-form-1.png', 'The maintenance record form'),
    ('ADMIN_ASSET_MAINTENANCE', 3, $s$Choose the Maintenance type from the list "Select…". It is required. Then, optionally, "Performed on" (a date, not in the future), Description and Notes.$s$, NULL, NULL),
    ('ADMIN_ASSET_MAINTENANCE', 4, $s$Press "Add record". The form closes and the new entry appears in the list. If you did not choose a type, a red message says "Select the maintenance type."$s$, NULL, NULL),
    ('ADMIN_ASSET_MAINTENANCE', 5, $s$To correct an entry, press Edit on its row. The form opens with the entry's values. Change them and press "Save changes".$s$, NULL, NULL),
    ('ADMIN_ASSET_MAINTENANCE', 6, $s$To remove an entry made by mistake, press Delete on its row. A box asks: Delete this maintenance record? The entry is retracted but kept in the audit trail. Press Delete in red to confirm.$s$, NULL, NULL),
    ('ADMIN_ASSET_MAINTENANCE', 7, $s$An entry without a date shows "Date not recorded". A red message or a message box shows any refusal.$s$, NULL, NULL),

    -- ===== Statutory =====
    ('ADMIN_ASSET_STATUTORY', 1, $s$Statutory records note the legal obligations of a property. They exist only for properties, not for assets. The form has no amount or date: it only identifies the obligation. Open a property and find the part Statutory records.$s$, NULL, NULL),
    ('ADMIN_ASSET_STATUTORY', 2, $s$Press "+ Add record" (only an administrator who may manage assets sees it). The link now reads Cancel.$s$, 'admin-asset-statutory-form-1.png', 'The statutory record form'),
    ('ADMIN_ASSET_STATUTORY', 3, $s$Choose the Obligation type from the list "Select…". It is required. Then, optionally, "Reference number" (up to 100 characters), Description and Notes.$s$, NULL, NULL),
    ('ADMIN_ASSET_STATUTORY', 4, $s$Press "Add record". The form closes and the entry appears in the list. If you did not choose a type, a red message says "Select the obligation type."$s$, NULL, NULL),
    ('ADMIN_ASSET_STATUTORY', 5, $s$To correct an entry, press Edit on its row, change it and press "Save changes".$s$, NULL, NULL),
    ('ADMIN_ASSET_STATUTORY', 6, $s$To remove an entry made by mistake, press Delete on its row. A box asks: Delete this statutory record? The entry is retracted but kept in the audit trail. Press Delete in red to confirm.$s$, NULL, NULL),

    -- ===== Documents =====
    ('ADMIN_ASSET_DOCUMENTS', 1, $s$This part links a document that is already in the document registry to the record. Files are not uploaded here. The note on the form says so: "Only documents already in the registry can be attached; files are not uploaded here."$s$, NULL, NULL),
    ('ADMIN_ASSET_DOCUMENTS', 2, $s$Open the record and, in the part Documents, press "+ Attach document" (only an administrator who may manage assets sees it). The link now reads Cancel.$s$, 'admin-asset-attach-document-1.png', 'The Attach document form'),
    ('ADMIN_ASSET_DOCUMENTS', 3, $s$In the list Document, choose the document ("Select from the document registry…"). Each entry shows its name, its type and, if it has one, its number. A document already attached to this record is not offered again. If the registry has nothing to offer, the list says "No documents available".$s$, NULL, NULL),
    ('ADMIN_ASSET_DOCUMENTS', 4, $s$Optional: choose a Relationship (the list starts at "None") and type Notes.$s$, NULL, NULL),
    ('ADMIN_ASSET_DOCUMENTS', 5, $s$Press "Attach document". The form closes and the document appears in the list with the date it was attached. If you chose none, a red message says "Select a document from the registry."$s$, NULL, NULL),
    ('ADMIN_ASSET_DOCUMENTS', 6, $s$If you may not browse the registry, a note says "You do not have permission to browse the document registry." If the document is already attached, the system says "That document is already attached to this property." (or "asset"). If it is not in the registry, it says "Document not found in the document registry."$s$, NULL, NULL),
    ('ADMIN_ASSET_DOCUMENTS', 7, $s$To remove a link, press Detach on the row. A box asks: Detach "the document's name" from this property? The document stays in the registry. Press Detach in red to confirm. The document itself is not deleted.$s$, NULL, NULL)
) AS v(topic_code, step_no, step_text, shot, alt)
JOIN nss.guide_topic t
  ON t.topic_code = v.topic_code AND t.language_code = 'en'
ON CONFLICT (guide_topic_pk, step_no) DO NOTHING;

INSERT INTO nss.guide_faq
    (faq_code, audience, permission_code, question, answer, language_code, sort_order)
VALUES
    ('ADMIN_FAQ_ASSET_NO_NEW_BUTTON', 'ADMIN', 'ASSET_VIEW',
     $q$Why is there no "+ New property" or "+ New asset" button, and no Edit button?$q$,
     $a$Those buttons are shown only to an administrator who may manage assets and property. An administrator who may only view, such as an Auditor, a Report Viewer, or an Anchalika or Zilla administrator, sees the lists and pages but none of the buttons that change something.$a$, 'en', 800),
    ('ADMIN_FAQ_ASSET_CUSTODIAN_TYPES', 'ADMIN', 'ASSET_VIEW',
     $q$Why can I not choose an Anchalika, a Zilla or a wing as the custodian?$q$,
     $a$Property and assets are held only by physical organizations: Sakha, Patha Chakra, Kendra, Nilachala Kutira and Smruti Mandira. A grouping such as an Anchalika or Zilla Sangha, a wing such as Kumari or Mahila, or the Advisory Board cannot hold them, so the pickers do not offer them and the system refuses them. To see everything held beneath an Anchalika or Zilla, use the Custodian organization filter with "Include sub-organizations".$a$, 'en', 801),
    ('ADMIN_FAQ_ASSET_BELONGS_TO', 'ADMIN', 'ASSET_VIEW',
     $q$What is the difference between the Custodian and "Belongs to"?$q$,
     $a$The Custodian is the physical organization that holds the record. It decides who may see and change it. "Belongs to" is optional information for the case where the record belongs to another organization, for example the Mahila Sangha, while it is held by the Kendra Sangha. It can be any kind of organization and it changes nobody's access.$a$, 'en', 802),
    ('ADMIN_FAQ_ASSET_NO_ASSIGN_BUTTON', 'ADMIN', 'ASSET_VIEW',
     $q$A record has "No custodian" but I cannot see "Assign custodian". Why?$q$,
     $a$Only an NSS-wide administrator can give a record its first custodian, because a record with no custodian belongs to no organization yet. A scope-bound administrator must name the custodian when registering the record. The link is also hidden for a Disposed or Retired record, whose custody can no longer change.$a$, 'en', 803),
    ('ADMIN_FAQ_ASSET_CANNOT_CHANGE_STATUS', 'ADMIN', 'ASSET_VIEW',
     $q$Why can a Disposed property or a Retired asset not be changed any more?$q$,
     $a$Disposal and retirement are permanent. The record keeps its history and its last custodian, but its status cannot change again, its custody can no longer be assigned or transferred, and it can only be archived. The decision itself belongs to the Governing Body; the screen only records it together with the reference you give.$a$, 'en', 804),
    ('ADMIN_FAQ_ASSET_NOT_IN_LIST', 'ADMIN', 'ASSET_VIEW',
     $q$A property or an asset is missing from my list. Why?$q$,
     $a$You see only the records whose custodian is inside your own admin scope. Check also the filters (press Reset), and remember that an archived record no longer appears. A record that has no custodian is shown only to NSS-wide administrators. After a transfer to an organization outside your scope, the record leaves your list.$a$, 'en', 805)
ON CONFLICT (faq_code, language_code) DO NOTHING;
