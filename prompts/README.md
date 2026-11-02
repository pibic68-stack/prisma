# Registro das conversas com IA

Tudo que o time conversa com o Claude fica guardado aqui, para consulta e para mostrar como o projeto foi feito.

| Caminho | O que é |
|---|---|
| `conversas/` | Conversa completa de cada sessão do Claude Code, atualizada a cada resposta |
| `exportar_conversa.py` | Converte o histórico do Claude Code (.jsonl) em Markdown |
| `hooks/salvar_conversa.sh` | Hook que exporta, faz commit e envia ao GitHub sozinho (ligado em `.claude/settings.json`) |

As conversas do hackathon ficaram no repositório do evento (`pibic68-stack/hackathon-lep-carcara`, pasta `prompts/`).

Conversa feita no chat (app ou claude.ai), sem hooks: exporte o texto e salve em `conversas/`.
