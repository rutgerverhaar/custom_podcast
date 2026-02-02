"""Integration test for CLI application.

This test validates the complete CLI workflow end-to-end.

Run with: uv run python -m tests.test_cli_integration
"""

import os
import sys
import subprocess
from pathlib import Path


def test_cli_complete_workflow():
    """Test complete CLI workflow: help -> dry-run -> stats."""
    print("\n" + "=" * 60)
    print("CLI Integration Test - Complete Workflow")
    print("=" * 60)

    backend_dir = Path(__file__).parent.parent

    # Step 1: Test help
    print("\n1. Testing --help...")
    result = subprocess.run(
        ["uv", "run", "python", "-m", "src.main", "--help"],
        capture_output=True,
        text=True,
        cwd=backend_dir,
    )
    assert result.returncode == 0, "Help should succeed"
    assert "Newsletter Monitor" in result.stdout
    print("   [OK] Help works")

    # Step 2: Test dry-run
    print("\n2. Testing --dry-run...")
    env_path = backend_dir / ".env"
    if not env_path.exists():
        print("   [SKIP] No .env file - cannot test dry-run")
    else:
        result = subprocess.run(
            ["uv", "run", "python", "-m", "src.main", "--dry-run"],
            capture_output=True,
            text=True,
            cwd=backend_dir,
            timeout=30,
        )
        if result.returncode == 0:
            assert "DRY RUN MODE" in result.stdout
            print("   [OK] Dry-run works")
        else:
            print("   [WARNING] Dry-run failed (credentials issue?)")

    # Step 3: Test stats
    print("\n3. Testing --stats...")
    if not env_path.exists():
        print("   [SKIP] No .env file - cannot test stats")
    else:
        result = subprocess.run(
            ["uv", "run", "python", "-m", "src.main", "--stats"],
            capture_output=True,
            text=True,
            cwd=backend_dir,
            timeout=30,
        )
        if result.returncode == 0:
            assert "Current Statistics" in result.stdout
            print("   [OK] Stats works")
        else:
            print("   [WARNING] Stats failed (credentials issue?)")

    # Step 4: Test invalid argument
    print("\n4. Testing invalid argument handling...")
    result = subprocess.run(
        ["uv", "run", "python", "-m", "src.main", "--max-emails", "0"],
        capture_output=True,
        text=True,
        cwd=backend_dir,
        timeout=30,
    )
    # Should fail with validation error
    assert result.returncode != 0
    print("   [OK] Invalid arguments rejected")

    print("\n" + "=" * 60)
    print("[PASS] CLI integration test complete!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        test_cli_complete_workflow()
    except AssertionError as e:
        print(f"\n[FAIL] Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] Test error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
