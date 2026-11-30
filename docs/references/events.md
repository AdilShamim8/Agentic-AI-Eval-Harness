# Event reference — the observability vocabulary

Every run writes `evals/runs/<run_id>.events.jsonl`: one JSON object per
decision, tool call, state change, evaluator, and gate — redacted at the
export boundary. Events are span-shaped (name/ts/ids/payload) so the OTLP
exporter (`agent-eval otlp RUN_ID`) projects them without schema surgery.

## Kinds observed in the committed run artifacts

- `agent_done`
- `case_end`
- `case_start`
- `evaluator_end`
- `evaluator_start`
- `fault_injected`
- `run_end`
- `run_start`
- `tool_call`
- `tool_result`
- `tool_retry`

(The set above is derived from the tracked `.events.jsonl` files — the same
records the dashboard replays.)

## Lifecycle

benchmark → case → agent step → tool call → evaluator → metric → report.
Each event carries `{'ts','kind','phase','case_id','payload'}`; queries via
`EventRecorder.by_kind` / `.for_case` / `.counts`; export via
`export_jsonl` (atomic tmp+os.replace) or `events_to_otlp` (one trace per
case, one span per event).
