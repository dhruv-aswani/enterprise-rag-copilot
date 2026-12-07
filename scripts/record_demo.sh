#!/usr/bin/env bash
# Record the terminal walkthrough used for docs/demo.gif.
#
# Requires a running API server:
#   uvicorn app.main:app --port 8000
# Then:
#   asciinema rec --headless --window-size 112x15 \
#     --command "bash scripts/record_demo.sh" demo.cast
#   agg --theme github-dark --font-family "JetBrains Mono" \
#     --font-size 19 --line-height 1.45 --speed 1.2 \
#     --cols 112 --rows 15 demo.cast docs/demo.gif
set -euo pipefail

cd "$(dirname "$0")/.."

GREEN='\033[1;32m'
CYAN='\033[1;36m'
BOLD='\033[1;37m'
DIM='\033[0;37m'
RESET='\033[0m'

clear_screen() {
  printf '\033[2J\033[H'
}

type_cmd() {
  local text="$1"
  local delay="${2:-0.018}"
  printf "${GREEN}\$ ${RESET}"
  local i
  for ((i = 0; i < ${#text}; i++)); do
    printf '%s' "${text:i:1}"
    sleep "$delay"
  done
  printf '\n'
}

type_cont() {
  local text="$1"
  local delay="${2:-0.018}"
  printf "${DIM}    ${RESET}"
  local i
  for ((i = 0; i < ${#text}; i++)); do
    printf '%s' "${text:i:1}"
    sleep "$delay"
  done
  printf '\n'
}

for _ in $(seq 1 50); do
  curl -sf http://127.0.0.1:8000/health >/dev/null && break
  sleep 0.2
done

clear_screen
printf '\n\n\n'
printf "${CYAN}Enterprise RAG Copilot${RESET}\n"
printf "${DIM}Citation-first retrieval over a synthetic policy corpus${RESET}\n\n"
printf "${BOLD}extractive mode${RESET}  ·  no API key  ·  10 documents  ·  15 golden cases\n"
sleep 2.4

clear_screen
printf "${CYAN}Health${RESET}\n\n"
type_cmd "curl -s localhost:8000/health | jq"
printf '\n'
curl -s localhost:8000/health | jq
sleep 2.4

clear_screen
printf "${CYAN}Grounded answer${RESET}\n\n"
type_cmd "curl -s localhost:8000/query --json '{\"question\":\"How long are audit logs retained?\"}' \\" 0.012
type_cont "  | jq '{answer, citations: (.citations|length), retrieved: (.retrieved|length)}'" 0.012
printf '\n'
curl -s localhost:8000/query --json '{"question":"How long are audit logs retained?"}' \
  | jq '{answer, citations: (.citations|length), retrieved: (.retrieved|length)}'
sleep 3.2

clear_screen
printf "${CYAN}Refusal${RESET}\n\n"
type_cmd "curl -s localhost:8000/query --json '{\"question\":\"What is the CEO salary?\"}' \\" 0.012
type_cont "  | jq '{refused, citations: (.citations|length), retrieved: (.retrieved|length)}'" 0.012
printf '\n'
curl -s localhost:8000/query --json '{"question":"What is the CEO salary?"}' \
  | jq '{refused, citations: (.citations|length), retrieved: (.retrieved|length)}'
sleep 2.8

clear_screen
printf "${CYAN}Golden evaluation${RESET}\n\n"
type_cmd "python3 scripts/run_eval.py --fail-under 0.85 | tail -1"
printf '\n'
python3 scripts/run_eval.py --fail-under 0.85 | tail -1
sleep 2.8

clear_screen
printf '\n\n\n'
printf "${BOLD}15/15 golden cases${RESET}  ·  ${BOLD}17 tests${RESET}  ·  ${BOLD}CI green${RESET}\n\n"
printf "${DIM}github.com/dhruv-aswani/enterprise-rag-copilot${RESET}\n"
sleep 8
