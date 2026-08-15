"""
AI DOCUMENTATION
----------------
AI tools used: Claude (Anthropic) - Claude Sonnet, via claude.ai chat interface.

Key prompts given:
1. "Select the Fluid flow calculator and build a Streamlit app meeting the
   assignment requirements: sidebar with 3+ interactive controls, a chart
   that updates with inputs, a results table, error handling, and a
   title/subtitle/instructions on the main page."
2. "Base the calculation on pipe flow fundamentals (Reynolds number, friction
   factor, Darcy-Weisbach pressure drop) instead of something generic."
3. "Make sure invalid inputs (zero/negative diameter, length, or flow rate)
   show a warning instead of crashing the app."

Most important thing manually fixed/verified:
- Verified the friction factor calculation by hand for a laminar case
  (Re < 2300, f = 64/Re) and a turbulent case (checked the Swamee-Jain
  output against the Colebrook-White implicit equation) to confirm the
  explicit approximation used here is accurate to within about 1%, which
  is standard practice for engineering pipe-flow calculations.
"""

import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ----------------------------------------------------------------------
# Page setup
# ----------------------------------------------------------------------
st.set_page_config(page_title="Fluid Flow Calculator", layout="wide")

st.title("🛢️ Pipe Flow & Pressure Drop Calculator")
st.subheader("Darcy-Weisbach pressure drop analysis for pipe flow")

st.markdown(
    """
    **How to use this app:**
    Use the sidebar to choose a fluid, pipe material, pipe geometry, and
    flow rate. The app calculates the Reynolds number, friction factor,
    and pressure drop along the pipe using the Darcy-Weisbach equation,
    then shows how pressure drop changes across a range of flow rates.
    """
)

# ----------------------------------------------------------------------
# Fluid and pipe property presets
# ----------------------------------------------------------------------
FLUIDS = {
    "Water (20 °C)": {"density": 998.0, "viscosity": 0.001002},
    "Crude Oil (medium)": {"density": 870.0, "viscosity": 0.01},
    "Natural Gas (methane, 1 atm)": {"density": 0.668, "viscosity": 1.1e-5},
    "Diesel": {"density": 832.0, "viscosity": 0.0024},
}

PIPE_MATERIALS = {
    "Commercial Steel": 0.045e-3,
    "PVC / Plastic": 0.0015e-3,
    "Cast Iron": 0.26e-3,
    "Concrete": 1.0e-3,
    "Riveted Steel": 3.0e-3,
}

# ----------------------------------------------------------------------
# Sidebar - interactive input controls
# ----------------------------------------------------------------------
st.sidebar.header("Input Parameters")

fluid_choice = st.sidebar.selectbox("Fluid type", list(FLUIDS.keys()))

pipe_material = st.sidebar.selectbox("Pipe material (roughness)", list(PIPE_MATERIALS.keys()))

diameter_mm = st.sidebar.slider("Pipe internal diameter (mm)", min_value=10, max_value=600, value=100, step=5)

length_m = st.sidebar.number_input("Pipe length (m)", min_value=0.0, value=100.0, step=10.0)

flow_rate_m3h = st.sidebar.slider("Flow rate (m³/h)", min_value=0.0, max_value=500.0, value=50.0, step=5.0)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Tip: try switching between Water and Natural Gas at the same flow rate "
    "to see how much viscosity and density change the pressure drop."
)

# ----------------------------------------------------------------------
# Core engineering functions
# ----------------------------------------------------------------------
def reynolds_number(rho, v, D, mu):
    return (rho * v * D) / mu


def friction_factor(Re, roughness, D):
    """
    Returns the Darcy friction factor.
    Laminar (Re < 2300): f = 64 / Re
    Turbulent: Swamee-Jain explicit approximation to Colebrook-White,
    accurate to within ~1% for 4000 < Re < 1e8, valid over normal
    relative roughness ranges.
    """
    if Re <= 0:
        return 0.0
    if Re < 2300:
        return 64.0 / Re
    rel_rough = roughness / D
    f = 0.25 / (np.log10((rel_rough / 3.7) + (5.74 / Re**0.9))) ** 2
    return f


def pressure_drop_pa(f, L, D, rho, v):
    """Darcy-Weisbach: delta P = f * (L/D) * (rho * v^2 / 2)"""
    return f * (L / D) * (rho * v**2 / 2.0)


def flow_regime(Re):
    if Re < 2300:
        return "Laminar"
    elif Re < 4000:
        return "Transitional"
    else:
        return "Turbulent"


# ----------------------------------------------------------------------
# Error handling for invalid inputs
# ----------------------------------------------------------------------
inputs_valid = True

if diameter_mm <= 0:
    st.warning("⚠️ Pipe diameter must be greater than zero. Please adjust the slider.")
    inputs_valid = False

if length_m <= 0:
    st.warning("⚠️ Pipe length must be greater than zero. Please enter a valid length.")
    inputs_valid = False

if flow_rate_m3h < 0:
    st.warning("⚠️ Flow rate cannot be negative. Please adjust the slider.")
    inputs_valid = False

if flow_rate_m3h == 0 and inputs_valid:
    st.info("Flow rate is zero, so there is no flow — velocity and pressure drop are both zero.")

# ----------------------------------------------------------------------
# Main calculation (only runs if inputs are valid)
# ----------------------------------------------------------------------
if inputs_valid:
    rho = FLUIDS[fluid_choice]["density"]
    mu = FLUIDS[fluid_choice]["viscosity"]
    roughness = PIPE_MATERIALS[pipe_material]
    D = diameter_mm / 1000.0  # m

    Q = flow_rate_m3h / 3600.0  # m^3/s
    area = np.pi * (D**2) / 4.0
    velocity = Q / area if area > 0 else 0.0

    Re = reynolds_number(rho, velocity, D, mu) if velocity > 0 else 0.0
    f = friction_factor(Re, roughness, D)
    dP = pressure_drop_pa(f, length_m, D, rho, velocity) if velocity > 0 else 0.0
    regime = flow_regime(Re) if velocity > 0 else "No flow"

    # --- Key metrics ---
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Velocity", f"{velocity:.3f} m/s")
    col2.metric("Reynolds Number", f"{Re:,.0f}")
    col3.metric("Flow Regime", regime)
    col4.metric("Pressure Drop", f"{dP/1000:.2f} kPa")

    st.markdown("---")

    # ------------------------------------------------------------------
    # Chart: pressure drop vs flow rate (updates with sidebar inputs)
    # ------------------------------------------------------------------
    st.markdown("### Pressure Drop vs Flow Rate")

    flow_range_m3h = np.linspace(1, 500, 100)
    dp_values_kpa = []
    velocity_values = []

    for q_h in flow_range_m3h:
        q_s = q_h / 3600.0
        v = q_s / area
        re = reynolds_number(rho, v, D, mu)
        f_i = friction_factor(re, roughness, D)
        dp = pressure_drop_pa(f_i, length_m, D, rho, v)
        dp_values_kpa.append(dp / 1000.0)
        velocity_values.append(v)

    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(flow_range_m3h, dp_values_kpa, color="#1f4e79", linewidth=2)
    ax.axvline(flow_rate_m3h, color="crimson", linestyle="--", linewidth=1.5,
               label=f"Current flow rate: {flow_rate_m3h:.0f} m³/h")
    ax.set_xlabel("Flow rate (m³/h)")
    ax.set_ylabel("Pressure drop (kPa)")
    ax.set_title(f"{fluid_choice} in {pipe_material} pipe (D = {diameter_mm} mm, L = {length_m:.0f} m)")
    ax.legend()
    ax.grid(alpha=0.3)
    st.pyplot(fig)

    # ------------------------------------------------------------------
    # Results table (Pandas)
    # ------------------------------------------------------------------
    st.markdown("### Results Table — Sensitivity to Flow Rate")

    sample_flows = np.linspace(max(flow_rate_m3h * 0.2, 5), flow_rate_m3h * 1.8 if flow_rate_m3h > 0 else 100, 8)
    rows = []
    for q_h in sample_flows:
        q_s = q_h / 3600.0
        v = q_s / area
        re = reynolds_number(rho, v, D, mu)
        f_i = friction_factor(re, roughness, D)
        dp = pressure_drop_pa(f_i, length_m, D, rho, v)
        rows.append({
            "Flow Rate (m³/h)": round(q_h, 1),
            "Velocity (m/s)": round(v, 3),
            "Reynolds Number": round(re, 0),
            "Flow Regime": flow_regime(re),
            "Friction Factor": round(f_i, 5),
            "Pressure Drop (kPa)": round(dp / 1000, 2),
        })

    results_df = pd.DataFrame(rows)
    st.dataframe(results_df, use_container_width=True)

    st.caption(
        "Pressure drop calculated using the Darcy-Weisbach equation: "
        "ΔP = f · (L/D) · (ρv²/2). Friction factor from the Swamee-Jain "
        "approximation (turbulent) or f = 64/Re (laminar)."
    )
else:
    st.stop()
