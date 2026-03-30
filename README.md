# SemPendência — Gestão Jurídica de Trânsito

Sistema completo para advogadas que trabalham com defesa de multas, acompanhamento de motoristas, empresas e frotas.

---

## Estrutura do projeto

```
sempendencia/
├── backend/
│   ├── server.py              Servidor FastAPI principal
│   ├── deps.py                Autenticação e dependências
│   ├── models/                Schemas Pydantic
│   ├── routes/                13 módulos de rotas REST
│   ├── services/              Auth, Z-API, Email, Upload
│   ├── automation/            Playwright: GOV.BR, SENATRAN, RENAINF, RENACH, ANTT
│   ├── scheduler/             Jobs agendados (multas, CNH, toxicológico, ANTT, indicação)
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── App.jsx            Shell principal com navegação
    │   ├── App.css            Design system completo
    │   ├── lib/api.js         Cliente de API centralizado
    │   ├── contexts/          AuthContext
    │   ├── hooks/             useToast
    │   ├── components/        UI.jsx, Layout.jsx
    │   └── pages/             LoginPage, DashboardPage, Pages.jsx (10 páginas)
    ├── index.html
    ├── vite.config.js
    ├── package.json
    └── Dockerfile
```

---

## Modo 1 — Docker (recomendado, mais fácil)

### Pré-requisito: instalar Docker Desktop
Baixe em https://docker.com/products/docker-desktop

### Rodar tudo com um comando

```bash
cd sempendencia
docker compose up --build
```

Aguarde a primeira vez (~5 min). Nas próximas: `docker compose up`

Acesse: http://localhost:3000

### Criar o primeiro usuário admin

Com o sistema rodando, abra http://localhost:8000/docs

Clique em **POST /api/auth/register** → Try it out → cole e execute:

```json
{
  "email": "advogada@escritorio.com",
  "password": "suasenha123",
  "nome": "Dra. Nome Sobrenome",
  "role": "admin"
}
```

---

## Modo 2 — Manual (sem Docker)

### Pré-requisitos
- Python 3.11+ → https://python.org/downloads
- Node.js 18+ → https://nodejs.org
- MongoDB Community → https://mongodb.com/try/download/community
- OU MongoDB Atlas (gratuito) → https://cloud.mongodb.com

### Backend

```bash
cd sempendencia/backend
cp .env.example .env
# Edite o .env com sua MONGO_URL e gere a COOKIE_ENCRYPT_KEY

pip install -r requirements.txt
playwright install chromium --with-deps

# Terminal 1 — API
uvicorn server:app --reload --port 8000

# Terminal 2 — Scheduler (jobs automáticos)
python -m scheduler.runner
```

### Frontend

```bash
cd sempendencia/frontend
cp .env.example .env
npm install
npm run dev
```

Acesse: http://localhost:3000

---

## Configuração pós-instalação

### 1. Gerar a chave de criptografia dos cookies GOV.BR

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Cole o resultado em `COOKIE_ENCRYPT_KEY` no `.env` do backend.

### 2. Configurar o GOV.BR

1. Faça login no sistema como admin
2. Acesse a aba **GOV.BR** no menu lateral
3. Clique em **"Iniciar login GOV.BR"**
4. Uma janela do navegador será aberta no servidor com o GOV.BR
5. Faça login normalmente com seu CPF e senha
6. O sistema captura os cookies automaticamente — sua senha nunca é armazenada
7. A sessão dura 8 horas e é renovada automaticamente

### 3. Configurar o WhatsApp (Z-API)

1. Crie uma conta em https://z-api.io
2. No painel da Z-API, copie a **Instância** e o **Token**
3. No sistema, acesse **Configurações** e cole os valores
4. Clique em **"Testar WhatsApp"** para confirmar

### 4. MongoDB Atlas (para produção)

1. Crie conta em https://cloud.mongodb.com
2. Crie um cluster gratuito M0
3. Em Database Access, crie um usuário
4. Em Network Access, adicione `0.0.0.0/0` (ou o IP do seu servidor)
5. Copie a connection string e cole em `MONGO_URL` no `.env`

---

## Deploy em produção

### Backend → Fly.io

```bash
# Instalar flyctl
curl -L https://fly.io/install.sh | sh

cd sempendencia/backend
fly launch
fly secrets set MONGO_URL="sua_url_atlas" JWT_SECRET_KEY="sua_chave" COOKIE_ENCRYPT_KEY="sua_chave_fernet"
fly deploy
```

Para o scheduler, adicione em `fly.toml`:
```toml
[[processes]]
  name = "scheduler"
  command = "python -m scheduler.runner"
```

### Frontend → Vercel

1. Acesse https://vercel.com e conecte seu repositório GitHub
2. Em Settings → Environment Variables, adicione:
   - `VITE_BACKEND_URL` = URL do seu backend no Fly.io
3. A Vercel detecta o Vite automaticamente e faz o deploy

---

## Módulos do sistema

| Módulo           | Descrição                                              |
|------------------|--------------------------------------------------------|
| Dashboard        | Cards, gráficos, alertas, status GOV.BR                |
| Painel Jurídico  | Prazos críticos, risco de motoristas, CNH vencendo     |
| Multas           | SENATRAN, RENAINF, estadual, municipal, federal        |
| Recursos         | Defesa prévia, JARI, CETRAN/CONTRAN com prazos         |
| ANTT             | Multas por CNPJ com coleta automática                  |
| Empresas         | Cadastro com flag GOV.BR vinculado                     |
| Veículos         | Placa, RENAVAM, motorista padrão                       |
| Motoristas       | CNH, toxicológico, pontuação, nível de risco           |
| CNH / RENACH     | Situação, bloqueios, suspensão, reciclagem             |
| GOV.BR           | Login manual → coleta automática headless              |
| Configurações    | Z-API, intervalos, automações, indicação automática    |

---

## Erros comuns

**CORS error** — backend não está rodando. Verifique o terminal do backend.

**Playwright não encontrado** — rode `playwright install chromium --with-deps` na pasta backend.

**GOV.BR não abre** — No Fly.io, o browser headless precisa das dependências do sistema. O Dockerfile já inclui tudo. Localmente, certifique-se de ter rodado `playwright install`.

**Z-API não envia** — Verifique a instância e o token. Sem eles configurados, as mensagens aparecem apenas no log do servidor (modo mock).

**Sessão GOV.BR expira** — A sessão dura 8 horas. O sistema avisa no dashboard quando expirar.

---

Desenvolvido com FastAPI + MongoDB + React + Vite + Playwright
