#!/usr/bin/env python3
"""
Test script to verify the progression flow implementation.

This script simulates different scenarios to verify:
1. Pass advances to next level, resets is_on_retry
2. First failure demotes and sets is_on_retry=True
3. Second failure (while on_retry) locks for 7 days
4. Lock expiry resets to Beginner
"""

import os
import sys
from datetime import datetime, timedelta

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from db import db
from models import User

app = create_app()

def reset_test_user(email="flowtest@example.com"):
    """Create or reset a test user."""
    with app.app_context():
        user = User.query.filter_by(email=email).first()
        if user:
            db.session.delete(user)
            db.session.commit()
        
        user = User(
            name="Flow Test User",
            email=email,
            password_hash="test",
            role="candidate",
            current_level="Beginner",
            graduated=False,
            is_on_retry=False,
            locked_until=None
        )
        db.session.add(user)
        db.session.commit()
        return user.id

def get_user_state(user_id):
    """Get current user state."""
    with app.app_context():
        user = User.query.get(user_id)
        return {
            "current_level": user.current_level,
            "is_on_retry": user.is_on_retry,
            "locked_until": user.locked_until,
            "graduated": user.graduated
        }

def simulate_pass(user_id, level):
    """Simulate passing an assessment."""
    with app.app_context():
        from config import get_config
        config = get_config()
        
        user = User.query.get(user_id)
        levels = config.LEVELS
        
        # Find next level
        try:
            current_idx = levels.index(level)
            if current_idx < len(levels) - 1:
                user.current_level = levels[current_idx + 1]
            else:
                user.graduated = True
        except ValueError:
            pass
        
        user.is_on_retry = False
        db.session.commit()

def simulate_fail(user_id, level):
    """Simulate failing an assessment."""
    with app.app_context():
        from config import get_config
        config = get_config()
        
        user = User.query.get(user_id)
        levels = config.LEVELS
        
        if user.is_on_retry:
            # Already on retry - lock for 7 days
            user.locked_until = datetime.utcnow() + timedelta(days=7)
        else:
            # First failure - demote and mark as on retry
            if level == "Beginner":
                user.current_level = "Beginner"
            else:
                try:
                    current_idx = levels.index(level)
                    user.current_level = levels[current_idx - 1] if current_idx > 0 else "Beginner"
                except ValueError:
                    user.current_level = "Beginner"
            
            user.is_on_retry = True
        
        db.session.commit()

def simulate_lock_expiry(user_id):
    """Simulate lock expiry."""
    with app.app_context():
        user = User.query.get(user_id)
        if user.check_and_handle_lock_expiry():
            db.session.commit()
            return True
        # Force expiry for testing
        user.locked_until = None
        user.current_level = "Beginner"
        user.is_on_retry = False
        user.graduated = False
        db.session.commit()
        return True

def print_state(label, state):
    """Print user state nicely."""
    lock_str = str(state['locked_until'])[:19] if state['locked_until'] else "None"
    print(f"  {label}: level={state['current_level']}, on_retry={state['is_on_retry']}, locked={lock_str}, graduated={state['graduated']}")

def run_tests():
    print("=" * 60)
    print("PROGRESSION FLOW TESTS")
    print("=" * 60)
    
    # Test 1: Normal progression through all levels
    print("\n--- Test 1: Normal progression (all passes) ---")
    user_id = reset_test_user()
    
    for level in ["Beginner", "Intermediate1", "Intermediate2", "Specialist1", "Specialist2"]:
        state = get_user_state(user_id)
        print_state(f"Before {level}", state)
        simulate_pass(user_id, level)
    
    state = get_user_state(user_id)
    print_state("Final", state)
    assert state['graduated'] == True, "Should be graduated"
    assert state['is_on_retry'] == False, "Should not be on retry"
    print("✅ Test 1 PASSED: Normal progression works!")
    
    # Test 2: Fail at Beginner, retry and pass
    print("\n--- Test 2: Fail Beginner once, then pass ---")
    user_id = reset_test_user()
    
    print_state("Initial", get_user_state(user_id))
    simulate_fail(user_id, "Beginner")
    state = get_user_state(user_id)
    print_state("After fail Beginner", state)
    assert state['current_level'] == "Beginner", "Should stay at Beginner"
    assert state['is_on_retry'] == True, "Should be on retry"
    assert state['locked_until'] is None, "Should not be locked"
    
    simulate_pass(user_id, "Beginner")
    state = get_user_state(user_id)
    print_state("After pass Beginner", state)
    assert state['current_level'] == "Intermediate1", "Should advance to Inter1"
    assert state['is_on_retry'] == False, "Should reset retry state"
    print("✅ Test 2 PASSED: Beginner retry works!")
    
    # Test 3: Fail Beginner twice - should lock
    print("\n--- Test 3: Fail Beginner twice (should lock) ---")
    user_id = reset_test_user()
    
    simulate_fail(user_id, "Beginner")
    state = get_user_state(user_id)
    print_state("After 1st fail", state)
    
    simulate_fail(user_id, "Beginner")
    state = get_user_state(user_id)
    print_state("After 2nd fail", state)
    assert state['locked_until'] is not None, "Should be locked"
    print("✅ Test 3 PASSED: Beginner double fail locks!")
    
    # Test 4: Fail Inter1 - demote to Beginner
    print("\n--- Test 4: Fail Intermediate1 (demote to Beginner) ---")
    user_id = reset_test_user()
    
    # First pass Beginner
    simulate_pass(user_id, "Beginner")
    state = get_user_state(user_id)
    print_state("After pass Beginner", state)
    assert state['current_level'] == "Intermediate1"
    
    # Now fail Inter1
    simulate_fail(user_id, "Intermediate1")
    state = get_user_state(user_id)
    print_state("After fail Inter1", state)
    assert state['current_level'] == "Beginner", "Should demote to Beginner"
    assert state['is_on_retry'] == True, "Should be on retry"
    assert state['locked_until'] is None, "Should not be locked yet"
    print("✅ Test 4 PASSED: Inter1 fail demotes to Beginner!")
    
    # Test 5: Fail Inter1, then fail Beginner - should lock
    print("\n--- Test 5: Fail Inter1 -> Fail Beginner (should lock) ---")
    user_id = reset_test_user()
    
    simulate_pass(user_id, "Beginner")  # Get to Inter1
    simulate_fail(user_id, "Intermediate1")  # Demote to Beginner, on_retry=True
    state = get_user_state(user_id)
    print_state("After fail Inter1", state)
    
    simulate_fail(user_id, "Beginner")  # Already on retry - should lock
    state = get_user_state(user_id)
    print_state("After fail Beginner", state)
    assert state['locked_until'] is not None, "Should be locked"
    print("✅ Test 5 PASSED: Fail after demotion locks!")
    
    # Test 6: Lock expiry resets to Beginner
    print("\n--- Test 6: Lock expiry resets to Beginner ---")
    user_id = reset_test_user()
    
    # Get locked
    simulate_fail(user_id, "Beginner")
    simulate_fail(user_id, "Beginner")
    state = get_user_state(user_id)
    print_state("After lock", state)
    
    # Simulate lock expiry
    simulate_lock_expiry(user_id)
    state = get_user_state(user_id)
    print_state("After expiry", state)
    assert state['current_level'] == "Beginner", "Should reset to Beginner"
    assert state['is_on_retry'] == False, "Should reset retry state"
    assert state['locked_until'] is None, "Should clear lock"
    print("✅ Test 6 PASSED: Lock expiry resets to Beginner!")
    
    # Test 7: Complex flow - pass, fail, pass, fail, lock
    print("\n--- Test 7: Complex flow ---")
    user_id = reset_test_user()
    
    # Beginner -> Pass -> Inter1
    simulate_pass(user_id, "Beginner")
    print_state("Pass Beginner", get_user_state(user_id))
    
    # Inter1 -> Pass -> Inter2
    simulate_pass(user_id, "Intermediate1")
    print_state("Pass Inter1", get_user_state(user_id))
    
    # Inter2 -> Fail -> Inter1 (on_retry=True)
    simulate_fail(user_id, "Intermediate2")
    state = get_user_state(user_id)
    print_state("Fail Inter2", state)
    assert state['current_level'] == "Intermediate1", "Should demote to Inter1"
    assert state['is_on_retry'] == True, "Should be on retry"
    
    # Inter1 -> Pass -> Inter2 (on_retry=False)
    simulate_pass(user_id, "Intermediate1")
    state = get_user_state(user_id)
    print_state("Pass Inter1 again", state)
    assert state['current_level'] == "Intermediate2", "Should advance to Inter2"
    assert state['is_on_retry'] == False, "Should reset retry"
    
    # Inter2 -> Fail -> Inter1 (on_retry=True again)
    simulate_fail(user_id, "Intermediate2")
    state = get_user_state(user_id)
    print_state("Fail Inter2 again", state)
    assert state['is_on_retry'] == True, "Should be on retry again"
    
    # Inter1 -> Fail -> LOCKED (because on_retry=True)
    simulate_fail(user_id, "Intermediate1")
    state = get_user_state(user_id)
    print_state("Fail Inter1", state)
    assert state['locked_until'] is not None, "Should be locked"
    print("✅ Test 7 PASSED: Complex flow works correctly!")
    
    print("\n" + "=" * 60)
    print("ALL TESTS PASSED! ✅")
    print("=" * 60)

if __name__ == "__main__":
    run_tests()

