"""
Price-year normalization (review item 1).

Every historical USD cost in this project is converted to constant 2025 USD
before it is combined with any other cost:

    C_2025 = C_y * CPI_2025 / CPI_y

CPI_y is the annual-average Consumer Price Index for All Urban Consumers
(CPI-U), U.S. city average, all items, not seasonally adjusted (BLS series
CUUR0000SA0, 1982-84 = 100). A general price index is used on purpose. It
corrects only for the changing purchasing power of the dollar and avoids
component-specific escalation assumptions.

Only years that were read directly from the BLS annual tables are listed.
Asking for any other year raises an error instead of guessing.
BLS notes that October 2025 data are missing (federal appropriations lapse)
and still publishes 321.943 as the 2025 annual average.
Source: https://www.bls.gov/regions/northeast/data/consumerpriceindex_us_table.htm
        https://www.bls.gov/regions/mid-atlantic/data/consumerpriceindexannualandsemiannual_table.htm
"""

TARGET_YEAR = 2025

CPI_U_ANNUAL_AVG = {
    2003: 184.0,
    2006: 201.6,
    2010: 218.056,
    2012: 229.594,
    2013: 232.957,
    2015: 237.017,
    2021: 270.970,
    2025: 321.943,
}


def cpi_factor(source_year: int) -> float:
    """Multiplier that carries a source-year USD value to constant 2025 USD."""
    if source_year not in CPI_U_ANNUAL_AVG:
        raise KeyError(f"CPI-U for {source_year} is not in the verified table. "
                       f"Read it from the BLS annual table and add it to price_year.py.")
    return CPI_U_ANNUAL_AVG[TARGET_YEAR] / CPI_U_ANNUAL_AVG[source_year]


def to_2025(value: float, source_year: int) -> float:
    return value * cpi_factor(source_year)


if __name__ == "__main__":
    for y in sorted(CPI_U_ANNUAL_AVG):
        print(f"{y}: CPI-U {CPI_U_ANNUAL_AVG[y]:8.3f}  factor to 2025 = {cpi_factor(y):.4f}")
