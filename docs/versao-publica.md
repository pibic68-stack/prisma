# Versão pública: o que entra, o que sai e em que ordem

Escrito em 06/12. **Hoje a PRISMA está em teste privado**: roda no computador do time, com alunos fictícios. O site
da Vercel do hackathon está congelado. Este documento diz o que muda quando a PRISMA abrir para escolas de verdade,
e por quê. Nada daqui foi feito ainda: cada linha precisa do "sim" do Gabriel e do Ricardo.

Como ler: cada item tem **o que é hoje**, **como fica na versão pública** e **para que serve**.

## 1. O que entra, o que sai e o que muda

| Item | Hoje (teste privado) | Na versão pública | Para que serve |
|---|---|---|---|
| Página Administração (`admin.html`) | Abre só no computador da PRISMA, ou de fora com a senha `PRISMA_ADMIN_SENHA` | **Não existe para o público.** O endereço responde "não encontrado". A administração vira um lugar à parte, com login próprio de administrador (2 pessoas do time), segundo fator (código no celular) e registro de quem fez o quê | Quem acha o endereço não descobre que ele existe; uma senha vazada não basta para entrar |
| Contas de demonstração ("Experimentar sem cadastro") | Ligadas no modo público (`PRISMA_DEMO_PUBLICA=1`); senhas sorteadas em `backend/dados/demo.json` | Ficam num **site de demonstração separado** (outro endereço e outro banco), que **zera sozinho toda noite**. No site das escolas, não existem | Ninguém mistura teste com dado de escola; um curioso na demonstração nunca vê nada de verdade |
| Zerar os dados ("reset") | Administração → "Zerar": move tudo para uma pasta de lixo | **Só no site de demonstração**, agendado (de madrugada), com cópia antes e **sem tirar do ar** (a cópia nova sobe ao lado e troca de uma vez). No site das escolas não há zerar geral: só **apagar uma escola** quando ela pedir (LGPD) | Recomeçar a demonstração sem parar o site; nunca apagar escola por engano |
| Cópia de segurança | Automática no computador (`backend/copias/`, 14 mais novas) e, se ligada, numa pasta do Google Drive | No banco da nuvem: **histórico automático** (voltar a qualquer minuto dos últimos 7 dias) + **cópia semanal cifrada** guardada em outro serviço + **teste de restauração todo mês** | Cópia que nunca foi restaurada não é cópia. Duas empresas diferentes: se uma cair, a outra tem |
| Cadastro de professor | Código da escola | Código da escola **e e-mail confirmado** (link no e-mail) | Recuperar a senha por e-mail; saber que a pessoa existe; avisar sobre mudanças |
| Esqueci a senha | Professor: a escola gera um código. Escola: código de recuperação | Professor e escola: **link no e-mail**, válido por 30 minutos, uso único. O código pela escola continua como plano B | Ninguém precisa pedir ajuda ao time para entrar |
| Aluno e família | Código da turma + 3 figurinhas; família com código próprio | **Igual** (criança não tem e-mail). Só muda: o professor pode gerar figurinhas novas se o aluno esquecer | Criança entra sozinha, sem dado pessoal |
| Contato com o time | O guia do professor diz "WhatsApp ou e-mail combinado": é o contato que o time manda **no convite do piloto**, pessoa a pessoa | **Formulário de contato** na página "Ajuda" e um e-mail do projeto (por exemplo, contato@ o domínio da PRISMA). **Nenhum número pessoal no site** | O professor sempre acha onde pedir ajuda; o celular de ninguém do time fica público |
| IA | Gemini gratuito, só com material de domínio público e alunos fictícios | **IA paga que não treina com o conteúdo** (contrato) antes de qualquer aluno real, com limite de uso por escola | LGPD: material com nome de aluno não pode ir para IA que aprende com ele |
| Respostas dos alunos (responder na tela) | Ficam só no aparelho do aluno; a PRISMA não guarda | **Igual.** Se um dia for guardar (para o professor ver), vira decisão nova, com acordo da escola | Menos dado guardado = menos dado para vazar |
| Termos e privacidade | Não existem | **Termos de uso**, **política de privacidade** e **acordo com a escola** (a escola decide; a PRISMA só opera). Encarregado de dados com nome e e-mail | Obrigação da LGPD; a escola precisa assinar antes de usar com alunos reais |
| Erros | O usuário vê um código ("ERR-1234"); o detalhe fica no diário da Administração | **Igual**, e o diário avisa o time por e-mail quando o mesmo erro se repete | Ninguém de fora vê como o sistema funciona por dentro |

## 2. Segurança: o que precisamos ter e o que não podemos fazer

### Agora (teste privado)
- Já temos: senhas embaralhadas (scrypt), limite de tentativas, cookie que o JavaScript não lê, cabeçalho `X-Prisma`
  contra pedidos de outros sites, cabeçalhos de proteção, Administração só no computador, cópia automática.
- Gabarito (06/12): o aluno só abre o gabarito com a liberação do professor, **conferido no servidor** (não basta
  esconder o botão: o endereço direto também responde "não encontrado"). Teste: `test_api_gabarito_nao_vaza_para_o_aluno`.
- Falta agora: trocar a chave da IA quando ela aparecer num chat; atualizar as bibliotecas uma vez por mês.

### Na versão pública (precisamos ter)
1. **Invasão**: administração com segundo fator; senhas de pelo menos 10 caracteres; proteção da hospedagem contra
   excesso de pedidos (Vercel ou Cloudflare); alerta quando muitas senhas erradas chegam do mesmo lugar.
2. **Cópia (alguém copiar a PRISMA)**: o repositório é **público**. Isso é bom para a banca e para a confiança, mas
   qualquer um pode copiar o código. Decisão pendente: escolher a **licença** (sugestão: código com licença que
   obriga quem copiar a abrir as mudanças, a AGPL; Manual e textos com Creative Commons sem uso comercial).
   A marca "PRISMA" e o nome do time não passam com a licença.
3. **Originalidade (material copiado de livro)**: a PRISMA não consegue saber se o material do professor é dele.
   Os termos de uso dizem que o professor só envia o que pode usar. A criação com a IA já pede "nunca copiar texto
   de livros ou sites".
4. **Selo falso**: hoje o selo "Revisado com a PRISMA" é um texto no fim da página; qualquer um pode copiar. Na
   versão pública, o selo ganha um **link de conferência** (a PRISMA mostra a data e a nota guardadas daquele
   material). Selo sem link = selo que não vale.

### O que NÃO podemos fazer (com o repositório público)
- Commitar chave de IA, código de escola, código de piloto, senha (nem de demonstração), endereço do banco.
- Commitar dado real de aluno, professor ou escola, nem print com nome ou rosto.
- Deixar a Administração aberta sem senha na nuvem.
- Mostrar o erro técnico para o usuário.
- Pôr número de celular pessoal no site ou no guia.

## 3. Passo a passo da transposição (na ordem)

Cada passo diz quem faz. Nada começa sem o "sim" dos dois.

1. **Decidir** (Gabriel e Ricardo): licença; domínio; e-mail do projeto; qual IA paga; quem são os 2 administradores.
2. **Termos e privacidade** (Ricardo, frente Para fora; o Claude escreve o rascunho): termos de uso, política de
   privacidade, acordo com a escola. Revisão por alguém de Direito antes de publicar.
3. **E-mail** (Gabriel, backend): confirmar e-mail no cadastro; "esqueci a senha" por link; formulário de contato.
4. **Dois sites** (Gabriel): o das escolas (sem demonstração) e o de demonstração (zera toda noite).
5. **Administração separada** (Gabriel): login de administrador com segundo fator e registro de ações; `admin.html`
   some do site das escolas.
6. **Banco e cópias** (Gabriel): banco na nuvem com histórico; cópia semanal cifrada; primeiro teste de restauração.
7. **IA paga** (Ricardo, frente IA): contrato sem treino; limite por escola; teste com os materiais de
   `materiais-teste/por-funcao/`.
8. **Selo com link** (Gabriel): página de conferência do selo.
9. **Ensaio** (os dois): uma escola piloto usa por 2 semanas com acordo assinado; o Revisor de cada um roda os
   testes e os prints; só depois abre para outras escolas.

## 4. Ideia guardada para a versão pública

- **Vídeo em MP4 para mandar no WhatsApp** (D1): hoje o vídeo é uma página (voz do aparelho, legenda, Libras). Para
  virar arquivo de vídeo, a PRISMA precisa gravar a voz e montar os quadros no servidor, o que pede mais
  processamento. Fica para quando houver servidor pago. Desenho em `docs/ideias/avaliador-e-criacao-proximos.md`.
