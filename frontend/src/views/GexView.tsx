import React from 'react';
import { DashboardData } from '../types/market';
import GexProfileWidget from '../components/GexProfileWidget';
import GexChart from '../components/GexChart';
import GexHeatmap from '../components/GexHeatmap';
import OptionsFlowScanner from '../components/OptionsFlowScanner';

interface ViewProps {
  data: DashboardData;
  theme: string;
}

const GexView: React.FC<ViewProps> = ({ data, theme }) => (
  <div className="flex flex-col gap-2 h-full overflow-y-auto pr-1">
    {/* Top: Profile Widget (Advanced Greeks) */}
    <div className="min-h-[450px]">
      <GexProfileWidget
        gexData={data.gex_0dte}
        vannaData={data.vanna}
        charmData={data.charm}
        cascadeRiskData={data.cascade_risk}
        unusualActivityData={data.unusual_activity}
        spotPrice={data.spot_price}
        callWall={data.key_levels.call_wall}
        putWall={data.key_levels.put_wall}
        zeroGamma={data.key_levels.zero_gamma}
        theme={theme}
      />
    </div>

    {/* Middle: Heatmap & Flow Scanner */}
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-2 min-h-[400px]">
      <GexHeatmap data={data.gex_heatmap} theme={theme} />
      <OptionsFlowScanner trades={data.options_flow} />
    </div>

    {/* Bottom: Full Term Profile */}
    <div className="terminal-card p-0 overflow-hidden min-h-[350px] mb-4">
      <div className="terminal-header">Net Gamma Profile (Term Structure Aggregated)</div>
      <GexChart
        data={data.gex_profile}
        spotPrice={data.spot_price}
        callWall={data.key_levels.call_wall}
        putWall={data.key_levels.put_wall}
        zeroGamma={data.key_levels.zero_gamma}
        orientation="v"
        theme={theme}
      />
    </div>
  </div>
);

export default React.memo(GexView);
