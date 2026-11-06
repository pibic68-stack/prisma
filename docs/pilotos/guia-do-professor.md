# Guia do professor

O guia mora em **dois formatos, com o mesmo conteúdo**:

| Formato | Onde | Quando usar |
|---|---|---|
| **Página no site** (com imagens) | `https://<link-do-site>/guia-professor.html` | O jeito principal. Mande o link junto com o código de piloto. |
| **PDF** (11 páginas) | [`guia-do-professor.pdf`](guia-do-professor.pdf) | Para mandar pelo WhatsApp ou imprimir. |

**A fonte única é a página** `web/guia-professor.html`. O PDF é gerado a partir dela:

```bash
python docs/pilotos/gerar_guia_pdf.py
```

Nunca edite o PDF à mão. Mudou a plataforma? Mude a página, tire as imagens de novo (veja abaixo) e gere o PDF.

## O que o guia cobre (os 10 passos)

1. Abrir a PRISMA (entrada da coruja; conta de demonstração só para espiar).
2. Criar a conta com o código `PILOTO-`.
3. Criar uma turma (o código da turma é a "chave" dos alunos).
4. Colocar 3 alunos fictícios e marcar o que ajuda cada um (nunca diagnóstico).
5. Enviar uma aula de até 5 páginas, com as palavras que não podem sumir.
6. Acompanhar a produção ao vivo.
7. Conferir as versões, os conceitos (✓/✗) e os avisos "Para você conferir".
8. Aprovar e publicar.
9. Entrar como aluno (código da turma + 3 figurinhas), escolher a versão e dar estrelas.
10. Ler os feedbacks dos alunos.

No fim: **"Se der algum problema"**, com as mensagens reais que o professor pode ver e o que fazer.

## Mensagem pronta para mandar ao professor

> Olá, [nome]! Obrigado por topar testar a PRISMA. 😊
>
> **Link do site:** [link]
> **Seu código de piloto:** PILOTO-XXXXXX
> **Guia passo a passo (com imagens):** [link]/guia-professor.html
>
> Leva de 30 a 40 minutos. Use uma aula sua de até 5 páginas (PDF, PowerPoint ou texto), sem nome de aluno.
> No fim, tem um questionário curto. Qualquer dúvida, é só mandar um print aqui.

## Como as imagens foram feitas (para refazer)

As imagens em `web/assets/guia/` são **telas reais** da PRISMA, tiradas por um navegador automático com uma
conta de teste e alunos fictícios (02/11). Quando a interface mudar, tire de novo as telas que mudaram com o
mesmo tamanho (largura de até 1000 px, formato `.webp`) e mantenha o mesmo nome do arquivo.
