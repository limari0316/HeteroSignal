# Interactive dashboard

The optional Streamlit application presents the synthetic country-month
integration example as an interactive table and set of charts.

## Run locally

Install the dashboard extra and start the application from the repository root:

```bash
python -m pip install -e ".[dashboard]"
streamlit run app.py
```

The dashboard currently uses only the bundled fictional sample datasets. It
does not fetch live World Bank data, estimate a validated early-warning score,
or display real economic conditions. The charts are exploratory views of
keyword-derived text features and illustrative numeric observations.
