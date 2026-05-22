from fastapi import APIRouter, HTTPException
import pandas as pd
from data_engine import get_deribit_options, get_btc_price
from data_engine_v2 import get_deribit_instruments_detailed
from gamma_calc import compute_gex_profile, find_key_levels, compute_dealer_flow, determine_regime
from greeks_calc import compute_vanna_exposure, compute_charm_exposure

router = APIRouter(prefix="/api", tags=["GEX"])

@router.get("/gex")
async def get_gex_data():
    """Returns core GEX profile and key levels."""
    try:
        options_df = get_deribit_instruments_detailed()
        if options_df.empty:
            options_df = get_deribit_options()
        
        spot_price = get_btc_price()
        gex_profile = compute_gex_profile(options_df)
        key_levels = find_key_levels(options_df, gex_profile)
        dealer_flow = compute_dealer_flow(gex_profile, spot_price)
        regime = determine_regime(spot_price, key_levels["zero_gamma"])
        
        return {
            "spot_price": spot_price,
            "key_levels": key_levels,
            "dealer_flow": dealer_flow,
            "regime": regime,
            "gex_profile": gex_profile.to_dict()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/greeks")
async def get_greeks_data():
    try:
        options_df = get_deribit_instruments_detailed()
        spot_price = get_btc_price()
        vanna = compute_vanna_exposure(options_df, spot_price)
        charm = compute_charm_exposure(options_df, spot_price)
        return {"vanna": vanna.to_dict(), "charm": charm.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
