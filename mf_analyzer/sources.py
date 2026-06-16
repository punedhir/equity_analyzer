"""
mf_analyzer/sources.py
Registry of AMC names, PDF download links, and their fund categories.

To add a new AMC or category:
  1. Add an entry to SOURCES below.
  2. category must be one of the keys in CATEGORY_DIRS (config.py handles dirs).
"""

# category → subfolder under data/mf_data/
CATEGORY_DIRS = {
    "flexi_cap": "flexi_cap",
    "multi_asset": "multi_asset",
}

# Each source:
#   name        : display name
#   amc         : short identifier (used in filenames)
#   category    : key in CATEGORY_DIRS
#   url         : landing page to scrape PDF links from
#   direct_pdf  : optional direct PDF URL (skips scraping if set)
SOURCES = [
    {
        "name": "Parag Parikh Flexi Cap Fund",
        "amc": "ppfas",
        "category": "flexi_cap",
        "url": "https://amc.ppfas.com/downloads/portfolio-disclosure/",
        "direct_pdf": None,
    },
    {
        "name": "HDFC Flexi Cap Fund",
        "amc": "hdfc",
        "category": "flexi_cap",
        "url": "https://www.hdfcfund.com/statutory-disclosure/portfolio/monthly-portfolio",
        "direct_pdf": None,
    },
    {
        "name": "Jio BlackRock Flexi Cap Fund",
        "amc": "jio",
        "category": "flexi_cap",
        "url": "https://www.jioblackrockamc.com/statutory-disclosure/disclosures/monthly-portfolio-disclosure",
        "direct_pdf": None,
    },
    # Multi-Asset entries — add when AMCs publish those portfolios
    # {
    #     "name": "HDFC Multi Asset Fund",
    #     "amc": "hdfc_multi",
    #     "category": "multi_asset",
    #     "url": "https://www.hdfcfund.com/...",
    #     "direct_pdf": None,
    # },
]
