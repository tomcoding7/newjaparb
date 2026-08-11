from typing import Dict, Any
from core.config import Config

def evaluate_deal(
    total_landed_cost_usd: float,
    global_market_value_usd: float,
    data_reliability: float = 1.0  # Float from 0.0 to 1.0 indicating price check reliability
) -> Dict[str, Any]:
    """
    Evaluates an arbitrage deal and returns a score out of 100 points,
    as well as a recommendation action: STRONG BUY, BUY, CONSIDER, or PASS.
    
    Score Weights:
    - 40 points: Profit Margin (reaches max score at 40% margin)
    - 40 points: Net Profit (reaches max score at $100+ profit)
    - 20 points: Data Reliability (multiplied by the reliability input factor)
    """
    # Safeguard division by zero
    if global_market_value_usd <= 0:
        return {
            "net_profit_usd": 0.0,
            "profit_margin": 0.0,
            "deal_score": 0,
            "action": "PASS",
            "reason": "Invalid or missing global market value estimation"
        }
        
    net_profit = global_market_value_usd - total_landed_cost_usd
    margin = net_profit / global_market_value_usd if global_market_value_usd > 0 else 0.0
    
    # 1. Profit Margin Score (0 to 40 pts)
    # Reaches maximum score at 40% margin or above
    margin_pts = min(max(margin / 0.40, 0.0), 1.0) * 40.0
    
    # 2. Net Profit Score (0 to 40 pts)
    # Reaches maximum score at $100 USD profit or above
    profit_pts = min(max(net_profit / 100.0, 0.0), 1.0) * 40.0
    
    # 3. Data Reliability Score (0 to 20 pts)
    reliability_pts = min(max(data_reliability, 0.0), 1.0) * 20.0
    
    total_score = round(margin_pts + profit_pts + reliability_pts)
    
    # Determine Action Category based on profit thresholds and total score
    if net_profit < 0:
        action = "PASS"
        reason = "Negative profit (arbitrage loss opportunity)"
    elif net_profit < Config.MIN_PROFIT_USD:
        action = "PASS"
        reason = f"Net profit (${net_profit:.2f}) below threshold limit (${Config.MIN_PROFIT_USD:.2f})"
    elif margin < Config.MIN_PROFIT_MARGIN:
        action = "CONSIDER"
        reason = f"Profit margin ({margin*100:.1f}%) below minimum required margin ({Config.MIN_PROFIT_MARGIN*100:.1f}%)"
    else:
        # High profit, high margin deals
        if total_score >= 75:
            action = "STRONG BUY"
            reason = "High profit margin and absolute returns backed by reliable historical data"
        elif total_score >= 50:
            action = "BUY"
            reason = "Solid margins and profit parameters matching sourcing criteria"
        else:
            action = "CONSIDER"
            reason = "Profitable, but profit levels or data reliability are slightly low"
            
    return {
        "net_profit_usd": round(net_profit, 2),
        "profit_margin_pct": round(margin * 100, 1),
        "score_breakdown": {
            "margin_points": round(margin_pts, 1),
            "profit_points": round(profit_pts, 1),
            "reliability_points": round(reliability_pts, 1)
        },
        "deal_score": total_score,
        "action": action,
        "reason": reason
    }
