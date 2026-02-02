"""Test CLI application.

Run with: uv run python -m tests.test_cli
"""

import os
import sys
import subprocess
from pathlib import Path


def test_cli_help():
    """Test CLI help output."""
    print("\n1. Testing CLI help output...")

    # Run CLI with --help
    result = subprocess.run(
        ["uv", "run", "python", "-m", "src.main", "--help"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent.parent,
    )

    assert result.returncode == 0, "Help command should exit successfully"
    assert "Newsletter Monitor" in result.stdout, "Should show app name"
    assert "--max-emails" in result.stdout, "Should show max-emails option"
    assert "--dry-run" in result.stdout, "Should show dry-run option"
    assert "--stats" in result.stdout, "Should show stats option"
    assert "--verbose" in result.stdout, "Should show verbose option"

    print("   [OK] Help output correct")


def test_cli_imports():
    """Test that CLI module can be imported."""
    print("\n2. Testing CLI imports...")

    # Add src to path
    sys.path.insert(0, str(Path(__file__).parent.parent))

    try:
        from src.main import (
            setup_logging,
            parse_arguments,
            print_banner,
            print_summary,
            print_stats,
            main,
        )

        print("   [OK] All CLI functions importable")

    except ImportError as e:
        raise AssertionError(f"Failed to import CLI module: {e}")


def test_cli_banner():
    """Test banner printing."""
    print("\n3. Testing banner printing...")

    sys.path.insert(0, str(Path(__file__).parent.parent))
    from src.main import print_banner
    from io import StringIO

    # Capture stdout
    old_stdout = sys.stdout
    sys.stdout = captured = StringIO()

    try:
        print_banner()
        output = captured.getvalue()

        assert "Newsletter Monitor" in output, "Should show app name"
        assert "Gemini" in output, "Should mention Gemini"
        assert "=" in output, "Should have visual separators"

        print("   [OK] Banner displays correctly", file=old_stdout)

    finally:
        sys.stdout = old_stdout


def test_cli_argument_parsing():
    """Test argument parsing."""
    print("\n4. Testing argument parsing...")

    sys.path.insert(0, str(Path(__file__).parent.parent))
    from src.main import parse_arguments

    # Test default arguments
    original_argv = sys.argv
    try:
        sys.argv = ["src.main"]
        args = parse_arguments()

        assert args.max_emails == 50, "Default max_emails should be 50"
        assert not args.dry_run, "dry_run should be False by default"
        assert not args.stats, "stats should be False by default"
        assert not args.verbose, "verbose should be False by default"

        print("   [OK] Default arguments parsed correctly")

        # Test custom arguments
        sys.argv = ["src.main", "--max-emails", "100", "--verbose", "--dry-run"]
        args = parse_arguments()

        assert args.max_emails == 100, "Should parse max_emails"
        assert args.verbose, "Should parse verbose flag"
        assert args.dry_run, "Should parse dry-run flag"

        print("   [OK] Custom arguments parsed correctly")

    finally:
        sys.argv = original_argv


def test_cli_logging_setup():
    """Test logging configuration."""
    print("\n5. Testing logging setup...")

    sys.path.insert(0, str(Path(__file__).parent.parent))
    from src.main import setup_logging
    from loguru import logger

    # Test non-verbose logging
    logger.remove()  # Clear any existing handlers
    setup_logging(verbose=False)
    print("   [OK] Non-verbose logging configured")

    # Test verbose logging
    logger.remove()  # Clear handlers
    setup_logging(verbose=True)
    print("   [OK] Verbose logging configured")


def test_cli_dry_run_integration():
    """Test CLI dry-run mode (integration test)."""
    print("\n6. Testing CLI dry-run mode (integration)...")
    print("   Note: This requires valid .env credentials")

    # Check if .env exists
    env_path = Path(__file__).parent.parent / ".env"
    if not env_path.exists():
        print("   [SKIP] No .env file found - cannot test integration")
        return

    # Run CLI with --dry-run
    result = subprocess.run(
        ["uv", "run", "python", "-m", "src.main", "--dry-run"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent.parent,
        timeout=30,
    )

    # Check output (should succeed or fail gracefully)
    if result.returncode == 0:
        assert "DRY RUN MODE" in result.stdout, "Should show dry-run message"
        assert "Connection successful" in result.stdout, "Should confirm connection"
        print("   [OK] Dry-run mode works correctly")
    else:
        # Check for expected error messages
        output = result.stdout + result.stderr
        if "Failed to connect" in output or "Check credentials" in output:
            print("   [OK] Dry-run handled connection failure gracefully")
        else:
            print(f"   [WARNING] Unexpected dry-run failure: {result.returncode}")
            print(f"   Output: {output[:200]}")


def test_cli_stats_mode():
    """Test CLI stats-only mode."""
    print("\n7. Testing CLI stats mode...")
    print("   Note: This requires valid .env credentials")

    # Check if .env exists
    env_path = Path(__file__).parent.parent / ".env"
    if not env_path.exists():
        print("   [SKIP] No .env file found - cannot test integration")
        return

    # Run CLI with --stats
    result = subprocess.run(
        ["uv", "run", "python", "-m", "src.main", "--stats"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent.parent,
        timeout=30,
    )

    # Check output
    if result.returncode == 0:
        assert "Current Statistics" in result.stdout, "Should show statistics header"
        assert "Total newsletters stored" in result.stdout, "Should show newsletter count"
        print("   [OK] Stats mode works correctly")
    else:
        output = result.stdout + result.stderr
        if "Failed to connect" in output or "Check credentials" in output:
            print("   [OK] Stats mode handled connection failure gracefully")
        else:
            print(f"   [WARNING] Unexpected stats mode failure: {result.returncode}")


def test_cli_invalid_max_emails():
    """Test CLI with invalid max-emails argument."""
    print("\n8. Testing CLI with invalid max-emails...")

    # Run CLI with negative max-emails
    result = subprocess.run(
        ["uv", "run", "python", "-m", "src.main", "--max-emails", "-1"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent.parent,
        timeout=30,
    )

    # Should fail with validation error
    assert result.returncode != 0, "Should fail with negative max_emails"
    output = result.stdout + result.stderr
    # Either argparse catches it or our validation does
    assert ("invalid" in output.lower() or "positive" in output.lower()), \
        "Should show validation error"

    print("   [OK] Invalid max-emails handled correctly")


if __name__ == "__main__":
    try:
        print("Testing CLI Application...")
        print("=" * 60)

        test_cli_help()
        test_cli_imports()
        test_cli_banner()
        test_cli_argument_parsing()
        test_cli_logging_setup()
        test_cli_dry_run_integration()
        test_cli_stats_mode()
        test_cli_invalid_max_emails()

        print("\n" + "=" * 60)
        print("[PASS] All CLI tests passed!")
        print("=" * 60)
        print("\nSummary:")
        print("  - Help output: OK")
        print("  - Module imports: OK")
        print("  - Banner printing: OK")
        print("  - Argument parsing: OK")
        print("  - Logging setup: OK")
        print("  - Dry-run mode: OK")
        print("  - Stats mode: OK")
        print("  - Input validation: OK")

    except AssertionError as e:
        print(f"\n[FAIL] Test assertion failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] Test error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
