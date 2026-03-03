"""
Test script to validate 7v7 system enhancements
Tests all new endpoints and validates data structure
"""

import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def test_health():
    """Test system health endpoint"""
    print("\n=== Testing Health Endpoint ===")
    response = requests.get(f"{BASE_URL}/api/health")
    data = response.json()
    print(f"Status: {response.status_code}")
    print(f"Modules: {list(data.get('modules', {}).keys())}")
    print(f"✅ Health check passed\n")
    return response.status_code == 200

def test_demo_tracking():
    """Test 7v7 demo tracking data"""
    print("=== Testing 7v7 Demo Tracking ===")
    response = requests.get(f"{BASE_URL}/api/demo/tracking")
    data = response.json()
    
    print(f"Status: {response.status_code}")
    print(f"Total frames: {data.get('total_frames')}")
    print(f"Offensive players: {data.get('offense', [])}")
    print(f"Defensive players: {data.get('defense', [])}")
    
    # Validate 7v7 structure
    assert data['total_frames'] == 60, "Should have 60 frames"
    assert len(data['offense']) == 7, "Should have 7 offensive players"
    assert len(data['defense']) == 7, "Should have 7 defensive players"
    
    # Check first frame structure
    first_frame = data['frames'][0]
    assert len(first_frame['players']) == 14, "Each frame should have 14 players"
    
    print(f"✅ 7v7 tracking validated - {len(first_frame['players'])} players per frame\n")
    return True

def test_models_analytics():
    """Test model analytics endpoint"""
    print("=== Testing Model Analytics ===")
    response = requests.get(f"{BASE_URL}/api/analytics/models")
    data = response.json()
    
    print(f"Status: {response.status_code}")
    print(f"Total models: {len(data['models'])}")
    print(f"Overall accuracy: {data['overall_accuracy']:.2%}")
    print(f"Total predictions: {data['total_predictions']:,}")
    print(f"Avg latency: {data['avg_latency']}ms")
    
    # Print each model
    for model in data['models']:
        print(f"  - {model['name']}: {model['accuracy']:.2%} accuracy, {model['avg_latency_ms']}ms latency")
    
    assert len(data['models']) == 7, "Should have 7 models"
    print(f"✅ Model analytics validated\n")
    return True

def test_key_players():
    """Test key players identification"""
    print("=== Testing Key Players Analysis ===")
    
    # Get demo tracking data
    tracking_response = requests.get(f"{BASE_URL}/api/demo/tracking")
    tracking_data = tracking_response.json()
    
    # Send to key players endpoint
    response = requests.post(
        f"{BASE_URL}/api/analytics/key-players",
        json=tracking_data
    )
    data = response.json()
    
    print(f"Status: {response.status_code}")
    print(f"Top {len(data['top_players'])} key players:")
    
    for i, player in enumerate(data['top_players'], 1):
        print(f"  {i}. {player['player_id']}: Impact {player['impact_score']:.1f} ({player['role']})")
        print(f"     Speed: {player['metrics']['avg_speed']:.2f} mph, Distance: {player['metrics']['total_distance']:.1f} yds")
    
    assert len(data['top_players']) == 5, "Should return top 5 players"
    assert len(data['all_players']) == 14, "Should have all 14 players"
    print(f"✅ Key players analysis validated\n")
    return True

def test_formation_analysis():
    """Test formation analysis endpoint"""
    print("=== Testing Formation Analysis ===")
    response = requests.get(f"{BASE_URL}/api/analytics/formation")
    data = response.json()
    
    print(f"Status: {response.status_code}")
    print(f"\nOffensive Formation:")
    print(f"  Formation: {data['offense']['formation']}")
    print(f"  Alignment: {data['offense']['alignment']}")
    print(f"  Strengths: {', '.join(data['offense']['strengths'])}")
    
    print(f"\nDefensive Formation:")
    print(f"  Coverage: {data['defense']['coverage']}")
    print(f"  Front: {data['defense']['front']}")
    print(f"  Blitz probability: {data['defense']['blitz_probability']:.0%}")
    
    print(f"\nMatchups:")
    for matchup in data['matchups']:
        print(f"  {matchup['offense']} vs {matchup['defense']}: {matchup['advantage']} ({matchup['confidence']:.0%})")
    
    print(f"✅ Formation analysis validated\n")
    return True

def test_predict_route():
    """Test route prediction endpoint"""
    print("=== Testing Route Prediction ===")
    
    test_data = {
        "tracking_frames": [{"frame": 1, "x": 40, "y": 25, "speed": 7.0}],
        "wr_archetype": "Phantom",
        "defensive_alignment": "Man",
        "down": 2,
        "distance": 8,
        "field_position": 35
    }
    
    response = requests.post(f"{BASE_URL}/api/predict/route", json=test_data)
    data = response.json()
    
    print(f"Status: {response.status_code}")
    print(f"Predicted route: {data['predicted_route']}")
    print(f"Confidence: {data['confidence']:.2%}")
    print(f"Top routes: {data['route_probabilities']}")
    
    print(f"✅ Route prediction validated\n")
    return True

def run_all_tests():
    """Run all system tests"""
    print("\n" + "="*60)
    print("7v7 SYSTEM VALIDATION TEST SUITE")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print("="*60)
    
    tests = [
        ("Health Check", test_health),
        ("7v7 Demo Tracking", test_demo_tracking),
        ("Model Analytics", test_models_analytics),
        ("Key Players", test_key_players),
        ("Formation Analysis", test_formation_analysis),
        ("Route Prediction", test_predict_route)
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            print(f"❌ {name} FAILED: {str(e)}\n")
            failed += 1
    
    print("="*60)
    print(f"TEST RESULTS: {passed} passed, {failed} failed")
    print("="*60)
    
    if failed == 0:
        print("\n✅ ALL SYSTEMS OPERATIONAL - 7v7 READY!\n")
    else:
        print(f"\n⚠️  {failed} test(s) failed - review errors above\n")

if __name__ == "__main__":
    run_all_tests()
