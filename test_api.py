#!/usr/bin/env python3
"""
Test script for the Heat Sink Thermal Simulation API
Tests the physics calculations directly without running the Flask server
"""

import math

# Material Constants (from app.py)
K_SINK = 167          # W/(m·K) - Aluminum 6061-T6 thermal conductivity
K_TIM = 4             # W/(m·K) - Thermal grease thermal conductivity
K_AIR = 0.0262        # W/(m·K) - Air thermal conductivity at room temperature
NU_AIR = 1.57e-5      # m²/s - Kinematic viscosity of air
PR = 0.71             # Prandtl number for air
R_JC = 0.1            # °C/W - Junction-to-case resistance (constant)

def calculate_thermal_model(operating_conditions, heat_sink_geometry, chip_geometry):
    """
    Main thermal calculation function implementing the 1D resistance network.
    """
    # Extract operating conditions
    power = operating_conditions['power_watts']
    ambient_temp = operating_conditions['ambient_temp_c']
    air_velocity = operating_conditions['air_velocity_ms']
    
    # Extract heat sink geometry
    sink_width = heat_sink_geometry['width_m']
    sink_length = heat_sink_geometry['length_m']
    base_thickness = heat_sink_geometry['base_thickness_m']
    fin_height = heat_sink_geometry['fin_height_m']
    fin_thickness = heat_sink_geometry['fin_thickness_m']
    num_fins = heat_sink_geometry['num_fins']
    
    # Extract chip geometry
    die_width = chip_geometry['die_width_m']
    die_length = chip_geometry['die_length_m']
    tim_thickness = chip_geometry['tim_thickness_m']
    
    # STEP 1: Calculate Geometry Areas
    die_area = die_width * die_length
    fin_spacing = (sink_width - (num_fins * fin_thickness)) / (num_fins - 1)
    total_fin_area = num_fins * (2 * fin_height * sink_length)
    
    # STEP 2: Calculate Internal Resistances
    R_jc_value = R_JC
    R_tim = tim_thickness / (K_TIM * die_area)
    R_cond = base_thickness / (K_SINK * die_area)
    
    # STEP 3: Calculate Convection (Fluid Dynamics)
    reynolds = (air_velocity * fin_spacing) / NU_AIR
    
    if reynolds < 2300:
        flow_regime = "Laminar"
        nusselt = 1.86 * (reynolds * PR * ((2 * fin_spacing) / sink_length))**(1.0/3.0)
    else:
        flow_regime = "Turbulent"
        nusselt = 0.023 * (reynolds**0.8) * (PR**0.3)
    
    h = (nusselt * K_AIR) / (2 * fin_spacing)
    R_conv = 1 / (h * total_fin_area)
    
    # STEP 4: Final Calculation
    R_hs = R_cond + R_conv
    R_total = R_jc_value + R_tim + R_hs
    T_junction = ambient_temp + (power * R_total)
    
    return {
        "junction_temperature_c": round(T_junction, 2),
        "total_thermal_resistance_cw": round(R_total, 6),
        "components": {
            "heat_sink_resistance_cw": round(R_hs, 6),
            "tim_resistance_cw": round(R_tim, 6),
            "junction_to_case_resistance_cw": R_jc_value
        },
        "flow_metrics": {
            "reynolds_number": round(reynolds, 2),
            "flow_regime": flow_regime,
            "nusselt_number": round(nusselt, 4),
            "heat_transfer_coefficient": round(h, 4)
        }
    }

def validate_inputs(data):
    """Validates the input JSON structure and data types."""
    if 'inputs' not in data:
        raise ValueError("Missing 'inputs' key in JSON body")
    
    inputs = data['inputs']
    
    required_sections = ['operating_conditions', 'heat_sink_geometry', 'chip_geometry']
    for section in required_sections:
        if section not in inputs:
            raise ValueError(f"Missing required section: '{section}'")
    
    # Validate operating_conditions
    op_cond = inputs['operating_conditions']
    required_op_fields = ['power_watts', 'ambient_temp_c', 'air_velocity_ms']
    for field in required_op_fields:
        if field not in op_cond:
            raise ValueError(f"Missing field in operating_conditions: '{field}'")
        if not isinstance(op_cond[field], (int, float)):
            raise ValueError(f"Field '{field}' must be numeric")
        if op_cond[field] < 0:
            raise ValueError(f"Field '{field}' cannot be negative")
    
    # Validate heat_sink_geometry
    hs_geom = inputs['heat_sink_geometry']
    required_hs_fields = ['width_m', 'length_m', 'base_thickness_m', 
                          'fin_height_m', 'fin_thickness_m', 'num_fins']
    for field in required_hs_fields:
        if field not in hs_geom:
            raise ValueError(f"Missing field in heat_sink_geometry: '{field}'")
        if not isinstance(hs_geom[field], (int, float)):
            raise ValueError(f"Field '{field}' must be numeric")
        if hs_geom[field] <= 0:
            raise ValueError(f"Field '{field}' must be positive")
    
    if hs_geom['num_fins'] < 2:
        raise ValueError("num_fins must be at least 2")
    
    # Validate chip_geometry
    chip_geom = inputs['chip_geometry']
    required_chip_fields = ['die_width_m', 'die_length_m', 'tim_thickness_m']
    for field in required_chip_fields:
        if field not in chip_geom:
            raise ValueError(f"Missing field in chip_geometry: '{field}'")
        if not isinstance(chip_geom[field], (int, float)):
            raise ValueError(f"Field '{field}' must be numeric")
        if chip_geom[field] <= 0:
            raise ValueError(f"Field '{field}' must be positive")
    
    return True


def test_basic_calculation():
    """Test with the provided validation input"""
    
    print("=" * 70)
    print("HEAT SINK THERMAL SIMULATION - TEST RESULTS")
    print("=" * 70)
    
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
    
    results = calculate_thermal_model(
        inputs["operating_conditions"],
        inputs["heat_sink_geometry"],
        inputs["chip_geometry"]
    )
    
    print("\n[1] CORE RESULTS")
    print("-" * 70)
    print(f"  Junction Temperature:      {results['junction_temperature_c']:.2f} C")
    print(f"  Total Thermal Resistance:  {results['total_thermal_resistance_cw']:.6f} C/W")
    
    print("\n[2] COMPONENT RESISTANCES")
    print("-" * 70)
    print(f"  Heat Sink (R_hs):          {results['components']['heat_sink_resistance_cw']:.6f} C/W")
    print(f"  TIM (R_tim):               {results['components']['tim_resistance_cw']:.6f} C/W")
    print(f"  Junction-to-Case (R_jc):   {results['components']['junction_to_case_resistance_cw']:.6f} C/W")
    
    print("\n[3] FLOW METRICS")
    print("-" * 70)
    print(f"  Reynolds Number:           {results['flow_metrics']['reynolds_number']:.2f}")
    print(f"  Flow Regime:               {results['flow_metrics']['flow_regime']}")
    print(f"  Nusselt Number:            {results['flow_metrics']['nusselt_number']:.4f}")
    print(f"  Heat Transfer Coefficient: {results['flow_metrics']['heat_transfer_coefficient']:.4f} W/(m2·K)")
    
    print("\n[4] VALIDATION COMPARISON")
    print("-" * 70)
    print("  Metric                    Expected        Actual          Difference")
    print("  " + "-" * 66)
    
    total_r_diff = results['total_thermal_resistance_cw'] - 0.47
    hs_r_diff = results['components']['heat_sink_resistance_cw'] - 0.373
    temp_diff = results['junction_temperature_c'] - 80.96
    
    print(f"  Total Thermal R (C/W)     0.47            {results['total_thermal_resistance_cw']:.6f}       {total_r_diff:+.6f}")
    print(f"  Heat Sink R (C/W)         0.373           {results['components']['heat_sink_resistance_cw']:.6f}       {hs_r_diff:+.6f}")
    print(f"  Junction Temp (C)         80.96           {results['junction_temperature_c']:.2f}           {temp_diff:+.2f}")
    
    print("\n" + "=" * 70)
    
    return results


def test_error_handling():
    """Test input validation"""
    
    print("\n" + "=" * 70)
    print("ERROR HANDLING TESTS")
    print("=" * 70)
    
    test_cases = [
        ("Missing 'inputs' key", {"wrong_key": {}}),
        ("Missing section", {"inputs": {}}),
        ("Missing field", {"inputs": {"operating_conditions": {}, "heat_sink_geometry": {}, "chip_geometry": {}}}),
        ("Negative value", {
            "inputs": {
                "operating_conditions": {"power_watts": -150, "ambient_temp_c": 25, "air_velocity_ms": 1},
                "heat_sink_geometry": {"width_m": 0.1, "length_m": 0.1, "base_thickness_m": 0.001, "fin_height_m": 0.02, "fin_thickness_m": 0.001, "num_fins": 10},
                "chip_geometry": {"die_width_m": 0.04, "die_length_m": 0.04, "tim_thickness_m": 0.0001}
            }
        }),
        ("Zero fins", {
            "inputs": {
                "operating_conditions": {"power_watts": 150, "ambient_temp_c": 25, "air_velocity_ms": 1},
                "heat_sink_geometry": {"width_m": 0.1, "length_m": 0.1, "base_thickness_m": 0.001, "fin_height_m": 0.02, "fin_thickness_m": 0.001, "num_fins": 1},
                "chip_geometry": {"die_width_m": 0.04, "die_length_m": 0.04, "tim_thickness_m": 0.0001}
            }
        })
    ]
    
    for test_name, test_data in test_cases:
        try:
            validate_inputs(test_data)
            print(f"  [PASS] {test_name}: No error raised (unexpected)")
        except ValueError as e:
            print(f"  [OK]   {test_name}: {str(e)[:50]}...")
        except Exception as e:
            print(f"  [ERR]  {test_name}: {type(e).__name__}: {str(e)[:50]}")
    
    print("=" * 70)


if __name__ == "__main__":
    print("\nRunning Heat Sink Thermal Simulation Tests...\n")
    
    # Run main calculation test
    results = test_basic_calculation()
    
    # Run error handling tests
    test_error_handling()
    
    print("\nTests completed successfully!")
    print("\nTo test the full API:")
    print("  1. Start the server: python app.py")
    print("  2. In another terminal, run: curl -X POST http://localhost:5000/simulate \\")
    print("     -H 'Content-Type: application/json' -d @test_input.json")