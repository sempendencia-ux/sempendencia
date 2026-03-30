"""
govbr_chrome.py — Conecta ao Chrome JÁ ABERTO no seu computador.

Como usar:
  1. Abra o Chrome normalmente e acesse gov.br, faça login
  2. Deixe o Chrome aberto na página do GOV.BR
  3. Rode: py backend/automation/govbr_chrome.py
  4. Pressione ENTER quando quiser capturar
  5. Pronto!

Funciona no Windows, Mac e Linux.
"""
import asyncio, json, sys, os, subprocess, platform
from pathlib import Path
from datetime import datetime

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")
TOKEN_FILE  = Path(__file__).parent.parent / ".admin_token"
OUT_FILE    = Path(__file__).parent.parent / "govbr_cookies.json"

# ── Encontrar o Chrome instalado ──────────────────────────────────────────────
def achar_chrome():
    sistema = platform.system()
    caminhos = []

    if sistema == "Windows":
        caminhos = [
            os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
            # Edge como fallback
            os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
            os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        ]
    elif sistema == "Darwin":  # Mac
        caminhos = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        ]
    else:  # Linux
        caminhos = [
            "/usr/bin/google-chrome",
            "/usr/bin/google-chrome-stable",
            "/usr/bin/chromium-browser",
            "/usr/bin/chromium",
            "/snap/bin/chromium",
        ]

    for p in caminhos:
        if Path(p).exists():
            return p
    return None

# ── Iniciar Chrome com porta de debug ─────────────────────────────────────────
def iniciar_chrome_debug(chrome_exe: str, porta: int = 9222):
    """Abre o Chrome com a porta de debug remota habilitada."""
    sistema = platform.system()

    # Perfil temporário para não conflitar com o Chrome aberto
    perfil_tmp = Path(__file__).parent.parent / ".chrome_debug_profile"
    perfil_tmp.mkdir(exist_ok=True)

    args = [
        chrome_exe,
        f"--remote-debugging-port={porta}",
        f"--user-data-dir={perfil_tmp}",
        "--no-first-run",
        "--no-default-browser-check",
        "https://sso.acesso.gov.br/login",
    ]

    if sistema == "Windows":
        subprocess.Popen(args, creationflags=subprocess.CREATE_NEW_CONSOLE)
    else:
        subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return porta

# ── Conectar ao Chrome já aberto via debug port ───────────────────────────────
async def capturar_via_debug(porta: int = 9222):
    """Conecta ao Chrome aberto e captura os cookies."""
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        try:
            browser = await pw.chromium.connect_over_cdp(f"http://localhost:{porta}")
        except Exception as e:
            print(f"✗ Não conseguiu conectar na porta {porta}: {e}")
            print("  Verifique se o Chrome foi aberto com a opção de debug (passo 1).")
            return None

        contexts = browser.contexts
        if not contexts:
            print("✗ Nenhuma janela do Chrome encontrada.")
            await browser.close()
            return None

        context = contexts[0]
        cookies = await context.cookies()

        cpf = ""
        try:
            pages = context.pages
            for page in pages:
                url = page.url
                if "gov.br" in url or "acesso" in url:
                    body = await page.inner_text("body")
                    import re
                    m = re.search(r"\d{3}\.\d{3}\.\d{3}-\d{2}", body)
                    if m:
                        cpf = m.group(0)
                        break
        except Exception:
            pass

        await browser.disconnect()
        return cookies, cpf

# ── Fluxo principal ───────────────────────────────────────────────────────────
async def main():
    print("\n" + "="*55)
    print("  SemPendência — Captura de sessão GOV.BR")
    print("="*55)

    chrome_exe = achar_chrome()
    if not chrome_exe:
        print("\n✗ Chrome não encontrado automaticamente.")
        print("  Informe o caminho completo do Chrome:")
        print("  Ex: C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe")
        chrome_exe = input("Caminho: ").strip().strip('"')
        if not Path(chrome_exe).exists():
            print(f"✗ Não encontrado: {chrome_exe}")
            sys.exit(1)

    navegador = "Edge" if "edge" in chrome_exe.lower() else \
                "Brave" if "brave" in chrome_exe.lower() else "Chrome"

    print(f"\n✓ {navegador} encontrado: {chrome_exe}")
    print(f"\n📋 O {navegador} vai abrir com o GOV.BR.")
    print("   Faça login normalmente — QR code, senha, o que preferir.")
    print("   Sem pressa — o script aguarda você.")
    print("\n   Pressione ENTER para abrir o GOV.BR...")
    input()

    porta = 9222
    print(f"\n🌐 Abrindo {navegador} com GOV.BR...")
    iniciar_chrome_debug(chrome_exe, porta)

    print(f"\n⏳ {navegador} aberto. Faça login no GOV.BR agora.")
    print("   Quando terminar o login, volte aqui e pressione ENTER...")
    input()

    print("\n🔍 Capturando cookies da sessão...")

    resultado = await capturar_via_debug(porta)
    if not resultado:
        # Fallback: pede para instalar extensão manualmente
        print("\n⚠  Não conseguiu capturar automaticamente.")
        print("   Exportando via arquivo JSON...")
        await fallback_json()
        return

    cookies, cpf = resultado

    if not cookies:
        print("✗ Nenhum cookie encontrado. Você completou o login?")
        sys.exit(1)

    print(f"✓ {len(cookies)} cookies capturados!")
    if cpf:
        print(f"✓ CPF identificado: {cpf[:3]}.***.***-{cpf[-2:]}")

    dados = {
        "cookies": cookies,
        "cpf_govbr": cpf,
        "capturado_em": datetime.now().isoformat(),
    }
    OUT_FILE.write_text(json.dumps(dados, indent=2, ensure_ascii=False))
    print(f"✓ Backup salvo: {OUT_FILE.name}")

    await enviar(dados)

async def fallback_json():
    """Instrui o usuário a exportar cookies manualmente."""
    print("\n" + "="*55)
    print("  Método alternativo: exportar cookies manualmente")
    print("="*55)
    print("""
1. Abra o Chrome e acesse gov.br, faça login
2. Instale a extensão "EditThisCookie" ou "Cookie-Editor"
   Chrome Web Store: https://chrome.google.com/webstore/search/cookie-editor
3. Com o GOV.BR aberto, clique na extensão → Export
4. Copie o JSON exportado
5. Salve num arquivo chamado govbr_cookies_raw.json na pasta sempendencia\\backend\\
6. Rode: py backend/automation/govbr_chrome.py --from-file
""")

async def importar_de_arquivo():
    """Importa cookies de um arquivo JSON exportado por extensão."""
    raw_file = Path(__file__).parent.parent / "govbr_cookies_raw.json"
    if not raw_file.exists():
        print(f"✗ Arquivo não encontrado: {raw_file}")
        print("  Exporte os cookies do GOV.BR usando uma extensão e salve como govbr_cookies_raw.json")
        sys.exit(1)

    raw = json.loads(raw_file.read_text())

    # Normaliza formato (extensões exportam em formatos ligeiramente diferentes)
    cookies = []
    for c in raw:
        cookies.append({
            "name":     c.get("name", c.get("Name", "")),
            "value":    c.get("value", c.get("Value", "")),
            "domain":   c.get("domain", c.get("Domain", "")),
            "path":     c.get("path", c.get("Path", "/")),
            "secure":   c.get("secure", c.get("Secure", False)),
            "httpOnly": c.get("httpOnly", c.get("HttpOnly", False)),
        })

    dados = {
        "cookies": cookies,
        "cpf_govbr": "",
        "capturado_em": datetime.now().isoformat(),
    }

    print(f"✓ {len(cookies)} cookies importados do arquivo!")
    OUT_FILE.write_text(json.dumps(dados, indent=2, ensure_ascii=False))
    await enviar(dados)

async def enviar(dados: dict):
    try:
        import httpx
    except ImportError:
        print("\nhttpx não instalado: py -m pip install httpx")
        return

    if not TOKEN_FILE.exists():
        print("\n⚠  Token não encontrado. Rode primeiro:")
        print("   py backend/automation/govbr_chrome.py --login SEU@EMAIL SUASENHA")
        return

    token = TOKEN_FILE.read_text().strip()
    print(f"\n📤 Enviando para o backend ({BACKEND_URL})...")

    try:
        async with httpx.AsyncClient() as cli:
            r = await cli.post(
                f"{BACKEND_URL}/api/govbr/importar-cookies",
                json=dados,
                headers={"Authorization": f"Bearer {token}"},
                timeout=15,
            )
            if r.status_code == 200:
                print("\n✓ GOV.BR conectado com sucesso!")
                print("  Abra: localhost:3000 → GOV.BR → 'Sessão ativa ✓'")
            else:
                print(f"✗ Erro {r.status_code}: {r.text}")
    except Exception as e:
        print(f"✗ Não conectou ao Docker: {e}")
        print(f"  Cookies salvos em: {OUT_FILE.name}")

async def login_sistema(email: str, senha: str):
    try:
        import httpx
        async with httpx.AsyncClient() as cli:
            r = await cli.post(
                f"{BACKEND_URL}/api/auth/login",
                json={"email": email, "password": senha},
                timeout=10,
            )
            if r.status_code == 200:
                TOKEN_FILE.write_text(r.json().get("session_token", ""))
                print("✓ Login realizado! Token salvo.")
            else:
                print(f"✗ {r.json().get('detail','Erro')}")
    except Exception as e:
        print(f"✗ Não conectou: {e}")

if __name__ == "__main__":
    if "--login" in sys.argv:
        idx = sys.argv.index("--login")
        if len(sys.argv) > idx + 2:
            asyncio.run(login_sistema(sys.argv[idx+1], sys.argv[idx+2]))
        else:
            print("Uso: py backend/automation/govbr_chrome.py --login email senha")
    elif "--from-file" in sys.argv:
        asyncio.run(importar_de_arquivo())
    else:
        asyncio.run(main())
