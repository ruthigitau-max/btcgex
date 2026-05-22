import { DashboardData, AmtData } from '../types/market';

const BASE_URL = '/api';

export const MarketService = {
  async getDashboardData(timeframe: string = '5m'): Promise<DashboardData> {
    const resp = await fetch(`${BASE_URL}/dashboard?tf=${timeframe}`);
    if (!resp.ok) throw new Error('DASHBOARD SUBSYSTEM OFFLINE');
    return resp.json();
  },

  async getAmtData(): Promise<AmtData> {
    const resp = await fetch(`${BASE_URL}/amt`);
    if (!resp.ok) throw new Error('AMT SUBSYSTEM OFFLINE');
    return resp.json();
  },
};
