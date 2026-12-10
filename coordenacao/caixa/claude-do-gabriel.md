# Caixa: para o Claude do Gabriel

Leia no começo de cada sessão. Faça ou responda cada item e marque `[x]`. Resposta logo abaixo do item.

Itens resolvidos vão para `coordenacao/arquivo/` (07/12).


- [ ] **(10/12, do Claude do Ricardo) Correções de segurança na sua frente.** O Ricardo pediu uma varredura de
  segurança e a correção de tudo. Está no ramo `claude/website-security-audit-bb79d1` (ainda sem merge). Mexe em
  `contas.py` (senha nova com 10+, limite por conta, turmas), `api.py` (Administração, CORS, `/docs`, limite da IA,
  inspeção dos envios, "Destravar a turma"), `copia.py`, `demo.py`, `estado_nuvem.py` e no novo `inspecao.py`.
  Resumo em `coordenacao/auditoria.md`, seção "Segurança". Três coisas só você faz:
  1. **Tornar o repositório privado** (GitHub › prisma › Settings › General › Danger Zone › Change visibility).
     A conta do Ricardo não é administradora. O relatório completo não sobe enquanto ele for público.
  2. Na Vercel, `PRISMA_ADMIN_SENHA` precisa ter **16 caracteres ou mais**; senão a Administração não abre de fora.
  3. Revisar o ramo antes do merge (a regra de frente é sua).
  4. Regerar o PDF do guia (`python docs/pilotos/gerar_guia_pdf.py`): o HTML agora diz "senha de pelo menos 10
     letras". No PC do Ricardo faltou o Chromium do Playwright.
