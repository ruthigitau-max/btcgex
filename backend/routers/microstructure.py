from fastapi import APIRouter, HTTPException
from data_engine import get_btc_price
from data_engine_v2 import get_deribit_instruments_detailed, get_btc_order_book
from gamma_calc import compute_gex_profile, compute_strike_stability

router = APIRouter(prefix="/api", tags=["Microstructure"])

@router.get("/microstructure")
async def get_microstructure():
    try:
        spot_price = get_btc_price()
        order_book = get_btc_order_book(samples=1)
        options_df = get_deribit_instruments_detailed()
        gex_profile = compute_gex_profile(options_df)
        stability = compute_strike_stability(gex_profile, order_book, spot_price)
        return {"stability_map": stability}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
