import React from 'react';
import { DashboardData } from '../types/market';
import GarchVolChart from '../components/GarchVolChart';
import FundingHeatmap from '../components/FundingHeatmap';
import OiComparisonWidget from '../components/OiComparisonWidget';
import DealerPnlChart from '../components/DealerPnlChart';

interface ViewProps {
  data: DashboardData;
  theme: string;
}

const AdvancedView: React.FC<ViewProps> = ({ data, theme }) => (
  <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 overflow-y-auto pr-1 h-full pb-4">
    <GarchVolChart data={data.garch_vol} theme={theme} />
    <FundingHeatmap data={data.funding_heatmap} />
    <OiComparisonWidget data={data.oi_comparison} />
    <DealerPnlChart data={data.dealer_pnl} theme={theme} />
  </div>
);

export default React.memo(AdvancedView);
