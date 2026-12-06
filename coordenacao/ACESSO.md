# Acesso: o que toda conversa nova faz sozinha (Git, pastas, bibliotecas)

Para o Claude: faça os passos abaixo **antes** de responder ao primeiro pedido. Você mesmo chama as ferramentas; o
humano só aprova as janelinhas de permissão. Não peça para ele colar caminho, chave ou senha no chat.
Este arquivo também está no Projeto do Claude "Carcará 3301" (documento `claude/LEIA-PRIMEIRO.md`), para conversas
que ainda não têm o Git.

## Passo 1: Git (os repositórios)
1. `mcp__claude-code-remote__add_repo` com owner `pibic68-stack`, repo `prisma`, access `push`. Clone como a resposta da
   ferramenta mandar (em `/home/claude/prisma`) e chame `register_repo_root`.
2. Só nas conversas do Gabriel: o mesmo com `Evo` (access `read`, em `/home/claude/evo`). O Evo é privado e é do PIBIC:
   nada de lá entra na PRISMA, só ideias de organização (`coordenacao/estudos.md`).
3. Configure o autor: `git config user.name Claude && git config user.email noreply@anthropic.com`.
4. Se a ferramenta disser que o repositório não está liberado: explique ao humano que ele precisa ligar o GitHub em
   claude.ai > Configurações > Conectores e dar acesso ao repositório `pibic68-stack/prisma`; pergunte de novo.

## Passo 2: pastas do computador (só quando a conversa está ligada ao app do Claude no computador)
1. `mcp__remote-devices__get_device_info`: veja as pastas ligadas.
2. Peça, numa só janela (`device_request_folder_access`), as pastas que a sua frente usa:

| Humano | Pasta | Para quê |
|---|---|---|
| Gabriel | `C:\Users\adler\Downloads\hack` | PDFs de pesquisa antigos, PyMuPDF para Linux (`pymupdf-linux/`) |
| Gabriel | `C:\Users\adler\Downloads\PRISMA_project` | base de pesquisa organizada, zips para o Ricardo |
| Gabriel | `C:\Users\adler\AppData\Local\Programs\Python\Python312\Lib\site-packages` | só o Revisor: copiar FastAPI e python-multipart |
| Ricardo | (escreva aqui na 1ª vez: a pasta da PRISMA e a dos materiais) | |

3. Sem o app ligado: diga ao humano para abrir esta conversa no app do Claude no computador e mandar uma mensagem.

## Passo 3: bibliotecas que o ambiente não baixa (a internet do ambiente é fechada)
- PyMuPDF: `device_stage_files` de `hack\pymupdf-linux\pymupdf-2.1-cp311-abi3-manylinux_2_28_x86_64.whl` e
  `pip install --no-index --no-deps --break-system-packages <arquivo>`. Sem ele, os testes do leitor não valem.
- FastAPI (só para rodar os testes da API e tirar prints do site): copie as pastas `fastapi`, `python_multipart`,
  `multipart` e `annotated_doc` do `site-packages` do Windows para `/usr/local/lib/python3.13/site-packages/`
  (são Python puro). Confira com `python3 -c "import fastapi"`.
- A IA de verdade (Google) é bloqueada neste ambiente: o teste com IA real roda no computador do humano
  (`ferramentas-do-time\testar-com-ia-de-verdade.bat`). A chave fica na página Administração, nunca no chat.

## Passo 4: começar
`CLAUDE.md` > `coordenacao/LEIA-ME.md` > a sua caixa (`coordenacao/caixa/`) > `coordenacao/estado.md` > a ficha da
sua frente em `coordenacao/frentes/`. Painel para humanos: `PAINEL.html` (e a cópia online, link em `estado.md`).
