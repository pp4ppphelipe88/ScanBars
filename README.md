# 📱 Central Operacional E-Commerce Pro (Shopee Dispute & Scanner Hub)

Aplicação Web local em Python (Flask) que transforma o smartphone em uma central operacional completa para o computador, combinando:
1. **Leitor de Código de Barras & QR Code**: Com digitação remota via `pyautogui` + `ENTER` automático.
2. **Captura de Fotos de Prova Shopee**: Compactação inteligente em JPEG (< 10 MB) para garantir alta nitidez de etiquetas e envio direto ao PC.
3. **Gravação de Vídeos de Disputa Shopee (60s)**: Gravação com limite exato de 60 segundos, cronômetro regressivo na tela, controle de bitrate (15 MB ~ 25 MB < limite de 30 MB da Shopee) e barra de progresso de upload.
4. **Clipboard Automático**: Copia instantaneamente o caminho absoluto do arquivo salvo no computador para a área de transferência do Windows/Linux (`pyperclip`), permitindo colar (`Ctrl+V`) direto no formulário de disputa da Shopee!

---

## 🛠️ Tecnologias Utilizadas

- **Backend**: Python 3 / Flask
- **Automação de Teclado**: PyAutoGUI
- **Integração Clipboard**: Pyperclip
- **Geração de QR Code**: `qrcode` + `Pillow`
- **Frontend Mobile & PC**: HTML5, Tailwind CSS (Dark Mode estilo iOS / Samsung One UI), Lucide Icons
- **Leitor de Câmera**: `html5-qrcode` JS Library
- **Mídia & Gravação**: HTML5 Canvas API + MediaRecorder API (Vídeo HD 60s)
- **Feedback Tátil & Sonoro**: Web Audio API (Bip sintetizado) + `navigator.vibrate`

---

## 📦 Instalação e Requisitos

Instale os pacotes necessários via pip:

```bash
pip install flask pyautogui qrcode pillow pyperclip
```

---

## 🚀 Como Executar

1. Abra o terminal e inicie o Ngrok (para HTTPS mobile):
   ```bash
   ngrok http 5000
   ```

2. Execute o servidor Flask:
   ```bash
   python app.py
   ```

3. Abra `http://localhost:5000` no seu PC e escaneie o QR Code com o smartphone para abrir a Central Operacional com as 3 abas ativas!

---

## 📂 Diretório de Mídias Gravadas

Todos os arquivos enviados pelo celular são salvos automaticamente na pasta:
```
./evidencias_shopee/YYYY-MM-DD/PROVA_[HORAMINUTOSEGUNDO]_[TIPO].[ext]
```
E o caminho absoluto fica disponível imediatamente na sua área de transferência do Windows (`Ctrl+V`).
