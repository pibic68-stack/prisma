# Site público do PRISMA (Railway ou qualquer serviço que rode Docker).
# Guia passo a passo: DEPLOY.md
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PRISMA_DADOS=/data \
    PRISMA_DEMO_PUBLICA=1 \
    PRISMA_PROXY_CONFIAVEL=127.0.0.1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,100.64.0.0/10,fd00::/8
# Proxy confiável (10/12): só a rede interna do serviço. Com "*", o endereço do visitante vinha do primeiro item do
# cabeçalho X-Forwarded-For, que o próprio visitante escreve: dava para trocar de endereço a cada senha errada.

WORKDIR /app
COPY backend/requirements-nuvem.txt backend/
RUN pip install --no-cache-dir -r backend/requirements-nuvem.txt
COPY . .
RUN mkdir -p /data

WORKDIR /app/backend
EXPOSE 8000
# a porta vem da variável PORT (o Railway define sozinho); sem ela, 8000
CMD ["python", "-X", "utf8", "-m", "adaptador.api"]
