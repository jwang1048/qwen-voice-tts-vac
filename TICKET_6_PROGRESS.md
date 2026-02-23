# Ticket #6: End-to-end Testing and Validation - Execution Plan

## Baseline Assessment
- 185 tests pass, 48 tests fail in existing suite
- Failures are mostly in test_integration.py and test_main_pipeline.py (API mismatches: `voice_file` vs `reference_audio`, `'str' has no attribute 'value'` for PipelineMode)
- WSL environment: sounddevice NOT available (PortAudio missing), no PulseAudio
- VoiceCloner mock mode works correctly for synthesis

## Execution Steps
1. ✅ Audit environment and run existing test suite
2. Write tests/test_e2e_pipeline.py (comprehensive e2e)
3. Write edge-case tests (noisy input, long text, rapid switching, missing deps)
4. Write latency/stability tests (50+ cycles, memory tracking, mode switching)
5. Run full suite and validate
6. Produce E2E_TEST_REPORT.md
