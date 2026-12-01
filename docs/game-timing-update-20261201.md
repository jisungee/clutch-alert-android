# 경기 재현 시간 변경 (2026-12-01)

기준: 전달된 clutch-alert-android-server-integrated.zip. 사용자 제공 신규 JSON 10개를 바이트 단위로 그대로 복사했다. 경기 ID, 점수, 선수, 이벤트 종류 및 기존 알림 발생 조건은 유지했다. 실제 경기 시간은 제공 파일의 값이며 외부 기록을 재검증하지 않았다. 이닝 및 대부분의 세부 시각은 추정치이다.

- `delay_sec`를 누적하는 기존 어댑터 및 1/2/5/10배속 재생 엔진을 그대로 이용한다. `fast_delay_sec`는 사용하지 않는다.
- 1배속은 143~257분, 10배속은 약 14~26분이다. 앱의 UI, 알림 및 서버 인증 기능은 기존 로직을 유지하되 재현 시각 및 경기 길이 표시 문구를 변경한다.
- 원본 JSON과 APK용 assets, 해시, 카탈로그, 5초 고정 테스트를 갱신했다. 과거 인계 보고서의 재생 시간 및 QA 결과는 당시 기록이며 새 버전의 검증 결과가 아니다.
- `python3 tools/verify_game_timing.py`로 원본 바이트, 시간, 종료 점수, 카탈로그를 검증한다. APK 빌드 후 `python3 tools/verify_game_timing.py --apk app/build/outputs/apk/debug/app-debug.apk`로 실제 APK의 파일을 확인한다.
- Android SDK 및 Gradle 환경이 없는 작업 환경에서 APK 및 Kotlin 테스트 실행은 미검증이다. 실제 기기에서 검증할 것.
- 서버 코드/DB/Render 설정은 수정하지 않는다. 동일한 Render URL로 APK 재빌드하고 동일 패키지와 서명으로 업데이트 설치한다. 기존 계정 및 설치 단위 이벤트 순번은 일반적으로 유지된다. 새 사용자 이벤트 시험은 별도 테스트 설치에서 실시한다.
