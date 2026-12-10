# Pacote NotebookLM — <Título do Tópico>

## 1. Arquivos desta pasta para enviar ao NotebookLM
Acesse [notebooklm.google.com](https://notebooklm.google.com/), crie um notebook chamado **`<Matéria> · <Título do Tópico>`** e faça upload dos arquivos desta pasta:

1. `01-notas-<topico>.md` — notas estruturadas com modelo mental, vocabulário, caso concreto e armadilhas.
2. `02-roteiro-aula-interativa.md` *(se houver)* — roteiro da aula visual mantendo o mesmo caso único.
3. `03-apostila-aula-<topico>.pdf` *(opcional)* — apostila PDF gerada pela `aula-interativa`.
4. `04-livro-<topico>.pdf` *(opcional, ignorado no Git)* — recorte local de páginas do material de referência em `conteudo/`.

---

## 2. Prompts prontos para o *Audio Overview* (botão **Customize**)

### Opção A — Episódio Principal (*Deep Dive* · 10–15 min)
Copie e cole no campo **Customize** do *Audio Overview* (idioma: **Português — Brasil**):

```text
Gere o episódio em Português do Brasil (PT-BR), com tom natural, didático e rigoroso na medida certa — como uma conversa entre um especialista experiente e um estudante curioso que está construindo a base do zero.

Use o caso concreto principal das fontes (<descrever caso único>) como fio condutor do começo ao fim, definindo cada termo técnico antes de cobrá-lo.

Cubra obrigatoriamente nesta ordem:
1. <Bloco / Conceito 1>
2. <Bloco / Conceito 2>
3. <Bloco / Conceito 3>
4. <Bloco / Conceito 4>

Feche recapitulando as principais ideias práticas para aplicar no dia a dia. Evite floreios de marketing; priorize clareza, causa e efeito, exemplos concretos e perguntas provocativas entre os apresentadores.
```

---

### Opção B — Episódio de Revisão & Pegadinhas (*Debate* · 5–8 min)
Ideal para ouvir antes da sessão do `socratic-tutor`:

```text
Gere um episódio curto (5 a 8 minutos) em Português do Brasil no formato de revisão rápida e "caça-mitos" sobre <Título do Tópico>.

Um apresentador defende 5 afirmações comuns porém erradas, e o outro desmonta cada uma usando argumentos concretos das fontes:
1. "<Mito ou erro comum 1>"
2. "<Mito ou erro comum 2>"
3. "<Mito ou erro comum 3>"
4. "<Mito ou erro comum 4>"
5. "<Mito ou erro comum 5>"

Encerre lançando 3 perguntas relâmpago para o ouvinte testar a própria memória.
```

---

## 3. Prompt extra para o Chat do NotebookLM
```text
Com base exclusivamente nas fontes enviadas, crie 3 cenários inéditos de aplicação ou diagnóstico sobre <Título do Tópico> e me faça um por vez. Aguarde minha resposta antes de revelar o gabarito e explicar o porquê.
```
