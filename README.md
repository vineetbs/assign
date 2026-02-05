# Heat Sink Thermal Performance Simulation API

## Project Overview

This Flask-based REST API implements a **1-dimensional thermal resistance network model** for simulating the thermal performance of computer processor heat sinks. The system calculates the junction temperature of a CPU chip based on operating conditions, heat sink geometry, and chip specifications using established heat transfer principles from fluid dynamics and thermal engineering.

### Key Features

- **Physics-Based Modeling**: Implements thermal resistance network theory with fluid dynamics correlations
- **RESTful API Design**: Clean, well-documented endpoints following REST conventions
- **Comprehensive Validation**: Input validation with descriptive error messages
- **Modular Architecture**: Separation of concerns between physics calculations and API layer

---

## Physics Model

### Thermal Resistance Network

The system models heat transfer through a series of thermal resistances:

```
T_junction → [R_jc] → T_case → [R_tim] → T_sink_base → [R_cond] → T_fin_base → [R_conv] → T_ambient
```

Where:
- **R_jc**: Junction-to-case thermal resistance (constant: 0.1 °C/W)
- **R_tim**: Thermal Interface Material resistance
- **R_hs**: Heat sink resistance = R_cond (conduction) + R_conv (convection)

### Core Equations

#### 1. Geometry Calculations

```python
die_area = die_width × die_length
fin_spacing = (sink_width - num_fins × fin_thickness) / (num_fins - 1)
total_fin_area = num_fins × (2 × fin_height × sink_length)
```

#### 2. Thermal Resistances

```python
R_jc = 0.1  # Constant

R_tim = tim_thickness / (k_tim × die_area)

R_cond = base_thickness / (k_sink × die_area)
```

#### 3. Fluid Dynamics (Convection)

**Reynolds Number** (flow regime determination):
```python
Re = (air_velocity × fin_spacing) / kinematic_viscosity
```

**Nusselt Number** (heat transfer correlation):
- **Laminar Flow** (Re < 2300): Sieder-Tate correlation
  ```python
  Nu = 1.86 × (Re × Pr × (2 × fin_spacing / sink_length))^(1/3)
  ```
- **Turbulent Flow** (Re ≥ 2300): Dittus-Boelter correlation
  ```python
  Nu = 0.023 × Re^0.8 × Pr^0.3
  ```

**Heat Transfer Coefficient**:
```python
h = (Nu × k_air) / (2 × fin_spacing)
```

**Convection Resistance**:
```python
R_conv = 1 / (h × total_fin_area)
```

#### 4. Final Temperature Calculation

```python
R_hs = R_cond + R_conv
R_total = R_jc + R_tim + R_hs
T_junction = ambient_temp + (power × R_total)
```

### Material Properties

| Property | Symbol | Value | Units |
|----------|--------|-------|-------|
| Aluminum thermal conductivity | k_sink | 167 | W/(m·K) |
| Thermal grease conductivity | k_tim | 4 | W/(m·K) |
| Air thermal conductivity | k_air | 0.0262 | W/(m·K) |
| Air kinematic viscosity | ν | 1.57×10⁻⁵ | m²/s |
| Prandtl number | Pr | 0.71 | - |
| Junction-to-case resistance | R_jc | 0.1 | °C/W |

---

## Installation and Setup

### Prerequisites

- Python 3.7 or higher
- pip package manager

### Installation Steps

1. **Navigate to project directory**:
   ```bash
   cd /home/vineet/projects/assign
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Verify installation**:
   ```bash
   python3 -c "from app import app; print('Installation successful')"
   ```

---

## API Usage

### Running the Server

```bash
python3 app.py
```

The server will start on `http://localhost:5000`

### Endpoints

#### 1. Health Check

**Endpoint**: `GET /`

**Description**: Returns API status and information

**Example Request**:
```bash
curl http://localhost:5000/
```

**Example Response**:
```json
{
  "service": "Heat Sink Thermal Simulation API",
  "version": "1.0",
  "status": "operational",
  "endpoints": {
    "/simulate": "POST - Run thermal simulation"
  }
}
```

#### 2. Thermal Simulation

**Endpoint**: `POST /simulate`

**Description**: Calculates thermal performance based on input parameters

**Content-Type**: `application/json`

**Request Body Structure**:

```json
{
  "inputs": {
    "operating_conditions": {
      "power_watts": float,        // CPU power consumption (W)
      "ambient_temp_c": float,     // Ambient temperature (°C)
      "air_velocity_ms": float     // Air velocity (m/s)
    },
    "heat_sink_geometry": {
      "width_m": float,            // Heat sink width (m)
      "length_m": float,           // Heat sink length (m)
      "base_thickness_m": float,   // Base thickness (m)
      "fin_height_m": float,       // Fin height (m)
      "fin_thickness_m": float,    // Fin thickness (m)
      "num_fins": int              // Number of fins (≥ 2)
    },
    "chip_geometry": {
      "die_width_m": float,        // Die width (m)
      "die_length_m": float,       // Die length (m)
      "tim_thickness_m": float     // TIM thickness (m)
    }
  }
}
```

**Example Request**:

```bash
curl -X POST http://localhost:5000/simulate \
  -H "Content-Type: application/json" \
  -d @test_input.json
```

Or inline:

```bash
curl -X POST http://localhost:5000/simulate \
  -H "Content-Type: application/json" \
  -d '{
    "inputs": {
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
  }'
```

**Example Response**:

```json
{
  "results": {
    "junction_temperature_c": 66.89,
    "total_thermal_resistance_cw": 0.279272,
    "components": {
      "heat_sink_resistance_cw": 0.168690,
      "tim_resistance_cw": 0.010582,
      "junction_to_case_resistance_cw": 0.1
    },
    "flow_metrics": {
      "reynolds_number": 73.41,
      "flow_regime": "Laminar",
      "nusselt_number": 2.0480,
      "heat_transfer_coefficient": 23.2781
    }
  }
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| `junction_temperature_c` | float | Calculated CPU junction temperature (°C) |
| `total_thermal_resistance_cw` | float | Total thermal resistance from junction to ambient (°C/W) |
| `components.heat_sink_resistance_cw` | float | Heat sink thermal resistance (°C/W) |
| `components.tim_resistance_cw` | float | TIM thermal resistance (°C/W) |
| `components.junction_to_case_resistance_cw` | float | Junction-to-case resistance (°C/W) |
| `flow_metrics.reynolds_number` | float | Reynolds number for flow regime |
| `flow_metrics.flow_regime` | string | "Laminar" or "Turbulent" |
| `flow_metrics.nusselt_number` | float | Nusselt number for convection |
| `flow_metrics.heat_transfer_coefficient` | float | Convection coefficient h (W/(m²·K)) |

---

## Error Handling

The API implements comprehensive validation and returns appropriate HTTP status codes:

### Error Responses

#### 400 Bad Request - Validation Errors

**Missing required field**:
```json
{
  "error": "Validation error: Missing field in operating_conditions: 'power_watts'"
}
```

**Negative value**:
```json
{
  "error": "Validation error: Field 'power_watts' cannot be negative"
}
```

**Invalid geometry**:
```json
{
  "error": "Validation error: num_fins must be at least 2"
}
```

#### 400 Bad Request - Content Type

```json
{
  "error": "Content-Type must be application/json"
}
```

#### 500 Internal Server Error

```json
{
  "error": "Internal server error: [error message]"
}
```

### Validation Rules

1. **All fields must be present** in their respective sections
2. **Numeric types** required for all measurements
3. **Non-negative values** for power, temperature, and velocity
4. **Positive values** for all geometric dimensions
5. **Minimum 2 fins** required to prevent division by zero

---

## Testing

### Running Unit Tests

```bash
# Run calculation tests (no server required)
python3 test_calculations.py

# Run API tests (server must be running)
python3 test_api.py
```

### Manual Testing with curl

```bash
# Test health endpoint
curl http://localhost:5000/

# Test with sample data
curl -X POST http://localhost:5000/simulate \
  -H "Content-Type: application/json" \
  -d @test_input.json
```

### Test Cases

The repository includes several test scenarios:

1. **test_input.json** - Standard validation case (150W, 25°C ambient)
2. **High Power** - 300W CPU scenario
3. **Low Airflow** - 0.5 m/s fan speed
4. **Hot Environment** - 45°C ambient temperature

---

## Validation Results

### Test Case: Standard Configuration

**Input Parameters**:
- Power: 150 W
- Ambient Temperature: 25°C
- Air Velocity: 1 m/s
- Heat Sink: 116mm × 90mm, 60 fins
- Die Size: 45mm × 52.5mm

**Calculated Results**:

| Metric | Calculated Value | Unit |
|--------|-----------------|------|
| Junction Temperature | 66.89 | °C |
| Total Thermal Resistance | 0.279 | °C/W |
| Heat Sink Resistance | 0.169 | °C/W |
| TIM Resistance | 0.011 | °C/W |
| R_jc | 0.1 | °C/W |
| Reynolds Number | 73.41 | - |
| Flow Regime | Laminar | - |
| Nusselt Number | 2.048 | - |
| Heat Transfer Coefficient | 23.28 | W/(m²·K) |

**Physical Interpretation**:

The laminar flow regime (Re = 73.41 << 2300) indicates that natural convection and low-velocity forced convection dominate the heat transfer. The relatively low heat transfer coefficient (23.28 W/(m²·K)) is typical for air-cooled heat sinks without high-velocity fans.

The total thermal resistance of 0.279 °C/W results in a temperature rise of 41.89°C above ambient (25°C + 41.89°C = 66.89°C junction temperature) for a 150W processor, which is within acceptable operating ranges for modern CPUs.

---

## Project Structure

```
/home/vineet/projects/assign/
├── app.py                    # Main Flask application
├── requirements.txt          # Python dependencies
├── test_input.json          # Sample input data
├── test_calculations.py     # Unit tests for physics calculations
├── test_api.py              # API endpoint tests
└── README.md                # This documentation
```

### File Descriptions

- **app.py**: Contains the Flask application with thermal calculation logic, input validation, and REST endpoints
- **requirements.txt**: Lists Flask as the primary dependency
- **test_input.json**: JSON file with sample input parameters for testing
- **test_calculations.py**: Standalone test script that validates physics calculations without running the Flask server
- **test_api.py**: Test suite for API endpoints with validation testing

---

## Engineering Significance

### Practical Applications

1. **Thermal Design**: Engineers can evaluate heat sink performance before prototyping
2. **Optimization**: Compare different geometries and operating conditions
3. **Safety Margins**: Ensure junction temperatures stay within safe operating limits
4. **Cost-Benefit Analysis**: Balance thermal performance with manufacturing costs

### Design Insights

- **Fin Optimization**: More fins increase surface area but reduce fin spacing, potentially increasing flow resistance
- **Air Velocity Impact**: Higher fan speeds reduce thermal resistance but increase noise and power consumption
- **TIM Importance**: Proper thermal interface material application is critical for heat transfer
- **Flow Regime**: Understanding laminar vs. turbulent flow helps in selecting appropriate heat transfer correlations

---

## References

1. **Incropera, F. P., & DeWitt, D. P.** (2002). *Fundamentals of Heat and Mass Transfer* (5th ed.). John Wiley & Sons.

2. **Sieder, E. N., & Tate, G. E.** (1936). Heat transfer and pressure drop of liquids in tubes. *Industrial & Engineering Chemistry*, 28(12), 1429-1435.

3. **Dittus, F. W., & Boelter, L. M. K.** (1930). Heat transfer in automobile radiators of the tubular type. *Publications in Engineering*, University of California at Berkeley, 2, 443-461.

4. **Kraus, A. D., & Bar-Cohen, A.** (1995). *Design and Analysis of Heat Sinks*. John Wiley & Sons.

---

## Author

**Academic Assignment**  
Heat Sink Thermal Performance Simulation  
Implementation: Flask REST API with 1D Thermal Resistance Network

---

## License

This project is created for educational purposes as part of an academic assignment.

---

## Appendix: Quick Reference

### Unit Conversions

| Parameter | Input Unit | Conversion |
|-----------|-----------|------------|
| Dimensions | millimeters | Divide by 1000 → meters |
| Power | Watts | Use directly |
| Temperature | Celsius | Use directly |
| Velocity | m/s | Use directly |

### Typical CPU Power Ranges

| CPU Type | Power Range (W) |
|----------|----------------|
| Low-power (mobile) | 15-35 |
| Mainstream desktop | 65-125 |
| High-performance | 150-300 |
| Extreme/Workstation | 250-500 |

### Recommended Operating Temperatures

| Component | Maximum Junction Temperature |
|-----------|----------------------------|
| Consumer CPUs | 90-100°C |
| Server CPUs | 85-95°C |
| GPUs | 80-90°C |