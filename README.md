# Learning Studio

Template de estúdio pessoal de estudos assistido por IA, adaptável a **qualquer área do conhecimento** (programação, ciência de dados, matemática, idiomas, sistemas distribuídos, finanças, etc.).

O repositório integra duas skills open-source de referência em um fluxo pedagógico completo:

- **[`socratic-tutor`](https://github.com/janestreet/agent_skills)** (Jane Street) — tutoria socrática rigorosa com diagnóstico inicial, mapa de habilidades (`0–5`), uma pergunta por vez, revisão espaçada e avaliação final.
- **[`aula-interativa`](https://github.com/gabrielgreco1/skills/tree/main/aula-interativa)** (Gabriel Greco) — produção de aulas interativas em HTML autossuficiente com simulações, diagramas animados, gaveta de fontes e auditoria visual automatizada via Playwright.

Compatível nativamente com **Antigravity** (`.agents/skills/` + `AGENTS.md`) e **Claude Code** (via symlinks `.claude/skills` + `CLAUDE.md`).

---

## Como Começar

```bash
# 1. Clone o repositório
git clone https://github.com/MarcosMob/Learning-Studio.git
cd Learning-Studio

# 2. Instale as dependências de auditoria visual da aula-interativa (Playwright + Sharp)
npm install
npx playwright install chromium

# 3. Valide o ambiente
npm run check:aula-env

# 4. (Recomendado) Crie o ambiente Python para podcasts (.mp3) e ingestão de vídeos/playlists do YouTube
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

*(Opcional)* Crie uma pasta local `conteudo/` (já listada no `.gitignore`) para colocar seus próprios PDFs, livros e videoaulas (`.mp4`/`.mp3`/`.srt`), ou armazenar automaticamente transcrições do YouTube (`conteudo/youtube/`) e clones rasos de repositórios (`conteudo/repos/`) sem subir arquivos pesados ao Git.

---

## Estrutura do Projeto

```text
Learning-Studio/
├── AGENTS.md                   # Regras de orquestração e integração entre skills
├── CLAUDE.md -> AGENTS.md      # Compatibilidade com Claude Code
├── package.json                # Playwright + Sharp para auditoria da aula-interativa
├── requirements.txt            # Dependências Python (.venv): edge-tts, yt-dlp, youtube-transcript-api
├── scripts/
│   ├── sync-upstream-skills.sh # Sincroniza socratic-tutor e aula-interativa
│   ├── ingest_youtube.py       # Extrai metadados e transcrições de vídeos e playlists do YouTube
│   └── ingest_repo.py          # Faz clone raso (--depth 1 / sparse) de repos GitHub e gera repo-map.md
├── .agents/skills/             # Fonte única de verdade das 7 skills
│   ├── socratic-tutor/         # [Upstream] janestreet/agent_skills
│   ├── aula-interativa/        # [Upstream] gabrielgreco1/skills
│   ├── research-assistant/     # Pesquisa estruturada com fontes primárias
│   ├── study-planner/          # Planejamento de trilhas e revisões espaçadas
│   ├── flashcard-generator/    # Flashcards em Markdown + exportação Anki (.tsv)
│   ├── practical-lab/          # Laboratórios práticos reproduzíveis
│   └── podcast-generator/      # Podcasts em .mp3 (edge-tts) e pacotes para NotebookLM
├── .claude/skills -> ../.agents/skills
├── materias/                   # Roadmaps e notas por matéria (crie as suas aqui)
├── aulas/                      # Aulas interativas HTML geradas
├── exercicios/                 # Flashcards (Markdown/Anki) e labs focados
├── projetos/                   # Projetos práticos integradores
└── progresso/                  # Dashboard e Skill Maps persistidos (0–5)
```

---

## Como Usar no Dia a Dia

### 1. Criar sua primeira trilha de estudos
> *"Use o `study-planner` para criar uma matéria `estruturas-de-dados` com roadmap inicial e tracker em `progresso/`."*

### 2. Aprender um tema novo (Ciclo A — Visual → Socrático → Prático)
1. **Pesquisar:** *"Pesquise sobre `<tópico>` e estruture notas em `materias/<materia>/<topico>/`."* (`research-assistant`)
2. **Visualizar:** *"Crie uma aula interativa sobre `<tópico>` em português, profundidade 2."* (`aula-interativa`)
3. **Dominar ativamente:** *"Agora me ensine e me teste sobre `<tópico>` com o `socratic-tutor`."* (`socratic-tutor`)
4. **Fixar e praticar:** *"Gere flashcards das minhas lacunas"* (`flashcard-generator`) ou *"Crie um lab prático sobre `<tópico>`"* (`practical-lab`).

### 3. Diagnóstico direto (Ciclo B — para temas que você já conhece)
> *"Quero dominar `<tópico>` — comece pelo diagnóstico do `socratic-tutor`."*  
O agente mapeia seus níveis `0–5` e gera micro-aulas com `aula-interativa` apenas nos subconceitos em que você travar.

### 4. Estudar a partir de vídeos e playlists do YouTube (ou videoaulas locais)
Além de PDFs e livros colocados em `conteudo/`, o estúdio suporta **vídeos únicos do YouTube**, **playlists inteiras** e **videoaulas locais** (`.mp4`, `.mp3`, `.srt`, `.vtt`):

- **Vídeo único → notas, aula interativa e flashcards:**
  > *"Extraia a transcrição deste vídeo do YouTube (`<URL>`), estruture notas em `materias/<materia>/<topico>/` e gere uma aula interativa."*  
  O agente usa `scripts/ingest_youtube.py` para baixar metadados e transcrição com timestamps em `conteudo/youtube/<slug>/` (sem baixar arquivos de vídeo pesados) e conduz o ciclo completo.
- **Playlist inteira → roadmap automático + estudo por módulo:**
  > *"Use o `study-planner` para transformar esta playlist do YouTube (`<URL_PLAYLIST>`) em uma matéria com roadmap e tracker de progresso."*  
  O script mapeia todos os vídeos em ordem (`--metadata-only`), gera `materias/<materia>/roadmap.md` + `progresso/<materia>.md`, e transcreve cada módulo sob demanda conforme você avança.
- **Videoaulas locais:** coloque o arquivo (`.mp4`, `.mp3`, `.srt`, `.vtt`) em `conteudo/` e peça ao agente para destrinchar o conteúdo.

### 5. Estudar a partir de repositórios GitHub (arquitetura e código real)
Você também pode informar `owner/repo` ou uma URL do GitHub para aprender como um projeto real funciona por dentro:

- **Clone raso + mapa de módulos (`scripts/ingest_repo.py`):** faz `git clone --depth 1` (sem histórico pesado) em `conteudo/repos/<owner>-<repo>/repo/` e gera `repo-map.md` (linguagens, módulos de topo, pontos de entrada, árvore resumida e prévia do README).
- **Repositórios grandes → roadmap dedicado por módulo/fluxo:** em projetos extensos, o ideal é estudar um recorte específico (ex.: *"como funciona o sistema de autenticação"* ou *"como o roteamento funciona"*), em vez de ler tudo de uma vez. Use `--subdir` (sparse-checkout) e `--focus` junto ao `study-planner`:
  > *"Use `scripts/ingest_repo.py` em `fastapi/fastapi` com foco em `routing`, leia `repo-map.md` e monte um roadmap dedicado no `study-planner` para eu dominar o roteamento passo a passo."*
- **Repositórios privados:** passe `--private` para autenticar usando `gh_token` do `.env` (sem gravar o token no Git).
- **Ciclo completo sobre código real:** a partir do roadmap, o `research-assistant` gera notas citando arquivos e linhas reais, seguido de `aula-interativa`, `socratic-tutor` e `flashcard-generator`.

### 6. Gerar podcast em áudio (`podcast-generator` — MP3 direto ou NotebookLM)
A skill **`podcast-generator`** suporta dois fluxos complementares salvos dentro da pasta da aula (`aulas/<materia>/<topico>/`):

- **Modo 1 — Áudio `.mp3` automatizado no terminal (`podcast/`):**
  > *"Use o `podcast-generator` para criar um podcast em MP3 sobre `<tópico>` em diálogo entre dois apresentadores."*  
  Gera `roteiro-podcast.json`, sintetiza o diálogo em vozes neurais PT-BR com `edge-tts` em `podcast/<topico>.mp3` e salva a transcrição em Markdown (`podcast/<topico>.md`).
- **Modo 2 — Pacote pronto para o Google NotebookLM (`notebooklm/`):**
  > *"Use o `podcast-generator` para montar o pacote de fontes e prompts do NotebookLM para `<tópico>`."*  
  Organiza notas, roteiro e apostila PDF (opcional) em `notebooklm/` junto com `PROMPT-NOTEBOOKLM.md` (prompts prontos de *Deep Dive*, *Debate/Caça-mitos* e chat guiado para colar no *Audio Overview*).

### 7. Retomar nos dias seguintes
> *"O que devo estudar hoje?"*  
O `study-planner` consulta `progresso/dashboard.md` e prioriza revisões espaçadas vencidas, lacunas abertas, labs pendentes e novos tópicos.

---

## Comandos Úteis

```bash
# Atualizar as skills upstream (socratic-tutor e aula-interativa)
npm run sync:skills

# Verificar ambiente Playwright + Sharp para a aula-interativa
npm run check:aula-env

# Rodar testes internos do player e das ferramentas da aula-interativa
npm run test:aula-player
npm run test:aula-tools

# Instalar/atualizar dependências Python (.venv)
.venv/bin/pip install -r requirements.txt

# Extrair transcrição de um vídeo único do YouTube (salva em conteudo/youtube/<slug>/)
.venv/bin/python scripts/ingest_youtube.py "https://www.youtube.com/watch?v=<VIDEO_ID>"

# Mapear uma playlist inteira sem baixar transcrições (para gerar roadmap no study-planner)
.venv/bin/python scripts/ingest_youtube.py "https://www.youtube.com/playlist?list=<PLAYLIST_ID>" --metadata-only

# Extrair transcrições de um intervalo específico de vídeos de uma playlist (ex.: vídeos 1 a 5)
.venv/bin/python scripts/ingest_youtube.py "https://www.youtube.com/playlist?list=<PLAYLIST_ID>" --range 1-5 --lang pt,pt-BR,en

# Clonar de forma rasa um repositório GitHub e gerar repo-map.md em conteudo/repos/<owner>-<repo>/
python3 scripts/ingest_repo.py "pallets/flask"

# Para repositórios grandes: baixar apenas um subdiretório (sparse-checkout) com foco em um fluxo
python3 scripts/ingest_repo.py "fastapi/fastapi" --subdir fastapi --focus routing

# Clonar repositório privado usando gh_token do .env (sem salvar credenciais no Git)
python3 scripts/ingest_repo.py "meu-usuario/meu-repo-privado" --private

# Sintetizar um podcast .mp3 manualmente a partir de um roteiro JSON
.venv/bin/python .agents/skills/podcast-generator/scripts/generate_podcast.py \
  aulas/<materia>/<topico>/podcast/roteiro-podcast.json \
  --out aulas/<materia>/<topico>/podcast/<topico>.mp3
```

---

## Créditos e Licenças Upstream

As skills importadas mantêm seus respectivos repositórios, commits e licenças registrados em [`.agents/skills/UPSTREAM.md`](./.agents/skills/UPSTREAM.md):
- `socratic-tutor`: [janestreet/agent_skills](https://github.com/janestreet/agent_skills) (MIT License)
- `aula-interativa`: [gabrielgreco1/skills](https://github.com/gabrielgreco1/skills)
