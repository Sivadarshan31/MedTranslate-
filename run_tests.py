import argparse
import asyncio
import sys
import time

from tests.unit.test_general import run_general_tests
from tests.unit.test_prescription import run_prescription_unit_tests
from tests.unit.test_speech import run_speech_unit_tests
from tests.unit.test_translation import run_translation_unit_tests
from tests.unit.test_tts import run_tts_unit_tests
from tests.live.test_live_sarvam import run_live_sarvam_tests


async def main():
    parser = argparse.ArgumentParser(
        description="MediTranslate Automated Test Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_tests.py          # Run fast, offline unit tests (zero API calls)
  python run_tests.py --live   # Run unit tests followed by live Sarvam AI tests
        """,
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Run live Sarvam AI integration tests after completing unit tests",
    )
    args = parser.parse_args()

    start_time = time.time()

    print("=" * 70)
    print("MEDITRANSLATE TEST SUITE EXECUTION")
    print("=" * 70)
    print("Tier 1: Running Mocked Unit Tests (Zero External API Calls)...")

    unit_failed = False

    try:
        await run_general_tests()
    except Exception as exc:
        print(f"\n[FAIL] General unit tests encountered an error: {exc}")
        unit_failed = True

    try:
        await run_speech_unit_tests()
    except Exception as exc:
        print(f"\n[FAIL] Speech unit tests encountered an error: {exc}")
        unit_failed = True

    try:
        await run_translation_unit_tests()
    except Exception as exc:
        print(f"\n[FAIL] Translation unit tests encountered an error: {exc}")
        unit_failed = True

    try:
        await run_tts_unit_tests()
    except Exception as exc:
        print(f"\n[FAIL] Text-to-Speech unit tests encountered an error: {exc}")
        unit_failed = True

    try:
        await run_prescription_unit_tests()
    except Exception as exc:
        print(f"\n[FAIL] Prescription unit tests encountered an error: {exc}")
        unit_failed = True

    if unit_failed:
        print("\n" + "=" * 70)
        print("UNIT TESTS FAILED! Aborting test execution.")
        print("=" * 70)
        sys.exit(1)

    print("\n" + "=" * 70)
    print("ALL UNIT TESTS PASSED SUCCESSFULLY! (Zero Sarvam API quota consumed)")
    print("=" * 70)

    if args.live:
        print("\nTier 2: Running Live Integration Tests (Requires SARVAM_API_KEY)...")
        live_success = await run_live_sarvam_tests()
        if not live_success:
            print("\n[ERROR] Live integration tests failed.")
            sys.exit(1)

    elapsed = time.time() - start_time
    print(f"\nTest run completed in {elapsed:.2f}s.")
    sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())
