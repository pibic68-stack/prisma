# PRISMA · Plataforma de Recursos Inclusivos e Sala de Materiais Acessíveis

> **Uma aula entra e várias versões saem, para todos.** O professor envia o material, o PRISMA cria versões
> acessíveis, o professor aprova e a turma estuda do jeito que aprende melhor.

Time **Carcará 3301** (alunos do IME). Finalista do hackathon de educação da Liga de Empreendedorismo da Praia
Vermelha (**LEPV**, out/2026), com nota máxima em Educação. Este repositório é a continuação do projeto; o do evento
(`hackathon-lep-carcara`) fica congelado como registro.

## O que o PRISMA faz

- **Lê o material como ele é**: PDF (inclusive fórmulas e PDF escaneado), PowerPoint, texto, áudio e vídeo.
- **Aplica o Manual PRISMA** (`docs/manual/padroes.json`: 10 padrões, 51 critérios) e cria as versões:
  - **Padrão** acessível, **Letras grandes** (alto contraste), **Ouvir**, **Texto mais direto** (Leitura Fácil);
  - **Do meu jeito**: uma página só, onde cada aluno liga o que ajuda (texto direto, ouvir, um pedaço por vez,
    mais espaço, letra grande, contraste, símbolos nas cores, Libras pelo VLibras);
  - **Braille**: arquivo pronto para o Braille Fácil (CAP/AEE), com anotações para o transcritor;
  - **Desafios para ir além** (altas habilidades) e **sinais em Libras** por conceito.
- **Confere a IA**: frases curtas, fórmulas protegidas e **conceitos-chave que não podem sumir**; se falhar, plano B
  sem IA e aviso ao professor. **Nada chega ao aluno sem o professor aprovar.**
- **IA trocável**: Gemini, Groq, Cerebras, OpenRouter, GitHub Models, Mistral ou Ollama, uma por tarefa, escolhidas na
  página **Administração**; `comparar-ias.bat` compara as IAs com os critérios do Manual.
- **Contas**: escola, professor (com código da escola, código de piloto, plano Grátis ou Professor+), aluno (código da
  turma + figurinhas, avalia com estrelas) e família.
- **Administração**: escolher a IA, testar, criar códigos de piloto, baixar os dados do piloto e **começar do zero**
  guardando uma cópia.

## Como rodar

**Windows, sem terminal:** dois cliques em `publicar.bat`. Ele instala o que faltar, liga o site e cria um link
público. Na primeira vez, abre a página **Administração** para escolher a IA (veja `docs/ia/trocar-de-ia.md`).

**Terminal (Python 3.10 ou mais novo):**
```bash
cd backend
python -m pip install -r requirements-nuvem.txt
python -m adaptador.api            # http://127.0.0.1:8000  (Administração: /admin.html)
python -m pytest testes            # testes automáticos
```

**Nuvem (link fixo para os professores do piloto):** `DEPLOY.md`.

## Onde está cada coisa

| Pasta | Conteúdo |
|---|---|
| `backend/adaptador/` | servidor (FastAPI): leitores, regras do Manual, IA, braille, conceitos, contas, administração |
| `web/` | site (HTML, CSS e JS puros), painéis, Administração e aba Instruções |
| `docs/manual/` | Manual PRISMA: `padroes.json` (fonte única) e o PDF gerado |
| `docs/pesquisa/` | fontes, lacunas, matriz de barreiras e `acessibilidade-ampliada.md` (braille, Libras, outras) |
| `docs/negocio/` | plano de negócio (v2, com planos de professor), modelo dos números e passos curtos e longos |
| `docs/pilotos/` | o que entregamos a quem testa de fora (hoje: professores) e o que queremos medir |
| `docs/ia/` | como trocar de IA e como comparar as IAs |
| `materiais-teste/` | materiais do time (ciclo da água) e `listas/` (34 listas e fichas, 5 disciplinas) |
| `prompts/` | as conversas com a IA, exportadas sozinhas |
| `CLAUDE.md` | memória do projeto: cada decisão do time, com data |

## Princípios

- **Identificar barreiras, nunca diagnosticar.** O cadastro registra o que ajuda ("letra grande"), não doenças.
- **O professor revisa e aprova** tudo o que a IA gera.
- **Mesmo conteúdo para todos**: muda a forma, não o objetivo de aprendizagem.
- **LGPD**: IA gratuita só com material sem dado de aluno; alunos com apelido; dado real de aluno só com IA paga que
  não treina com o conteúdo.
- **A própria interface é acessível.**
