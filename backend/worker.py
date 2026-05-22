import asyncio
import time
from typing import Dict, Any
from backend.services.cache import cache_store
from data_engine import get_deribit_options, get_btc_price, get_funding_rate
from data_engine_v2 import get_btc_klines_intraday, get_deribit_options_flow, get_deribit_instruments_detailed

class BackgroundWorker:
    def __init__(self):
        self.running = False
        self._task = None

    async def start(self):
        if self.running:
            return
        self.running = True
        self._task = asyncio.create_task(self._worker_loop())
        print("[Worker] Background data engine started.")

    async def stop(self):
        self.running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        print("[Worker] Background data engine stopped.")

    async def _worker_loop(self):
        """
        Continuously fetch and cache core market data.
        Ensures the dashboard API always serves fresh data from memory.
        """
        while self.running:
            try:
                # 1. Options Data (heavy)
                options_df = get_deribit_instruments_detailed()
                if options_df.empty:
                    options_df = get_deribit_options()
                cache_store.set("deribit_options", options_df, ttl=30)
                
                # 2. Spot Price (frequent)
                spot = get_btc_price()
                cache_store.set("btc_price", spot, ttl=10)
                
                # 3. Funding Rate
                funding = get_funding_rate()
                cache_store.set("funding_rate", funding, ttl=300)
                
                # 4. Klines (Multi-timeframe pre-fetch)
                for tf in ["1m", "5m", "15m", "1h"]:
                    klines = get_btc_klines_intraday(interval=tf)
                    cache_store.set(f"klines_{tf}", klines, ttl=30)
                
                # 5. Options Flow
                flow = get_deribit_options_flow()
                cache_store.set("options_flow", flow, ttl=15)
                
                # Wait for next cycle
                await asyncio.sleep(15)
                
            except Exception as e:
                print(f"[Worker] Error in loop: {e}")
                await asyncio.sleep(5)

# Singleton instance
worker = BackgroundWorker()
