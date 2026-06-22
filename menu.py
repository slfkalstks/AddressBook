import csv
import os

import models
from utils import (
    QuitSignal, safe_input, print_header, print_divider, press_enter,
    format_contact, ljust_display,
    validate_phone, validate_email, validate_date, format_phone,
)

PAGE_SIZE = 20

# 정렬 옵션 (메뉴 표시용 ↔ models 키)
_SORT_LABELS = {
    "1": ("name", "이름순"),
    "2": ("recent", "최근 등록순"),
    "3": ("favorite", "즐겨찾기 우선"),
    "4": ("group", "그룹순"),
}


# ── 공통 헬퍼 ────────────────────────────────────────────

def _pick_contact(prompt="연락처 ID: "):
    val = safe_input(f"  {prompt}").strip()
    try:
        cid = int(val)
        return cid if cid > 0 else None
    except ValueError:
        return None


def _pick_sort(default="name"):
    print("\n  정렬: 1.이름순  2.최근순  3.즐겨찾기  4.그룹순  (Enter=이름순)")
    choice = safe_input("  정렬 선택: ").strip()
    return _SORT_LABELS.get(choice, (default, ""))[0]


def _paginate(rows):
    """연락처 목록을 페이지 단위로 출력한다."""
    total = len(rows)
    for start in range(0, total, PAGE_SIZE):
        chunk = rows[start:start + PAGE_SIZE]
        for r in chunk:
            print(format_contact(r))
        shown = min(start + PAGE_SIZE, total)
        if shown < total:
            print_divider()
            nxt = safe_input(
                f"  {shown}/{total} — 다음 페이지(Enter) / 중단(q): "
            ).strip().lower()
            if nxt == "q":
                break


def _show_contact_list(rows, title="연락처 목록"):
    if not rows:
        print("  등록된 연락처가 없습니다.")
        return
    h_name = ljust_display("이름", 12)
    h_phone = ljust_display("전화번호", 16)
    print(f"\n    {'ID':>4}  {h_name} {h_phone} 그룹")
    print_divider()
    _paginate(rows)
    print_divider()
    print(f"  총 {len(rows)}건")


def _pick_group():
    groups = models.group_list()
    if not groups:
        print("  등록된 그룹이 없습니다.")
        return None
    print("\n  그룹 목록:")
    for g in groups:
        print(f"    [{g['group_id']}] {g['name']} ({g['member_count']}명)")
    try:
        gid = int(safe_input("  그룹 ID (없으면 0): ").strip())
        return gid if gid != 0 else None
    except ValueError:
        return None


def _ask_field(prompt, validator=None, error="형식이 올바르지 않습니다."):
    """검증을 통과할 때까지(또는 빈 입력) 받는다. 빈칸 허용."""
    while True:
        val = safe_input(prompt).strip()
        if not val or validator is None or validator(val):
            return val
        print(f"  {error} (다시 입력하거나 Enter로 건너뛰기)")


# ── 메뉴 1: 연락처 관리 ───────────────────────────────────

def menu_contacts():
    while True:
        print_header("연락처 관리")
        print("  1. 연락처 추가")
        print("  2. 전체 목록 보기")
        print("  3. 상세 정보 보기")
        print("  4. 연락처 수정")
        print("  5. 전화번호 추가")
        print("  6. 전화번호 삭제")
        print("  7. 연락처 삭제")
        print("  0. 뒤로")
        print_divider()
        choice = safe_input("  선택: ").strip()

        if choice == "1":
            _contact_add()
        elif choice == "2":
            _contact_list()
        elif choice == "3":
            _contact_detail()
        elif choice == "4":
            _contact_edit()
        elif choice == "5":
            _phone_add()
        elif choice == "6":
            _phone_delete()
        elif choice == "7":
            _contact_delete()
        elif choice == "0":
            break
        else:
            print("  잘못된 입력입니다.")
            press_enter()


def _contact_add():
    print_header("연락처 추가")
    name = safe_input("  이름 (필수): ").strip()
    if not name:
        print("  이름은 필수입니다.")
        press_enter()
        return

    phone = _ask_field("  전화번호: ", validate_phone, "전화번호 형식이 올바르지 않습니다.")
    email = _ask_field("  이메일: ", validate_email, "이메일 형식이 올바르지 않습니다.")
    address = safe_input("  주소: ").strip()
    birthday = _ask_field("  생일 (YYYY-MM-DD): ", validate_date,
                          "날짜는 YYYY-MM-DD 형식이어야 합니다.")
    memo = safe_input("  메모: ").strip()
    group_id = _pick_group()

    cid = models.contact_add(name, format_phone(phone), email, address,
                             birthday, memo, group_id)
    print(f"\n  연락처가 추가되었습니다. (ID: {cid})")
    press_enter()


def _contact_list():
    print_header("전체 연락처 목록")
    sort = _pick_sort()
    print_header("전체 연락처 목록")
    rows = models.contact_list_all(sort=sort)
    _show_contact_list(rows)
    press_enter()


def _contact_detail():
    print_header("연락처 상세 보기")
    cid = _pick_contact()
    if not cid:
        return
    row = models.contact_get(cid)
    if not row:
        print("  해당 연락처를 찾을 수 없습니다.")
        press_enter()
        return

    print_divider()
    print(f"  이름     : {row['name']}")
    print(f"  그룹     : {row['group_name'] or '-'}")
    print(f"  전화번호 : {row['phone'] or '-'}")
    print(f"  이메일   : {row['email'] or '-'}")
    print(f"  주소     : {row['address'] or '-'}")
    print(f"  생일     : {row['birthday'] or '-'}")
    print(f"  메모     : {row['memo'] or '-'}")
    print(f"  즐겨찾기 : {'★' if row['is_favorite'] else '-'}")
    print(f"  등록일   : {row['created_at']}")

    phones = models.phone_list(cid)
    if phones:
        print(f"\n  추가 전화번호:")
        for p in phones:
            print(f"    [{p['phone_id']:3d}] ({p['label']}) {p['number']}")
    press_enter()


def _contact_edit():
    print_header("연락처 수정")
    cid = _pick_contact()
    if not cid:
        return
    row = models.contact_get(cid)
    if not row:
        print("  해당 연락처를 찾을 수 없습니다.")
        press_enter()
        return

    print(f"\n  수정할 항목을 선택하세요. (현재: {row['name']})")
    print("  1. 이름      2. 전화번호   3. 이메일")
    print("  4. 주소      5. 생일       6. 메모")
    print("  7. 그룹      0. 취소")
    print_divider()
    fc = safe_input("  선택: ").strip()

    if fc == "1":
        value = safe_input("  새 이름: ").strip()
        if not value:
            print("  이름은 비울 수 없습니다.")
            press_enter()
            return
        models.contact_update(cid, "name", value)
    elif fc == "2":
        value = _ask_field("  새 전화번호: ", validate_phone,
                           "전화번호 형식이 올바르지 않습니다.")
        models.contact_update(cid, "phone", format_phone(value))
    elif fc == "3":
        value = _ask_field("  새 이메일: ", validate_email,
                           "이메일 형식이 올바르지 않습니다.")
        models.contact_update(cid, "email", value)
    elif fc == "4":
        value = safe_input("  새 주소: ").strip()
        models.contact_update(cid, "address", value)
    elif fc == "5":
        value = _ask_field("  새 생일 (YYYY-MM-DD): ", validate_date,
                           "날짜는 YYYY-MM-DD 형식이어야 합니다.")
        models.contact_update(cid, "birthday", value)
    elif fc == "6":
        value = safe_input("  새 메모: ").strip()
        models.contact_update(cid, "memo", value)
    elif fc == "7":
        group_id = _pick_group()
        models.contact_update(cid, "group_id", group_id)
    elif fc == "0":
        return
    else:
        print("  잘못된 입력입니다.")
        press_enter()
        return

    print("  수정되었습니다.")
    press_enter()


def _phone_add():
    print_header("전화번호 추가")
    cid = _pick_contact()
    if not cid:
        return
    row = models.contact_get(cid)
    if not row:
        print("  해당 연락처를 찾을 수 없습니다.")
        press_enter()
        return

    print(f"  연락처: {row['name']}")
    label = safe_input("  레이블 (mobile/home/work): ").strip() or "mobile"
    number = safe_input("  전화번호: ").strip()
    if not number:
        print("  전화번호를 입력해주세요.")
        press_enter()
        return
    if not validate_phone(number):
        print("  전화번호 형식이 올바르지 않습니다.")
        press_enter()
        return

    models.phone_add(cid, label, format_phone(number))
    print("  전화번호가 추가되었습니다.")
    press_enter()


def _phone_delete():
    print_header("전화번호 삭제")
    cid = _pick_contact()
    if not cid:
        return
    phones = models.phone_list(cid)
    if not phones:
        print("  등록된 추가 전화번호가 없습니다.")
        press_enter()
        return
    for p in phones:
        print(f"    [{p['phone_id']}] ({p['label']}) {p['number']}")
    try:
        pid = int(safe_input("  삭제할 전화번호 ID: ").strip())
    except ValueError:
        return
    models.phone_delete(pid)
    print("  삭제되었습니다.")
    press_enter()


def _contact_delete():
    print_header("연락처 삭제")
    cid = _pick_contact()
    if not cid:
        return
    row = models.contact_get(cid)
    if not row:
        print("  해당 연락처를 찾을 수 없습니다.")
        press_enter()
        return

    confirm = safe_input(
        f"  '{row['name']}'을(를) 삭제하시겠습니까? (y/N): "
    ).strip().lower()
    if confirm == "y":
        models.contact_delete(cid)
        print("  연락처가 삭제되었습니다.")
    else:
        print("  취소되었습니다.")
    press_enter()


# ── 메뉴 2: 그룹 관리 ────────────────────────────────────

def menu_groups():
    while True:
        print_header("그룹 관리")
        print("  1. 그룹 목록 보기")
        print("  2. 그룹 추가")
        print("  3. 그룹 수정")
        print("  4. 그룹 멤버 보기")
        print("  5. 연락처 그룹 이동")
        print("  6. 그룹 삭제")
        print("  0. 뒤로")
        print_divider()
        choice = safe_input("  선택: ").strip()

        if choice == "1":
            _group_list()
        elif choice == "2":
            _group_add()
        elif choice == "3":
            _group_edit()
        elif choice == "4":
            _group_members()
        elif choice == "5":
            _group_move_contact()
        elif choice == "6":
            _group_delete()
        elif choice == "0":
            break
        else:
            print("  잘못된 입력입니다.")
            press_enter()


def _group_list():
    print_header("그룹 목록")
    rows = models.group_list()
    if not rows:
        print("  등록된 그룹이 없습니다.")
        press_enter()
        return
    print(f"\n   {'ID':>3}  {ljust_display('그룹명', 16)} {'멤버':>5}  설명")
    print_divider()
    for g in rows:
        desc = g["description"] or ""
        name_col = ljust_display(g["name"], 16)
        print(f"  [{g['group_id']:3d}] {name_col} {g['member_count']:>4}명  {desc}")
    press_enter()


def _group_add():
    print_header("그룹 추가")
    name = safe_input("  그룹명 (필수): ").strip()
    if not name:
        print("  그룹명은 필수입니다.")
        press_enter()
        return
    desc = safe_input("  설명: ").strip()
    if models.group_add(name, desc):
        print(f"  그룹 '{name}'이(가) 추가되었습니다.")
    else:
        print("  이미 존재하는 그룹명입니다.")
    press_enter()


def _group_edit():
    print_header("그룹 수정")
    rows = models.group_list()
    if not rows:
        print("  등록된 그룹이 없습니다.")
        press_enter()
        return
    for g in rows:
        print(f"    [{g['group_id']}] {g['name']}")
    try:
        gid = int(safe_input("\n  수정할 그룹 ID: ").strip())
    except ValueError:
        return
    g = models.group_get(gid)
    if not g:
        print("  존재하지 않는 그룹입니다.")
        press_enter()
        return
    name = safe_input(f"  새 그룹명 (Enter=유지: {g['name']}): ").strip() or g["name"]
    desc = safe_input(f"  새 설명 (Enter=유지): ").strip()
    desc = desc if desc else g["description"]
    if models.group_update(gid, name, desc):
        print("  수정되었습니다.")
    else:
        print("  이미 존재하는 그룹명입니다.")
    press_enter()


def _group_members():
    print_header("그룹 멤버 보기")
    rows = models.group_list()
    if not rows:
        print("  등록된 그룹이 없습니다.")
        press_enter()
        return
    for g in rows:
        print(f"    [{g['group_id']}] {g['name']}")
    try:
        gid = int(safe_input("\n  그룹 ID: ").strip())
    except ValueError:
        return

    g = models.group_get(gid)
    if not g:
        print("  존재하지 않는 그룹입니다.")
        press_enter()
        return

    members = models.group_members(gid)
    print_header(f"그룹: {g['name']}")
    _show_contact_list(members)
    press_enter()


def _group_move_contact():
    print_header("연락처 그룹 이동")
    cid = _pick_contact()
    if not cid:
        return
    row = models.contact_get(cid)
    if not row:
        print("  해당 연락처를 찾을 수 없습니다.")
        press_enter()
        return
    print(f"  연락처: {row['name']}  (현재 그룹: {row['group_name'] or '없음'})")
    group_id = _pick_group()
    models.contact_update(cid, "group_id", group_id)
    print("  그룹이 변경되었습니다.")
    press_enter()


def _group_delete():
    print_header("그룹 삭제")
    rows = models.group_list()
    if not rows:
        print("  등록된 그룹이 없습니다.")
        press_enter()
        return
    for g in rows:
        print(f"    [{g['group_id']}] {g['name']} ({g['member_count']}명)")
    try:
        gid = int(safe_input("\n  삭제할 그룹 ID: ").strip())
    except ValueError:
        return

    g = models.group_get(gid)
    if not g:
        print("  존재하지 않는 그룹입니다.")
        press_enter()
        return

    confirm = safe_input(
        f"  '{g['name']}' 그룹을 삭제하시겠습니까? (연락처는 유지됩니다) (y/N): "
    ).strip().lower()
    if confirm == "y":
        models.group_delete(gid)
        print("  그룹이 삭제되었습니다.")
    else:
        print("  취소되었습니다.")
    press_enter()


# ── 메뉴 3: 즐겨찾기 ──────────────────────────────────────

def menu_favorites():
    while True:
        print_header("즐겨찾기")
        print("  1. 즐겨찾기 목록")
        print("  2. 즐겨찾기 추가/제거 (토글)")
        print("  0. 뒤로")
        print_divider()
        choice = safe_input("  선택: ").strip()

        if choice == "1":
            print_header("즐겨찾기 목록")
            rows = models.favorites_list()
            _show_contact_list(rows)
            press_enter()
        elif choice == "2":
            print_header("즐겨찾기 토글")
            cid = _pick_contact()
            if not cid:
                continue
            row = models.contact_get(cid)
            if not row:
                print("  해당 연락처를 찾을 수 없습니다.")
            else:
                models.favorites_toggle(cid)
                state = "추가" if not row["is_favorite"] else "제거"
                print(f"  '{row['name']}' 즐겨찾기 {state}됨.")
            press_enter()
        elif choice == "0":
            break
        else:
            print("  잘못된 입력입니다.")
            press_enter()


# ── 메뉴 4: 검색 ─────────────────────────────────────────

def menu_search():
    while True:
        print_header("검색")
        print("  1. 통합 검색 (이름·전화·이메일·메모·주소)")
        print("  2. 이름으로 검색")
        print("  3. 전화번호로 검색")
        print("  4. 생일 월로 검색")
        print("  5. 그룹으로 검색")
        print("  0. 뒤로")
        print_divider()
        choice = safe_input("  선택: ").strip()

        if choice == "1":
            kw = safe_input("  검색어: ").strip()
            rows = models.search_global(kw)
            print_header(f"통합 검색 결과 ('{kw}')")
            _show_contact_list(rows)
            press_enter()
        elif choice == "2":
            kw = safe_input("  이름 검색어: ").strip()
            rows = models.search_by_name(kw)
            print_header(f"검색 결과 (이름: '{kw}')")
            _show_contact_list(rows)
            press_enter()
        elif choice == "3":
            kw = safe_input("  전화번호 검색어: ").strip()
            rows = models.search_by_phone(kw)
            print_header(f"검색 결과 (전화번호: '{kw}')")
            _show_contact_list(rows)
            press_enter()
        elif choice == "4":
            month = safe_input("  월 (1~12): ").strip()
            try:
                m = int(month)
                if not 1 <= m <= 12:
                    raise ValueError
            except ValueError:
                print("  올바른 월을 입력하세요.")
                press_enter()
                continue
            rows = models.search_by_birthday_month(m)
            print_header(f"{m}월 생일 연락처")
            if not rows:
                print("  해당 월에 생일인 연락처가 없습니다.")
            else:
                print(f"\n  {ljust_display('이름', 12)} {ljust_display('전화번호', 16)} 생일")
                print_divider()
                for r in rows:
                    print(f"  {ljust_display(r['name'], 12)} "
                          f"{ljust_display(r['phone'] or '-', 16)} {r['birthday']}")
            press_enter()
        elif choice == "5":
            kw = safe_input("  그룹명 검색어: ").strip()
            rows = models.search_by_group_name(kw)
            print_header(f"검색 결과 (그룹: '{kw}')")
            _show_contact_list(rows)
            press_enter()
        elif choice == "0":
            break
        else:
            print("  잘못된 입력입니다.")
            press_enter()


# ── 메뉴 5: 통계 ─────────────────────────────────────────

def menu_stats():
    print_header("통계")
    s = models.stats_summary()
    print(f"  전체 연락처 : {s['total']}명")
    print(f"  그룹 수     : {s['groups']}개")
    print(f"  즐겨찾기    : {s['favorites']}명")
    print(f"  미분류      : {s['ungrouped']}명")
    print_divider()
    print(f"  전화번호 보유 : {s['with_phone']}명")
    print(f"  이메일 보유   : {s['with_email']}명")
    print(f"  생일 등록     : {s['with_birthday']}명")

    if s["per_group"]:
        print_divider()
        print("  그룹별 인원:")
        maxc = max((g["cnt"] for g in s["per_group"]), default=0) or 1
        for g in s["per_group"]:
            bar = "█" * int(g["cnt"] / maxc * 20)
            print(f"    {ljust_display(g['name'], 14)} {g['cnt']:>3}명  {bar}")
    press_enter()


# ── 메뉴 6: 가져오기 / 내보내기 ──────────────────────────

def menu_io():
    while True:
        print_header("가져오기 / 내보내기 (CSV)")
        print("  1. CSV로 내보내기")
        print("  2. CSV에서 가져오기")
        print("  0. 뒤로")
        print_divider()
        choice = safe_input("  선택: ").strip()

        if choice == "1":
            _export_csv()
        elif choice == "2":
            _import_csv()
        elif choice == "0":
            break
        else:
            print("  잘못된 입력입니다.")
            press_enter()


def _export_csv():
    print_header("CSV 내보내기")
    default = "contacts_export.csv"
    path = safe_input(f"  저장 경로 (Enter={default}): ").strip() or default
    rows = models.export_rows()
    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(models.CSV_FIELDS)
            for r in rows:
                writer.writerow([r[c] if r[c] is not None else "" for c in models.CSV_FIELDS])
        print(f"  {len(rows)}건을 '{os.path.abspath(path)}'에 저장했습니다.")
    except OSError as e:
        print(f"  파일을 저장할 수 없습니다: {e}")
    press_enter()


def _import_csv():
    print_header("CSV 가져오기")
    path = safe_input("  CSV 파일 경로: ").strip()
    if not path or not os.path.exists(path):
        print("  파일을 찾을 수 없습니다.")
        press_enter()
        return
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            records = list(reader)
    except (OSError, csv.Error) as e:
        print(f"  파일을 읽을 수 없습니다: {e}")
        press_enter()
        return

    if not records:
        print("  가져올 데이터가 없습니다.")
        press_enter()
        return

    added = models.import_records(records)
    print(f"  {added}건을 가져왔습니다.")
    press_enter()


# ── 메인 메뉴 ─────────────────────────────────────────────

def run_main_menu():
    try:
        while True:
            print_header("주소록 관리 프로그램")
            print("  1. 연락처 관리")
            print("  2. 그룹 관리")
            print("  3. 즐겨찾기")
            print("  4. 검색")
            print("  5. 통계")
            print("  6. 가져오기/내보내기")
            print("  0. 종료")
            print_divider()
            choice = safe_input("  선택: ").strip()

            if choice == "1":
                menu_contacts()
            elif choice == "2":
                menu_groups()
            elif choice == "3":
                menu_favorites()
            elif choice == "4":
                menu_search()
            elif choice == "5":
                menu_stats()
            elif choice == "6":
                menu_io()
            elif choice == "0":
                break
            else:
                print("  잘못된 입력입니다.")
                press_enter()
    except QuitSignal:
        pass
    print("\n  프로그램을 종료합니다.\n")
