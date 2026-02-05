"""
Flask API for Heat Sink Thermal Performance Simulation
Implements 1D thermal resistance network model

Based on thermal resistance network theory for processor heat sinks.
"""

from flask import Flask, request, jsonify
import math

# ============================================================================
# MATERIAL CONSTANTS
# ============================================================================
K_SINK = 167          # W/(m·K) - Aluminum 6061-T6 thermal conductivity
K_TIM = 4             # W/(m·K) - Thermal grease thermal conductivity
K_AIR = 0.0262        # W/(m·K) - Air thermal conductivity at room temperature
NU_AIR = 1.57e-5      # m²/s - Kinematic viscosity of air
PR = 0.71             # Prandtl number for air
R_JC = 0.1            # °C/W - Junction-to-case resistance (constant)

# ============================================================================
# CORE PHYSICS ENGINE
# ============================================================================

def calculate_thermal_model(operating_conditions, heat_sink_geometry, chip_geometry):
    """
    Main thermal calculation function implementing the 1D resistance network.
    
    Args:
        operating_conditions: dict with power_watts, ambient_temp_c, air_velocity_ms
        heat_sink_geometry: dict with width_m, length_m, base_thickness_m, 
                           fin_height_m, fin_thickness_m, num_fins
        chip_geometry: dict with die_width_m, die_length_m, tim_thickness_m
    
    Returns:
        dict: Complete thermal results and flow metrics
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
    
    # -----------------------------------------------------------------------
    # STEP 1: Calculate Geometry Areas
    # -----------------------------------------------------------------------
    die_area = die_width * die_length
    fin_spacing = (sink_width - (num_fins * fin_thickness)) / (num_fins - 1)
    total_fin_area = num_fins * (2 * fin_height * sink_length)
    
    # -----------------------------------------------------------------------
    # STEP 2: Calculate Internal Resistances
    # -----------------------------------------------------------------------
    R_jc_value = R_JC  # Constant junction-to-case resistance
    R_tim = tim_thickness / (K_TIM * die_area)
    R_cond = base_thickness / (K_SINK * die_area)
    
    # -----------------------------------------------------------------------
    # STEP 3: Calculate Convection (Fluid Dynamics)
    # -----------------------------------------------------------------------
    
    # Reynolds number - ratio of inertial to viscous forces
    reynolds = (air_velocity * fin_spacing) / NU_AIR
    
    # Determine flow regime and calculate Nusselt number
    if reynolds < 2300:
        # Laminar flow - Sieder-Tate correlation for developing flow
        flow_regime = "Laminar"
        nusselt = 1.86 * math.pow(
            reynolds * PR * ((2 * fin_spacing) / sink_length),
            1.0/3.0
        )
    else:
        # Turbulent flow - Dittus-Boelter correlation
        flow_regime = "Turbulent"
        nusselt = 0.023 * math.pow(reynolds, 0.8) * math.pow(PR, 0.3)
    
    # Heat transfer coefficient using hydraulic diameter approximation
    h = (nusselt * K_AIR) / (2 * fin_spacing)
    
    # Convection resistance - 1/(h * A)
    R_conv = 1 / (h * total_fin_area)
    
    # -----------------------------------------------------------------------
    # STEP 4: Final Calculation
    # -----------------------------------------------------------------------
    R_hs = R_cond + R_conv
    R_total = R_jc_value + R_tim + R_hs
    T_junction = ambient_temp + (power * R_total)
    
    # Package results with appropriate precision
    results = {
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
    
    return results


# ============================================================================
# INPUT VALIDATION
# ============================================================================

def validate_inputs(data):
    """
    Validates the input JSON structure and data types.
    Raises ValueError with descriptive message if validation fails.
    
    Args:
        data: Parsed JSON dictionary
        
    Raises:
        ValueError: If validation fails with description
    """
    
    # Check top-level structure
    if 'inputs' not in data:
        raise ValueError("Missing 'inputs' key in JSON body")
    
    inputs = data['inputs']
    
    # Check for required sections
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
    
    # Additional validation: num_fins must be at least 2
    if hs_geom['num_fins'] < 2:
        raise ValueError("num_fins must be at least 2 (to avoid division by zero in fin_spacing calculation)")
    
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


# ============================================================================
# FLASK APPLICATION
# ============================================================================

app = Flask(__name__)


@app.route('/', methods=['GET'])
def index():
    """
    Health check endpoint with API information.
    """
    return jsonify({
        "service": "Heat Sink Thermal Simulation API",
        "version": "1.0",
        "status": "operational",
        "endpoints": {
            "/simulate": "POST - Run thermal simulation"
        }
    })


@app.route('/simulate', methods=['POST'])
def simulate():
    """
    Main simulation endpoint.
    Accepts JSON input and returns thermal analysis results.
    
    Expected JSON structure:
    {
        "inputs": {
            "operating_conditions": {...},
            "heat_sink_geometry": {...},
            "chip_geometry": {...}
        }
    }
    
    Returns:
        JSON with thermal simulation results
    """
    try:
        # Parse JSON from request
        if not request.is_json:
            return jsonify({
                "error": "Content-Type must be application/json"
            }), 400
        
        data = request.get_json()
        
        # Validate input structure
        validate_inputs(data)
        
        # Extract input sections
        inputs = data['inputs']
        operating_conditions = inputs['operating_conditions']
        heat_sink_geometry = inputs['heat_sink_geometry']
        chip_geometry = inputs['chip_geometry']
        
        # Run thermal calculation
        results = calculate_thermal_model(
            operating_conditions,
            heat_sink_geometry,
            chip_geometry
        )
        
        # Return results
        return jsonify({"results": results}), 200
        
    except ValueError as ve:
        # Validation errors
        return jsonify({"error": f"Validation error: {str(ve)}"}), 400
        
    except KeyError as ke:
        # Missing keys (backup check)
        return jsonify({"error": f"Missing required field: {str(ke)}"}), 400
        
    except ZeroDivisionError as zde:
        # Mathematical errors
        return jsonify({
            "error": "Division by zero in calculation - check geometry values"
        }), 400
        
    except Exception as e:
        # Catch-all for unexpected errors
        return jsonify({
            "error": f"Internal server error: {str(e)}"
        }), 500


# ============================================================================
# APPLICATION ENTRY POINT
# ============================================================================

if __name__ == '__main__':
    print("Heat Sink Thermal Simulation API starting...")
    print("Access the API at: http://localhost:5000")
    print("Test endpoint: http://localhost:5000/simulate")
    app.run(debug=True, host='0.0.0.0', port=5000)