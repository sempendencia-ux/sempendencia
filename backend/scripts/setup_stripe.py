"""
Cria os produtos e preços no Stripe.
Rode UMA VEZ após configurar o STRIPE_SECRET_KEY.

  python scripts/setup_stripe.py
"""
import os, stripe
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")
stripe.api_key = os.environ["STRIPE_SECRET_KEY"]

planos = [
    {"nome": "SemPendência Essencial",    "preco_cents": 14700, "key": "essencial"},
    {"nome": "SemPendência Profissional", "preco_cents": 34700, "key": "profissional"},
    {"nome": "SemPendência Enterprise",   "preco_cents": 89700, "key": "enterprise"},
]

print("Criando produtos e preços no Stripe...\n")
for p in planos:
    produto = stripe.Product.create(
        name=p["nome"],
        metadata={"plano": p["key"]}
    )
    preco = stripe.Price.create(
        product=produto.id,
        unit_amount=p["preco_cents"],
        currency="brl",
        recurring={"interval": "month"},
        metadata={"plano": p["key"]}
    )
    print(f"✓ {p['nome']}")
    print(f"  Product ID: {produto.id}")
    print(f"  Price ID:   {preco.id}  ← cole este no .env como STRIPE_PRICE_{p['key'].upper()}\n")

print("Pronto! Cole os Price IDs no seu .env e no Fly.io secrets.")
