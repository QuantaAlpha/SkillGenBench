#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${ROOT_DIR}"

REPOS_DIR="${ROOT_DIR}/repos"
mkdir -p "${REPOS_DIR}"

GIT_URL_PREFIX="${REPO2SKILL_GIT_URL_PREFIX:-}"
GIT_CLONE_RETRY="${REPO2SKILL_GIT_CLONE_RETRY:-2}"

REPO_NAMES=(
  "AnimeGANv3"
  "DeOldify"
  "DeScratch"
  "StyleTransfer"
  "SuperResolution"
  "TransparentBackground"
  "Eparse"
  "Faker"
  "FunASR"
  "SpeechBrain"
  "InvisibleWatermark"
  "NeuroKit"
  "PDFPlumber"
  "PyPDF2"
  "Scrapy"
  "Stegano"
  "Trafilatura"
  "VideoPose3D"
  "Docling"
  "Crawl4AI"
  "ScrapeGraphAI"
  "Kokoro"
  "F5TTS"
  "CoquiTTS"
  "Piper"
  "Diffusers"
  "Librosa"
  "MoviePy"
  "Pillow"
  "Remotion"
  "ScikitImage"
  "SoundFile"
)

REPO_URLS=(
  "https://github.com/TachibanaYoshino/AnimeGANv3"
  "https://github.com/jantic/DeOldify"
  "https://github.com/microsoft/Bringing-Old-Photos-Back-to-Life"
  "https://github.com/gordicaleksa/pytorch-neural-style-transfer"
  "https://github.com/idealo/image-super-resolution"
  "https://github.com/plemeri/transparent-background"
  "https://github.com/ChrisPappalardo/eparse"
  "https://github.com/joke2k/faker"
  "https://github.com/modelscope/FunASR"
  "https://github.com/speechbrain/speechbrain"
  "https://github.com/ShieldMnt/invisible-watermark"
  "https://github.com/neuropsychology/NeuroKit"
  "https://github.com/jsvine/pdfplumber"
  "https://github.com/py-pdf/pypdf"
  "https://github.com/scrapy/scrapy"
  "https://github.com/cedricbonhomme/Stegano"
  "https://github.com/adbar/trafilatura"
  "https://github.com/facebookresearch/VideoPose3d"
  "https://github.com/docling-project/docling"
  "https://github.com/unclecode/crawl4ai"
  "https://github.com/ScrapeGraphAI/Scrapegraph-ai"
  "https://github.com/hexgrad/kokoro"
  "https://github.com/SWivid/F5-TTS"
  "https://github.com/idiap/coqui-ai-TTS"
  "https://github.com/rhasspy/piper"
  "https://github.com/huggingface/diffusers"
  "https://github.com/librosa/librosa"
  "https://github.com/Zulko/moviepy"
  "https://github.com/python-pillow/Pillow"
  "https://github.com/remotion-dev/remotion"
  "https://github.com/scikit-image/scikit-image"
  "https://github.com/bastibe/python-soundfile"
)

FAILURES=()
CHECK_FAILURES=()
UPDATED=()
CLONED=()
SKIPPED=()

VERIFY_SUCCESS=0
VERIFY_TOTAL=0

usage() {
  cat <<'EOF'
Usage: bash pre_repos_and_verify.sh [--prepare-only | --verify-only]

Modes:
  default        prepare repos, then run repository verification checks
  --prepare-only clone/update repos and verify checkouts only
  --verify-only  skip repo checkout preparation and run verification checks only
EOF
}

rewrite_url() {
  local url="$1"
  printf '%s%s' "${GIT_URL_PREFIX}" "${url}"
}

record_failure() {
  local name="$1"
  local reason="$2"
  FAILURES+=("${name}: ${reason}")
}

record_check_failure() {
  local name="$1"
  local reason="$2"
  CHECK_FAILURES+=("${name}: ${reason}")
}

update_repo() {
  local dest_dir="$1"
  local default_branch

  git -C "${dest_dir}" fetch --depth 1 origin
  default_branch="$(git -C "${dest_dir}" remote show origin 2>/dev/null | sed -n '/HEAD branch/s/.*: //p')"
  if [[ -z "${default_branch}" ]]; then
    default_branch="$(git -C "${dest_dir}" rev-parse --abbrev-ref HEAD)"
  fi
  git -C "${dest_dir}" checkout "${default_branch}"
  git -C "${dest_dir}" reset --hard "origin/${default_branch}"
  git -C "${dest_dir}" clean -fd
}

clone_repo() {
  local url="$1"
  local dest_dir="$2"
  local attempts=0

  while (( attempts <= GIT_CLONE_RETRY )); do
    if git clone --depth 1 "${url}" "${dest_dir}"; then
      return 0
    fi
    attempts=$((attempts + 1))
    rm -rf "${dest_dir}"
    if (( attempts <= GIT_CLONE_RETRY )); then
      echo "[retry] clone failed, retry ${attempts}/${GIT_CLONE_RETRY}"
      sleep $((attempts * 2))
    fi
  done
  return 1
}

clone_or_update_repo() {
  local url="$1"
  local dest_name="$2"
  local resolved_url
  local dest_dir="${REPOS_DIR}/${dest_name}"

  resolved_url="$(rewrite_url "${url}")"

  if [[ -d "${dest_dir}/.git" ]]; then
    echo "[update] ${dest_name}"
    if update_repo "${dest_dir}"; then
      UPDATED+=("${dest_name}")
    else
      record_failure "${dest_name}" "update failed from ${resolved_url}"
    fi
  elif [[ -e "${dest_dir}" ]]; then
    echo "[skip] ${dest_name}: ${dest_dir} exists but is not a git repo"
    SKIPPED+=("${dest_name}")
  else
    echo "[clone] ${dest_name} <- ${resolved_url}"
    if clone_repo "${resolved_url}" "${dest_dir}"; then
      CLONED+=("${dest_name}")
    else
      record_failure "${dest_name}" "clone failed from ${resolved_url}"
    fi
  fi
}

check_repo() {
  local url="$1"
  local dest_name="$2"
  local dest_dir="${REPOS_DIR}/${dest_name}"
  local head_url
  local head_sha

  if [[ ! -d "${dest_dir}/.git" ]]; then
    record_check_failure "${dest_name}" "missing git checkout at ${dest_dir}"
    return
  fi
  if ! head_sha="$(git -C "${dest_dir}" rev-parse --verify HEAD 2>/dev/null)"; then
    record_check_failure "${dest_name}" "cannot resolve HEAD"
    return
  fi
  head_url="$(git -C "${dest_dir}" remote get-url origin 2>/dev/null || true)"
  if [[ -z "${head_url}" ]]; then
    record_check_failure "${dest_name}" "missing origin remote"
    return
  fi
  echo "[check] ${dest_name}: OK ${head_sha:0:12} (${head_url})"
}

print_network_tips() {
  cat <<'EOF'
Network tips if GitHub clone times out:
- Retry with a proxy, e.g. `HTTPS_PROXY=http://host:port bash pre_repos_and_verify.sh`
- Or set a URL prefix mirror, e.g. `REPO2SKILL_GIT_URL_PREFIX=https://ghproxy.com/ bash pre_repos_and_verify.sh`
- Verify direct access with `git ls-remote https://github.com/<owner>/<repo>`
- If your environment blocks GitHub, pre-clone the repos elsewhere and copy them into `repos/`
EOF
}

run_prepare() {
  FAILURES=()
  CHECK_FAILURES=()
  UPDATED=()
  CLONED=()
  SKIPPED=()

  echo "============================================================"
  echo "repo checkout preparation"
  echo "============================================================"

  for i in "${!REPO_NAMES[@]}"; do
    clone_or_update_repo "${REPO_URLS[$i]}" "${REPO_NAMES[$i]}"
  done

  echo
  echo "[check] verifying repo checkouts under ${REPOS_DIR}"
  for i in "${!REPO_NAMES[@]}"; do
    check_repo "${REPO_URLS[$i]}" "${REPO_NAMES[$i]}"
  done

  echo
  echo "Summary: cloned=${#CLONED[@]} updated=${#UPDATED[@]} skipped=${#SKIPPED[@]} clone_failures=${#FAILURES[@]} check_failures=${#CHECK_FAILURES[@]}"

  if (( ${#FAILURES[@]} > 0 )); then
    printf '%s\n' "${FAILURES[@]}"
  fi
  if (( ${#CHECK_FAILURES[@]} > 0 )); then
    printf '%s\n' "${CHECK_FAILURES[@]}"
  fi

  if (( ${#FAILURES[@]} > 0 || ${#CHECK_FAILURES[@]} > 0 )); then
    echo
    print_network_tips
    return 1
  fi

  echo
  echo "Done. Repo checkouts are under: ${REPOS_DIR}"
}

ok() {
  echo "[ok] $1"
  VERIFY_SUCCESS=$((VERIFY_SUCCESS + 1))
}

fail() {
  echo "[fail] $1"
}

check_file() {
  VERIFY_TOTAL=$((VERIFY_TOTAL + 1))
  if [[ -f "$1" ]]; then
    ok "$2"
  else
    fail "$2 ($1 missing)"
  fi
}

check_cmd() {
  VERIFY_TOTAL=$((VERIFY_TOTAL + 1))
  if bash -lc "$1" >/dev/null 2>&1; then
    ok "$2"
  else
    fail "$2"
  fi
}

run_verify() {
  VERIFY_SUCCESS=0
  VERIFY_TOTAL=0

  echo "============================================================"
  echo "repository verification"
  echo "============================================================"

  check_file "README.md" "README.md exists"
  check_file "docker/Dockerfile.claude" "Dockerfile.claude exists"
  check_file "docker/Dockerfile.claude-heavy" "Dockerfile.claude-heavy exists"
  check_file "scripts/runtime_config.py" "runtime_config.py exists"
  check_file "scripts/pipeline.py" "pipeline.py exists"
  check_file "scripts/run_eval.py" "run_eval.py exists"
  check_file "scripts/claude_runner.py" "claude_runner.py exists"
  check_file "baseline/naive_prompt/generate_skill.py" "naive_prompt baseline exists"
  check_file "baseline/_shared/anthropic_proxy.py" "anthropic_proxy.py exists"

  check_cmd "python3 scripts/run_eval.py --help" "run_eval CLI works"
  check_cmd "python3 scripts/pipeline.py --help" "pipeline CLI works"

  VERIFY_TOTAL=$((VERIFY_TOTAL + 1))
  if grep -q "pytest" docker/Dockerfile.claude; then
    ok "Dockerfile.claude includes pytest"
  else
    fail "Dockerfile.claude missing pytest"
  fi

  echo
  echo "Summary: ${VERIFY_SUCCESS}/${VERIFY_TOTAL} checks passed"
  if [[ "${VERIFY_SUCCESS}" -eq "${VERIFY_TOTAL}" ]]; then
    echo "All checks passed"
    return 0
  fi

  echo "Some checks failed; inspect output above"
  return 1
}

MODE="all"
if [[ $# -gt 1 ]]; then
  usage
  exit 1
fi

if [[ $# -eq 1 ]]; then
  case "$1" in
    --prepare-only)
      MODE="prepare-only"
      ;;
    --verify-only)
      MODE="verify-only"
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      usage
      exit 1
      ;;
  esac
fi

STATUS=0
if [[ "${MODE}" != "verify-only" ]]; then
  run_prepare || STATUS=1
fi
if [[ "${MODE}" != "prepare-only" ]]; then
  run_verify || STATUS=1
fi
exit "${STATUS}"
