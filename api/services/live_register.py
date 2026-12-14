"""
NSS ERP — the live "present" register, shared by every attendance list that records WHO WAS PRESENT (owner 12-12-2026: "use this
for all types of attendance marker").

Used by event attendance (api/routers/attendance.py, SOL-MOD21-006 §7 / §17) and governance meeting attendance
(api/routers/governance_meetings.py, SOL-GOV-006 M-6 / M-15). ONE implementation of:

  * the row read (who, which day, present or removed, who marked it last, the row's version);
  * the live poll (rows changed since the previous poll with a 1 s overlap, and an ETag over the whole state so an unchanged
    register answers 304);
  * saving marks with the weekly Puja register's conflict rules: when any item carries ``expected_version``, a mark someone else
    changed since that version - or last changed by a DIFFERENT member - whose state differs from the request is not saved;
    nothing is saved and the conflicts are returned (409), until the marker confirms them with ``overwrite_keys``.

A register is a ``PresenceTable``: the table, its key columns and (optionally) a day column; a row is PRESENT, and removing a
mark soft-deletes it. Who may mark and when is the caller's business (each router checks its own authority first). The
version expression and the marker attribution are the weekly register's (api/routers/attendance.py ``_ATT_VERSION_SQL`` /
``_ATT_MARKER_*``), so every register agrees about who changed what and when.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime

from fastapi import HTTPException, status

from api.helpers import as_utc, log_audit
from api.routers.governance import _person_name_sql

VERSION_SQL = "GREATEST(a.created_at, COALESCE(a.updated_at, a.created_at))"
MARKER_COLUMNS_SQL = f"NULLIF({_person_name_sql('mbp')}, ''), mbs.sangha_sevi_id, {VERSION_SQL}"
MARKER_JOINS_SQL = """
    LEFT JOIN nss.sangha_sevi mbs
           ON mbs.sangha_sevi_pk = COALESCE(a.updated_by_sangha_sevi_pk, a.created_by_sangha_sevi_pk)
    LEFT JOIN nss.person mbp ON mbp.person_pk = mbs.person_pk
"""
# A change committed by a transaction that STARTED earlier than the poller's cursor carries an older NOW() than the cursor, so
# the poll re-sends rows within this overlap and the client merges idempotently by version.
LIVE_OVERLAP_SECONDS = 1
WHOLE = "WHOLE"


@dataclass(frozen=True)
class PresenceTable:
    table: str                   # e.g. "event_attendance"
    pk: str                      # e.g. "event_attendance_pk"
    parent: str                  # e.g. "event_pk"
    day: str | None = None       # e.g. "event_day_pk"; None = one mark per member (a meeting)
    day_join: str = ""           # joins the day table as alias d (only with a day column)
    day_date: str = "NULL::date"
    audit_module: str = "attendance"


EVENT_ATTENDANCE = PresenceTable(
    table="event_attendance", pk="event_attendance_pk", parent="event_pk", day="event_day_pk",
    day_join="LEFT JOIN nss.event_day d ON d.event_day_pk = a.event_day_pk", day_date="d.day_date",
)
MEETING_ATTENDANCE = PresenceTable(
    table="governance_meeting_attendance", pk="governance_meeting_attendance_pk", parent="governance_meeting_pk",
    audit_module="governance",
)


def key(sangha_sevi_pk, day_pk=None) -> str:
    return f"{sangha_sevi_pk}|{day_pk or WHOLE}"


def _day_col(t: PresenceTable) -> str:
    return f"a.{t.day}" if t.day else "NULL::uuid"


def rows(cur, t: PresenceTable, where: str, params: list) -> list[dict]:
    """Mark rows (removed ones included when *where* allows), ordered by version: the last row per key is the current one."""
    cur.execute(
        f"""
        SELECT a.{t.pk}, a.sangha_sevi_pk, ss.sangha_sevi_id, NULLIF({_person_name_sql('mp')}, '') AS member_name,
               so.organization_name AS sakha_name, {_day_col(t)}, {t.day_date}, a.is_active, {MARKER_COLUMNS_SQL}
          FROM nss.{t.table} a
          JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = a.sangha_sevi_pk
          JOIN nss.person mp ON mp.person_pk = ss.person_pk
          LEFT JOIN nss.organization so ON so.organization_pk = ss.organization_pk
          {t.day_join}
          {MARKER_JOINS_SQL}
         WHERE {where}
         ORDER BY {VERSION_SQL}, a.{t.pk}
        """,
        params,
    )
    return [
        {"pk": r[0], "key": key(r[1], r[5]), "sangha_sevi_pk": r[1], "sangha_sevi_id": r[2], "member_name": r[3], "sakha_name": r[4],
         "day_pk": r[5], "day_date": r[6], "is_active": r[7], "marked_by_name": r[8], "marked_by_sangha_sevi_id": r[9], "version": r[10]}
        for r in cur.fetchall()
    ]


def current_marks(cur, t: PresenceTable, parent_pk) -> list[dict]:
    return rows(cur, t, f"a.{t.parent} = %s AND a.is_active = TRUE", [str(parent_pk)])


def poll(cur, t: PresenceTable, parent_pk, *, since: datetime | None, if_none_match: str | None) -> dict:
    """The live poll. Returns {"not_modified": True, "etag"} when the client's ETag still matches, else
    {"etag", "server_time", "marked_count", "changed"}."""
    cur.execute("SELECT clock_timestamp()")
    server_time = cur.fetchone()[0]
    cur.execute(
        f"""
        SELECT COUNT(*) FILTER (WHERE a.is_active),
               md5(COALESCE(string_agg(a.{t.pk}::text || '|' || ({VERSION_SQL})::text || '|' || a.is_active::text,
                                       ',' ORDER BY a.{t.pk}), ''))
          FROM nss.{t.table} a WHERE a.{t.parent} = %s
        """,
        (str(parent_pk),),
    )
    marked_count, state_hash = cur.fetchone()
    etag = '"' + hashlib.sha256(f"{marked_count}:{state_hash}".encode()).hexdigest()[:32] + '"'
    if if_none_match and etag in {tag.strip().removeprefix("W/") for tag in if_none_match.split(",")}:
        return {"not_modified": True, "etag": etag}
    where, params = f"a.{t.parent} = %s", [str(parent_pk)]
    if since is not None:
        where += f" AND {VERSION_SQL} > %s - make_interval(secs => %s)"
        params += [as_utc(since), LIVE_OVERLAP_SECONDS]
    return {"etag": etag, "server_time": server_time, "marked_count": marked_count, "changed": rows(cur, t, where, params)}


def save(cur, t: PresenceTable, parent_pk, items: list[dict], *, overwrite_keys, actor_sangha_sevi_pk, label: str) -> list[dict]:
    """
    Save marks. *items*: [{"sangha_sevi_pk", "day_pk" (or None), "present", "expected_version", "has_expected_version"}].
    Raises 409 with ``detail.conflicts`` (each {key, sangha_sevi_pk, <the day column> | day_pk, currently_present, changed_by_name,
    changed_by_sangha_sevi_id, changed_at, requested_present}, JSON-ready) and saves nothing when another member's change is in the way.
    Returns the latest row of every key touched. *label* names the register in the audit summaries.
    """
    members = sorted({str(i["sangha_sevi_pk"]) for i in items})
    cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (f"{t.table}:{parent_pk}",))
    day_col = _day_col(t)
    cur.execute(
        f"""
        SELECT DISTINCT ON (a.sangha_sevi_pk, {day_col})
               a.{t.pk}, a.sangha_sevi_pk, {day_col}, a.is_active, {MARKER_COLUMNS_SQL},
               COALESCE(a.updated_by_sangha_sevi_pk, a.created_by_sangha_sevi_pk)
          FROM nss.{t.table} a {MARKER_JOINS_SQL}
         WHERE a.{t.parent} = %s AND a.sangha_sevi_pk = ANY(%s::uuid[])
         ORDER BY a.sangha_sevi_pk, {day_col}, {VERSION_SQL} DESC
        """,
        (str(parent_pk), members),
    )
    latest = {key(r[1], r[2]): r for r in cur.fetchall()}
    if any(i["has_expected_version"] for i in items):
        confirmed = {str(k) for k in overwrite_keys}
        conflicts = []
        for item in items:
            k = key(item["sangha_sevi_pk"], item["day_pk"])
            row = latest.get(k)
            if row is None or k in confirmed or row[3] == item["present"]:
                continue                                  # nothing on file, confirmed, or already in the requested state
            version, marker_pk = row[6], row[7]
            version_matches = item["expected_version"] is not None and as_utc(item["expected_version"]) == as_utc(version)
            by_someone_else = marker_pk is not None and str(marker_pk) != str(actor_sangha_sevi_pk)
            if version_matches and not by_someone_else:
                continue
            conflicts.append({
                "key": k, "sangha_sevi_pk": str(item["sangha_sevi_pk"]),
                (t.day or "day_pk"): str(item["day_pk"]) if item["day_pk"] else None,
                "currently_present": row[3], "changed_by_name": row[4], "changed_by_sangha_sevi_id": row[5],
                "changed_at": version.isoformat() if version else None, "requested_present": item["present"],
            })
        if conflicts:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail={
                "message": "Some marks were changed by someone else since you last saw them.",
                "conflicts": conflicts,
            })
    touched: set[str] = set()
    for item in items:
        k = key(item["sangha_sevi_pk"], item["day_pk"])
        row = latest.get(k)
        is_present = row is not None and row[3]
        if item["present"] and not is_present:
            cols, vals = [t.parent, "sangha_sevi_pk", "created_by_sangha_sevi_pk"], [str(parent_pk), str(item["sangha_sevi_pk"]), actor_sangha_sevi_pk]
            if t.day:
                cols.append(t.day)
                vals.append(str(item["day_pk"]) if item["day_pk"] else None)
            cur.execute(f"INSERT INTO nss.{t.table} ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))}) RETURNING {t.pk}", vals)
            new_pk = cur.fetchone()[0]
            log_audit(cur, action="CREATE", table_name=t.table, record_pk=str(new_pk), actor_pk=actor_sangha_sevi_pk,
                      module=t.audit_module, summary=f"Marked present at {label}")
        elif not item["present"] and is_present:
            cur.execute(
                f"UPDATE nss.{t.table} SET is_active = FALSE, deleted_at = NOW(), deleted_by_sangha_sevi_pk = %s, "
                f"updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE {t.pk} = %s",
                (actor_sangha_sevi_pk, actor_sangha_sevi_pk, str(row[0])),
            )
            log_audit(cur, action="DELETE", table_name=t.table, record_pk=str(row[0]), actor_pk=actor_sangha_sevi_pk,
                      module=t.audit_module, summary=f"Removed a mark at {label}")
        touched.add(k)
    out: dict[str, dict] = {}
    for r in rows(cur, t, f"a.{t.parent} = %s AND a.sangha_sevi_pk = ANY(%s::uuid[])", [str(parent_pk), members]):
        if r["key"] in touched:                        # ordered by version: the last one per key wins
            out[r["key"]] = r
    return list(out.values())


def items_from(records, *, day_attr: str | None) -> list[dict]:
    """The request items in the shape save() takes (records are Pydantic models with sangha_sevi_pk / present /
    expected_version and, for a register with days, *day_attr*)."""
    return [
        {"sangha_sevi_pk": r.sangha_sevi_pk, "day_pk": getattr(r, day_attr) if day_attr else None, "present": r.present,
         "expected_version": r.expected_version, "has_expected_version": "expected_version" in r.model_fields_set}
        for r in records
    ]


def search_members(cur, term: str, *, extra_where: str = "", extra_params: dict | None = None, limit: int = 20) -> list[dict]:
    """Find a member to mark (a walk-in at an event, someone who came to a General Body meeting): by Sangha Sevi ID, by
    Local Sakha Number, or by name. *extra_where* narrows the candidates (alias ss = sangha_sevi). Exact IDs first."""
    term = term.strip()
    cur.execute(
        f"""
        SELECT ss.sangha_sevi_pk, ss.sangha_sevi_id, NULLIF({_person_name_sql('mp')}, ''), so.organization_name,
               (SELECT msa.local_sakha_erp_id FROM nss.membership_sakha_affiliation msa
                 WHERE msa.sangha_sevi_pk = ss.sangha_sevi_pk AND msa.organization_pk = ss.organization_pk
                   AND msa.effective_to IS NULL ORDER BY msa.effective_from DESC LIMIT 1) AS local_sakha_number
          FROM nss.sangha_sevi ss
          JOIN nss.person mp ON mp.person_pk = ss.person_pk
          LEFT JOIN nss.organization so ON so.organization_pk = ss.organization_pk
         WHERE ss.is_active = TRUE {extra_where}
           AND (UPPER(ss.sangha_sevi_id) = UPPER(%(term)s) OR mp.first_name ILIKE %(prefix)s OR mp.last_name ILIKE %(prefix)s
                OR {_person_name_sql('mp')} ILIKE %(anywhere)s
                OR EXISTS (SELECT 1 FROM nss.membership_sakha_affiliation x
                            WHERE x.sangha_sevi_pk = ss.sangha_sevi_pk AND x.effective_to IS NULL
                              AND UPPER(x.local_sakha_erp_id) = UPPER(%(term)s)))
         ORDER BY (UPPER(ss.sangha_sevi_id) = UPPER(%(term)s)) DESC, LOWER({_person_name_sql('mp')})
         LIMIT %(limit)s
        """,
        {"term": term, "prefix": f"{term}%", "anywhere": f"%{term}%", "limit": limit, **(extra_params or {})},
    )
    return [{"sangha_sevi_pk": r[0], "sangha_sevi_id": r[1], "member_name": r[2], "sakha_name": r[3], "local_sakha_number": r[4]}
            for r in cur.fetchall()]
