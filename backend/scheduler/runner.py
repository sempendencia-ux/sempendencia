"""scheduler/runner.py — Ponto de entrada do scheduler. Rode com: python -m scheduler.runner"""
import asyncio, logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

if __name__ == "__main__":
    from scheduler.jobs import run_scheduler
    asyncio.run(run_scheduler())
