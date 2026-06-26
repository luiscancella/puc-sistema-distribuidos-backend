# Campus Quest — Backend

Backend do Campus Quest, app de gamificação de frequência universitária feito como trabalho da disciplina de Sistemas Distribuídos e Computação em Nuvem (PUC Minas).

O estudante abre o app durante a aula, tira uma foto e faz check-in. A API valida se ele está dentro do raio da sala (geofencing), registra a presença, calcula pontos baseados na sequência de dias consecutivos e notifica os colegas do grupo.

## Arquitetura

O app mobile se comunica com uma API FastAPI via JWT. A API persiste os dados no PostgreSQL, armazena as fotos de check-in no MinIO e envia notificações push pelo Firebase FCM.

No check-in, o app manda a foto, latitude e longitude. A API valida se o aluno está dentro do raio da sala (Haversine), se está dentro do horário da aula, faz o upload da foto pro MinIO, calcula os pontos, salva tudo no banco e notifica os outros membros do grupo via FCM.

## Setup

### Com Docker (recomendado)

```bash
cp .env.example .env
# edite o .env com suas credenciais do Firebase
docker compose up --build
```

Sobe a API em `localhost:3000`, PostgreSQL em `5432` e MinIO em `9000` (console em `9001`). O banco é criado e populado com seed na primeira inicialização.

### Desenvolvimento local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# sobe só a infra
docker compose up postgres minio -d

# aponte o .env para localhost
# POSTGRES_HOST=localhost
# MINIO_ENDPOINT=localhost

uvicorn app.main:app --reload --port 3000
```

Docs em `http://localhost:3000/docs`.

### Variáveis de ambiente

O `.env.example` tem todos os valores com defaults para desenvolvimento. O único que precisa ser preenchido de verdade é o Firebase:

- `FIREBASE_CREDENTIALS_JSON` — conteúdo completo do JSON da service account (usar em produção)
- `FIREBASE_CREDENTIALS_PATH` — caminho para o arquivo JSON (alternativa local)

O restante (`JWT_SECRET`, senhas do banco, credenciais do MinIO) tem defaults no `.env.example` que funcionam para dev.

### Testes

```bash
pytest              # todos
pytest tests/unit/
pytest tests/integration/
```

Os testes de integração usam SQLite em memória, não precisam de Docker.

## Decisões técnicas

**FastAPI async:** A API lida com uploads de foto e chamadas ao Firebase ao mesmo tempo. Usar SQLAlchemy 2.x em modo async com `asyncpg` evita bloquear a thread principal nessas operações.

**MinIO para fotos:** Armazena as fotos de check-in em um bucket S3-compatível. A URL pública fica gravada no banco. Em produção é só trocar as variáveis de ambiente para apontar pro S3 da AWS — o cliente é o mesmo.

**Geofencing server-side:** A validação de distância usa Haversine calculado na API, não no cliente. O raio padrão é 100m por curso (configurável). A limitação conhecida é que coordenadas podem ser forjadas pelo cliente, mas está dentro do escopo aceito do projeto.

**Pontos por streak:** A recompensa cresce com dias consecutivos de check-in: 5 → 8 → 12 → 17 → 23 → 30 → 40 pontos. Do 7º ao 30º dia a curva é interpolada linearmente até 100. A lógica fica em `services/streak.py` e é compartilhada entre o check-in, home e profile.

**Notificação não bloqueia check-in:** O envio do push para o grupo fica em um `try/except` separado, depois do commit. Se o Firebase falhar o check-in já foi registrado. Tokens inválidos (`UnregisteredError`) são removidos automaticamente do banco.

**Credenciais Firebase em variável de ambiente:** A service account não pode ficar versionada. A aplicação aceita o JSON diretamente em `FIREBASE_CREDENTIALS_JSON` (ideal para Coolify/Railway/Render) ou via caminho de arquivo para desenvolvimento local.
