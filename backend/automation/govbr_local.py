"""
govbr_local.py — Script para rodar NO SEU COMPUTADOR (fora do Docker).
Abre o Chrome visível, você faz login no GOV.BR, ele salva os cookies
num arquivo JSON que o backend Docker usa depois.

Como usar:
  1. pip install playwright cryptography
  2. playwright install chromium
  3. python automation/govbr_local.py

O script vai:
  - Abrir o Chrome com o GOV.BR
  - Aguardar você fazer login (até 5 minutos)
  - Salvar os cookies em govbr_cookies.json
  - Você copia esse arquivo para o backend via API
"""
import asyncio, json, os, sys
from pathlib import Path
from datetime import datetime

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("❌ Playwright não instalado. Rode: pip install playwright && playwright install chromium")
    sys.exit(1)

GOVBR_URL    = "https://sso.acesso.gov.br/login"
OUTPUT_FILE  = Path(__file__).parent.parent / "govbr_cookies.json"
BACKEND_URL  = os.environ.get("BACKEND_URL", "http://localhost:8000")

async def capturar_sessao():
    print("\n" + "="*55)
    print("  SemPendência — Captura de sessão GOV.BR")
    print("="*55)
    print("\n📋 O Chrome vai abrir com o GOV.BR.")
    print("   Faça login normalmente com seu CPF.")
    print("   Aguardamos até 5 minutos.\n")

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=False,
            args=["--no-sandbox", "--start-maximized"],
        )
        context = await browser.new_context(
            viewport=None,
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )
        page = await context.new_page()

        print("🌐 Abrindo GOV.BR...")
        await page.goto(GOVBR_URL, wait_until="networkidle")

        print("⏳ Aguardando login... (faça login na janela que abriu)")
        print("   O Chrome vai fechar sozinho após o login.\n")

        # Aguarda sair da página de login (até 5 min)
        try:
            await page.wait_for_function(
                """() => {
                    const url = window.location.href;
                    return !url.includes('sso.acesso.gov.br/login') &&
                           !url.includes('sso.acesso.gov.br/authorize');
                }""",
                timeout=300_000
            )
        except Exception:
            print("⏰ Tempo esgotado (5 minutos). Tente novamente.")
            await browser.close()
            return None

        # Pequena pausa para carregar a sessão completa
        await page.wait_for_timeout(2000)

        # Captura cookies
        cookies = await context.cookies()
        print(f"✓ Login detectado! {len(cookies)} cookies capturados.")

        # Tenta extrair CPF da página
        cpf = ""
        try:
            body = await page.inner_text("body")
            import re
            match = re.search(r"\d{3}\.\d{3}\.\d{3}-\d{2}", body)
            if match:
                cpf = match.group(0)
                print(f"✓ CPF identificado: {cpf[:3]}.***.***-{cpf[-2:]}")
        except Exception:
            pass

        await browser.close()

        # Salva cookies localmente
        dados = {
            "cookies": cookies,
            "cpf_govbr": cpf,
            "capturado_em": datetime.now().isoformat(),
        }
        OUTPUT_FILE.write_text(json.dumps(dados, indent=2, ensure_ascii=False))
        print(f"\n✓ Cookies salvos em: {OUTPUT_FILE}")

        return dados

async def enviar_para_backend(dados: dict):
    """Envia os cookies capturados para o backend Docker via API."""
    try:
        import httpx
        print(f"\n📤 Enviando cookies para o backend ({BACKEND_URL})...")

        # Lê o session_token do arquivo local se existir
        token_file = Path(__file__).parent.parent / ".admin_token"
        token = token_file.read_text().strip() if token_file.exists() else ""

        if not token:
            print("⚠  Token de admin não encontrado.")
            print("   Execute primeiro: python automation/govbr_local.py --login admin@email.com suasenha")
            return False

        async with httpx.AsyncClient() as cli:
            r = await cli.post(
                f"{BACKEND_URL}/api/govbr/importar-cookies",
                json=dados,
                headers={"Authorization": f"Bearer {token}"},
                timeout=15
            )
            if r.status_code == 200:
                print("✓ Cookies importados pelo backend com sucesso!")
                print("  Volte ao sistema — GOV.BR estará conectado.")
                return True
            else:
                print(f"✗ Erro ao importar: {r.status_code} — {r.text}")
                return False
    except Exception as e:
        print(f"✗ Não foi possível conectar ao backend: {e}")
        print(f"  Verifique se o Docker está rodando em {BACKEND_URL}")
        return False

async def fazer_login_admin(email: str, senha: str):
    """Faz login no sistema e salva o token para uso posterior."""
    try:
        import httpx
        async with httpx.AsyncClient() as cli:
            r = await cli.post(
                f"{BACKEND_URL}/api/auth/login",
                json={"email": email, "password": senha},
                timeout=10
            )
            if r.status_code == 200:
                token = r.json().get("session_token", "")
                token_file = Path(__file__).parent.parent / ".admin_token"
                token_file.write_text(token)
                print(f"✓ Login realizado! Token salvo em .admin_token")
                return token
            else:
                print(f"✗ Erro no login: {r.json().get('detail','')}")
                return None
    except Exception as e:
        print(f"✗ Não foi possível conectar: {e}")
        return None

if __name__ == "__main__":
    import sys

    if "--login" in sys.argv:
        idx = sys.argv.index("--login")
        if len(sys.argv) > idx + 2:
            email = sys.argv[idx + 1]
            senha = sys.argv[idx + 2]
            asyncio.run(fazer_login_admin(email, senha))
        else:
            print("Uso: python govbr_local.py --login email@exemplo.com suasenha")
    else:
        dados = asyncio.run(capturar_sessao())
        if dados:
            asyncio.run(enviar_para_backend(dados))
