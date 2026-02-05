#!/usr/bin/env python3
"""
Test script for the Heat Sink Thermal Simulation API
Tests the physics calculations directly
"""

import math

# Material Constants
K_SINK = 167
K_TIM = 4
K_AIR = 0.0262
NU_AIR = 1.57e-5
PR = 0.71
R_JC = 0.1

# Test input from specification
inputs = {
    "operating_conditions": {
        "power_watts": 150,
        "ambient_temp_c": 25,
        "air_velocity_ms": 1
    },
    "heat_sink_geometry": {
        "width_m": 0.116,
        "length_m": 0.09,
        "base_thickness_m": 0.0025,
        "fin_height_m": 0.0245,
        "fin_thickness_m": 0.0008,
        "num_fins": 60
    },
    "chip_geometry": {
        "die_width_m": 0.045,
        "die_length_m": 0.0525,
        "tim_thickness_m": 0.0001
    }
}

print("=" * 70)
print("HEAT SINK THERMAL SIMULATION - TEST RESULTS")
print("=" * 70)

# Extract values
op = inputs["operating_conditions"]
hs = inputs["heat_sink_geometry"]
chip = inputs["chip_geometry"]

# STEP 1: Calculate Geometry Areas
die_area = chip["die_width_m"] * chip["die_length_m"]
fin_spacing = (hs["width_m"] - (hs["num_fins"] * hs["fin_thickness_m"])) / (hs["num_fins"] - 1)
total_fin_area = hs["num_fins"] * (2 * hs["fin_height_m"] * hs["length_m"])

print("\n[STEP 1] GEOMETRY AREAS")
print("-" * 70)
print(f"  Die Area:         {die_area:.10f} m²")
print(f"  Fin Spacing:      {fin_spacing:.10f} m ({fin_spacing*1000:.3f} mm)")
print(f"  Total Fin Area:   {total_fin_area:.10f} m²")

# STEP 2: Calculate Internal Resistances
R_jc_value = R_JC
R_tim = chip["tim_thickness_m"] / (K_TIM * die_area)
R_cond = hs["base_thickness_m"] / (K_SINK * die_area)

print("\n[STEP 2] INTERNAL RESISTANCES")
print("-" * 70)
print(f"  R_jc:            {R_jc_value:.6f} °C/W")
print(f"  R_tim:           {R_tim:.6f} °C/W")
print(f"  R_cond:          {R_cond:.6f} °C/W")

# STEP 3: Calculate Convection (Fluid Dynamics)
reynolds = (op["air_velocity_ms"] * fin_spacing) / NU_AIR

if reynolds < 2300:
    flow_regime = "Laminar"
    nusselt = 1.86 * (reynolds * PR * ((2 * fin_spacing) / hs["length_m"]))**(1.0/3.0)
else:
    flow_regime = "Turbulent"
    nusselt = 0.023 * (reynolds**0.8) * (PR**0.3)

h = (nusselt * K_AIR) / (2 * fin_spacing)
R_conv = 1 / (h * total_fin_area)

print("\n[STEP 3] FLUID DYNAMICS")
print("-" * 70)
print(f"  Reynolds Number:  {reynolds:.2f}")
print(f"  Flow Regime:      {flow_regime}")
print(f"  Nusselt Number:   {nusselt:.6f}")
print(f"  h (coefficient):  {h:.6f} W/(m²·K)")
print(f"  R_conv:           {R_conv:.6f} °C/W")

# STEP 4: Final Calculation
R_hs = R_cond + R_conv
R_total = R_jc_value + R_tim + R_hs
T_junction = op["ambient_temp_c"] + (op["power_watts"] * R_total)

print("\n[STEP 4] FINAL CALCULATIONS")
print("-" * 70)
print(f"  R_hs:             {R_hs:.6f} °C/W")
print(f"  R_total:          {R_total:.6f} °C/W")
print(f"  T_junction:       {T_junction:.2f} °C")

print("\n" + "=" * 70)
print("VALIDATION COMPARISON")
print("=" * 70)
print("\n  Metric                    Expected        Actual          Difference")
print("  " + "-" * 66)

total_r_diff = R_total - 0.47
hs_r_diff = R_hs - 0.373
temp_diff = T_junction - 80.96

print(f"  Total Thermal R (C/W)     0.470000        {R_total:.6f}       {total_r_diff:+.6f}")
print(f"  Heat Sink R (C/W)         0.373000        {R_hs:.6f}       {hs_r_diff:+.6f}")
print(f"  Junction Temp (C)         80.96           {T_junction:.2f}           {temp_diff:+.2f}")

print("\n" + "=" * 70)
print("\nTo test the full Flask API:")
print("  1. Start the server:   cd assign && python app.py")
print("  2. Test with curl:     curl -X POST http://localhost:5000/simulate \\")
print("                         -H 'Content-Type: application/json' -d @test_input.json")
print("=" * 70)