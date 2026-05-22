"""
Stealth Execution Engine — Real-time Limit Order Agent.
Based on Schnaubelt (2022) - 'Deep Reinforcement Learning for Limit Order Execution'.

This module simulates a professional 'Execution Desk' that 'walks' a limit order
just inside the best bid/ask to capture the spread and maker rebate.
"""

import time
import pandas as pd
import numpy as np
from datetime import datetime

# Fee Constants
TAKER_FEE = 0.0005     # 0.05%
MAKER_REBATE = -0.0001  # -0.01%
SPREAD_BPS = 2.0       # Average 2bps half-spread

class StealthOrderAgent:
    """
    State machine for a 'Stealth' limit order that adjusts based on live depth.
    """
    def __init__(self, side: str, qty: float, arrival_price: float):
        self.side = side.upper() # 'BUY' or 'SELL'
        self.qty = qty
        self.arrival_price = arrival_price
        
        # Initial 'Market' baseline (if we had bought instantly)
        self.market_cost = arrival_price * (1 + (SPREAD_BPS/2 / 10000)) * (1 + TAKER_FEE)
        
        # State
        self.status = "OPEN" # OPEN, WALKING, FILLED, TIMEOUT
        self.current_limit = arrival_price * (0.9995 if self.side == 'BUY' else 1.0005)
        self.filled_qty = 0.0
        self.avg_fill_price = 0.0
        self.start_time = time.time()
        self.last_update = time.time()
        self.logs = []
        
        self.add_log(f"Order initialized: {self.side} {qty} BTC at ${arrival_price:,.2f}")
        self.add_log(f"Market baseline cost: ${self.market_cost:,.2f} (inc. fees)")

    def add_log(self, msg: str):
        self.logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

    def update_state(self, spot_price: float, ob: dict):
        """
        Adjust the limit price based on the current order book.
        'Walks' the limit to stay at the front of the queue.
        """
        if self.status in ["FILLED", "TIMEOUT"]:
            return
            
        elapsed = time.time() - self.start_time
        self.last_update = time.time()
        
        # Get best bid/ask
        best_bid = ob['bids'][0][0] if ob.get('bids') else spot_price * 0.9999
        best_ask = ob['asks'][0][0] if ob.get('asks') else spot_price * 1.0001
        
        # 1. Update the 'Agent' Strategy
        # Lead the bid for BUY, Lead the ask for SELL
        if self.side == 'BUY':
            new_limit = best_bid + 0.5 # Lead by 50 cents
            # Safety: don't chase too high (adverse selection check)
            if new_limit > self.arrival_price * 1.005: 
                new_limit = self.arrival_price * 1.005
        else:
            new_limit = best_ask - 0.5 # Lead by 50 cents
            if new_limit < self.arrival_price * 0.995:
                new_limit = self.arrival_price * 0.995
                
        if new_limit != self.current_limit:
            self.add_log(f"Walking limit: ${self.current_limit:,.2f} -> ${new_limit:,.2f}")
            self.current_limit = new_limit

        # 2. Simulate Fill (Heuristic)
        # In a real-time sim, we look at if the price 'crossed' our limit.
        is_filled = False
        if self.side == 'BUY' and spot_price <= self.current_limit:
            is_filled = True
        elif self.side == 'SELL' and spot_price >= self.current_limit:
            is_filled = True
            
        if is_filled:
            self.status = "FILLED"
            self.filled_qty = self.qty
            self.avg_fill_price = self.current_limit
            self.add_log(f"FILLED at ${self.avg_fill_price:,.2f} (MAKER)")
            
        # 3. Timeout Check (e.g., 5 mins for this UI sim)
        elif elapsed > 300: 
            self.status = "TIMEOUT"
            # In timeout, we market buy/sell at the current spot (Taker)
            self.avg_fill_price = spot_price * (1.0002 if self.side == 'BUY' else 0.9998)
            self.filled_qty = self.qty
            self.add_log(f"TIMEOUT: Forced market fill at ${self.avg_fill_price:,.2f} (TAKER)")

    def get_savings_summary(self) -> dict:
        """
        Calculate Alpha (Savings) of the Optimizer vs. a Market order.
        """
        if self.filled_qty == 0:
            return {"savings_bps": 0, "savings_usd": 0}
            
        # Realized Cost (Price + Maker Rebate or Taker Fee)
        is_maker = self.status == "FILLED"
        fee = MAKER_REBATE if is_maker else TAKER_FEE
        realized_cost = (self.avg_fill_price * self.qty) * (1 + fee)
        
        savings_usd = (self.market_cost * self.qty / self.arrival_price * self.arrival_price) - realized_cost
        # Simplified:
        total_market_cost = self.market_cost * self.qty
        savings_usd = total_market_cost - realized_cost
        savings_bps = (savings_usd / total_market_cost) * 10000
        
        return {
            "savings_bps": round(savings_bps, 1),
            "savings_usd": round(savings_usd, 2),
            "is_maker": is_maker
        }
