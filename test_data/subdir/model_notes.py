# model_notes.py — scratch notes on Poisson regression for soccer

# Poisson model for expected goals (xG)
# lambda_home = exp(attack_home + defence_away + home_advantage)
# lambda_away = exp(attack_away + defence_home)

# To get match result probabilities:
# P(home wins) = sum over i>j of P(X=i)*P(Y=j)
# where X ~ Poisson(lambda_home), Y ~ Poisson(lambda_away)

# Fuzzy logic extension: apply handicap lines
# Asian handicap -1.5 means home team must win by 2+ goals

import math

def poisson_prob(lam, k):
    """P(X=k) for Poisson distribution with mean lam."""
    return (lam**k * math.exp(-lam)) / math.factorial(k)
