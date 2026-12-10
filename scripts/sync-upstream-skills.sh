#!/usr/bin/env bash
set -euo pipefail

# Sincroniza as skills upstream (socratic-tutor e aula-interativa) para .agents/skills/
# mantendo o histórico de commits e licenças em .agents/skills/UPSTREAM.md.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SKILLS_DIR="${REPO_ROOT}/.agents/skills"
UPSTREAM_FILE="${SKILLS_DIR}/UPSTREAM.md"

TMP_DIR="$(mktemp -d)"
cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

mkdir -p "${SKILLS_DIR}"

echo "==> Clonando janestreet/agent_skills..."
git clone --depth 1 https://github.com/janestreet/agent_skills.git "${TMP_DIR}/janestreet"
JS_SHA="$(git -C "${TMP_DIR}/janestreet" rev-parse HEAD)"
JS_DATE="$(git -C "${TMP_DIR}/janestreet" log -1 --format=%ci)"

if [[ ! -d "${TMP_DIR}/janestreet/socratic-tutor" ]]; then
  echo "Erro: pasta socratic-tutor não encontrada em janestreet/agent_skills" >&2
  exit 1
fi

rm -rf "${SKILLS_DIR}/socratic-tutor"
cp -R "${TMP_DIR}/janestreet/socratic-tutor" "${SKILLS_DIR}/socratic-tutor"
if [[ -f "${TMP_DIR}/janestreet/LICENSE" ]]; then
  cp "${TMP_DIR}/janestreet/LICENSE" "${SKILLS_DIR}/socratic-tutor/LICENSE"
fi

echo "==> Clonando gabrielgreco1/skills..."
git clone --depth 1 https://github.com/gabrielgreco1/skills.git "${TMP_DIR}/gabrielgreco1"
GG_SHA="$(git -C "${TMP_DIR}/gabrielgreco1" rev-parse HEAD)"
GG_DATE="$(git -C "${TMP_DIR}/gabrielgreco1" log -1 --format=%ci)"

if [[ ! -d "${TMP_DIR}/gabrielgreco1/aula-interativa" ]]; then
  echo "Erro: pasta aula-interativa não encontrada em gabrielgreco1/skills" >&2
  exit 1
fi

rm -rf "${SKILLS_DIR}/aula-interativa"
cp -R "${TMP_DIR}/gabrielgreco1/aula-interativa" "${SKILLS_DIR}/aula-interativa"
if [[ -f "${TMP_DIR}/gabrielgreco1/LICENSE" ]]; then
  cp "${TMP_DIR}/gabrielgreco1/LICENSE" "${SKILLS_DIR}/aula-interativa/LICENSE"
fi

SYNC_DATE="$(date -u +"%Y-%m-%d %H:%M:%S UTC")"

cat > "${UPSTREAM_FILE}" <<EOF
# Upstream Skills Registry

Este arquivo rastreia as skills importadas de repositórios externos via \`scripts/sync-upstream-skills.sh\`.
Não edite manualmente os arquivos dentro dessas pastas; concentre adaptações locais em \`AGENTS.md\`.

Última sincronização: **${SYNC_DATE}**

| Skill | Repositório de Origem | Subpasta | Commit SHA | Data do Commit |
| :--- | :--- | :--- | :--- | :--- |
| \`socratic-tutor\` | https://github.com/janestreet/agent_skills | \`socratic-tutor/\` | \`${JS_SHA}\` | ${JS_DATE} |
| \`aula-interativa\` | https://github.com/gabrielgreco1/skills | \`aula-interativa/\` | \`${GG_SHA}\` | ${GG_DATE} |

## Como atualizar

\`\`\`bash
./scripts/sync-upstream-skills.sh
\`\`\`
EOF

echo "==> Sincronização concluída!"
echo "    socratic-tutor  @ ${JS_SHA}"
echo "    aula-interativa @ ${GG_SHA}"
