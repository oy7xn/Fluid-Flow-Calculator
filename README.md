# Pipe Flow & Pressure Drop Calculator

A Streamlit web app that calculates fluid velocity, Reynolds number, friction factor, and pressure drop for flow through a pipe using the Darcy-Weisbach equation. Users select a fluid (water, crude oil, natural gas, or diesel), a pipe material, and pipe geometry from the sidebar, and the app instantly updates a pressure-drop-vs-flow-rate chart along with a results table showing how the flow regime and pressure drop change across a range of flow rates.

**Live app:** [ADD YOUR STREAMLIT CLOUD URL HERE AFTER DEPLOYING]

## Running locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Features

- Sidebar controls: fluid type, pipe material, pipe diameter, pipe length, flow rate
- Live-updating Matplotlib chart of pressure drop vs flow rate
- Pandas results table with sensitivity analysis across flow rates
- Error handling for invalid (zero/negative) inputs
