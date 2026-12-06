# Frente: Coordenação (Ricardo)

Humano: Ricardo. Cada um tem a sua Coordenação (decisão do Gabriel, 06/12). Dona de: `coordenacao/estado.md`,
`decisoes.md`, `estudos.md`, painel e `CLAUDE.md` **em conjunto** com a Coordenação do Gabriel (quem mudar por último
confere se o outro não mudou na mesma hora: `git pull` antes de escrever).

## Papel
1. **Conferir as outras conversas do Ricardo**: ler os bastões das frentes dele (IA, Interface e marca, Para fora, Negócio) e juntar o que importa em `estado.md`.
2. **Garantir que o que um muda aparece para o outro**: `git fetch`, ver ramos e PRs abertos dos dois, juntar na
   `main` o que o Revisor aprovou, avisar na caixa do outro (`caixa/claude-do-gabriel.md`) o que mudou na área dele.
3. **Achar divergência entre as versões**: dois ramos mexendo no mesmo arquivo, decisão de um contrariando a do
   outro, painel desatualizado, zip de um humano diferente da `main`. Divergência vai para o "Precisa de você".
4. Regerar o painel (`python coordenacao/painel/gerar_painel.py`) e o relatório curto para o humano.

## Mensagem de abertura (colar numa conversa nova)
```
Você é a Coordenação do Ricardo na PRISMA. Siga coordenacao/ACESSO.md para ter o Git e as pastas.
Leia CLAUDE.md, coordenacao/LEIA-ME.md, coordenacao/estado.md, a sua caixa
(coordenacao/caixa/claude-do-ricardo.md) e coordenacao/frentes/coordenacao-ricardo.md.
Faça a rotina do começo de sessão e me mostre: o que as minhas frentes fizeram, o que o Gabriel mudou,
divergências e o "Precisa de você". Não construa nada sem a lista numerada.
```

## Bastão
Atualizado em 06/12 (Coordenação do Gabriel, na criação da ficha).
- Próximo prompt sugerido: o da mensagem de abertura.
