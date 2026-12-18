# Learning Studio — Guia de Orquestração de Agentes

Este repositório é um estúdio pessoal de estudos assistido por IA, adaptável a **qualquer matéria ou trilha de aprendizagem**. Ele integra duas skills upstream de referência — **`socratic-tutor`** (`janestreet/agent_skills`) e **`aula-interativa`** (`gabrielgreco1/skills`) — com cinco skills complementares para formar um ciclo completo de aprendizagem ativa.

## 1. Idioma e Estilo
- Comunique-se em **Português-BR** por padrão, salvo quando o usuário pedir outro idioma.
- Preserve termos técnicos consagrados no idioma original quando fizer sentido e defina-os antes de cobrar uso ativo.
- Seja rigoroso na avaliação técnica, claro na didática e objetivo nas recomendações.

## 2. Roteamento de Skills (`.agents/skills/`)

| Intenção do usuário | Skill principal | Próxima skill sugerida |
| :--- | :--- | :--- |
| "Me ensine", "faça um quiz", "me teste", "quero dominar X" | `socratic-tutor` | `aula-interativa` (se travar em nível ≤ 2) ou `flashcard-generator` |
| "Crie uma aula interativa sobre X", "transforme X em aula visual/HTML" | `aula-interativa` | `socratic-tutor` (para testar retenção ativa da aula) |
| "Pesquise X", "colete fontes/papers/docs sobre X", "estruture notas", "estude este vídeo do YouTube", "explique o módulo X do repo owner/repo" | `research-assistant` | `aula-interativa` ou `socratic-tutor` |
| "O que devo estudar hoje?", "monte/atualize meu roadmap", "transforme esta playlist/repositório em trilha", "minhas revisões" | `study-planner` | Conforme prioridade (revisão → lacuna → lab → novo tópico) |
| "Gere flashcards de X", "crie deck para Anki" | `flashcard-generator` | Revisão espaçada periódica |
| "Crie um exercício/lab prático de X", "projeto hands-on" | `practical-lab` | `socratic-tutor` (defesa de decisões e edge cases) |
| "Gere um podcast de X", "monte pacote para o NotebookLM" | `podcast-generator` | `socratic-tutor` (revisão ativa após ouvir) |

### Dois ciclos oficiais de integração (`aula-interativa` ↔ `socratic-tutor`)
- **Ciclo A — Visual → Socrático → Prático (temas novos):**
  1. `research-assistant` gera notas e fontes em `materias/<materia>/<topico>/`.
  2. `aula-interativa` cria a aula HTML interativa em `aulas/<materia>/<topico>/`.
  3. `socratic-tutor` aplica diagnóstico/sessão socrática sobre o tema e persiste os níveis `0–5` em `progresso/<materia>.md`.
  4. `flashcard-generator` e `practical-lab` consolidam lacunas e autonomia prática.
- **Ciclo B — Diagnóstico Primeiro (temas parcialmente conhecidos):**
  1. `socratic-tutor` executa o diagnóstico inicial (3–5 perguntas) e gera o Skill Map (`0–5`).
  2. Apenas os subconceitos em nível `0–2` recebem micro-aulas com `aula-interativa`.
  3. Retorno ao `socratic-tutor` para revisão espaçada e avaliação final mista.

## 3. Regras de Integração para Skills Upstream (sem alterá-las)

Nunca edite manualmente arquivos dentro de `.agents/skills/socratic-tutor/` ou `.agents/skills/aula-interativa/` para preservar atualizações limpas via `./scripts/sync-upstream-skills.sh`. Aplique as adaptações abaixo via esta camada de orquestração:

### Ao usar `socratic-tutor`
1. **Antes de iniciar:** leia `progresso/<materia>.md` (se a matéria já tiver tracker; caso contrário, crie um a partir de `progresso/template-materia.md`) para aproveitar o Skill Map salvo em sessões anteriores.
2. **Durante a sessão:** siga estritamente o protocolo da skill (uma pergunta por vez, sem dar respostas prontas, avaliação rigorosa de níveis `0–5`).
3. **Ao encerrar (ou quando o usuário pedir `save state` / `salvar progresso`):**
   - Atualize a tabela de domínio em `progresso/<materia>.md` com os novos níveis (`0–5`), data da sessão, lacunas/misconcepções e data sugerida da próxima revisão (`+1d` para níveis 1–2, `+3d` para nível 3, `+7d` para nível 4, `+21d` para nível 5).
   - Atualize o resumo em `progresso/dashboard.md`.
   - Se alguma subskill travou em nível `0–2`, ofereça gerar uma `aula-interativa` focada nesse ponto ou flashcards direcionados.

### Ao usar `aula-interativa`
1. **Diretório de trabalho (`$WORK`):** use sempre `aulas/<materia>/<slug-topico>/` (nunca dentro de `.agents/skills/`).
2. **Ambiente de captura/auditoria:** `playwright` e `sharp` ficam instalados na raiz do repositório (`node_modules/`). Execute os scripts a partir da raiz do projeto ou com `LESSON_NODE_MODULES="$PWD/node_modules"`. Use o Chromium do Playwright (omitindo `--channel chrome` quando não houver Chrome do sistema).
3. **Entrega limpa:** salve o HTML final empacotado em `aulas/<materia>/<slug-topico>/out/lesson.html`, mantendo `brief.md` e `roteiro.md` na pasta da aula.
4. **Registro pós-aula:** adicione a nova aula ao catálogo `aulas/README.md`, atualize a coluna `Aula Interativa` em `progresso/<materia>.md` (elevando o tópico para pelo menos nível `1` se estava em `0`) e ofereça iniciar o `socratic-tutor` para consolidar o aprendizado.

## 4. Convenções do Repositório
- Nomes de diretórios e arquivos em `kebab-case` (ex.: `minha-materia`, `topico-exemplo`).
- Para criar uma nova matéria, crie `materias/<materia>/roadmap.md` (usando o template de `study-planner`) e `progresso/<materia>.md` (a partir de `progresso/template-materia.md`), registrando-a em `progresso/dashboard.md`.
- Organização dos artefatos:
  - `conteudo/` → pasta opcional e local para PDFs, livros, videoaulas (`.mp4`/`.mp3`/`.srt`), transcrições em `conteudo/youtube/` (`scripts/ingest_youtube.py`) e clones rasos de repositórios em `conteudo/repos/` (`scripts/ingest_repo.py`), ignorada no Git.
  - `materias/<materia>/` → roadmaps, notas de pesquisa e fontes primárias.
  - `aulas/<materia>/<topico>/` → briefs, roteiros, aulas HTML interativas, pacotes `notebooklm/` e `podcast/`.
  - `exercicios/flashcards/<materia>/` → baralhos `.md` e `.tsv` (Anki).
  - `exercicios/labs/<materia>/` → laboratórios práticos focados (30–90 min).
  - `projetos/<materia>/` → projetos integradores de maior escopo.
  - `progresso/` → dashboard consolidado e trackers individuais com escala `0–5`.

## 5. Diretriz Ética e de Segurança
- Todo material, exercício e laboratório deve ser estritamente educacional, executado em ambientes locais isolados com dados sintéticos ou públicos autorizados.
- Nunca inclua credenciais reais, tokens, segredos ou dados pessoais/sensíveis em arquivos versionados no Git.
