# 10-pjt · Django 비동기 요청과 응답

SSAFY 16기 관통 프로젝트(2인 페어, 본인 역할: 필수 기능 F1001~F1004와 문서, 팀원: AI 도서 추천 F1005)를 SSAFY GitLab에서 옮겨 왔습니다. (2026.11)

AI 기반 도서 분석과 창작 지원 통합 솔루션 서비스 **ThRead**의 10회차 프로젝트입니다.
제공된 Django 프로젝트에 **AJAX(Axios) + JSON**을 적용해, 새로고침 없이 데이터를 주고받는 기능을 구현했습니다.

- 기술 스택: Python 3.11+, Django 5.2, JavaScript, Axios, Bootstrap 5.3

---

## 실행 방법

```bash
cd 10-pjt
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py loaddata categories.json books.json
python manage.py runserver
```

fixture는 SSAFY 제공 데이터라 포함하지 않았고, 같은 형식의 샘플 데이터로 대체했습니다.

AI 표지 생성과 AI 도서 추천을 사용하려면 `.env.sample`을 복사해 `.env`를 만들고 `GMS_KEY`를 입력하세요. 도서 추천은 GMS 설정 없이도 도서 카탈로그를 바탕으로 동작합니다.

## 폴더 구조

```
.
├── README.md
├── screenshots/      # 요구사항별 실행 결과 캡처 (규칙은 screenshots/README.md)
└── 10-pjt/
    ├── mypjt/        # 프로젝트 설정
    ├── accounts/     # 회원, 프로필, 팔로우 (F1001)
    ├── books/        # 도서, 쓰레드, 좋아요, 댓글, 필터링, 추천 (F1002~F1005)
    └── templates/    # base.html
```

---

## 주요 기능

> 요구사항별 실행 화면은 [screenshots/README.md](screenshots/README.md)에 모아 두었습니다.

모든 기능은 Axios로 비동기 요청을 보내고, 서버는 `JsonResponse`로 응답합니다. 화면은 응답 JSON을 바탕으로 JS가 직접 갱신합니다.

| 번호 | 기능 | 요청 | 응답 JSON |
|---|---|---|---|
| F1001 | 유저 팔로우 | `POST /accounts/<user_pk>/follow/` | `is_followed`, `followers_count`, `followings_count` |
| F1002 | 쓰레드 좋아요 | `POST /books/<book_pk>/thread/<thread_pk>/likes/` | `is_liked`, `likes_count` |
| F1003 | 댓글 작성 | `POST /books/<book_pk>/comment/<thread_pk>/create/` | `id`, `content`, `username`, `profile_url`, `delete_url` |
| F1003 | 댓글 삭제 | `POST /books/<book_pk>/comment/<comment_pk>/delete/` | `id` |
| F1004 | 도서 분류 필터링 | `GET /books/filter-category/?category=<이름>` | `books: [{id, title, description, cover}]` |
| F1005 | 다음에 읽을 도서 추천 | `POST /books/<book_pk>/recommendations/` | `source`, `books: [{title, author, cover, detail_url}]` |

### F1001 유저 팔로우
- 프로필 페이지(`/accounts/profile/<username>/`)에 팔로워 수, 팔로잉 수와 팔로우/언팔로우 버튼을 표시합니다.
- 다른 사용자의 프로필에서만 버튼이 보이며, 자기 자신을 팔로우하려는 요청은 서버에서도 `400`으로 거절합니다.
- `User.followings`는 자기 자신을 참조하는 **M:N** 관계(`symmetrical=False`)입니다. 역참조 이름은 `followers`입니다.

📷 [실행 화면 보기](screenshots/README.md#f1001-유저-팔로우)

### F1002 쓰레드 좋아요
- 쓰레드 상세 페이지에 좋아요 개수와 `좋아요` / `좋아요 취소` 버튼을 표시합니다.
- `Thread.likes`는 User와 Thread 사이의 **M:N** 관계입니다. 이미 눌렀으면 `remove`, 아니면 `add`로 토글합니다.

📷 [실행 화면 보기](screenshots/README.md#f1002-쓰레드-좋아요)

### F1003 댓글 작성 및 삭제
- 작성하면 응답 JSON으로 댓글 요소를 만들어 목록 끝에 추가하고, 첫 댓글이면 "작성된 댓글이 없습니다." 문구를 지웁니다.
- 삭제는 작성자만 할 수 있으며, 다른 사용자의 요청은 `403`으로 거절합니다. 마지막 댓글을 지우면 안내 문구가 다시 나타납니다.
- 새로 추가된 댓글의 삭제 버튼도 동작하도록 **이벤트 위임**(목록 컨테이너에 click 리스너 하나)을 사용했습니다.
- `Comment → Thread`, `Comment → User`는 **N:1** 관계(ForeignKey)입니다.

📷 [실행 화면 보기](screenshots/README.md#f1003-댓글-작성-및-삭제)

### F1004 도서 분류 필터링
- `/books/` 첫 접속 시 전체 도서를 출력합니다.
- 분류 링크를 누르면 해당 분류의 도서만 받아 카드 목록을 교체하고, `전체`를 누르면 다시 모든 도서를 보여줍니다.
- JS가 꺼져 있어도 `?category=` 쿼리로 같은 결과를 볼 수 있도록 `index` view도 필터를 지원합니다.
- `Book → Category`는 **N:1** 관계이며, `category__name`으로 필터링합니다.

📷 [실행 화면 보기](screenshots/README.md#f1004-도서-분류-필터링)

### 공통 처리
- **CSRF:** 템플릿의 `{% csrf_token %}` 값을 읽어 `X-CSRFToken` 헤더로 전송합니다.
- **권한:** 비동기 요청에 `@login_required`를 쓰면 로그인 페이지로 리다이렉트되어 JS가 HTML을 받게 됩니다. 그래서 직접 인증을 확인해 `401` JSON을 반환하고, 화면에서는 에러 메시지를 alert로 보여줍니다.
- **HTTP 메서드:** 데이터를 바꾸는 요청은 `@require_POST`, 조회는 `@require_safe`로 제한합니다.
- **XSS 방지:** 서버에서 받은 텍스트는 `textContent`로 넣거나 이스케이프한 뒤 HTML에 삽입합니다.
- **404:** 없는 사용자나 쓰레드에 접근하면 `get_object_or_404`로 404를 반환합니다.

### 제공 코드에서 수정한 버그
- `index.html`: JS 템플릿 문자열 안의 `${book.description|truncatechars:180}`는 Django 필터라 JS에서 `ReferenceError`가 발생합니다. 같은 동작을 하는 JS 함수로 바꿨습니다.
- `thread_detail.html`: 좋아요 영역의 `<div>`가 닫히지 않아 아래 댓글 영역까지 flex 레이아웃이 적용되던 문제를 고쳤습니다.

### 심화 과제 (F1005 도서 추천)

도서 상세 페이지에서 `추천 도서 보기`를 누르면 Axios 요청으로 최대 3권의 표지, 제목과 저자가 표시됩니다. 카드를 클릭하면 해당 도서 상세 페이지로 이동합니다.

1. 현재 도서를 제외하고, 제목·부제·소개를 단어 안의 연속된 두 글자 조각으로 나눕니다. 두 도서가 공유하는 조각 수를 각 조각 집합 크기의 기하평균으로 나눠 코사인 유사도를 구합니다. 같은 장르는 0.15점, 같은 저자는 0.10점을 더합니다.
2. 점수가 높은 최대 12권을 후보로 고릅니다. GMS가 설정돼 있으면 `gpt-5-nano`에 현재 도서와 후보들의 ID, 제목, 저자, 장르, 부제와 소개의 앞 300자를 보내 주제와 소재가 가까운 순서로 최대 3권을 고르게 합니다.
3. 서버는 AI가 반환한 ID의 개수, 후보 포함 여부, 중복 여부를 검사합니다. GMS 설정이 없거나 호출에 실패하거나 응답이 유효하지 않으면 카탈로그 점수 순으로 추천합니다. 화면에서 어떤 방식으로 골랐는지 확인할 수 있습니다.

GMS는 추천 버튼을 눌렀을 때만 호출합니다. 요청 한 번에 API 호출을 최대 한 번 시도하고, 모델·입력 데이터가 같은 성공 결과는 Django 캐시에 최대 24시간 보관합니다.

📷 [실행 화면 보기](screenshots/README.md#f1005-도서-추천)

---

## 협업 규칙 (NF1001)

### Commit 메시지
`타입(범위): 요약 (요구사항 번호)` 형식으로 작성하고, 본문에 변경 내용을 나열합니다.

| 타입 | 용도 |
|---|---|
| `feat` | 기능 추가 |
| `fix` | 버그 수정 |
| `docs` | 문서 수정 |
| `chore` | 설정, 초기 구성 등 기능과 무관한 작업 |

커밋은 **요구사항(기능) 하나가 동작하는 시점**에 남겨, 커밋 하나가 하나의 기능을 나타내도록 했습니다.

### Branch 원칙
GitHub Flow를 참고하되, 2인 소규모 프로젝트에 맞춰 **`master` 단일 브랜치**에서 작업하기로 했습니다.

- **기능별 작업 분담:** 요구사항 단위로 담당을 나눴습니다. 팀원 1 (본인)은 필수 기능 F1001~F1004와 문서, 팀원 2는 심화 기능 F1005를 맡았습니다. 각자 다루는 기능과 파일이 대부분 달라 같은 코드를 동시에 수정할 일이 적었고, 충돌 위험이 낮다고 판단해 기능 브랜치를 따로 만들지 않았습니다.
- **작업 전 pull:** `books/views.py`, `README.md`처럼 함께 수정하는 파일이 있으므로, 작업을 시작하거나 push하기 전에 항상 `git pull`로 최신 상태를 받습니다.
- **기능 단위 push:** 기능 하나가 동작하는 상태가 되면 커밋하고 push해, 팀원이 바로 이어서 작업할 수 있게 합니다.

| 브랜치 | 용도 |
|---|---|
| `master` | 개발용 기본 브랜치 |

### 운영 중 발생한 문제
- **원격 저장소의 기존 커밋:** GitLab에서 프로젝트를 만들 때 자동 생성된 `Initial commit`(README 템플릿)이 원격에 먼저 있었습니다. 로컬 작업을 그대로 push하면 이력이 갈라지기 때문에, 원격 이력을 먼저 받아 그 위에 커밋을 쌓았습니다. 강제 push(`-f`)로 덮어쓰지 않았습니다.
- 이후에는 작업 전 pull 규칙을 지켜 merge 충돌 없이 진행했습니다.

### 원칙 점검
| 원칙 | 결과 |
|---|---|
| 기능별 작업 분담 | ✅ F1001~F1004와 F1005가 각각 별도 커밋으로 나뉘어, 기능별로 변경 내용을 추적할 수 있음 |
| 작업 전 pull | ✅ 공유 파일(`books/views.py`, `README.md`)을 둘 다 수정했지만 충돌 없음 |
| 커밋 메시지 형식 | ✅ 두 팀원 모두 `타입(범위): 요약 (요구사항 번호)` 형식을 지킴 |
| 기능 단위 커밋 | ✅ 커밋 하나가 요구사항 하나(또는 문서 작업 하나)에 대응 |

### Commit 기록

```
docs: README 협업 규칙(branch 원칙, 원칙 점검) 정리
docs: README 느낀 점 작성 (팀원 1)
docs: README 느낀점 작성
feat(books): AI 도서 추천 구현 (F1005)
docs: README 느낀 점 팀원별 작성란 추가
docs: 스크린샷을 screenshots/README.md로 분리
docs: 요구사항별 실행 결과 스크린샷 추가
docs: README 작성
feat(books): 쓰레드 좋아요, 댓글 작성/삭제 비동기 처리 구현 (F1002, F1003)
feat(books): 도서 분류 필터링 비동기 처리 구현 (F1004)
feat(accounts): 유저 팔로우 비동기 처리 구현 (F1001)
chore: 프로젝트 초기 설정 (skeleton, .gitignore, 명세서 정리)
Initial commit
```

---

## 학습 내용

- **동기 vs 비동기:** 폼 제출은 페이지 전체를 새로 받아오지만, AJAX는 필요한 데이터만 JSON으로 받아 화면 일부만 갱신합니다. 스크롤 위치나 입력 상태가 유지되어 사용 경험이 좋아집니다.
- **Axios와 Promise:** 요청은 Promise를 반환하므로 `.then()`에서 성공 응답을, `.catch()`에서 실패를 처리합니다. `error.response.status`로 401/403/400을 구분해 상황에 맞는 메시지를 보여줄 수 있었습니다.
- **JsonResponse:** view가 템플릿 대신 dict를 JSON으로 반환하면, 같은 서버를 다른 클라이언트(JS, 앱)도 사용할 수 있게 됩니다. 응답에 필요한 값만 담는 것이 중요합니다.
- **N:1 관계:** `ForeignKey`로 정의하며, 역참조는 `thread.comments.all()`처럼 `related_name`으로 접근합니다.
- **M:N 관계:** `ManyToManyField`는 중개 테이블을 만들고, `add` / `remove` / `filter(...).exists()`로 관계를 다룹니다. 팔로우처럼 같은 모델끼리의 관계는 `'self'`와 `symmetrical=False`로 단방향을 표현합니다.
- **Django 템플릿과 JS의 경계:** `{{ }}`, `|filter`는 서버에서 렌더링할 때만 동작하고, JS가 실행되는 시점에는 이미 사라진 뒤입니다. 제공 코드의 `truncatechars` 버그로 이 차이를 확인했습니다.

## 느낀 점

### 팀원 1 (본인)
폼 제출로 페이지 전체를 다시 받아오던 방식을 AJAX로 바꾸면서, 버튼 하나를 눌러도 필요한 데이터만 주고받으면 된다는 점이 인상 깊었다. 서버는 JSON만 돌려주고 화면은 JS가 직접 그리도록 역할을 나누니 view 함수도 더 단순해졌다. 또 제공된 코드에서 JS 안에 쓴 Django 필터가 오류를 내는 것을 보고, 템플릿 문법은 서버에서 렌더링할 때만 동작한다는 걸 확실히 이해했다. 서버와 클라이언트가 각각 언제 실행되는지 구분하는 것이 비동기 구현의 핵심이라고 느꼈다.

### 팀원 2
도서 추천 기능을 만들면서 AI에 어떤 후보와 정보를 전달하느냐에 따라 결과가 달라진다는 점을 배웠다. 도서 소개와 장르를 기준으로 후보를 먼저 좁히고, AI가 후보들의 주제와 소재를 비교해 순위를 정하도록 했다. 특히 AI가 반환한 도서 ID를 서버에서 검증하고, API 호출에 실패해도 카탈로그 점수로 추천을 보여주도록 구현하면서 외부 API가 실패했을 때의 동작도 처음부터 설계해야 한다는 걸 느꼈다.

