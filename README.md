# Rink planner

A small website for finding outdoor skating times in Toronto and building your own schedule. `site/` is the website. `refresh.py` updates `site/rink-data.json` from the City of Toronto; the workflow in `.github/workflows/site.yml` runs it twice a day and publishes the site.
Contains information licensed under the Open Government Licence – Toronto. Postal code locations come from the MIT-licensed npm package canada-postal-codes by Reza Banitaba.
