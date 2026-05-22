export interface GexKeyLevels {
  call_wall: number;
  put_wall: number;
  zero_gamma: number;
  max_gamma_strike?: number;
}

export interface DealerFlow {
  zone: string;
  net_gamma?: number;
}

export interface MarketRegime {
  regime: string;
  description: string;
}

export interface GexProfile {
  [strike: string]: number;
}

export interface GexPoint {
  strike: number;
  value: number;
}

export interface Funding {
  current: number;
  avg_24h: number;
  trend: string;
}

export interface Bias {
  daily: string;
  weekly: string;
  conviction: string;
}

export interface VpinData {
  vpin: number;
  label: string;
  status: string;
  color: string;
}

export interface CascadeRisk {
  strike: number;
  risk_score: number;
  status: string;
  gex: number;
}

export interface StabilityInfo {
  label: string;
  score: number;
}

export interface Squeeze {
  velocity: number;
  direction?: string;
  label?: string;
}

export interface RvIv {
  ratio: number;
  rv?: number;
  iv?: number;
  label?: string;
}

export interface Pcr {
  put_call_ratio: number;
  label?: string;
}

export interface Kline {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface UnusualActivity {
  strike: number;
  type: string;
  volume: number;
  open_interest: number;
  iv: number;
  expiry: string;
}

export interface AmtMetrics {
  vah: number;
  val: number;
  poc: number;
}

export interface AmtData {
  yesterday: AmtMetrics | null;
  today: AmtMetrics | null;
}

export interface GarchVol {
  current_rv: number;
  forecast_vol: number;
  vol_trend: string;
  forecast_series: { hour: number; vol: number }[];
  persistence: number;
  half_life: number;
}

export interface FundingHeatmapEntry {
  date: string;
  period: number;
  rate: number;
  rate_pct: number;
  intensity: number;
}

export interface OiComparison {
  deribit_total_oi: number;
  deribit_call_oi: number;
  deribit_put_oi: number;
  deribit_notional_usd: number;
  binance_futures_oi: number;
  oi_ratio: number;
  divergence: string;
  interpretation: string;
}

export interface DealerPnlEntry {
  time: string;
  pnl: number;
  cumulative: number;
}

export interface DealerPnl {
  estimated_pnl_24h: number;
  pnl_per_bar: DealerPnlEntry[];
  regime_impact: string;
  regime_description: string;
  avg_gamma_at_spot: number;
}

export interface GexHeatmap {
  strikes: number[];
  expiries: string[];
  values: number[][];
}

export interface OptionsFlowTrade {
  time: string;
  instrument_name: string;
  type: string;
  strike: number;
  side: string;
  amount: number;
  price_usd: number;
  notional: number;
  flow_type: string;
}

export interface DashboardData {
  spot_price: number;
  key_levels: GexKeyLevels;
  dealer_flow: DealerFlow;
  regime: MarketRegime;
  bias: Bias;
  funding: Funding;

  gex_profile: GexPoint[];
  gex_0dte: GexPoint[];

  vanna: GexPoint[];
  charm: GexPoint[];
  unusual_activity: UnusualActivity[];
  vol_term: any[];
  pcr: Pcr;

  vpin: VpinData;
  cascade_risk: CascadeRisk[];
  stability_map: Record<string, StabilityInfo>;

  squeeze: Squeeze;
  rv_iv: RvIv;
  cvd: any[];
  vwap: any[];
  vol_profile: any[];
  liq_bubbles: any[];

  klines: Kline[];
  klines_5m: Kline[];
  oi_hist: any[];
  ls_ratio: any[];
  funding_hist: any[];

  # Advanced Features
  garch_vol?: GarchVol;
  funding_heatmap?: FundingHeatmapEntry[];
  oi_comparison?: OiComparison;
  dealer_pnl: DealerPnl;
  gex_heatmap: GexHeatmap;
  options_flow: OptionsFlowTrade[];
}
