
from marketmind.fundamentals import calculate_financial_health_score


def test_complete_financial_data():
    ratios = {
        "gross_profit_margin": 35,
        "operating_profit_margin": 18,
        "net_profit_margin": 12,
        "current_ratio": 2,
        "debt_to_equity": 0.4,
        "revenue_growth": 12,
        "free_cash_flow": 5000
    }

    score, breakdown, coverage = calculate_financial_health_score(ratios)

    assert score == 100
    assert coverage == 100
    assert len(breakdown) == 5


def test_missing_financial_data():
    ratios = {
        "gross_profit_margin": 35,
        "operating_profit_margin": None,
        "net_profit_margin": 12,
        "current_ratio": None,
        "debt_to_equity": 0.4,
        "revenue_growth": None,
        "free_cash_flow": 5000
    }

    score, breakdown, coverage = calculate_financial_health_score(ratios)

    assert score == 100
    assert coverage == 55
    assert breakdown["Liquidity"]["score"] is None
    assert breakdown["Revenue Growth"]["score"] is None


def test_poor_financial_performance():
    ratios = {
        "gross_profit_margin": 10,
        "operating_profit_margin": 5,
        "net_profit_margin": 2,
        "current_ratio": 0.8,
        "debt_to_equity": 1.5,
        "revenue_growth": -5,
        "free_cash_flow": -1000
    }

    score, breakdown, coverage = calculate_financial_health_score(ratios)

    assert score == 15
    assert coverage == 100


def test_no_financial_data():
    ratios = {}

    score, breakdown, coverage = calculate_financial_health_score(ratios)

    assert score is None
    assert coverage == 0


if __name__ == "__main__":
    test_complete_financial_data()
    test_missing_financial_data()
    test_poor_financial_performance()
    test_no_financial_data()

    print("All Financial Health Score tests passed!")
