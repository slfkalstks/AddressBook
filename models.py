from database import db_session

# 연락처 목록/검색 결과 공통 SELECT 절
_LIST_COLS = (
    "c.contact_id, c.name, c.phone, c.email, c.is_favorite, "
    "g.name AS group_name"
)

# 정렬 키 화이트리스트 (사용자 입력 → 안전한 ORDER BY 절)
_SORT_OPTIONS = {
    "name": "c.name COLLATE NOCASE",
    "recent": "c.created_at DESC, c.contact_id DESC",
    "favorite": "c.is_favorite DESC, c.name COLLATE NOCASE",
    "group": "group_name IS NULL, group_name COLLATE NOCASE, c.name COLLATE NOCASE",
}


def _order_by(sort):
    return _SORT_OPTIONS.get(sort, _SORT_OPTIONS["name"])


# ── Contacts ──────────────────────────────────────────────

def contact_add(name, phone=None, email=None, address=None,
                birthday=None, memo=None, group_id=None):
    with db_session(commit=True) as conn:
        cur = conn.execute(
            "INSERT INTO contacts (name, phone, email, address, birthday, memo, group_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (name, phone or None, email or None, address or None,
             birthday or None, memo or None, group_id or None),
        )
        return cur.lastrowid


def contact_list_all(sort="name"):
    with db_session() as conn:
        return conn.execute(
            f"SELECT {_LIST_COLS} "
            "FROM contacts c LEFT JOIN groups g ON c.group_id = g.group_id "
            f"ORDER BY {_order_by(sort)}"
        ).fetchall()


def contact_count():
    with db_session() as conn:
        return conn.execute("SELECT COUNT(*) FROM contacts").fetchone()[0]


def contact_get(contact_id):
    with db_session() as conn:
        return conn.execute(
            "SELECT c.*, g.name AS group_name "
            "FROM contacts c LEFT JOIN groups g ON c.group_id = g.group_id "
            "WHERE c.contact_id = ?",
            (contact_id,),
        ).fetchone()


# 단일 필드 수정 (메뉴/단발성 수정용) — 컬럼명은 화이트리스트로 검증
_EDITABLE = {"name", "phone", "email", "address", "birthday", "memo", "group_id"}


def contact_update(contact_id, field, value):
    if field not in _EDITABLE:
        raise ValueError(f"수정할 수 없는 항목입니다: {field}")
    with db_session(commit=True) as conn:
        conn.execute(
            f"UPDATE contacts SET {field} = ? WHERE contact_id = ?",
            (value if value not in ("", None) else None, contact_id),
        )


def contact_update_many(contact_id, **fields):
    """여러 필드를 한 번에 수정한다. (GUI 다이얼로그용)"""
    cols = {k: v for k, v in fields.items() if k in _EDITABLE}
    if not cols:
        return
    assignments = ", ".join(f"{k} = ?" for k in cols)
    params = [v if v not in ("", None) else None for v in cols.values()]
    params.append(contact_id)
    with db_session(commit=True) as conn:
        conn.execute(
            f"UPDATE contacts SET {assignments} WHERE contact_id = ?", params
        )


def contact_delete(contact_id):
    with db_session(commit=True) as conn:
        conn.execute("DELETE FROM contacts WHERE contact_id = ?", (contact_id,))


# ── Phone Numbers ─────────────────────────────────────────

def phone_add(contact_id, label, number):
    with db_session(commit=True) as conn:
        conn.execute(
            "INSERT INTO phone_numbers (contact_id, label, number) VALUES (?, ?, ?)",
            (contact_id, label, number),
        )


def phone_list(contact_id):
    with db_session() as conn:
        return conn.execute(
            "SELECT phone_id, label, number FROM phone_numbers "
            "WHERE contact_id = ? ORDER BY phone_id",
            (contact_id,),
        ).fetchall()


def phone_delete(phone_id):
    with db_session(commit=True) as conn:
        conn.execute("DELETE FROM phone_numbers WHERE phone_id = ?", (phone_id,))


def phone_replace(contact_id, items):
    """연락처의 추가 전화번호를 items 로 통째로 교체한다.

    items 는 (label, number) 튜플 리스트. 하나의 트랜잭션으로 기존
    행을 모두 지우고 새로 넣는다. (GUI 다이얼로그 일괄 저장용)
    """
    with db_session(commit=True) as conn:
        conn.execute("DELETE FROM phone_numbers WHERE contact_id = ?", (contact_id,))
        for label, number in items:
            if not number:
                continue
            conn.execute(
                "INSERT INTO phone_numbers (contact_id, label, number) VALUES (?, ?, ?)",
                (contact_id, label or "mobile", number),
            )


# ── Groups ────────────────────────────────────────────────

def group_add(name, description=None):
    """그룹을 추가한다. 이름이 중복되면 False 를 반환한다."""
    import sqlite3
    try:
        with db_session(commit=True) as conn:
            conn.execute(
                "INSERT INTO groups (name, description) VALUES (?, ?)",
                (name, description or None),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def group_list():
    with db_session() as conn:
        return conn.execute(
            "SELECT g.group_id, g.name, g.description, "
            "       COUNT(c.contact_id) AS member_count "
            "FROM groups g LEFT JOIN contacts c ON g.group_id = c.group_id "
            "GROUP BY g.group_id ORDER BY g.name COLLATE NOCASE"
        ).fetchall()


def group_get(group_id):
    with db_session() as conn:
        return conn.execute(
            "SELECT * FROM groups WHERE group_id = ?", (group_id,)
        ).fetchone()


def group_update(group_id, name, description):
    """그룹명/설명을 수정한다. 이름 중복이면 False 를 반환한다."""
    import sqlite3
    try:
        with db_session(commit=True) as conn:
            conn.execute(
                "UPDATE groups SET name = ?, description = ? WHERE group_id = ?",
                (name, description or None, group_id),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def group_members(group_id, sort="name"):
    with db_session() as conn:
        return conn.execute(
            f"SELECT {_LIST_COLS} "
            "FROM contacts c LEFT JOIN groups g ON c.group_id = g.group_id "
            f"WHERE c.group_id = ? ORDER BY {_order_by(sort)}",
            (group_id,),
        ).fetchall()


def group_delete(group_id):
    with db_session(commit=True) as conn:
        conn.execute("DELETE FROM groups WHERE group_id = ?", (group_id,))


# ── Favorites ────────────────────────────────────────────

def favorites_list(sort="name"):
    with db_session() as conn:
        return conn.execute(
            f"SELECT {_LIST_COLS} "
            "FROM contacts c LEFT JOIN groups g ON c.group_id = g.group_id "
            f"WHERE c.is_favorite = 1 ORDER BY {_order_by(sort)}"
        ).fetchall()


def favorites_toggle(contact_id):
    with db_session(commit=True) as conn:
        conn.execute(
            "UPDATE contacts SET is_favorite = CASE WHEN is_favorite=1 THEN 0 ELSE 1 END "
            "WHERE contact_id = ?",
            (contact_id,),
        )


# ── Search ───────────────────────────────────────────────

def search_by_name(keyword, sort="name"):
    with db_session() as conn:
        return conn.execute(
            f"SELECT {_LIST_COLS} "
            "FROM contacts c LEFT JOIN groups g ON c.group_id = g.group_id "
            f"WHERE c.name LIKE ? ORDER BY {_order_by(sort)}",
            (f"%{keyword}%",),
        ).fetchall()


def search_by_phone(keyword, sort="name"):
    like = f"%{keyword}%"
    with db_session() as conn:
        return conn.execute(
            "SELECT DISTINCT c.contact_id, c.name, c.phone, c.email, "
            "       c.is_favorite, g.name AS group_name "
            "FROM contacts c "
            "LEFT JOIN phone_numbers p ON c.contact_id = p.contact_id "
            "LEFT JOIN groups g ON c.group_id = g.group_id "
            f"WHERE c.phone LIKE ? OR p.number LIKE ? ORDER BY {_order_by(sort)}",
            (like, like),
        ).fetchall()


def search_global(keyword, sort="name"):
    """이름·전화·이메일·메모·주소를 한 번에 검색한다."""
    like = f"%{keyword}%"
    with db_session() as conn:
        return conn.execute(
            "SELECT DISTINCT c.contact_id, c.name, c.phone, c.email, "
            "       c.is_favorite, g.name AS group_name "
            "FROM contacts c "
            "LEFT JOIN phone_numbers p ON c.contact_id = p.contact_id "
            "LEFT JOIN groups g ON c.group_id = g.group_id "
            "WHERE c.name LIKE ? OR c.phone LIKE ? OR p.number LIKE ? "
            "   OR c.email LIKE ? OR c.memo LIKE ? OR c.address LIKE ? "
            f"ORDER BY {_order_by(sort)}",
            (like, like, like, like, like, like),
        ).fetchall()


def search_by_birthday_month(month):
    with db_session() as conn:
        return conn.execute(
            "SELECT c.contact_id, c.name, c.phone, c.birthday, "
            "       c.is_favorite, g.name AS group_name "
            "FROM contacts c LEFT JOIN groups g ON c.group_id = g.group_id "
            "WHERE c.birthday IS NOT NULL AND strftime('%m', c.birthday) = ? "
            "ORDER BY strftime('%d', c.birthday)",
            (f"{int(month):02d}",),
        ).fetchall()


def search_by_group_name(keyword, sort="name"):
    with db_session() as conn:
        return conn.execute(
            f"SELECT {_LIST_COLS} "
            "FROM contacts c JOIN groups g ON c.group_id = g.group_id "
            f"WHERE g.name LIKE ? ORDER BY {_order_by(sort)}",
            (f"%{keyword}%",),
        ).fetchall()


# ── Statistics ───────────────────────────────────────────

def stats_summary():
    """전체 통계 요약을 dict 로 반환한다."""
    with db_session() as conn:
        total = conn.execute("SELECT COUNT(*) FROM contacts").fetchone()[0]
        groups = conn.execute("SELECT COUNT(*) FROM groups").fetchone()[0]
        favorites = conn.execute(
            "SELECT COUNT(*) FROM contacts WHERE is_favorite = 1"
        ).fetchone()[0]
        with_phone = conn.execute(
            "SELECT COUNT(*) FROM contacts WHERE phone IS NOT NULL"
        ).fetchone()[0]
        with_email = conn.execute(
            "SELECT COUNT(*) FROM contacts WHERE email IS NOT NULL"
        ).fetchone()[0]
        with_birthday = conn.execute(
            "SELECT COUNT(*) FROM contacts WHERE birthday IS NOT NULL"
        ).fetchone()[0]
        ungrouped = conn.execute(
            "SELECT COUNT(*) FROM contacts WHERE group_id IS NULL"
        ).fetchone()[0]
        per_group = conn.execute(
            "SELECT g.name, COUNT(c.contact_id) AS cnt "
            "FROM groups g LEFT JOIN contacts c ON g.group_id = c.group_id "
            "GROUP BY g.group_id ORDER BY cnt DESC, g.name COLLATE NOCASE"
        ).fetchall()
    return {
        "total": total,
        "groups": groups,
        "favorites": favorites,
        "with_phone": with_phone,
        "with_email": with_email,
        "with_birthday": with_birthday,
        "ungrouped": ungrouped,
        "per_group": per_group,
    }


# ── CSV Import / Export ──────────────────────────────────

# CSV 컬럼 순서 (가져오기/내보내기 공통)
CSV_FIELDS = ["name", "phone", "email", "address", "birthday", "memo", "group_name"]


def export_rows():
    """내보내기용 전체 연락처 (그룹명 포함) 를 반환한다."""
    with db_session() as conn:
        return conn.execute(
            "SELECT c.name, c.phone, c.email, c.address, c.birthday, c.memo, "
            "       g.name AS group_name "
            "FROM contacts c LEFT JOIN groups g ON c.group_id = c.group_id "
            "ORDER BY c.name COLLATE NOCASE"
        ).fetchall()


def _group_id_by_name(conn, name):
    if not name:
        return None
    row = conn.execute(
        "SELECT group_id FROM groups WHERE name = ?", (name,)
    ).fetchone()
    if row:
        return row[0]
    cur = conn.execute("INSERT INTO groups (name) VALUES (?)", (name,))
    return cur.lastrowid


def import_records(records):
    """dict 리스트를 일괄 등록한다. (그룹은 없으면 자동 생성)

    하나의 트랜잭션으로 처리하며, 추가된 연락처 수를 반환한다.
    """
    added = 0
    with db_session(commit=True) as conn:
        for rec in records:
            name = (rec.get("name") or "").strip()
            if not name:
                continue
            gid = _group_id_by_name(conn, (rec.get("group_name") or "").strip())
            conn.execute(
                "INSERT INTO contacts (name, phone, email, address, birthday, memo, group_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    name,
                    (rec.get("phone") or "").strip() or None,
                    (rec.get("email") or "").strip() or None,
                    (rec.get("address") or "").strip() or None,
                    (rec.get("birthday") or "").strip() or None,
                    (rec.get("memo") or "").strip() or None,
                    gid,
                ),
            )
            added += 1
    return added
