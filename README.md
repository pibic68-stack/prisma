# PRISMA · Plataforma de Recursos Inclusivos e Sala de Materiais Acessíveis

> **Uma aula entra e várias versões saem, para todos.** O professor envia o material, a PRISMA cria versões
> acessíveis, o professor aprova e a turma estuda do jeito que aprende melhor.

Time **Carcará 3301** (alunos do IME): Gabriel Szpigel, Ricardo Coelho, Marianna Nunes e Raphael Bechtinger.
Finalista do hackathon de educação da Liga de Empreendedorismo da Praia Vermelha (**LEPV**, out/2026), com nota
máxima em Educação. Este repositório é a continuação do projeto; o do evento (`hackathon-lep-carcara`) fica
congelado como registro.

## Comece por aqui

> **Só quer usar?** Leia `COMECE-AQUI.txt` (passo a passo) e abra `PAINEL.html` (o que a PRISMA faz, o que
> falta, quem faz o quê). **É um Claude?** Leia `coordenacao/LEIA-ME.md`.

| Você quer… | Vá para |
|---|---|
| **mandar a PRISMA para um professor testar** | [`docs/pilotos/guia-do-professor.md`](docs/pilotos/guia-do-professor.md) (link, PDF e mensagem pronta) |
| saber o que falta para abrir a outras pessoas | [`docs/pilotos/antes-de-abrir.md`](docs/pilotos/antes-de-abrir.md) |
| segurança e cópias de segurança | [`docs/seguranca.md`](docs/seguranca.md) |
| saber o que fazer agora e quem faz | [`docs/pos-evento/README.md`](docs/pos-evento/README.md) (as 8 fases) |
| ligar a PRISMA no seu computador | "Como rodar", logo abaixo |
| colocar o site no ar | [`docs/deploy.md`](docs/deploy.md) |
| entender o código | [`backend/adaptador/LEIA-ME.md`](backend/adaptador/LEIA-ME.md) e [`web/README.md`](web/README.md) |
| ver todas as decisões do time, com data | [`CLAUDE.md`](CLAUDE.md) |

## O que a PRISMA faz

- **Lê o material como ele é**: PDF (inclusive em duas colunas, com tabelas, fórmulas e figuras, e PDF
  escaneado), PowerPoint, texto, áudio e vídeo.
- **Aplica o Manual PRISMA** (`docs/manual/padroes.json`: 10 padrões, 58 critérios) e cria as versões:
  - **Padrão** acessível, **Letras grandes** (alto contraste), **Ouvir**, **Texto mais direto** (Leitura Fácil);
  - **Do meu jeito**: uma página só, onde cada aluno liga o que ajuda (texto direto, ouvir, um pedaço por vez,
    mais espaço, letra grande, contraste, Libras pelo VLibras);
  - **Braille**: arquivo pronto para o Braille Fácil (CAP/AEE);
  - **Desafios para ir além** e **sinais em Libras** por conceito.
- **Confere a IA**: frases curtas, fórmulas protegidas e **conceitos-chave que não podem sumir**. Se a IA falhar,
  plano B sem IA e aviso ao professor. **Nada chega ao aluno sem o professor aprovar.**
- **Desenha bonito, para todos** (04/11): fórmulas como em livro (fração em pé), tabelas de verdade, questões em
  cartões, caixas de "Exemplo" e "Atenção". Libras (VLibras) em todas as versões e no site inteiro.
- **Ajuda quem está fora da escola**: **Raio-x** grátis de páginas e materiais (`/raio-x.html`), **selo** do raio-x
  e **API para plataformas parceiras** (`/parceiros.html`). Envio de vários materiais de uma vez no painel.
- **IA**: hoje só o **Gemini** (o único grátis que faz tudo). Escolhida e testada na página **Administração**.
- **Contas**: escola, professor (código da escola, código de piloto, plano Grátis ou Professor+), aluno (código da
  turma + 3 figurinhas, avalia com estrelas) e família.

## Como rodar

**Windows, sem terminal:** dois cliques em `publicar.bat`. Ele instala o que faltar, liga o site e cria um link
público. Na primeira vez, abre a página **Administração** para ligar a IA (veja `docs/ia/trocar-de-ia.md`).

**Terminal (Python 3.10 ou mais novo):**
```bash
cd backend
python -m pip install -r requirements-nuvem.txt
python -m adaptador.api                       # http://127.0.0.1:8000  (Administração: /admin.html)
python -m unittest discover -s testes         # testes automáticos: tem de terminar com OK
```

## Mapa do repositório

| Pasta ou arquivo | O que é | Quem mais mexe |
|---|---|---|
| `backend/adaptador/` | o servidor: lê o arquivo, aplica o Manual, chama a IA, gera as versões, contas | Gabriel |
| `backend/testes/` | testes automáticos (rodar antes de qualquer entrega) | Gabriel |
| `backend/cache/` | respostas da IA guardadas (de propósito no Git: a demo funciona sem internet) | ninguém à mão |
| `backend/dados/` | banco de contas e materiais **(fora do Git: tem dados de uso)** | ninguém à mão |
| `web/` | o site: página inicial, Entrar, painéis, Administração, **guia do professor**, aba Instruções | Ricardo (visual), Gabriel |
| `docs/` | Manual, pilotos, pós-evento, negócio, ideias, IA, pesquisa (veja `docs/LEIA-ME.md`) | todos |
| `materiais-teste/` | aulas do time (ciclo da água), 34 listas de 5 disciplinas e `novos/` (LaTeX e slides), para testar | todos |
| `prompts/` | as conversas com a IA, exportadas sozinhas (registro) | ninguém à mão |
| `publicar.bat` | liga a PRISMA no Windows e cria o link público | — |
| `ferramentas-do-time/comparar-ias.bat` | compara modelos de IA com os mesmos materiais | Gabriel |
| `ferramentas-do-time/testar-com-ia-de-verdade.bat` | passa os materiais pela IA real e gera um relatório para o Claude analisar | Gabriel |
| `app.py`, `vercel.json`, `requirements.txt` | o site na Vercel | Gabriel |
| `Dockerfile` | o site em qualquer serviço com disco fixo | Gabriel |
| `CLAUDE.md` | memória do projeto: cada decisão do time, com data | todos |

## Princípios

- **Identificar barreiras, nunca diagnosticar.** O cadastro registra o que ajuda ("letra grande"), não doenças.
- **O professor revisa e aprova** tudo o que a IA gera.
- **Mesmo conteúdo para todos**: muda a forma, não o objetivo de aprendizagem.
- **LGPD**: IA gratuita só com material sem dado de aluno; alunos com apelido; dado real de aluno só com IA paga que
  não treina com o conteúdo.
- **A própria interface é acessível** (letra mínima de 14 pt, linhas de até 60 letras, frases de até 20 palavras).
