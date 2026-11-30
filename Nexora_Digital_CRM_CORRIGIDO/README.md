# Nexora Digital — site + CRM + prospecção assistida por IA

## Funcionalidades
- Site responsivo com formulário que **grava diretamente** no SQLite via API `/api/quotes`.
- CRM protegido por token em `/admin`: leads, etapas, notas e cadastro manual.
- Rascunhos comerciais com IA opcional; sem chave, mensagem padrão. **Não envia mensagens automaticamente**.
- Limite básico de solicitações por IP, campo antispam, validação e SQL parametrizado.

## Iniciar no computador (Python 3.10+; sem dependências)
1. Extraia o ZIP.
2. No terminal, entre na pasta `nexora-digital-crm`.
3. Configure um token longo e aleatório, **não use o exemplo abaixo em produção**:
   - PowerShell: `$env:NEXORA_ADMIN_TOKEN="COLOQUE_AQUI_UMA_CHAVE_ALEATORIA_LONGA"`
   - Linux/macOS: `export NEXORA_ADMIN_TOKEN='COLOQUE_AQUI_UMA_CHAVE_ALEATORIA_LONGA'`
4. Rode `python server.py` (ou `python3 server.py`).
5. Abra `http://localhost:8000` e `http://localhost:8000/admin`.
6. Envie um orçamento de teste e veja se apareceu no CRM.

## IA opcional
Configure `OPENAI_API_KEY` no ambiente do servidor (NUNCA no JavaScript). Opcionalmente configure `OPENAI_MODEL`. Requer conexão à internet, conta/API com cobrança própria. Sem chave, o sistema gera rascunhos por modelo fixo.

## Publicação
**Não publique esta versão apenas no GitHub Pages ou enviando arquivos estáticos para `public_html`**: isso não executa Python nem armazena orçamentos.
- Hospede a aplicação Python em serviço compatível com processo web (VPS ou PaaS que suporte Python). Defina `NEXORA_ADMIN_TOKEN`, `PORT` e, se desejar, `OPENAI_API_KEY` no painel de variáveis de ambiente.
- Configure HTTPS, domínio, backups do SQLite e armazenamento persistente. Plataformas com disco efêmero podem apagar o banco em reinicializações: use volume persistente ou migre para PostgreSQL.
- Antes de expor ao público, implemente proteção adicional: autenticação robusta com sessões e MFA, rate limiting persistente no proxy, monitoramento, política de privacidade, retenção/exclusão de dados e proteção contra abuso. O token atual é adequado apenas a protótipo controlado, não a operação pública sensível.
- Se usar DirectAdmin em hospedagem compartilhada, confirme suporte a Python WSGI/ASGI ou VPS; não basta enviar o ZIP.
- Não inclua `data/`, tokens ou `.env` no repositório público. Banco de dados contém dados pessoais de contatos.
- Verifique disponibilidade do nome comercial e autorização para divulgar projetos de portfólio.

## Teste rápido
`python -m unittest discover -s tests -v`

## Arquivos
`index.html`, `styles.css`, `script.js`: site; `admin.html`, `admin.js`: CRM; `server.py`: API/SQLite; `tests/`: testes.
