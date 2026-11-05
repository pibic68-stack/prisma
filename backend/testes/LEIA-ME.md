# Testes automáticos

**Rode sempre antes de mandar uma versão para alguém** (leva uns 30 segundos):

```bash
cd backend
python -m unittest discover -s testes
```

Tem de terminar com `OK`. Se aparecer `FAILED`, o nome do teste diz o que quebrou.

| Arquivo | O que confere |
|---|---|
| `test_materiais_teste.py` | **a rede de segurança**: todos os materiais de `materiais-teste/` (inclusive `novos/`) passam por todas as versões; com o PyMuPDF, confere também que o texto continua texto, a ordem das duas colunas, tabelas, sublinhado, ligaduras e figuras |
| `test_adaptador.py` | regras do Manual, matemática em PDF de LaTeX, questões e itens |
| `test_formatos.py` | cada formato (PDF, PowerPoint, texto, áudio, vídeo) |
| `test_ia.py` | a camada de IA com uma IA de mentira: lotes, conferência, plano B |
| `test_api.py` | o servidor: contas, envio, aprovação, biblioteca |
| `test_cores_midia.py` | cores, símbolos nas imagens, produção em segundo plano |
| `test_escola_avaliacao.py` | conta da escola, estrelas e sugestões |
| `test_novidades.py` | conceitos-chave, planos de professor, braille, Libras, desafios, Administração |
| `test_tunel.py` | o link público |
| `test_compatibilidade.py` | o código compila no Python 3.10/3.11 (o renderizador quebrava neles até 05/11) |
| `test_fora.py` | raio-x (nota, endereço interno recusado, limite por dia), selo e API de parceiros do começo ao fim |
| `test_fachadas.py` | os sites de fachada (`web/teste-plataforma/fachadas/`) ganham a nota esperada no raio-x; `python testes/test_fachadas.py --tabela` mostra as notas |

Alguns testes só rodam com o **PyMuPDF** instalado (o leitor de PDF de verdade) ou com o **pdflatex**. Sem eles,
aparecem como `skipped`. No computador do time, o `publicar.bat` instala o PyMuPDF.

Nenhum teste usa a IA de verdade nem a internet: todos usam uma "IA de mentira" que responde na hora.
