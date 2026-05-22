import React, { useState, useEffect } from 'react';
import { DashboardData } from './types/market';
import { MarketService } from './services/marketService';
import MetricCard from './components/MetricCard';
import {
  LayoutDashboard, Activity, Layers, ShieldAlert, Cpu, Zap,
  TrendingUp, BarChart3, Eye, BrainCircuit,
  Sun, Moon, Clock, Menu, X
} from 'lucide-react';

// Sub-Views
import SummaryView from './views/SummaryView';
import GexView from './views/GexView';
import GreeksView from './views/GreeksView';
import IntradayView from './views/IntradayView';
import MicroView from './views/MicroView';
import MacroView from './views/MacroView';
import DirectionView from './views/DirectionView';
import AdvancedView from './views/AdvancedView';

type ViewId = 'summary' | 'gex' | 'greeks' | 'intraday' | 'micro' | 'macro' | 'direction' | 'advanced';

const VIEWS: { id: ViewId; label: string; icon: any }[] = [
  { id: 'summary', label: 'SUMMARY', icon: LayoutDashboard },
  { id: 'gex', label: 'GEX PROFILE', icon: BarChart3 },
  { id: 'greeks', label: 'GREEKS', icon: Layers },
  { id: 'intraday', label: 'INTRADAY', icon: Activity },
  { id: 'micro', label: 'MICRO-STRUCT', icon: Eye },
  { id: 'macro', label: 'MACRO', icon: TrendingUp },
  { id: 'direction', label: 'DIRECTION', icon: ShieldAlert },
  { id: 'advanced', label: 'ADV-QUANT', icon: BrainCircuit },
];

const App: React.FC = () => {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<ViewId>('summary');
  const [lastUpdate, setLastUpdate] = useState<string>('');
  const [timeframe, setTimeframe] = useState<string>('5m');
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const fetchData = async (tf?: string) => {
    try {
      const d = await MarketService.getDashboardData(tf || timeframe);
      setData(d);
      setError(null);
      setLastUpdate(new Date().toLocaleTimeString());
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const iv = setInterval(() => fetchData(), 15000);
    return () => clearInterval(iv);
  }, [timeframe]);

  useEffect(() => {
    if (theme === 'light') {
      document.documentElement.classList.add('theme-light');
    } else {
      document.documentElement.classList.remove('theme-light');
    }
  }, [theme]);

  if (loading && !data) return (
    <div className="flex flex-col items-center justify-center min-h-screen bg-black font-mono text-signal-orange">
      <Zap className="w-10 h-10 mb-4 animate-pulse" />
      <div className="text-lg animate-pulse font-bold tracking-widest uppercase">
        Initializing Institutional Data Feed...
      </div>
    </div>
  );

  const d = data!;
  const spot = d.spot_price;
  const kl = d.key_levels;

  return (
    <div className="flex min-h-screen bg-bg-primary text-text-primary p-2 gap-2 overflow-hidden transition-colors duration-300">
      {/* ── Sidebar ── */}
      <aside className={`flex flex-col flex-shrink-0 border-r border-border transition-all duration-300 ease-in-out ${
        sidebarOpen ? 'w-44 opacity-100' : 'w-0 opacity-0 pointer-events-none'
      }`}>
        <div className="flex items-center gap-2 p-3 border-b border-border mb-4">
          <div className="w-7 h-7 bg-signal-orange flex items-center justify-center rounded">
            <Zap className="text-black w-4 h-4" />
          </div>
          <div className="font-bold text-sm tracking-tight overflow-hidden whitespace-nowrap">GEX-TERM v3</div>
        </div>

        <nav className="flex flex-col gap-0.5 flex-1 overflow-hidden">
          {VIEWS.map(v => (
            <div
              key={v.id}
              onClick={() => setView(v.id)}
              className={`flex items-center gap-3 px-3 py-2.5 cursor-pointer transition-all text-[10px] font-bold uppercase tracking-widest whitespace-nowrap ${
                view === v.id
                  ? 'nav-active text-text-primary border-r-2 border-signal-orange bg-white/[0.03]'
                  : 'text-text-muted hover:text-text-primary hover:bg-white/[0.02]'
              }`}
            >
              <v.icon className="w-4 h-4 flex-shrink-0" />
              <span>{v.label}</span>
            </div>
          ))}
        </nav>

        <div className="p-3 mt-auto flex flex-col gap-2 overflow-hidden">
          <button
            onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
            className="flex items-center justify-between px-3 py-2 rounded-md bg-bg-elevated border border-border hover:border-border-bright transition-all text-[9px] font-bold uppercase tracking-widest text-text-muted hover:text-text-primary whitespace-nowrap"
          >
            <div className="flex items-center gap-2">
              {theme === 'dark' ? <Moon size={12} /> : <Sun size={12} />}
              <span>{theme === 'dark' ? 'Dark' : 'Light'}</span>
            </div>
          </button>

          <div className="glass-panel p-3 min-w-[120px]">
            <div className="text-[8px] text-text-muted uppercase font-bold mb-2">System</div>
            <div className="flex items-center gap-2">
              <div className={`w-1.5 h-1.5 rounded-full animate-pulse-dot ${error ? 'bg-signal-red' : 'bg-signal-green'}`} />
              <span className={`text-[9px] font-bold ${error ? 'text-signal-red' : 'text-signal-green'}`}>
                {error ? 'DISCONNECTED' : 'LIVE'}
              </span>
            </div>
          </div>
        </div>
      </aside>

      {/* ── Main Content ── */}
      <main className="flex-1 flex flex-col gap-2 overflow-auto">
        {/* ── Price Header Bar ── */}
        <div className="terminal-card flex justify-between items-center py-2 px-4 border-b-2 border-signal-orange">
          <div className="flex items-center gap-5">
            <button 
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="p-1.5 hover:bg-white/5 rounded transition-colors text-text-muted hover:text-signal-orange"
            >
              {sidebarOpen ? <X size={20} /> : <Menu size={20} />}
            </button>

            <div className="flex flex-col">
              <span className="text-signal-orange font-bold text-[8px] uppercase tracking-widest">BTC/USD</span>
              <span className="text-3xl font-mono font-bold tracking-tighter leading-none">
                ${spot?.toLocaleString(undefined, { maximumFractionDigits: 0 })}
              </span>
            </div>
            
            <div className="h-8 w-px bg-border mx-2" />

            <div className="flex flex-col gap-1">
              <span className="text-text-muted text-[8px] uppercase font-bold flex items-center gap-1">
                <Clock size={10} /> Timeframe
              </span>
              <div className="flex gap-1">
                {['1m', '5m', '15m', '1h'].map(tf => (
                  <button
                    key={tf}
                    onClick={() => setTimeframe(tf)}
                    className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border transition-all ${
                      timeframe === tf
                        ? 'bg-signal-orange border-signal-orange text-black'
                        : 'bg-bg-elevated border-border text-text-muted hover:border-border-bright hover:text-text-primary'
                    }`}
                  >
                    {tf}
                  </button>
                ))}
              </div>
            </div>
          </div>
          <div className="flex gap-6 text-[10px] font-bold">
            <div className="flex flex-col items-end">
              <span className="text-text-muted text-[8px] uppercase">Regime</span>
              <span className="text-signal-blue uppercase">{d.regime?.regime || '—'}</span>
            </div>
            <div className="flex flex-col items-end">
              <span className="text-text-muted text-[8px] uppercase">Dealer</span>
              <span className="text-signal-green uppercase">{d.dealer_flow?.zone || '—'}</span>
            </div>
            <div className="flex flex-col items-end">
              <span className="text-text-muted text-[8px] uppercase">Funding</span>
              <span className="text-text-primary font-mono">
                {d.funding ? `${(d.funding.current * 100).toFixed(4)}%` : '—'}
              </span>
            </div>
          </div>
        </div>

        {/* ── Key Level Metrics ── */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-2">
          <MetricCard title="Live Index" value={`$${spot?.toLocaleString()}`} status="orange" />
          <MetricCard title="Call Wall (Ceiling)" value={`$${kl?.call_wall?.toLocaleString()}`} status="red" />
          <MetricCard title="Put Wall (Floor)" value={`$${kl?.put_wall?.toLocaleString()}`} status="green" />
          <MetricCard title="Gamma Flip" value={`$${kl?.zero_gamma?.toLocaleString()}`} status="gold" />
          <MetricCard
            title="Bias"
            value={d.bias?.daily?.toUpperCase() || '—'}
            status={d.bias?.daily === 'bullish' ? 'green' : d.bias?.daily === 'bearish' ? 'red' : 'orange'}
            subtitle={`Conviction: ${d.bias?.conviction || '—'}`}
          />
        </div>

        {/* ── View Content (Memoized Switcher) ── */}
        <div className="flex-1 min-h-0">
          <React.Suspense fallback={<div className="p-10 text-center animate-pulse">Loading View...</div>}>
            {view === 'summary' && <SummaryView data={d} theme={theme} />}
            {view === 'gex' && <GexView data={d} theme={theme} />}
            {view === 'greeks' && <GreeksView data={d} theme={theme} />}
            {view === 'intraday' && <IntradayView data={d} theme={theme} />}
            {view === 'micro' && <MicroView data={d} theme={theme} />}
            {view === 'macro' && <MacroView data={d} theme={theme} />}
            {view === 'direction' && <DirectionView data={d} theme={theme} />}
            {view === 'advanced' && <AdvancedView data={d} theme={theme} />}
          </React.Suspense>
        </div>
      </main>
    </div>
  );
};

export default App;
