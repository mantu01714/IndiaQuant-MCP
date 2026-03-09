import numpy as np
from scipy.stats import norm

class BlackScholesGreeks:
    @staticmethod
    def calculate_greeks(S, K, T, r, sigma, option_type='call'):
        """Calculate option Greeks using Black-Scholes"""
        if T <= 0:
            return {'delta': 0, 'gamma': 0, 'theta': 0, 'vega': 0, 'iv': sigma * 100}
        
        d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)
        
        if option_type == 'call':
            delta = norm.cdf(d1)
            theta = (-(S * norm.pdf(d1) * sigma) / (2 * np.sqrt(T)) 
                    - r * K * np.exp(-r * T) * norm.cdf(d2))
        else:
            delta = -norm.cdf(-d1)
            theta = (-(S * norm.pdf(d1) * sigma) / (2 * np.sqrt(T)) 
                    + r * K * np.exp(-r * T) * norm.cdf(-d2))
        
        gamma = norm.pdf(d1) / (S * sigma * np.sqrt(T))
        vega = S * norm.pdf(d1) * np.sqrt(T) / 100
        
        return {
            'delta': round(delta, 4),
            'gamma': round(gamma, 4),
            'theta': round(theta / 365, 2),
            'vega': round(vega, 2),
            'iv': round(sigma * 100, 1)
        }
    
    @staticmethod
    def calculate_max_pain(strikes_data):
        """Calculate max pain point"""
        strikes = {}
        for strike_info in strikes_data:
            strike = strike_info['strike']
            strikes[strike] = {
                'ce_oi': strike_info.get('call_oi', 0),
                'pe_oi': strike_info.get('put_oi', 0)
            }
        
        max_pain = None
        min_pain_value = float('inf')
        
        for test_strike in strikes.keys():
            total_pain = 0
            for strike, oi in strikes.items():
                if strike < test_strike:
                    total_pain += (test_strike - strike) * oi['pe_oi']
                elif strike > test_strike:
                    total_pain += (strike - test_strike) * oi['ce_oi']
            
            if total_pain < min_pain_value:
                min_pain_value = total_pain
                max_pain = test_strike
        
        return max_pain
