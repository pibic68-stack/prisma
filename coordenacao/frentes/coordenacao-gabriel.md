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

## Mensagem de abertura (colar numa conversa nova)
```
Você é a Coordenação do Gabriel na PRISMA. Siga coordenacao/ACESSO.md para ter o Git e as pastas.
Leia CLAUDE.md, coordenacao/LEIA-ME.md, coordenacao/estado.md, a sua caixa
(coordenacao/caixa/claude-do-gabriel.md) e coordenacao/frentes/coordenacao-gabriel.md.
Faça a rotina do começo de sessão e me mostre: o que as minhas frentes fizeram, o que o Ricardo mudou,
divergências e o "Precisa de você". Não construa nada sem a lista numerada.
```

## Bastão
Atualizado em 06/12 (Coordenação do Gabriel, na criação da ficha).
- Próximo prompt sugerido: o da mensagem de abertura.
