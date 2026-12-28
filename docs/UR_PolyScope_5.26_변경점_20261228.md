# UR PolyScope 5.26 변경점 — cell6·cell7 UR7e

2026-12-28 작성. 이슈 #82 (#76 하위).

두 UR7e 컨트롤러가 PolyScope 5.26.4로 올라간 뒤, 매뉴얼에서 무엇이
바뀌었고 그것이 우리 셀에 영향을 주는지 정리한 문서입니다.

## 1. 결론

- 매뉴얼 기준으로 우리 셀 동작에 영향을 주는 변경은 찾지 못했습니다.
  새로 생긴 동작 설정(Motion Version, OptiMove, Motion Limits)은 우리
  프로그램과 설치 파일에서 업데이트 전후 값이 같습니다(3절).
- 5.26.4에서 M2 동작 테스트를 두 셀 모두 다시 돌렸고 통과했습니다
  (4절).
- 매뉴얼은 펜던트 화면 설명서라서, 드라이버가 쓰는 Dashboard·RTDE·
  URScript의 변경은 다루지 않습니다. 그 부분은 확인하지 못했습니다
  (5절).

## 2. 로봇 버전

| 로봇 | 주소 | 업데이트 전 | 업데이트 후 | 근거 |
|---|---|---|---|---|
| cell7 | 192.168.0.144 | 5.26.3.140631 | 5.26.4.140676 (Dec 04 2026) | Dashboard `PolyscopeVersion`, `scenarios/URRobot/Cell7_144/MANIFEST.md` |
| cell6 | 192.168.0.143 | 5.25.2 | 5.26.4.140676 (Dec 04 2026) | Dashboard `PolyscopeVersion`, `scenarios/URRobot/Cell6_143/MANIFEST.md` |

cell6의 M1·M2는 5.25.2에서, M3부터는 5.26.4에서 실행했습니다.

## 3. 매뉴얼 비교

### 비교한 문서

- 이전판: `UR_e-Series_Software_Handbook_PolyScope5_SW5.19_en.pdf`
  (249쪽, `external/URRobotController`의 커밋 `ef27c98` 직전 판)
- 현재판: `docs/UR_e-Series_Software_Handbook_PolyScope5_SW5.26_en.pdf`
  (257쪽)

5.25판은 저장소에 없습니다. 그래서 아래 변경은 5.20부터 5.26까지 쌓인
것이 섞여 있고, 5.25에서 5.26으로 갈 때만 바뀐 것을 따로 가려낼 수는
없습니다.

방법: 두 PDF를 `pdftotext`로 텍스트로 바꾼 뒤 쪽 머리글·쪽 번호·줄바꿈을
지우고 문장 단위로 비교했습니다. 바뀐 덩어리 150개 중 대부분은 문장
다듬기와 표 배치 차이였고, 내용이 달라진 것은 아래와 같습니다. 쪽
번호는 5.26판 기준입니다.

### 우리 셀과 관련 있는 변경

| 변경 | 5.26판 | 우리 셀 |
|---|---|---|
| **Motion Version 2**: MoveL·MoveJ의 가감속을 부드럽게 하고, 속도·가속도를 한계 안으로 자동 제한하고, 블렌드 반경을 동적으로 줄임. 설치 → Motion → Motion Version | 190쪽 | 두 로봇 모두 `motionVersion="JERK_LIMITED"`. cell7은 업데이트 전 백업(git `HEAD`)과 후 백업이 같음. cell6은 업데이트 전 설치 파일 백업이 없어 비교하지 못함 |
| **Smooth Transition**: 메뉴 위치가 General에서 Motion으로 옮겨짐 | 190쪽 | 두 로봇 모두 `transitionHardness="SOFT"`, cell7은 전후 같음 |
| **OptiMove**: Move 노드의 Motion Controls에서 고르는 속도 지정 방식. 켜면 블렌드가 겹쳐도 웨이포인트를 건너뛰지 않고 반경을 동적으로 조정 | 90–92, 107, 110쪽 | 세 프로그램 모두 `optimoveEnabled="false"`(cell7 `Test1.urp`·`Test1_slow.urp`, cell6 `Test1.urp`) |
| **Motion Limits**: 페이로드에 걸리는 가속력(F)·가속 모멘트(M)를 제한 | 190–191쪽 | 설치 파일에 해당 항목 없음, 쓰지 않음 |
| **업그레이드 호환성**: 5.25보다 이전 버전에서 만든 백업 파일은 5.26과 호환되지 않음. 5.25로 먼저 올리고 백업을 새로 만든 뒤 5.26으로 올리라고 안내 | 248쪽 | 두 로봇 모두 업데이트 뒤 프로그램을 다시 백업함. 5.25 이전 버전의 펜던트 백업 파일로 복원할 일이 생기면 쓸 수 없음 |
| 업그레이드 뒤 프로그램을 확인하라는 경고("궤적이 바뀔 수 있음") | 247쪽 | 5.19판에도 있던 경고. 4절의 재검증이 이에 대한 확인 |

### 우리 셀과 관련 없는 변경

| 변경 | 5.26판 |
|---|---|
| **Wrist Clamping Torque Limit**: 손목 관절의 끼임 토크 제한. 기본은 켜짐이고, 5.25부터 끌 수 있음 | 41쪽 |
| SSH 22번만 여는 방법 안내(나머지 포트는 막힘) | 250쪽 |
| "Applied Standards" 절 신설(적용 규격 목록) | 7쪽 |
| PROFIsafe 제어·상태 신호표에 0/1 값 의미 추가 | — |
| 용어: "System Emergency Stop"이 "System Stop"으로 바뀜(펜던트에는 예전 이름이 나올 수 있음) | 47쪽 |
| 로봇 설치면 안내에서 "베이스 관절 최대 토크의 10배, 로봇 무게의 5배를 견딜 것" 문장 삭제 | — |
| USB 드라이브를 Teach Pendant가 아니라 Control Box에 꽂으라고 정정 | — |

Wrist Clamping Torque Limit은 안전 설정이라 백업한 설치 파일에는 값이
없습니다. 우리 로봇에서 켜져 있는지는 확인하지 않았습니다(기본값은
켜짐).

"Robot stop은 예전 Protective Stop"이라는 각주는 5.19판에도 있었으므로
새 변경이 아닙니다.

## 4. 5.26.4 재검증

`claude_test/test_ur_arm_cell.py`를 `UR_MOTION=1`로 실행했습니다(작업자
승인). 테스트 동안 각 UR 셀 서버를 잠시 내렸다가
다시 띄웠습니다.

| 셀 | 결과 | 시간 | 영상 |
|---|---|---|---|
| cell7 | 26/26 passed | 9.48 s | `docs/media/m2_motion_tests_cell7_5264_20261228.mp4` (cam2) |
| cell6 | 26/26 passed | 8.10 s | `docs/media/m2_motion_tests_cell6_5264_20261228.mp4` (cam1) |

그 뒤 L2 시나리오 `scenarios/ur_test1.yaml`도 5.26.4에서 12/12로
완료했습니다. cell7은 2.330 s 걸렸고 끝 자세가 WP1과 0.009° 차이였고,
cell6은 2.084 s 걸렸고 WP3과 0.006° 차이였습니다
(`claude_test/l2_ur_test1_20261228.md`).

이번 재검증은 업데이트 전과 같은 프로그램(웨이포인트, MoveL 0.25 m/s,
가속 1.2)으로 했습니다. 끝 자세 오차는 업데이트 전 기록(cell7 M3
0.008°, cell6 M3 0.005°)과 같은 수준입니다.

## 5. 확인하지 못한 것

- **Dashboard·RTDE·URScript 변경.** 드라이버
  (`external/URRobotController`)가 실제로 쓰는 인터페이스입니다.
  매뉴얼에는 나오지 않으므로 5.25부터 5.26.4까지의 릴리스 노트와 Script
  Manual로 확인해야 합니다. 이번 재검증은 우리가 쓰는 명령(load, play,
  stop, 상태 조회, RTDE 관절값)이 5.26.4에서 동작함을 보여 줄 뿐, 다른
  명령이 바뀌지 않았다는 증거는 아닙니다.
- **보호 정지 해제 시간.** 드라이버는 `triggerProtectiveStop`으로 생긴
  정지가 0.5 s 뒤 풀렸다는 5.25.2 측정값에 기대고 있습니다
  (`external/URRobotController/LearnedPatterns.md`). 5.26.4에서는
  측정하지 않았습니다. M3에서도 보호 정지 복구는 실행하지 않았습니다.
- **Wrist Clamping Torque Limit 설정값.** 3절 참고.

## 6. 손대지 않은 것

`external/URRobotController`의 README·`docs/VerificationReport.md`에
있는 5.25.2 표기는 고치지 않았습니다. 그 문서들은 이 저장소의
cell6·cell7이 아니라 192.168.1.238의 UR7e(2026-08 검증)를 기록한
것이라서, 거기 적힌 5.25.2는 그 로봇에 대해 맞는 값입니다.
