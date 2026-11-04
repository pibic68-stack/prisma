# Estudo: o PRISMA como parceiro de outras plataformas (04/11)

O time quer estudar um foco novo: ser "contratado para melhorar outras plataformas", e não só atender a escola.
Este arquivo junta o que já foi construído, os caminhos possíveis e as perguntas que decidem o rumo.

## O que já existe (construído em 04/11)

| Peça | Para quê | Onde |
|---|---|---|
| **Raio-x grátis** | vitrine: qualquer pessoa vê as barreiras de uma página ou material, sem conta | `/raio-x.html`, `adaptador/raiox.py` |
| **Selo do raio-x** | o site parceiro mostra a nota; quem clica confere | `/api/selo/…svg` |
| **API de versões** | a plataforma manda o arquivo e recebe as versões como rascunho | `/api/v1/materiais`, `adaptador/api_fora.py` |
| **Chaves de parceiro** | o time cria e revoga; limite por mês | página Administração |
| **Envio em lote** | muitos materiais de uma vez | painel do professor e API |

## Caminhos possíveis (do mais simples ao mais ambicioso)

1. **Auditoria como serviço**: uma editora ou cursinho manda o acervo; o PRISMA devolve o raio-x de cada material
   e um relatório geral (quantos sem descrição de imagem, quantos com cor sozinha). Vende-se por acervo.
2. **Versões por material (API)**: a plataforma paga por material convertido. Precisa de IA paga (dado de cliente
   não pode ir para IA gratuita que treina).
3. **Plugin dentro do ambiente da escola** (Moodle, Google Sala de Aula): o professor clica "versões acessíveis"
   sem sair da plataforma. Padrão técnico: LTI 1.3 (Moodle e outros).
4. **Raio-x de site inteiro**: hoje é uma página por vez. Seguir os links do mesmo site, até um limite, e dar o
   relatório geral. Cuidado: carga no site do outro e no nosso servidor.
5. **Selo com renovação**: o selo vence em 6 meses; o raio-x é refeito sozinho. Gera visita recorrente.
6. **Consultoria de Manual**: outras empresas adotam o Manual PRISMA como guia de estilo de acessibilidade.

## Riscos

- **IA gratuita e dado de terceiros**: para cliente pagante, a IA tem de ser paga e sem treino (LGPD e contrato).
- **Nota automática não é laudo**: o raio-x já diz o que não confere. O selo não pode virar "certificado".
- **Foco**: o piloto com professores (fase 4 do plano) continua sendo a prova de que a ideia funciona.

## Perguntas para o time

1. Qual cliente de fora testamos primeiro: editora, cursinho on-line ou site de escola?
2. Cobrança: por material convertido, por acervo auditado ou assinatura mensal?
3. O plugin para Moodle ou Google Sala de Aula vale o esforço agora, ou depois do piloto?
4. Raio-x de site inteiro: até quantas páginas por pedido? (sugestão: 20)
5. Qual e-mail de contato aparece em `parceiros.html`?
