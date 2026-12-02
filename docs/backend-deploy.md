# 클러치알림 서버 연동 구현 / 배포 안내

기준: 첨부된 `codex/handoff-20261127` 소스. 기존 10경기, 알림 규칙, 화면은 유지한다. 내장 QA 인증은 제거되어 모든 빌드가 서버 인증을 사용한다.
이 문서는 새 구현에 해당하며 기존 `server-handoff.md` / `final-qa-report.md`는 이전 클라이언트 QA 증거이다.

## 1. 기존 GitHub 작업 폴더에 적용

`feature/backend` 등 현재 Render가 바라볼 브랜치를 체크아웃한다. 기존 변경이 있다면 먼저 백업/커밋한다.
`clutch-backend-overlay.zip` 내부 경로는 저장소 루트 기준이다. 기존 최소 서버 `server/main.py` 및 requirements를 교체한다.
Linux/macOS 예:

```bash
cd /path/to/clutch-alert-android
git status
git branch --show-current
unzip -o ~/Downloads/clutch-backend-overlay.zip -d .
git diff --check
git status
git add app server docs/backend-deploy.md
git commit -m "Implement backend auth and durable behavior collection"
git push -u origin HEAD
```

Windows PowerShell (저장소 루트):

```powershell
Expand-Archive -Path "$HOME\Downloads\clutch-backend-overlay.zip" -DestinationPath . -Force
git status
git add app server docs/backend-deploy.md
git commit -m "Implement backend auth and durable behavior collection"
git push -u origin HEAD
```

ZIP 전체본은 새 폴더에서 참고/빌드할 때 사용한다. 기존 `.git`은 건드리지 않는다.

## 2. 로컬 테스트 (Render 전에 가능)

Python 3.12 또는 3.13. `server/`에서 가상환경 생성:

```bash
cd server
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Windows: `python -m venv .venv` 후 `.\.venv\Scripts\Activate.ps1`.
기본 테스트는 별도 임시 SQLite를 사용한다. PostgreSQL 검증은 별도 빈 테스트 DB 이름이 `_test`로 끝나야 하고,
`TEST_DATABASE_URL` 및 `CLUTCH_ALLOW_TEST_DB_RESET=YES`를 설정해야 한다. 테스트는 그 DB의 앱 테이블 행을 삭제한다. 운영 DB 사용 금지.

로컬 API 실행(개발 전용 SQLite, Linux/macOS):

```bash
export CLUTCH_LOCAL_DEV=1
export DATABASE_URL=sqlite:///./clutch_local.db
export TOKEN_ROTATION_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

PowerShell:

```powershell
$env:CLUTCH_LOCAL_DEV="1"
$env:DATABASE_URL="sqlite:///./clutch_local.db"
$env:TOKEN_ROTATION_SECRET=(python -c "import secrets; print(secrets.token_hex(32))")
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

`http://127.0.0.1:8000/docs`에서 API 테스트. 실제 모바일 앱은 HTTPS만 허용하므로 이 로컬 HTTP 주소를 앱에 넣지 않는다.
로컬 DB의 토큰 갱신 재현에 같은 환경변수 값을 유지한다.

## 3. Render 설정

기존 Render Postgres/Web Service를 재사용한다. 새 DB를 만들 필요가 없다(기존 DB에 이 앱의 테이블과 충돌하지 않는다는 전제).

| 항목 | 값 |
|---|---|
| Repository | jisungee/clutch-alert-android |
| Branch | 실제로 push한 작업 브랜치 (예: feature/backend) |
| Region | DB와 같은 지역 |
| Root Directory | server |
| Runtime | Python |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/health/db` |

Environment에 다음 두 값을 설정한다.
- `DATABASE_URL`: Render DB의 Internal Database URL.
- `TOKEN_ROTATION_SECRET`: 아래 명령 결과. GitHub에 올리지 않고 최초 한 번 생성해 Render에 저장하며 이후 재배포에서 유지한다.

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Render에는 `CLUTCH_LOCAL_DEV`를 설정하지 않는다. 서버 첫 실행 시 SQLAlchemy가 네 테이블을 생성한다.
기존 테이블을 변경하는 자동 migration은 제공하지 않는다. 기존 동일 이름의 테이블이 있는 DB에 무작정 적용하지 않는다.
Manual Deploy / Deploy latest commit 후 발급 주소의 `/health`, `/health/db`, `/docs` 확인.
Free Postgres는 장기 저장 용도로 사용하지 않는다. 무료 웹 서버가 휴면 상태일 때 처음 요청이 느릴 수 있다.
Koyeb 사용 시 동일 GitHub 브랜치, Work Directory `server`, Buildpack, Run Command `uvicorn main:app --host 0.0.0.0 --port 8000`, exposed port 8000, 위 환경변수 사용. DB 주소는 Koyeb에서 접근 가능한 주소여야 한다.

## 4. Android 앱 빌드

JDK17, SDK36, ADB 필요. 프로젝트 루트에서 서버 주소를 Gradle 속성으로 주입한다.
`API_BASE_URL`이 비어 있으면 미연동 상태이며 로그인할 수 없다. 모든 빌드에서 동일한 서버 인증 경로를 사용한다.

Linux/macOS:

```bash
sh ./gradlew :app:testDebugUnitTest
sh ./gradlew -PapiBaseUrl=https://YOUR-SERVICE.onrender.com :app:assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

Windows PowerShell:

```powershell
.\gradlew.bat :app:testDebugUnitTest
.\gradlew.bat "-PapiBaseUrl=https://YOUR-SERVICE.onrender.com" :app:assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

`YOUR-SERVICE`를 본인 Render 주소로 교체. 테스트는 URL 없이 실행해 실서버 접근을 방지한다.
기존 APK와 서명이 다르면 업데이트가 실패할 수 있다. 기존 사용자의 데이터 삭제를 강행하지 말고 새 테스트 기기 또는 동일 서명 사용.
릴리스 APK는 별도 서명 필요. `-PbehaviorQa=true`는 디버그 행동 이벤트 진단과 별도 앱 ID만 활성화한다. 모의 인증이나 고정 계정을 제공하지 않는다.

## 5. API 계약 및 설계 선택

| HTTP | Endpoint | 성공 |
|---|---|---|
| GET | /health, /health/db | 200 |
| POST | /api/auth/signup | 201, 중복 409 |
| POST | /api/auth/login | 200 tokens, 오류 401 |
| POST | /api/auth/refresh | 200 tokens, 요청 ID 필수 |
| GET | /api/auth/me | 200 email, Authorization: Bearer accessToken |
| POST | /api/auth/logout | 204, refreshToken으로 현재 세션 폐기 |
| DELETE | /api/auth/account | 204, refreshToken으로 사용자 및 모든 세션 삭제 |
| POST | /api/events | 200 `{event_id,status: stored/duplicate}` |

가입/로그인 JSON `email,password`. 가입은 자동 로그인하지 않는다. 이메일은 소문자로 정규화하며 이메일 소유 검증 및 비밀번호 재설정은 이번 MVP에 포함하지 않았다. 비밀번호 8~128자(가입), Argon2id로 해싱.
access 15분, refresh 30일 고정 만료. 불투명 토큰은 서버 DB에 SHA-256 해시만 저장하고 앱은 기존 Keystore 암호화 저장을 사용한다. 토큰 갱신 요청 ID는 서버 요청 전 영속화하고 이전 토큰+동일 요청 ID의 재시도만 허용한다. 로그아웃은 현재 기기 세션만; 원격 오류에도 기존 정책대로 로컬 정리한다. 탈퇴는 실제 서버 삭제가 확인되어야 성공; 동일 refresh로 응답 유실을 재시도할 수 있도록 해시 영수증을 30일간 유효하게 한다(만료 행은 다음 탈퇴 시 정리). 별도의 비밀번호 재인증 UI는 추가하지 않았다. 앱 재실행 전 탈퇴 응답이 유실되어 서버에서 이미 삭제된 경우 세션 복원은 무효 처리될 수 있다.

행동 이벤트는 설치 ID 기준 익명/가명 분석을 선택했다. 로그인 전 app_open과 계정 전환을 잘못 연결하지 않도록 이메일·인증 토큰·회원 ID와 결합하지 않는다. 따라서 회원 탈퇴는 회원/세션을 삭제하고 설치 기준 행동 데이터는 자동 삭제하지 않는다. 연구 수집 전에 동의·보존·철회 정책을 결정해야 한다. 설치 ID도 개인정보가 될 수 있다. 공개 이벤트 API는 실제 행동 증명 수단이 아니며 외부 조작에 취약하다. 통제된 MVP 검증용이며 공개 장기 연구에는 별도 수집 인증/abuse 방지 및 개인정보 정책이 필요하다.

열람 및 설정 재저장 이벤트는 해당 DataStore 변경과 같은 트랜잭션에 저장한다. app_open/drop은 작은 AtomicFile 저널에 먼저 기록하고 WorkManager가 이를 영속 outbox로 옮긴다. 이벤트 ID/시각/스키마 버전을 최초 기록 시 정하고 ACK 후 제거한다. HTTP 오류는 백오프 재시도, 잘못된 이벤트(400/409/422)는 로컬 격리 보관. 주기 작업은 프로세스 종료/재실행 후 복구를 보조한다. 강제 종료 그 자체를 drop으로 감지하지 않으며 디스크 부족/OS 강제 중지/앱 삭제는 전송 보장 밖이다. app_open/drop의 동기 저널 기록은 짧은 디스크 I/O가 발생하며 실기기 성능 검증 필요. 큐/격리 파일의 장기 보존·용량 정책 및 연구용 통합 모니터링은 남아 있다.

## 6. 서버 저장 검증 및 CSV 추출

앱 새 설치 후 회원가입 → 로그인 → 팀/알림 설정 최초 저장 → 모의 경기 재생 → 첫 실제 시스템 알림 열람 → 두 번째 알림 열람 → 알림 설정 재저장 → 설정 토글 후 저장 없이 나가기.
같은 설치의 동일 프로세스 시나리오 예상: app_open=1, first_done=1, repeat_done=2, drop=1. 다른 실행 이벤트가 섞이지 않게 한다.

PostgreSQL 쿼리:

```sql
SELECT installation_id, name, COUNT(*) AS n
FROM behavior_events
GROUP BY installation_id, name
ORDER BY installation_id, name;
```

외부 PC에서 CSV 내보낼 때는 Render의 External Database URL을 로컬 환경변수 `DATABASE_URL`로 설정하고, DB 접근 허용 범위와 TLS 설정을 확인한다. `server/`에서 `python export_events.py --out events.csv` 실행. 선택적으로 `--installation-id UUID` 필터 사용. 결과 CSV는 Git에 올리지 않는다. DB 외부 접속이 필요 없다면 외부 접근을 제한한다.

## 7. 검증 범위 및 남은 작업

- 실제 실행: 백엔드 pytest 11개 통과 (임시 SQLite), Uvicorn HTTP smoke test 통과(health, DB, signup, login, me, events, delete).
- PostgreSQL 드라이버/인스턴스가 이 작업 환경에 없어 실제 PostgreSQL 통합 테스트 미실행. SQLAlchemy PostgreSQL 경로와 별도 테스트 옵션 제공.
- Android Gradle wrapper 실행 시 services.gradle.org DNS 실패로 Gradle 다운로드가 불가능했고 Android SDK도 없어 신규 Android 컴파일·단위 테스트·실기기 테스트 미실행. 신규 Kotlin 테스트 3개 포함. 기존 149개는 이전 인계 버전 결과이며 이번 변경 후 결과로 간주하지 않는다.
- Render 계정/GitHub 원격에 실제 배포하거나 push하지 않았다. 사용자가 적용/배포해야 한다.
- 연구 MVP 기준으로 API 계약을 새로 결정했다. 운영 전 이메일 인증/재설정, 보안 검토, 분산 rate limiting, DB migrations/백업, 수집 인증 및 동의·보존 정책, 기기 장애/오프라인·권한·회귀 테스트 필요.


## 8. 내장 QA 로그인 제거 및 배포 서버 검증 (2026-12-02 KST)

### 변경 및 Git 기준

작업 시작 시 로컬 변경은 없었다. 최신 서버 연동 브랜치 `origin/feature/backend`의
`4dfd2d5055066ec067b9d3c8424f273ddbdfe96a`를 기준으로 `codex/remove-qa-login`에서 작업했다.
검증을 재개한 시점에는 QA 제거 커밋 `9b6e99184e97fff44835a15ca247b35941c21844`가 이미 로컬과 원격에 반영되어 있었다.
기존 커밋을 보존하고 검증 증거만 후속 커밋으로 추가한다.

- `src/behaviorQa`의 인증 제공자·고정 계정·QA 로그인/가입/탈퇴 문구 제거.
- `src/productionAuth`의 서버 인증 제공자와 일반 화면 문구를 `src/main`으로 이동.
- `qaLoginAvailable`, 로그인 안내, 홈의 QA 로그인 복귀 버튼 및 ViewModel 전환 제거.
- Gradle의 인증 소스 선택 제거. 로그인과 무관한 `behaviorQa` 진단 옵션, `QA_DIAGNOSTICS`, 별도 디버그 앱 ID 및 행동/알림 진단은 유지.
- `AuthenticationRepository`, HTTP 인증, Keystore 세션 저장 및 행동 이벤트 전송 구현은 최종 변경하지 않았다. 테스트 인증 대역도 유지했다.

### 빌드·기존 테스트

배포와 기기 검증은 모두 `https://clutch-alarm-api.onrender.com`을 `-PapiBaseUrl`로 전달하며
`behaviorQa=true`를 사용하지 않는다. 초기 진단 옵션 회귀 검증 결과는 별도 과거 증거(`qa-login-removal-diagnostics-audit.json`)다.

```powershell
.\gradlew.bat "-PapiBaseUrl=https://clutch-alarm-api.onrender.com" :app:assembleDebug :app:testDebugUnitTest :app:bundleRelease
python tools/audit-auth-artifact.py app/build/outputs/bundle/release/app-release.aab --expected-origin https://clutch-alarm-api.onrender.com
```

최초 Gradle 데몬 연결 실패 후 안정 실행 옵션으로 `--no-daemon --max-workers=2 "-Dorg.gradle.jvmargs=-Xmx1536m -Dfile.encoding=UTF-8" "-Pkotlin.compiler.execution.strategy=in-process"`를 사용했다.
Android 단위 테스트 153개 통과(실패/오류/건너뜀 0), 디버그 빌드 및 릴리스 AAB 빌드 성공.
서버 pytest 11개 통과(임시 SQLite, Starlette/httpx 사용 중단 예고 경고 1개).
회원가입, 로그아웃, 탈퇴, 갱신 및 이벤트 중복/횟수는 기존 Kotlin/서버 테스트로 회귀 검증했다.
배포 서버의 실제 회원가입·로그아웃·탈퇴는 이번 기기 시나리오에서 실행하지 않았다. 기존 검증 계정을 삭제하지 않았다.

### 실제 로그인 및 프로세스 재실행

기기: `Medium_Phone`, `emulator-5554`, Android 16 / API 36.
기존 앱에 `adb install -r` 성공; 서명 충돌, 앱 삭제, 데이터 초기화 없음.
사용자가 검증 계정 `test@test.com`을 화면에서 직접 입력했다. 비밀번호·인증 토큰은 소스·보고서·로그에 저장하지 않았다.

| KST 시각 | 실제 관찰 |
|---|---|
| 17:06:10 | PC `/health`: HTTP 403 Cloudflare HTML. 서버 정상으로 판정하지 않음 |
| 17:19:19.991 | Android 직접 `/health`: HTTP 200, `status=ok`, `service=clutch-alarm` |
| 17:19:46.183 | PID 3642, `authenticated source=login`, 삼성 홈 표시 |
| 17:20:13 | `am force-stop` 후 `pidof` 공백 확인, 앱 재실행 |
| 17:20:14.977 | 새 PID 4332, `restore result=AUTHENTICATED`, 비밀번호 재입력 없이 홈 복귀 |
| 17:20 이후 | 마이페이지에서 서버 계정 `test@test.com`, 삼성 라이온즈·알림 15/16 유지 확인 |
| 17:25:19.774 | 관찰 코드 없는 최종 APK 업데이트 후 새 PID 8206에서 `restore result=AUTHENTICATED`, 홈 표시 |

초기 에뮬레이터 종료 후 재시작에서는 Quick Boot가 11월 10일의 과거 앱 상태를 복원했다.
이 결과는 세션 검증에서 제외했다. 스냅샷을 로드하지 않는 콜드 부팅 후 최신 APK를 재설치하고 사용자 로그인부터 다시 수행했다.
이후 검증은 에뮬레이터를 재부팅하지 않고 앱 프로세스만 종료했다.

### 행동 이벤트: 앱 API 응답과 서버 저장 조회 구분

실제 사용자 지표에서 제외할 검증 계정은 `test@test.com`, 설치 ID는
`a9442cbe-1d28-4190-b350-95536144df65`다. 유효 이벤트 시각은 아래와 같으며,
준비·최초 로그인 시도의 추가 이벤트가 섞일 수 있으므로 2026-12-02 17:07 KST부터 최종 검증 종료까지도 테스트 구간으로 구분한다.
관찰용 APK에서 프로세스 재실행 때문에 서로 다른 `app_open` 이벤트 2개가 ACK됐고, 임시 코드를 제거한 최종 APK 재실행에서도 추가 `app_open` 1개가 생성됐다. 최종 추가 이벤트의 ACK는 관찰 코드 제거 후이므로 직접 기록하지 않았다.

| 이벤트 | KST API ACK 시각 | 앱에서 확인한 API 응답 | 서버 DB 직접 조회 |
|---|---|---|---|
| app_open | 17:19:22.363 / 17:20:15.191 | HTTP 200, event_id 일치, stored | 미확인 |
| first_done | 17:21:23.031 | HTTP 200, event_id 일치, stored | 미확인 |
| repeat_done (settings_resave) | 17:22:03.618 | HTTP 200, event_id 일치, stored | 미확인 |
| drop | 17:22:38.593 | HTTP 200, event_id 일치, stored | 미확인 |

`app_open` 최초 이벤트의 동일 ID 재시도에는 HTTP 200 / duplicate도 관찰했다.
실제 경기 시작 시스템 알림(설치 sequence=1)을 눌러 `first_done`을 발생시켰다. ADB Intent로 열람을 대체하지 않았다.
알림 설정값을 그대로 재저장하여 `repeat_done(settings_resave)`, 일부 항목을 편집한 뒤 저장 없이 뒤로 이동하여 `drop`을 발생시켰다.
미저장 편집 후 기존 15/16 설정이 유지됐다. 반복 알림 열람의 실제 API 전송은 별도로 실행하지 않았으며 해당 분기는 단위 테스트 범위다.

서버 DB/관리 조회 권한이 제공되지 않아 **저장 결과 직접 조회는 미확인**이다.
`stored` ACK는 서버 API의 응답으로만 기록하며 DB 직접 확인과 동일하게 취급하지 않는다.
이벤트 ID·발생 시각·ACK 세부 내용은 `qa-login-removal-device-results.json`, 필터링한 기기 로그는 `qa-login-removal-device-log.txt`에 기록했다.

관찰을 위해 health 상태와 이벤트 ACK 메타데이터만 출력하는 임시 디버그 코드를 사용했고,
최종 빌드·커밋 전 제거했다. 요청/응답의 비밀번호·토큰은 출력하지 않았다.

### 릴리스 산출물 및 제외 범위

AAB: `app/build/outputs/bundle/release/app-release.aab`.
APK: `app/build/outputs/apk/debug/app-debug.apk`(디버그 키 서명).
AAB는 배포 서버 주소가 DEX에 반영됐으며 업로드 키로 서명하지 않은 **unsigned** 상태다.
`jarsigner -verify`로 unsigned 확인. Play Console 업로드는 수행하지 않았다.

압축 해제된 번들 전체 항목을 UTF-8/UTF-16으로 검사해 QA 인증 구현명·고정 자격증명·전용 문구가 없고 서버 인증 구현이 포함됨을 확인했다.
지정 서버 주소도 DEX에 존재한다. 최종 SHA-256과 검사 결과는 `qa-login-removal-aab-audit.json`, `qa-login-removal-device-apk-audit.json` 참조.
서버 DB 테스트 계정 삭제는 범위 밖으로 수행하지 않았다.
