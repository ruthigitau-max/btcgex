from fpdf import FPDF

class PDF(FPDF):
    def header(self):
        self.set_font('helvetica', 'B', 16)
        self.set_text_color(0, 180, 216) # Color from dashboard theme (primary blue)
        self.cell(0, 10, 'BTC GEX STREAM TERMINAL -- USER GUIDE', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('helvetica', 'I', 8)
        self.set_text_color(128)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

def create_pdf():
    pdf = PDF()
    pdf.add_page()
    pdf.set_font("helvetica", size=12)
    
    sections = [
        ("1. The Core Dashboard (Top Row)", 
         "These are your 'Quick Stats' for a 5-second market check.\n\n"
         "  * BTC Price: The current spot price of Bitcoin (Binance).\n"
         "  * Call Wall: The 'Ceiling.' This is the price level where the most Call Options are concentrated. Bitcoin usually struggles to break above this.\n"
         "  * Put Wall: The 'Floor.' This is the price level with the most Put Options. It acts as strong support.\n"
         "  * Gamma Flip: The most important 'vibe check' level. Above this price, the market is stable. Below this price, the market becomes wild and prone to fast moves.\n"
         "  * Funding Rate: Shows if traders are mostly Long (Green) or Short (Red). If it's very high, the market is 'crowded' and might crash soon."),
        
        ("2. GEX Profile (Tab 1)",
         "What it is: A map of 'Dealer Gravity.' Options dealers have to buy and sell Bitcoin to manage their risk. This chart shows you exactly where they will be active.\n\n"
         "How to use it:\n"
         "  * Strike Heatmap: Bright colors show where the 'Big Money' is positioning.\n"
         "  * Wall Stability: [HARD] walls are solid (Price likely bounces). [LEAKY] walls are 'fake' (Price likely breaks).\n"
         "  * Combined Chart: Overlays these walls directly on the price candles."),
        
        ("3. Options Flow & Greeks (Tabs 2-5)",
         "What it is: These tools look 'under the hood' of the options market.\n\n"
         "  * Dealer Flow Oscillator: High line (Green Zone) means stable 'pinned' prices. Falling line (Red Zone) means volatile 'trending' moves.\n"
         "  * Unusual Activity: Bubble size shows trade volume. Large bubbles = 'Whale' activity.\n"
         "  * Vanna & Charm: Metrics that show how Gamma walls shift over time or as volatility changes."),
        
        ("4. NY Intraday Tools (Tab 8)",
         "What it is: Specially designed for high-volatility New York trading hours.\n\n"
         "  * 0DTE GEX: Powerful magnets for day trading (Expiring TODAY).\n"
         "  * VWAP Confluence: Where tech analysis meets Gamma Walls. Strong confluence = High-conviction trade.\n"
         "  * Squeeze Velocity: Measures how fast a short squeeze is building up at a level."),
        
        ("5. Microstructure & Risk (Tab 9)",
         "What it is: Tracking the 'Predatory' side of the market.\n\n"
         "  * V-PIN (Toxicity): Tells you if 'informed' sellers are active. If Red, stay out of longs.\n"
         "  * Cascade Risk Forecast: A heatmap of potential 'flash crash' zones.\n"
         "  * CVD: Tracks aggressive buying vs selling volume. Divergences signal price reversals."),
        
        ("6. Gamma Crisis Simulator (Tab 11)",
         "What it is: A 'What-if' engine for analyzing drastic market shocks.\n\n"
         "  * Stress Tester: Instead of placing trades, this tool allows you to simulate extreme events (e.g. a 10% spot drop or massive IV spike).\n"
         "  * How it works: It projects how dealer gamma walls will shift dynamically under stress, helping you identify true support/resistance levels before the crash happens.")
    ]
    
    for title, body in sections:
        pdf.set_font("helvetica", 'B', 14)
        pdf.set_text_color(0, 180, 216)
        pdf.cell(0, 10, title, 0, 1)
        pdf.ln(2)
        
        pdf.set_font("helvetica", size=11)
        pdf.set_text_color(0, 0, 0)
        pdf.multi_cell(0, 6, body)
        pdf.ln(8)

    # 7. Cheat Sheet
    pdf.set_font("helvetica", 'B', 14)
    pdf.set_text_color(255, 62, 62) # Reddish alert
    pdf.cell(0, 10, "STRETEGY CHEAT SHEET", 0, 1)
    pdf.ln(2)
    
    pdf.set_font("helvetica", size=10)
    pdf.set_text_color(0, 0, 0)
    data = [
        ["Market State", "Key Indicator", "Action"],
        ["Stable / Quiet", "Price > Gamma Flip", "Fade [HARD] walls (Bounces)."],
        ["Trending / Wild", "Price < Gamma Flip", "Trade Breakouts (Momentum)."],
        ["Danger Zone!", "High V-PIN + LEAKY", "Stop Trading / Tighten Stops."],
        ["Squeeze Alert", "High Squeeze Velocity", "Target Next GEX Magnet."]
    ]
    
    for row in data:
        line = f" {row[0]:<15} | {row[1]:<20} | {row[2]}"
        pdf.cell(0, 8, line, border=1, ln=1)

    # Save to file
    pdf.output("BTC_GEX_Terminal_Guide.pdf")
    print("PDF Generated successfully: BTC_GEX_Terminal_Guide.pdf")

if __name__ == "__main__":
    create_pdf()
