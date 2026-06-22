# 주소록 GUI 설계 (tkinter)

**날짜:** 2026-05-26
**기반:** 기존 CLI 버전 (database.py, models.py)

---

## 배경

기존 CLI 주소록(menu.py 기반)을 tkinter GUI로 전환한다. DB/모델 레이어는 그대로 유지하고, 표현 레이어만 교체한다.

---

## 설계 결정

| 항목 | 결정 | 이유 |
|------|------|------|
| 레이아웃 | 사이드 필터 + 테이블 | 그룹 필터와 목록을 동시에 볼 수 있음 |
| 상세 표시 | 인라인 확장 (아코디언) | 창 전환 없이 자연스러운 흐름 |
| 색상 테마 | 클린 블루 (#2563eb) | 깔끔하고 전문적인 느낌 |
| GUI 라이브러리 | tkinter (내장) | 별도 설치 불필요 |

---

## 화면 레이아웃

```
┌─────────────────────────────────────────────────┐
│  📒 주소록 관리                    (파란 타이틀)  │
├──────────┬──────────────────────────────────────┤
│  그룹    │  [🔍 검색창............] [+ 연락처 추가] │
│ ──────── │ ──────────────────────────────────── │
│  전체  ◀ │  ★   이름        전화번호      그룹    │
│  친구    │ ──────────────────────────────────── │
│  가족    │  ★   홍길동   010-1234-5678   친구    │
│          │  └─ 전화: 010-1234-5678  그룹: 친구   │
│ ──────── │     [수정]  [삭제]  [★ 즐겨찾기]      │
│  ★즐겨  │      김철수   010-9999-0000   가족    │
│          │      Alice    010-5555-1234   -       │
│ [그룹추가]│                                      │
└──────────┴──────────────────────────────────────┘
```

---

## 파일 구조

```
AddressBook/
├── database.py     # 변경 없음 — DB 연결 및 테이블 초기화
├── models.py       # 변경 없음 — 모든 SQL 쿼리 함수
├── app.py          # 신규 — tkinter GUI 앱 전체
├── main.py         # 수정 — GUI 실행으로 교체
├── utils.py        # 축소 — format_phone, validate_phone만 유지
└── menu.py         # 삭제 예정 (CLI 대체됨)
```

---

## 컴포넌트 상세

### `app.py` — `AddressBookApp(tk.Tk)`

#### 색상 상수
```python
BLUE       = "#2563eb"
BLUE_LIGHT = "#dbeafe"
BLUE_DARK  = "#1e40af"
BLUE_MID   = "#93c5fd"
BG         = "#f8faff"
SIDEBAR_BG = "#eff6ff"
WHITE      = "#ffffff"
GRAY       = "#6b7280"
RED        = "#ef4444"
STAR_COLOR = "#f59e0b"
```

#### 상태 변수
- `self._selected_cid` — 현재 선택된 연락처 ID (None이면 상세 패널 숨김)
- `self._active_filter` — `"all"` | `"fav"` | `int(group_id)`
- `self._search_var` — `tk.StringVar`, 검색창과 바인딩

#### 메서드 목록

| 메서드 | 역할 |
|--------|------|
| `__init__` | 창 설정, 레이아웃 초기화, DB 초기화 |
| `_build_sidebar()` | 왼쪽 사이드바 프레임 구성 |
| `_build_contact_panel()` | 오른쪽 패널 (검색바 + Treeview + 상세) |
| `_refresh_contacts()` | 현재 필터·검색어로 Treeview 갱신 |
| `_refresh_groups()` | 사이드바 그룹 목록 갱신 |
| `_on_row_select(event)` | 행 선택 시 상세 패널 토글 |
| `_show_detail(contact_id)` | 상세 패널에 데이터 채우고 표시 |
| `_hide_detail()` | 상세 패널 숨김 |
| `_open_add_dialog()` | 연락처 추가 Toplevel |
| `_open_edit_dialog(contact_id)` | 연락처 수정 Toplevel (기존 값 채워짐) |
| `_confirm_delete(contact_id)` | messagebox 확인 후 삭제 |
| `_toggle_favorite(contact_id)` | is_favorite 토글 후 갱신 |
| `_set_filter(filter_val)` | 사이드바 선택 변경 + 목록 갱신 |
| `_open_add_group_dialog()` | 그룹 추가 Toplevel |

#### Treeview 컬럼
| 컬럼 ID | 헤더 | 너비 | 비고 |
|---------|------|------|------|
| `fav`   | ★    | 30   | "★" 또는 "" |
| `name`  | 이름  | 120  | |
| `phone` | 전화번호 | 140 | format_phone 적용된 값 |
| `group` | 그룹  | 80   | group_name (없으면 "-") |
| `cid`   | (숨김) | 0   | contact_id 저장용 |

#### 상세 패널 구성 (Treeview 바로 아래 Frame)
- 파란 왼쪽 보더(3px) + 연한 파란 배경
- 라벨: 전화번호, 그룹, 메모
- 버튼: [수정], [삭제], [★ 즐겨찾기 추가/제거]

#### 추가/수정 다이얼로그 (`tk.Toplevel`)
- 필드: 이름(필수), 전화번호, 메모, 그룹(Combobox)
- [저장] 클릭 시 `_refresh_contacts()` + `_refresh_groups()` 호출

---

## 데이터 흐름

```
사용자 액션
    │
    ▼
app.py (이벤트 핸들러)
    │  models.py 함수 호출
    ▼
models.py (SQL 실행)
    │  결과 Row 객체 반환
    ▼
app.py (_refresh_contacts 등으로 UI 갱신)
    │  Treeview.delete/insert
    ▼
화면 갱신
```

---

## 검증 방법

```bash
python main.py
```

체크리스트:
- [ ] 그룹 사이드바 클릭 → 테이블 필터 적용
- [ ] 검색창 입력 → 실시간 이름·전화번호 필터
- [ ] 연락처 추가 → 테이블에 즉시 반영
- [ ] 행 클릭 → 상세 패널 확장, 재클릭 → 닫힘
- [ ] [수정] → 기존 값 채워진 다이얼로그
- [ ] [삭제] → 확인 후 목록 갱신
- [ ] [★] → 즐겨찾기 토글, 사이드바 즐겨찾기 필터 반영
- [ ] 그룹 추가 → 사이드바 즉시 갱신
