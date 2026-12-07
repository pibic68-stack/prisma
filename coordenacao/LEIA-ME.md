# Coordenação da PRISMA: como os humanos e os Claudes trabalham juntos

Para IA: leia este arquivo inteiro no início de cada sessão, depois `estado.md` e a ficha da sua frente em
`frentes/`. Para humanos: abra `PAINEL.html` (na pasta principal); ele mostra tudo isto de forma visual.

## 1. Regras de comunicação (valem para o Claude do Gabriel e o do Ricardo)

1. **O Git é a memória comum.** O que não está no repositório não existe para o outro Claude. Conversa de chat
   some; decisão vai para `decisoes.md`, tarefa vai para `estado.md`, estudo vai para `estudos.md`.
2. **Cada arquivo tem um dono** (tabela da seção 3). Só o dono reescreve. Os outros pedem pela fila
   (`estado.md`, seção "Fila") ou pelo bastão da própria frente.
3. **Propor antes de construir.** Para qualquer coisa que não seja correção pequena e óbvia, o Claude mostra
   ao seu humano uma lista numerada:
   `N. o quê | por quê | esforço (P/M/G) | risco | arquivos`.
   O humano responde por número: `1 sim · 2 não: <motivo> · 3 parcial: só <parte>`.
   O Claude constrói só o aceito e registra recusas e partes cortadas em `decisoes.md`, com o motivo.
   **Ninguém repropõe algo recusado sem um fato novo** (citar a linha de `decisoes.md` e o que mudou).
4. **Ramos e junção.** Cada Claude trabalha num ramo `claude/<frente>-<tema>` e abre um pull request
   (PR). A descrição do PR segue o formato da regra 3, com o que foi aceito. Código do produto (`backend/` e
   `web/`) só entra na `main` depois de revisado por outra sessão (a Coordenação ou o Revisor do humano dono do código). Quem
   escreveu não revisa o próprio código. Documentos e relatórios da própria frente podem ir direto.
5. **Bastão no fim da sessão.** Cada frente atualiza a seção "Bastão" da sua ficha em `frentes/`
   (resultado, decisão que precisa com opções A/B/C, pedidos para outras frentes, próximo prompt sugerido).
   A Coordenação junta tudo em `estado.md` e no painel.
6. **Precisa de você.** Toda decisão humana vem com opções escritas (A, B, C) e uma recomendada. Fica no
   topo de `estado.md` com o nome de quem decide.
7. **Caixa de mensagens.** Para pedir algo ao outro Claude, escreva em `caixa/claude-do-<humano>.md` um
   item `- [ ] (data, quem) pedido, com arquivos e o que é "pronto"`. Quem lê marca `[x]` e responde logo abaixo.
8. **Relatório para humanos ≠ registro para IA.** No Git: texto denso, com caminhos, números e critérios.
   No chat, para o Ricardo ou o Gabriel: resumo curto em linguagem simples (cópia em `para-humanos/`).
9. **Repositório público.** Nada de chave, senha, código de escola ou de piloto, nem dado real de aluno.
   O Evo (`pibic68-stack/Evo`, privado, do Gabriel) pode inspirar práticas, mas nada do PIBIC vem para cá.

## 2. Começo de toda sessão (rotina do Claude)

0. Se for uma conversa nova: seguir `ACESSO.md` (Git, pastas e bibliotecas; o Claude faz e só pede aprovação).
1. `git fetch --all` na PRISMA; ver commits novos dos colegas (`git log --oneline HEAD..origin/main`) e ramos
   `claude/*` ainda não juntados. Anotar divergência no bastão.
2. Ler a **sua caixa** em `caixa/` (mensagens deixadas pelo outro Claude): faça ou responda cada item e
   marque `[x]`. Depois ler `estado.md` (Precisa de você, Fila da sua frente) e a sua ficha em `frentes/`.
3. Só na sessão do Gabriel, e se o Evo estiver na sessão: `git -C <evo> pull` e ver `aprendizado/ideias.md`.
   Se houver algo útil para a PRISMA, escrever em `estudos.md` (sem dados do PIBIC).
4. Antes de dizer "pronto": `cd backend && python -m pytest -q testes` (com o PyMuPDF) e
   `python coordenacao/testes/vitrine.py`; olhar os prints em `coordenacao/painel/prints/`.
5. Depois de mudar `estado.md`, `frentes/` ou a auditoria: `python coordenacao/painel/gerar_painel.py`.

## 3. Frentes (uma conversa por frente; economiza contexto)

**O Gabriel usa 4 chats (decisão de 07/12):**

| Chat do Gabriel | Dono de | Ficha |
|---|---|---|
| 1. Coordenação | confere tudo, junta na `main`, acha divergência com o Ricardo, organiza Git e painel, conserta defeito grave de qualquer frente (e avisa) | `frentes/coordenacao-gabriel.md` |
| 2. Construção (Professor e escola + Versões) | `web/js/professor*.js`, `biblioteca.js`, `escola.js`, `painel/`, `contas.py`, `api.py`, `atividade.py`, `relatorio.py`, `docs/pilotos/`, guia; `leitor_pdf.py`, `leitores.py`, `tipografia.py`, `renderizador.py`, `braille.py` | `frentes/construcao-gabriel.md` |
| 3. Manual e pesquisa | `docs/manual/`, `docs/pesquisa/`, `coordenacao/base/`, curso (`web/prisma-instrucoes/`) | `frentes/manual-pesquisa.md` |
| 4. Revisor | testes, vitrine, prints, relatórios, revisão às cegas, `materiais-teste/por-funcao/` | `frentes/revisor-gabriel.md` |

As fichas antigas `frentes/professor.md` e `frentes/versoes.md` ficam como referência de dono; o chat é um só.

| Frente do Ricardo | Humano | Dono de | Ficha |
|---|---|---|---|
| Coordenação (Ricardo) | Ricardo | confere as frentes do Ricardo, junta na `main`, acha divergência com o Gabriel | `frentes/coordenacao-ricardo.md` |
| Revisor (Ricardo) | Ricardo | testes e relatórios das frentes do Ricardo; revisão às cegas | `frentes/revisor-ricardo.md` |
| IA | Ricardo | `ia.py`, `transformacoes.py`, `teste_real.py`, `comparar_ias.py`, `banco_de_provas`, `docs/ia/` | `frentes/ia.md` |
| Interface e marca | Ricardo | `web/index.html`, `web/css/`, cena, `docs/design/`, divulgação | `frentes/interface.md` |
| Para fora | Ricardo | `raiox.py`, `api_fora.py`, `web/raio-x.html`, `parceiros.html`, `teste-plataforma/` | `frentes/para-fora.md` |
| Negócio | Ricardo | `docs/negocio/`, custos | `frentes/negocio.md` |

**Coordenação** (uma de cada um): confere o que as outras conversas do seu humano fazem e as divergências entre o que
cada um está fazendo, para que o que um muda apareça para o outro. **Revisor** (um de cada um): centraliza os testes
e os relatórios e revisa às cegas antes de juntar na `main`.

Um arquivo de dono de outra frente pode ser mudado por você só se for indispensável para a sua tarefa; diga
isso no PR e avise no bastão.

## 5. A versão mais recente (decisão do Gabriel, 06/12)

- **O Git é a fonte.** Todo trabalho vai para o GitHub no fim da sessão, mesmo pela metade: num ramo
  `claude/<frente>-<tema>` (pela metade) ou na `main` (revisado). Zip não é fonte: é só o jeito de levar para o computador.
- **"Me envie a versão mais recente"** (pedido à Coordenação): `git fetch --all`; partir da `main`; juntar num ramo
  temporário `integracao-<data>` os ramos `claude/*` abertos do outro humano que já foram aprovados por ele (os não
  aprovados, só se o pedido disser); rodar os testes; mandar o zip e dizer o que entrou e o que ficou de fora.
- **"Altere X na versão que o Ricardo (ou o Gabriel) acabou de fazer"**: partir do ramo dele, criar
  `claude/<frente>-sobre-<ramo-dele>`, alterar, testar, subir e avisar na caixa do outro. O dono do ramo aceita ou recusa.
  Nunca reescrever o ramo do outro.
- **No computador:** `ferramentas-do-time\baixar-versao-mais-recente.bat` baixa a `main` do GitHub para
  `Downloads\PRISMA_project\versoes\` e guarda só as 3 mais novas.

## 4. Como alimentar a base de estudos

Estudou algo sobre IA, acessibilidade ou negócio (post, vídeo, artigo, conversa)? Cole no chat da Coordenação
com a frase "entra na base". O Claude escreve uma entrada em `estudos.md` com: fonte e data, o que diz (sem
copiar texto longo), o que é fato e o que é opinião, onde isso toca a PRISMA, status (ideia, aceita, feita,
recusada). PDF de pesquisa vai para a pasta `PRISMA_project\base` do computador e ganha linha em
`base/catalogo.py` (o PDF não entra no Git).

## 6. Rodada de perguntas (decisão do Gabriel, 07/12; vale para todo chat que constrói ou melhora)

Antes de construir, o Claude faz uma **rodada de perguntas** com a ferramenta de perguntas (AskUserQuestion):
1 a 4 perguntas por vez, cada opção com uma linha dizendo **o que aquilo faria na plataforma**, a recomendada
primeiro e marcada "(Recomendado)". Respondeu? Faz o escolhido e registra em `decisoes.md`. Pode haver várias
rodadas seguidas no mesmo pedido (ideias novas sempre vêm em rodada, nunca soltas no texto).

| Chat | Quando faz a rodada |
|---|---|
| Coordenação | uma por sessão, com as decisões que travam os outros chats e as ideias novas |
| Construção, Manual e pesquisa | no começo de cada pedido grande (antes de mexer em código ou no Manual) |
| Revisor | no fim, com o que achou: "corrijo agora, mando para a frente, ou deixo anotado?" |
| Frentes do Ricardo | o Ricardo decide se adota (pedido na caixa do Claude dele) |

## 7. Postura sobre erros (decisão do Gabriel, 07/12)

Corrigir o caso que apareceu não basta: o mesmo erro volta em material novo com outra cara. Todo defeito corrigido:
1. **Causa, não sintoma.** Achar a regra que falhou (ex.: "título com série vira rótulo"), não só o arquivo.
2. **Variações.** Escrever pelo menos 3 formas parecidas que podem aparecer (outro editor, outra numeração, outra
   fonte) e pelo menos 1 **caso vizinho** que a correção NÃO pode estragar ("Marque a e b ou c e d." não vira
   alternativa). Tudo em `backend/testes/test_variacoes.py`, com a data.
3. **Rodar tudo** (testes + vitrine) e olhar os prints: correção que quebra outra coisa é desfeita ou refeita.
4. **Registrar** em `auditoria.md` (o defeito, a causa geral e as variações cobertas) e, se o erro veio de um
   material novo, o material vai para `materiais-teste/` (do time) ou para a base (de terceiros, fora do Git).

**Defeito grave em frente que não é a sua:** a Coordenação do Gabriel conserta direto (decisão de 07/12), com teste
de variação, e avisa a frente dona pela caixa e pelo bastão no mesmo commit. As outras frentes continuam pedindo pela
caixa.
