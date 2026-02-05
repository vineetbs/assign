#!/usr/bin/env python3
"""
Simple Python client to test the Heat Sink Thermal Simulation API
"""

import requests
import json
import sys

BASE_URL = "http://localhost:5000"

def test_health_check():
    """Test the root endpoint"""
    print("\n" + "="*70)
    print("TEST 1: Health Check (GET /)")
    print("="*70)
    
    try:
        response = requests.get(f"{BASE_URL}/")
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"ERROR: {e}")
        return False

def test_valid_simulation():
    """Test with valid input"""
    print("\n" + "="*70)
    print("TEST 2: Valid Simulation (POST /simulate)")
    print("="*70)
    
    payload = {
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
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/simulate",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            results = data['results']
            print(f"\n✓ Junction Temperature: {results['junction_temperature_c']:.2f}°C")
            print(f"✓ Total Resistance: {results['total_thermal_resistance_cw']:.6f} °C/W")
            print(f"✓ Flow Regime: {results['flow_metrics']['flow_regime']}")
            print(f"\nFull Response:")
            print(json.dumps(data, indent=2))
            return True
        else:
            print(f"ERROR: {response.json()}")
            return False
    except Exception as e:
        print(f"ERROR: {e}")
        return False

def test_missing_inputs():
    """Test error handling for missing inputs"""
    print("\n" + "="*70)
    print("TEST 3: Missing 'inputs' Key")
    print("="*70)
    
    payload = {"wrong_key": {}}
    
    try:
        response = requests.post(
            f"{BASE_URL}/simulate",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 400
    except Exception as e:
        print(f"ERROR: {e}")
        return False

def test_missing_field():
    """Test error handling for missing field"""
    print("\n" + "="*70)
    print("TEST 4: Missing Required Field")
    print("="*70)
    
    payload = {
        "inputs": {
            "operating_conditions": {
                "power_watts": 150
                # Missing ambient_temp_c and air_velocity_ms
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
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/simulate",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 400
    except Exception as e:
        print(f"ERROR: {e}")
        return False

def test_negative_value():
    """Test error handling for negative values"""
    print("\n" + "="*70)
    print("TEST 5: Negative Power Value")
    print("="*70)
    
    payload = {
        "inputs": {
            "operating_conditions": {
                "power_watts": -150,  # Negative!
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
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/simulate",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 400
    except Exception as e:
        print(f"ERROR: {e}")
        return False

def test_invalid_content_type():
    """Test error handling for non-JSON content"""
    print("\n" + "="*70)
    print("TEST 6: Invalid Content-Type")
    print("="*70)
    
    try:
        response = requests.post(
            f"{BASE_URL}/simulate",
            data="not json",
            headers={"Content-Type": "text/plain"}
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 400
    except Exception as e:
        print(f"ERROR: {e}")
        return False

def run_all_tests():
    """Run all tests"""
    print("\n" + "="*70)
    print("HEAT SINK THERMAL SIMULATION API - TEST SUITE")
    print("="*70)
    print(f"\nTesting against: {BASE_URL}")
    print("Make sure the Flask server is running!")
    print("\nTo start the server:")
    print("  python app.py")
    
    tests = [
        ("Health Check", test_health_check),
        ("Valid Simulation", test_valid_simulation),
        ("Missing Inputs Key", test_missing_inputs),
        ("Missing Field", test_missing_field),
        ("Negative Value", test_negative_value),
        ("Invalid Content-Type", test_invalid_content_type),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success))
        except Exception as e:
            print(f"\nTEST FAILED with exception: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"  {status}: {name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    print("="*70)
    
    return passed == total

if __name__ == "__main__":
    if len(sys.argv) > 1:
        BASE_URL = sys.argv[1]
    
    success = run_all_tests()
    sys.exit(0 if success else 1)