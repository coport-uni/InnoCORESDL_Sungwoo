#!/usr/bin/env bash
# L1Server.sh — 셀별 L1 /v1 서버 시작 명령 모음 (셀당 한 줄).
#
# 사용법:  ./L1Server.sh <cell>      예) ./L1Server.sh cell4
#          ./L1Server.sh             (목록 출력)
#
# - 서버는 백그라운드(setsid nohup)로 뜨고 로그는 logs/<cell>.log 에 쌓인다.
# - 같은 config 로 이미 떠 있는 서버가 있으면 시작하지 않는다
#   (CLAUDE.md 규칙 2: 시리얼 포트 하나에 프로세스 하나).
# - 재시작: 기존 PID 를 kill 한 뒤 다시 실행.
#   PID 확인: pgrep -af -- '--config server/'
# - 서버 시작만으로는 아무것도 움직이지 않는다. 모션은 오케스트레이터나
#   /v1 호출로만 일어나니, 그 전에 작업자가 e-stop 옆에 있어야 한다.

set -u
cd "$(dirname "$0")"

PY=.venv/bin/python
LOG_DIR=logs

# start <cell> <config> <python args...>
start() {
    local cell=$1 cfg=$2
    shift 2
    if pgrep -f -- "--config ${cfg}" >/dev/null; then
        echo "${cell}: 이미 실행 중 — $(pgrep -af -- "--config ${cfg}")"
        return 1
    fi
    mkdir -p "${LOG_DIR}"
    setsid nohup "${PY}" "$@" --config "${cfg}" \
        >>"${LOG_DIR}/${cell}.log" 2>&1 </dev/null &
    echo "${cell}: 시작 (pid $!, log ${LOG_DIR}/${cell}.log)"
}

case "${1:-}" in
    # ---------------- NUC1 (이 머신) ----------------
    # cell1 — 펌프(SY-01B) + XZ 갠트리, 포트 17054
    cell1) start cell1 server/nuc1/cell1.toml -m server ;;
    # cell4 — MINAS A6 리니어 레일 + Entris-II 저울, 포트 17060.
    # 레일을 한 번에 이동시키는 런처(timeout_per_step 50 s)로 띄운다.
    # 표준 서버로 띄우려면: start cell4 server/nuc1/cell4.toml -m server
    cell4) start cell4 server/nuc1/cell4.toml claude_test/test_cell4_server_shinyeong.py ;;
    # cell6 — FR5 로봇팔, 합성 단계, 포트 17064 (config 는 nuc2/ 에 있지만 NUC1 에서 실행)
    cell6) start cell6 server/nuc2/cell6.toml -m server ;;
    # cell7 — FR5 로봇팔, 분석 단계, 포트 17066
    cell7) start cell7 server/nuc1/cell7.toml -m server ;;

    # ---------------- NUC2 (192.168.0.120, NUC2 에서 실행) ----------------
    # cell2 — XZ 갠트리, 포트 17056
    cell2) start cell2 server/nuc2/cell2.toml -m server ;;
    # cell3 — XZ 갠트리, 포트 17058
    cell3) start cell3 server/nuc2/cell3.toml -m server ;;
    # cell5 — 펌프 + Z + 핫플레이트 + IR 램프(+팬), 포트 17062
    cell5) start cell5 server/nuc2/cell5.toml -m server ;;

    *)
        echo "사용법: $0 <cell>"
        echo "  NUC1: cell1 cell4 cell6 cell7"
        echo "  NUC2: cell2 cell3 cell5"
        exit 2
        ;;
esac
