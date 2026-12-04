# 📱 ScanBars — Central Operacional E-Commerce Pro (Shopee Dispute & Scanner Hub)

Aplicação local em **Rust** que transforma o smartphone em uma central operacional completa para o computador, combinando:

1. **Leitor de Código de Barras & QR Code**: com digitação remota no PC + `ENTER` automático, validação de dígito verificador (EAN-13, EAN-8, UPC-A) e trava anti-duplicação.
2. **Captura de Fotos de Prova Shopee**: compactação inteligente em JPEG (< 10 MB) para etiquetas nítidas e envio direto ao PC.
3. **Gravação de Vídeos de Disputa Shopee (60s)**: limite exato de 60 segundos, cronômetro regressivo, bitrate controlado (15–25 MB, abaixo do limite de 30 MB da Shopee) e barra de progresso de upload.
4. **Clipboard Automático**: copia instantaneamente o caminho absoluto do arquivo salvo para a área de transferência, permitindo colar (`Ctrl+V`) direto no formulário de disputa da Shopee.
5. **Multi-PC em tempo real**: scans e mídias são transmitidos por SSE para todas as estações conectadas, com histórico persistido em SQLite.

> **v2.0 — reescrita em Rust.** O servidor original em Python/Flask foi arquivado em [`legacy/python/`](./legacy/python/) (só para referência). Todo o código ativo agora é Rust.

---

## 🛠️ Tecnologias

- **Backend**: Rust + Axum + Tokio + SQLite (rusqlite)
- **Digitação no PC**: Enigo (substitui o PyAutoGUI)
- **Clipboard**: utilitários nativos do SO (`clip` / `pbcopy` / `wl-copy` / `xclip` / `xsel`)
- **QR Code**: crate `qrcode` + `image`
- **Frontend Mobile & PC**: HTML5, Tailwind CSS (Dark Mode estilo iOS / Samsung One UI), Lucide Icons
- **Leitor de Câmera**: `html5-qrcode` JS Library
- **Mídia & Gravação**: HTML5 Canvas API + MediaRecorder API (Vídeo HD 60s)
- **Feedback Tátil & Sonoro**: Web Audio API (bip) + `navigator.vibrate`

---

## 🚀 Como executar

Pré-requisito: Rust estável (`rustup`).

```bash
cargo run --release
```

O servidor sobe em `http://0.0.0.0:5000` (porta corrigida: o Python antigo anunciava 5000 mas escutava 5001).

1. Abra `http://localhost:5000` no PC e escaneie o QR Code com o smartphone.
2. Para HTTPS no celular, rode o ngrok e informe a URL:
   ```bash
   ngrok http 5000
   PUBLIC_URL=https://sua-url.ngrok-free.app cargo run --release
   ```

### Configuração (variáveis de ambiente)

Veja [.env.example](./.env.example). Principais:

| Variável | Padrão | Descrição |
|---|---|---|
| `PORT` | `5000` | Porta HTTP |
| `PUBLIC_URL` | (vazio) | URL pública/HTTPS (ngrok) para o QR do celular |
| `EVIDENCE_DIR` | `./evidencias_shopee` | Pasta das mídias de prova |
| `DB_PATH` | `./scanbars.db` | Arquivo SQLite do histórico |
| `TYPING_ENABLED` | `true` | Digitar o código no PC local |
| `TYPING_ENTER` | `true` | Pressionar Enter após digitar |
| `CLIPBOARD_ENABLED` | `true` | Copiar caminho da mídia para o clipboard |
| `SCAN_DEDUP_SECONDS` | `5` | Janela anti-duplicação de scans |
| `MAX_PHOTO_MB` | `10` | Limite de upload de foto |
| `MAX_VIDEO_MB` | `30` | Limite de upload de vídeo |

---

## 📂 Diretório de mídias

Todos os arquivos enviados pelo celular são salvos em:

```
./evidencias_shopee/YYYY-MM-DD/PROVA_[HHMMSS]_[TIPO].[ext]
```

E o caminho absoluto fica disponível imediatamente na área de transferência (`Ctrl+V`).

---

## 🔌 API

Mesmo contrato da versão Python (o frontend atual funciona sem mudanças):

| Rota | Método | Descrição |
|---|---|---|
| `/` | GET | Central (QR de conexão + scanner + provas) |
| `/estacao` | GET | Página de estação para PCs secundários (SSE + histórico + stats) |
| `/api/health` | GET | Saúde do servidor (versão, uptime) |
| `/api/scan` | POST | Recebe `{code}`: valida, digita no PC, transmite e registra. Responde com `code_type`, `valid` e `duplicate` |
| `/api/upload-midia` | POST | Upload multipart (`file` + `type=FOTO\|VIDEO`), limites 10/30 MB |
| `/api/clients/register` | POST | Registra uma estação |
| `/api/clients/ping` | POST | Mantém a estação ativa |
| `/api/clients` | GET | Lista PCs conectados |
| `/api/clients/events` | GET | Stream SSE em tempo real |
| `/api/clients/poll` | GET | Polling alternativo (usado pelo cliente de estação) |
| `/api/test-broadcast` | POST | Dispara um código de teste para todos os PCs |
| `/api/history` | GET | Histórico — filtros: `?q=`, `?type=EAN-13`, `?date=YYYY-MM-DD`, `?limit=` |
| `/api/history/export` | GET | Exporta o histórico em CSV |
| `/api/clear_history` | POST | Limpa o histórico |
| `/api/stats` | GET | Estatísticas do dia (scans por tipo, mídias, PCs ativos) |
| `/download/cliente-pc` | GET | Baixa o cliente de estação (quando compilado em `dist/`) |
| `/download/cliente-bat` | GET | Baixa `iniciar-estacao.bat` |
| `/evidencias/<arquivo>` | GET | Serve uma mídia salva |

Descoberta automática na LAN: o servidor responde a `SCAN_HUB_DISCOVER` por UDP na porta **5005**.

### Validação de códigos

- `EAN-13`, `EAN-8` e `UPC-A`: dígito verificador conferido — código inválido é rejeitado com **422** e não é digitado.
- QR / Code128 / GS1-128: aceitos sem checksum.
- Mesmo código dentro de `SCAN_DEDUP_SECONDS` é ignorado (resposta com `duplicate: true`).

---

## 💻 Cliente de estação (outros PCs)

Para um PC secundário também receber os códigos **digitados** (não só ver na web), use o cliente Rust:

```bash
cargo build --release -p scanbars-estacao
# copie o binário para dist/ (para o download) ou para o outro PC
scanbars-estacao http://192.168.0.10:5000 --name "PC do Caixa"
```

No Windows, baixe `iniciar-estacao.bat` em `/download/cliente-bat` e coloque junto com o `scanbars-estacao.exe` na mesma pasta. Para compilar para Windows a partir do Linux: `cargo build --release --target x86_64-pc-windows-gnu -p scanbars-estacao` (requer o target instalado via rustup).

A página `/estacao` também funciona no navegador, sem instalar nada — mostra os eventos ao vivo, o histórico e as estatísticas.

---

## 📱 App mobile (em breve)

O app mobile (a ser subido neste repositório) deve falar com esta API:

- `POST /api/scan` com `{ "code": "..." }` para cada leitura.
- `POST /api/upload-midia` (multipart: `file` + `type=FOTO|VIDEO`) para as provas.
- `GET /api/clients/events` (SSE) ou `GET /api/clients/poll` para receber eventos.
- Descoberta do servidor na LAN: UDP `SCAN_HUB_DISCOVER` na porta 5005.

---

## 🧪 Desenvolvimento

```bash
cargo fmt --check   # formatação
cargo clippy --all-targets -- -D warnings   # lint
cargo test          # testes unitários (barcode, config, db, mídia, QR)
cargo build --release
```

Testes manuais (com digitação e clipboard desligados):

```bash
TYPING_ENABLED=false CLIPBOARD_ENABLED=false cargo run --release
curl http://localhost:5000/api/health
curl -X POST http://localhost:5000/api/scan -H 'Content-Type: application/json' -d '{"code":"7891234567890"}'
curl http://localhost:5000/api/history
```

## 📜 Legado

O código Python original (Flask) está arquivado em [`legacy/python/`](./legacy/python/) apenas para referência histórica. O arquivo compilado `__pycache__/app.cpython-313.pyc` foi removido — não execute nem importe nada de lá.
