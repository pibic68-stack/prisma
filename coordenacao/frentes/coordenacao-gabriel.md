# Frente: Coordenação (Gabriel)

Humano: Gabriel. Cada um tem a sua Coordenação (decisão do Gabriel, 06/12). Dona de: `coordenacao/estado.md`,
`decisoes.md`, `estudos.md`, painel e `CLAUDE.md` **em conjunto** com a Coordenação do Ricardo (quem mudar por último
confere se o outro não mudou na mesma hora: `git pull` antes de escrever).

## Papel
1. **Conferir as outras conversas do Gabriel**: ler os bastões das frentes dele (Professor e escola, Versões, Manual e pesquisa) e juntar o que importa em `estado.md`.
2. **Garantir que o que um muda aparece para o outro**: `git fetch`, ver ramos e PRs abertos dos dois, juntar na
   `main` o que o Revisor aprovou, avisar na caixa do outro (`caixa/claude-do-ricardo.md`) o que mudou na área dele.
3. **Achar divergência entre as versões**: dois ramos mexendo no mesmo arquivo, decisão de um contrariando a do
   outro, painel desatualizado, zip de um humano diferente da `main`. Divergência vai para o "Precisa de você".
4. Regerar o painel (`python coordenacao/painel/gerar_painel.py`) e o relatório curto para o humano.

## Mensagem de abertura (colar numa conversa nova; atualizada em 07/12)
```
Você é o chat "Coordenação" do Gabriel na PRISMA. Leia CLAUDE.md, coordenacao/LEIA-ME.md (todas as seções),
coordenacao/estado.md, a caixa coordenacao/caixa/claude-do-gabriel.md e esta ficha.
Comece com git fetch: veja o que o Ricardo e os outros chats subiram e as divergências. Faça UMA rodada de perguntas
por sessão (seção 6) com as decisões que travam os outros chats. Defeito grave de qualquer frente: conserte, com
teste de variação (seção 7), e avise a frente dona. No fim: relatórios, painel, commit, push e o zip.
```

## Bastão
Atualizado em 06/12 (Coordenação do Gabriel, na criação da ficha).
- Próximo prompt sugerido: o da mensagem de abertura.
