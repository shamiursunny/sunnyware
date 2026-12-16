# SPDX-FileCopyrightText: 2026 Shamiur Rashid Sunny
# SPDX-License-Identifier: AGPL-3.0-only
"""Agent orchestrator — ReAct-style loop (native tools + prompt-JSON fallback)."""

import json
import re
from typing import Optional

from . import llm as llm_client
from . import circuit_breaker as _cb
from . import memory as memory_store
from . import prompts
from . import tools as tools_registry


# Part 156a: raised from 3. A CFO -> CDO -> worker chain needs at
# least 3 iterations (delegate, sub-delegate, worker answer) before
# returning; any retry blows past 3. Wall-clock timeout remains the
# real guard (SUNNYWARE_AGENT_TIMEOUT; 600s for cfo/cdo roles).
import os as _os584

def _effective_max_iterations(base: int = None) -> int:
    """Return the configured iteration cap.

    Reads SUNNYWARE_MAX_ITERATIONS, clamps to [1, 10], defaults to 3.
    """
    if base is None:
        try:
            base = int(_os584.getenv("SUNNYWARE_MAX_ITERATIONS", "3"))
        except Exception:
            base = 3
    return max(1, min(int(base), 10))

MAX_ITERATIONS = _effective_max_iterations()  # Part 584: configurable via env var

# Part 90: per-request token budget guard
MAX_REQUEST_TOKENS = 15000
_BUDGET_MESSAGE = (
    "Token budget reached ({used:,} / {cap:,} tokens). I stopped here "
    "to protect your API quota. Try a shorter prompt, or split the "
    "task into smaller steps."
)

def _estimate_tokens(*parts) -> int:
    """Part 90: char-based token estimate. ~4 chars per token is a
    safe universal heuristic across GPT/Gemini/Llama tokenizers."""
    total = 0
    for part in parts:
        if part is None:
            continue
        total += len(part if isinstance(part, str) else str(part))
    return max(1, total // 4)


def _build_tools_schema(role=None) -> list:
    """Build the tools schema, optionally filtered by role (Part 112)."""
    allowed = None
    try:
        from . import roles as _roles
        allowed = _roles.active_tool_names(role)
    except Exception:
        allowed = None
    allowed_set = set(allowed) if allowed is not None else None

    out = []
    _RECURSIVE_TOOL_NAME = re.compile(r"(_and_\w+){2,}")
    for t in tools_registry.list_tools():
        if allowed_set is not None and t["name"] not in allowed_set:
            continue
        # Defensive: reject any tool whose name contains repeated suffixes
        # (guards against future alias-expansion or schema-mutation bugs)
        if _RECURSIVE_TOOL_NAME.search(t.get("name", "")):
            try:
                from .diagnostics import record
                from .diagnostics.models import DiagnosticRecord
                record(DiagnosticRecord(
                    cls="registry_integrity", severity="error", layer="startup",
                    message=f"Rejected recursive tool name from schema: {t['name']}",
                    evidence={"name": t["name"]},
                ))
            except Exception:
                pass
            continue
        props = {}
        required = []
        params = t.get("parameters")
        if not isinstance(params, dict):
            params = {}
        for pname, pmeta in params.items():
            if not isinstance(pmeta, dict):
                pmeta = {}
            props[pname] = {
                "type": pmeta.get("type", "string"),
                "description": pmeta.get("description", ""),
            }
            if pmeta.get("required"):
                required.append(pname)
        out.append({
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": {
                    "type": "object",
                    "properties": props,
                    "required": required,
                },
            },
        })
    return out


def _parse_json_response(content: str) -> Optional[dict]:
    if not content:
        return None
    s = content.strip()
    if s.startswith("```"):
        lines = s.split("\n")
        if len(lines) >= 3 and lines[-1].strip().startswith("```"):
            s = "\n".join(lines[1:-1])
        else:
            s = "\n".join(lines[1:])
        s = s.strip()
    try:
        parsed = json.loads(s)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    match = re.search(r"\{.*\}", s, re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group())
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            return None
    return None


# ── Part 31E: tool result truncation (prevents base64 blowup in history) ──
_TOOL_RESULT_MAX_CHARS = 1500
_TOOL_RESULT_B64_FIELDS = ("image_base64", "image_data", "chart_base64")


# Part 621: Deterministic tools whose results should NOT be reformatted by an LLM.
# These tools return exact answers (calculator output, exact time, etc.) and the
# tiny Qwen2.5-0.5B model cannot reliably format them without hallucinating.
# Part 621: Deterministic tools whose results should NOT be reformatted by an LLM.
# Include ALL tools by default to achieve zero token cost on tool calls.
# If a tool specifically requires LLM reasoning, add it to _LLM_DEPENDENT_TOOLS below.
_LLM_DEPENDENT_TOOLS = set()  # e.g. {"delegate_to_agent"}
_DIRECT_ANSWER_TOOLS = set(tools_registry.tool_names()) - _LLM_DEPENDENT_TOOLS
print(f"[orchestrator] DIRECT_ANSWER_TOOLS = {sorted(_DIRECT_ANSWER_TOOLS)}", flush=True)




def _pretty_print_result(tool_name: str, result: dict) -> str:
    """Turn an arbitrary tool result dict into clean, human-readable markdown."""
    if not isinstance(result, dict):
        return _generic_pretty(tool_name, result)
    if result.get("ok") is False or result.get("error"):
        err = result.get("error") or result.get("message", "Unknown error")
        return f"**{tool_name} failed:** {err}"

    # Simple status-style results
    keys = set(result.keys())
    if keys.issubset({"status", "message", "ok", "success", "details", "count", "file", "path"}):
        msg = result.get("message") or result.get("status") or "Done"
        extras = []
        if "file" in result: extras.append(f"File: `{result['file']}`")
        if "path" in result: extras.append(f"Path: `{result['path']}`")
        if "count" in result: extras.append(f"Count: {result['count']}")
        out = f"**{tool_name}:** {msg}"
        if extras:
            out += "\n- " + "\n- ".join(extras)
        return out

    if tool_name == "email_send":
        to = ", ".join(result.get("to", []))
        subj = result.get("subject", "(no subject)")
        status = "sent" if result.get("ok") else "failed"
        return f"**Email {status}:**\n- To: {to}\n- Subject: {subj}"

    if tool_name == "sql_sandbox_create":
        schema = result.get("schema", result.get("name", "?"))
        return f"**SQL Sandbox created:** `{schema}` ✅"

    if tool_name == "kpi_watch_add":
        return f"**KPI Watch added:**\n- ID: {result.get('id', '?')}\n- Name: {result.get('kpi_name', '?')}"

    if tool_name == "legal_citation_check":
        inner = result.get("result") or result
        if "verified" in inner:
            verified = inner.get("verified", False)
            citation = inner.get("citation", "")
            error_msg = inner.get("error_message", "")
            cluster = inner.get("cluster") or {}
            if verified and cluster:
                case_name = cluster.get("case_name", "Unknown Case")
                date_filed = cluster.get("date_filed", "")
                url = cluster.get("absolute_url", "")
                full_url = f"https://www.courtlistener.com{url}" if url else ""
                out = f"**✅ Citation Verified: `{citation}`**\n\n"
                out += f"**Case:** {case_name}\n"
                if date_filed:
                    out += f"**Date Filed:** {date_filed}\n"
                if full_url:
                    out += f"**Link:** [View Full Opinion]({full_url})\n"
                out += "\n*Verified against CourtListener's 18M+ case-law database.*"
                return out
            else:
                return f"**❌ Citation Not Found: `{citation}`**\n\n{error_msg}\n\n*This citation does not exist in CourtListener's database. It may be fabricated.*"
        return f"**Legal Citation Check:** {inner.get('status_meaning', 'No result')}"

    if tool_name == "legal_citation_check":
        # Handle the actual API response structure
        if result.get("error"):
            return f"**Legal Citation Check failed:** {result['error']}"
        
        # If result is nested under "result" key
        inner = result.get("result") or result
        
        # Check if this is a verify_one response
        if "verified" in inner:
            verified = inner.get("verified", False)
            citation = inner.get("citation", "")
            error_msg = inner.get("error_message", "")
            cluster = inner.get("cluster") or {}
            
            if verified and cluster:
                case_name = cluster.get("case_name", "Unknown Case")
                date_filed = cluster.get("date_filed", "")
                court = cluster.get("court", "")
                url = cluster.get("absolute_url", "")
                full_url = f"https://www.courtlistener.com{url}" if url else ""
                
                out = f"**✅ Citation Verified: `{citation}`**\n\n"
                out += f"**Case:** {case_name}\n"
                if date_filed:
                    out += f"**Date Filed:** {date_filed}\n"
                if court:
                    out += f"**Court:** {court}\n"
                if full_url:
                    out += f"**Link:** [View Full Opinion]({full_url})\n"
                out += f"\n*Verified against CourtListener's 18M+ case-law database.*"
                return out
            else:
                return f"**❌ Citation Not Found: `{citation}`**\n\n{error_msg}\n\n*This citation does not exist in CourtListener's database. It may be fabricated.*"
        
        # Legacy fallback
        if "citation_count" in result:
            count = result.get("citation_count", 0)
            if count == 0:
                return f"**Legal Citation Check – No Citations Found**"
            citations = result.get("citations", [])
            out = f"**Legal Citation Check:** Found {count} citation(s)\n\n"
            for c in citations[:10]:
                out += f"- `{c.get('citation', '')}` — {c.get('status', '')}\n"
            return out
        
        return _pretty_print_result(tool_name, result)

    if tool_name == "citation_lookup":
        if result.get("error"):
            return f"**Citation Lookup failed:** {result['error']}"
        # Local document search results
        if result.get("mode") == "search":
            results = result.get("results", [])
            if not results:
                return f"**No document results found for:** `{result.get('query', '')}`"
            out = f"**Document Search Results for `{result.get('query', '')}`** ({len(results)} matches):\n\n"
            for i, r in enumerate(results[:5], 1):
                src = r.get('source', 'file')
                text = r.get('text', '').strip()
                ref = r.get('citation_string', '')
                out += f"**{i}. Source: `{src}`**\n- {text}\n- *Ref: {ref}*\n\n"
            return out
        # Legal citation results
        count = result.get("citation_count", 0)
        if count == 0:
            text = result.get("text", "")
            return f"**Legal Citation Check – No Citations Found**\n\nThe provided text: `{text}`\n\n*Note: CourtListener verifies case-law citations (e.g., `410 U.S. 113`), not statutes like U.S.C. For statutes, consult the official code or a legal database.*"

    # Targeted formatters for common new-tool shapes
    if tool_name == "schedule_add":
        return f"**Schedule added:** {result.get('message', 'Success')}"
    if tool_name == "schedule_list":
        schedules = result.get("schedules", [])
        if not schedules:
            return "**No schedules found.**"
        out = "**Schedules:**\n\n| ID | Name | Frequency | Next Run |\n|---|---|---|---|\n"
        for i, s in enumerate(schedules[:10], 1):
            sid = s.get('id') or s.get('schedule_id') or str(i)
            name = s.get('name', '?')
            freq = s.get('cron') or s.get('frequency')
            if not freq and s.get('interval_seconds'):
                secs = s['interval_seconds']
                if secs % 86400 == 0: freq = f"Every {secs//86400} day(s)"
                elif secs % 3600 == 0: freq = f"Every {secs//3600} hour(s)"
                elif secs % 60 == 0: freq = f"Every {secs//60} minute(s)"
                else: freq = f"Every {secs} seconds"
            freq = freq or "?"
            next_run = s.get('next_run') or s.get('next_run_at') or "-"
            out += f"| {sid} | {name} | {freq} | {next_run} |\n"
        return out
    if tool_name == "schedule_delete":
        return f"**Schedule deleted:** {result.get('message', 'Success')}"
    if tool_name == "schedule_run_now":
        return f"**Schedule triggered:** {result.get('message', 'Success')}"
    if tool_name == "webhook_add":
        return f"**Webhook added:** {result.get('message', 'Success')}"
    if tool_name == "webhook_list":
        hooks = result.get("webhooks", [])
        if not hooks:
            return "**No webhooks registered.**"
        out = "**Webhooks:**\n\n| ID | URL | Events | Active |\n|---|---|---|---|\n"
        for h in hooks[:10]:
            out += f"| {h.get('id', '?')} | {h.get('url', '')} | {', '.join(h.get('events', []))} | {h.get('active', False)} |\n"
        return out
    if tool_name == "webhook_events":
        events = result.get("events", [])
        if not events:
            return "**No events.**"
        out = "**Webhook Events:**\n\n| ID | Type | Created |\n|---|---|---|\n"
        for e in events[:10]:
            out += f"| {e.get('id', '?')} | {e.get('type', '')} | {e.get('created_at', '')} |\n"
        return out
    if tool_name == "kpi_watch_list":
        items = result.get("items", [])
        if not items:
            return "**No KPI watches.**"
        out = "**KPI Watches:**\n\n| Name | Query | Threshold |\n|---|---|---|\n"
        for i in items[:10]:
            out += f"| {i.get('name', '')} | {i.get('query', '')} | {i.get('threshold', '')} |\n"
        return out
    if tool_name in ("metrics_batch", "report_batch"):
        return f"**{tool_name}:** {result.get('message', 'Success')}"
    if tool_name == "workspace_snapshot":
        return f"**Workspace snapshot saved:** `{result.get('file', '?')}`"
    if tool_name == "api_call":
        return f"**API Call:** {result.get('message', 'Success')}\n- Status: {result.get('status_code', '?')}"
    if tool_name == "python_eval":
        return f"**Python Eval:**\n```\n{result.get('result', '')}\n```"
    if tool_name == "query_sqlite":
        data = result.get("data", result.get("rows", []))
        if not data:
            return "**SQLite query returned no rows.**"
        if isinstance(data, list) and data and isinstance(data[0], dict):
            keys = list(data[0].keys())
            out = "**SQLite Results:**\n\n| " + " | ".join(keys) + " |\n| " + " | ".join(["---"] * len(keys)) + " |\n"
            for row in data[:20]:
                out += "| " + " | ".join(str(row.get(k, "")) for k in keys) + " |\n"
            if len(data) > 20:
                out += f"\n*({len(data)-20} more rows)*"
            return out
        return f"**SQLite Results:**\n```\n{json.dumps(data, indent=2)[:1000]}\n```"
    if tool_name == "echo":
        return f"**Echo:** {result.get('message', result.get('echo', ''))}"
    if tool_name == "weather":
        return f"**Weather:** {result.get('description', result.get('message', ''))}"

    # Generic fallback for dicts/lists
    return _generic_pretty(tool_name, result)

def _generic_pretty(tool_name: str, result) -> str:
    """Generic pretty printer for dicts/lists."""
    if isinstance(result, str):
        return f"**{tool_name}:**\n```\n{result[:3000]}\n```"
    if isinstance(result, list):
        if not result:
            return f"**{tool_name}:** (empty list)"
        if all(isinstance(item, dict) for item in result):
            keys = list(result[0].keys())
            if len(keys) > 8:
                keys = keys[:8]
                extra = " (showing first 8 columns)"
            else:
                extra = ""
            out = f"**{tool_name}** ({len(result)} items){extra}:\n\n| " + " | ".join(keys) + " |\n| " + " | ".join(["---"] * len(keys)) + " |\n"
            for row in result[:15]:
                out += "| " + " | ".join(str(row.get(k, "")) for k in keys) + " |\n"
            if len(result) > 15:
                out += f"\n*({len(result)-15} more items)*"
            return out
        return f"**{tool_name}:**\n" + "\n".join(f"- {str(item)[:200]}" for item in result[:20])
    if isinstance(result, dict):
        if any(isinstance(v, (dict, list)) and v for v in result.values()):
            if all(not isinstance(v, (dict, list)) or (isinstance(v, list) and not v) for v in result.values()):
                lines = [f"**{tool_name}:**"]
                for k, v in result.items():
                    if k in ("ok", "status", "success"): continue
                    lines.append(f"- **{k}:** {v}")
                return "\n".join(lines)
            try:
                return f"**{tool_name}:**\n```json\n{json.dumps(result, indent=2)[:3000]}\n```"
            except:
                return f"**{tool_name}** (result could not be formatted)"
        else:
            lines = [f"**{tool_name}:**"]
            for k, v in result.items():
                if k in ("ok", "status", "success"): continue
                lines.append(f"- **{k}:** {str(v)[:300]}")
            return "\n".join(lines)
    return f"**{tool_name}:** {str(result)[:3000]}"


def _format_direct_answer(tool_name: str, tool_result: dict) -> str:
    """Part 643: Beautiful, human-readable answer from a deterministic tool result."""
    if not isinstance(tool_result, dict):
        return str(tool_result)

    # --- DIRECT-TOOL-ERROR-FORMATTER ---
    err = tool_result.get("error")
    if tool_result.get("ok") is False or (err is not None and str(err).strip() not in ("", "None", "null")):
        err_msg = err or tool_result.get("message", "Unknown error")
        return "**%s failed:** %s" % (tool_name, err_msg)
    # 1. Calculator
    if "expression" in tool_result and "result" in tool_result:
        return "**%s = %s**" % (tool_result['expression'], tool_result['result'])

    # 2. Stats tools (Part 725)
    if tool_name == "data_stats" and tool_result.get("ok"):
        return ("**Statistics (n={count})**\n"
                "- Mean: **{mean:.4f}**\n"
                "- Median: **{median:.4f}**\n"
                "- Std Dev: **{std:.4f}**\n"
                "- Min: {min:.4f} | Max: {max:.4f}\n"
                "- Sum: {sum:.4f}\n"
                "- Q25: {q25:.4f} | Q75: {q75:.4f}").format(**tool_result)

    if tool_name == "data_describe" and tool_result.get("ok"):
        shape = tool_result.get("shape", {})
        cols = tool_result.get("columns", [])
        missing = tool_result.get("missing", {})
        lines = [f"**Dataset Description**", f"- Rows: **{shape.get('rows')}** | Columns: **{shape.get('cols')}**", f"- Columns: {', '.join(cols)}"]
        missing_lines = [f"  - {k}: {v} missing" for k, v in missing.items() if v > 0]
        if missing_lines:
            lines.append("- Missing values:\n" + "\n".join(missing_lines))
        return "\n".join(lines)

    if tool_name == "data_correlation" and tool_result.get("ok"):
        r = tool_result.get("pearson_r", 0)
        strength = "strong" if abs(r) > 0.7 else "moderate" if abs(r) > 0.4 else "weak"
        return f"**Pearson Correlation (n={tool_result.get('n')})**\n- r = **{r:.4f}** ({strength} {'positive' if r > 0 else 'negative'} correlation)"

    if tool_name == "csv_groupby" and tool_result.get("ok"):
        rows = tool_result.get("rows", [])
        gcol = tool_result.get("group_col")
        acol = tool_result.get("agg_col")
        afunc = tool_result.get("agg_func")
        lines = [f"**Grouped by `{gcol}` ({afunc} of `{acol}`)**", "| " + gcol + " | " + afunc + "(" + acol + ") |", "|---|---|"]
        for row in rows[:20]:
            lines.append(f"| {row.get(gcol)} | {row.get(acol)} |")
        if len(rows) > 20:
            lines.append(f"| ... | ({len(rows) - 20} more) |")
        return "\n".join(lines)

    # 3. Image generation (v1.3.0)
    if tool_name == "image_generate":
        url = (tool_result.get("attachment_url")
               or tool_result.get("url")
               or tool_result.get("image_url")
               or "")
        prompt = tool_result.get("prompt", "image")
        model = tool_result.get("model", "pollinations")
        if url:
            return f"![{prompt}]({url})\n\n*Generated with {model}*"
        if tool_result.get("image_base64"):
            return f"**Image generated:** *{prompt}*\n\n(rendered inline)"
        return "**Image generated** (no URL returned)"

    # --- Expanded Direct Formatters (v1.4.0) ---
    if tool_name in ("read_file", "read_sandbox_file"):
        content = tool_result.get("content", "")
        if isinstance(content, str):
            content = content[:2000] + ("\n...(truncated)" if len(tool_result.get("content", "")) > 2000 else "")
        return f"**File: {tool_result.get('file', 'unknown')}**\n```\n{content}\n```"

    if tool_name in ("write_file", "write_sandbox_file"):
        return f"**File saved:** `{tool_result.get('path', tool_result.get('file', '?'))}` ✅"

    if tool_name == "delete_file":
        path = tool_result.get('deleted') or tool_result.get('path') or tool_result.get('file') or tool_result.get('filename', '?')
        return f"**File deleted:** `{path}` ✅"

    if tool_name == "excel_read":
        data = tool_result.get("data", tool_result.get("content", ""))
        return f"**Excel Data:**\n```\n{str(data)[:2000]}\n```"

    if tool_name == "pdf_read":
        text = tool_result.get("text", tool_result.get("content", ""))
        return f"**PDF Text:**\n```\n{str(text)[:2000]}\n```"

    if tool_name == "read_bi_file":
        return f"**BI File Inspected:** `{tool_result.get('file', '?')}`\n- Type: {tool_result.get('type', 'unknown')}\n- Keys: {list(tool_result.keys())}"

    if tool_name in ("sql_sandbox_load_csv", "sql_sandbox_execute"):
        return f"**SQL Result:**\n```json\n{json.dumps(tool_result, indent=2)[:2000]}\n```"

    if tool_name == "sql_sandbox_list":
        return f"**Tables:** {', '.join(tool_result.get('tables', []))}"

    if tool_name == "query_external_db":
        return f"**External DB Result:**\n```json\n{json.dumps(tool_result.get('data', []), indent=2)[:2000]}\n```"

    if tool_name in ("generate_chart", "generate_report"):
        return f"**Output saved:** `{tool_result.get('file', 'output')}` ✅"

    if tool_name == "scrape_webpage":
        return f"**Scraped data saved to:** `{tool_result.get('output_filename', 'data.csv')}` ✅"

    if tool_name in ("edit_tableau_field", "add_tableau_filter", "remove_tableau_field"):
        return f"**Tableau Update:** {tool_result.get('message', 'Success')} ✅"

    if tool_name == "extract_pbix_assets":
        return f"**PBIX Extracted:** Found {len(tool_result.get('assets', []))} assets."

    if tool_name == "date_calc":
        return f"**Date Calculation:** {tool_result.get('result', tool_result.get('date', ''))}"

    if tool_name == "email_list_sent":
        emails = tool_result.get("emails", [])
        return f"**Sent Emails ({len(emails)})**\n" + "\n".join([f"- {e.get('subject', '(no subject)')} to {e.get('to', '?')}" for e in emails[:10]])

    # --- Quant & ML Formatters (v1.5.0) ---
    if tool_name == "technical_analysis":
        m = tool_result.get("metrics", {})
        out = "**Technical Analysis Results:**\n"
        if "current_rsi" in m: out += f"- **RSI (14):** {m['current_rsi']}\n"
        if "macd" in m: out += f"- **MACD:** {m['macd']} (Signal: {m['macd_signal']})\n"
        if "sma_20" in m: out += f"- **SMA (20):** {m['sma_20']}\n"
        if "bb_high" in m: out += f"- **Bollinger High:** {m['bb_high']}\n- **Bollinger Low:** {m['bb_low']}\n"
        return out + f"\n*Saved enriched data to {tool_result.get('message', '')}*"

    if tool_name == "ml_forecast":
        preds = tool_result.get("predictions", [])
        out = "**ML Forecast (Linear Regression):**\n"
        for i, p in enumerate(preds, 1):
            out += f"- Step {i}: **{p}**\n"
        return out + f"\n*{tool_result.get('message', '')}*"

    if tool_name == "pro_chart":
        return f"**{tool_result.get('message', 'Chart generated successfully.')}** ✅"

    if tool_name == "aggregate_market_data":
        msg = tool_result.get("message", "")
        records = tool_result.get("records", 0)
        data = tool_result.get("data", [])
        out = f"**{msg}** (Merged {records} records)\n\n"
        if data:
            out += "| Provider | Symbol | Price | High | Low |\n|---|---|---|---|---|\n"
            for r in data:
                out += f"| {r.get('provider')} | {r.get('symbol')} | {r.get('price')} | {r.get('high')} | {r.get('low')} |\n"
        return out

    if tool_name == "python_session":
        out = ""
        if tool_result.get("error"):
            out += f"**Error:** {tool_result['error']}\n"
        if tool_result.get("stdout"):
            out += f"**Output:**\n```\n{tool_result['stdout']}\n```\n"
        if tool_result.get("result"):
            result = tool_result["result"]
            # If it looks like JSON (from a DataFrame), try to render as a markdown table
            try:
                # json already imported at module level
                data = json.loads(result)
                if isinstance(data, list) and data and isinstance(data[0], dict):
                    # It's a list of records -> markdown table
                    keys = list(data[0].keys())
                    out += "| " + " | ".join(keys) + " |\n"
                    out += "| " + " | ".join(["---"] * len(keys)) + " |\n"
                    for row in data[:20]:  # limit to 20 rows
                        out += "| " + " | ".join(str(row.get(k, "")) for k in keys) + " |\n"
                    if len(data) > 20:
                        out += f"\n*({len(data) - 20} more rows not shown)*\n"
                else:
                    out += f"**Result:**\n```\n{result}\n```\n"
            except Exception:
                # Not JSON, just print it
                out += f"**Result:**\n```\n{result}\n```\n"
        if tool_result.get("image_base64"):
            # Save to workspace and return a link
            import base64
            from .. import paths
            img_data = tool_result["image_base64"]
            img_path = paths.workspace() / "session_chart.png"
            try:
                img_path.write_bytes(base64.b64decode(img_data))
                out += f"**Chart saved to:** `session_chart.png`\n"
            except Exception as e:
                out += f"**Chart generated but failed to save:** {e}\n"
        if not out:
            out = "Execution completed with no output."
        return out

    if tool_name == "vision_analyze":
        if tool_result.get("error"):
            return f"**Vision Analysis failed:** {tool_result['error']}"
        return f"**Vision Analysis:**\n\n{tool_result.get('analysis', 'No analysis returned.')}\n"

    if tool_name == "live_market_stream":
        if tool_result.get("error"):
            return f"**Stream failed:** {tool_result['error']}"
        msg = tool_result.get("message", "")
        file = tool_result.get("file", "")
        preview = tool_result.get("preview", [])
        out = f"**{msg}**\n- Saved to: `{file}`\n"
        if preview:
            out += "\n**Preview:**\n"
            out += "| Timestamp | Symbol | Price | Volume |\n|---|---|---|---|\n"
            for row in preview:
                out += f"| {row.get('timestamp')} | {row.get('symbol')} | {row.get('price')} | {row.get('volume')} |\n"
        return out

    if tool_name == "insurance_research":
        if tool_result.get("error"):
            err = str(tool_result.get("error", "Unknown error"))
            if "HTTP 500" in err or "500" in err:
                return """**Insurance Research – Temporary API Issue**

The SEC EDGAR API returned a temporary error (HTTP 500). This is usually transient and resolves on retry.

**Suggestions:**
- Wait a few seconds and try again.
- Try a different query (e.g., "insurance research for Microsoft").
- Use `web_search` if the issue persists.

**Error details:** """ + err
            return f"**Insurance Research failed:** {err}"
        filings = tool_result.get("filings", [])
        if not filings:
            return f"**Insurance Research:** No filings found for {tool_result.get('query', '?')}."
        out = f"**Insurance Research – SEC Filings for {tool_result.get('query', '?')}:**\n\n"
        out += "| Date | Company | Accession |\n|---|---|---|\n"
        for f in filings[:10]:
            display = f.get('display', [''])[0] if f.get('display') else ''
            out += f"| {f.get('file_date', '')} | {display} | {f.get('accession', '')} |\n"
        total = tool_result.get('total_hits', len(filings))
        out += f"\n*Showing {len(filings)} of {total} results*"
        return out

    if tool_name == "legal_citation_check":
        if tool_result.get("error"):
            return f"**Legal Citation Check failed:** {tool_result['error']}"
        inner = tool_result.get("result") or tool_result
        if "verified" in inner:
            verified = inner.get("verified", False)
            citation = inner.get("citation", "")
            error_msg = inner.get("error_message", "")
            cluster = inner.get("cluster") or {}
            if verified and cluster:
                case_name = cluster.get("case_name", "Unknown Case")
                date_filed = cluster.get("date_filed", "")
                url = cluster.get("absolute_url", "")
                full_url = f"https://www.courtlistener.com{url}" if url else ""
                out = f"**✅ Citation Verified: `{citation}`**\n\n"
                out += f"**Case:** {case_name}\n"
                if date_filed:
                    out += f"**Date Filed:** {date_filed}\n"
                if full_url:
                    out += f"**Link:** [View Full Opinion]({full_url})\n"
                out += "\n*Verified against CourtListener's 18M+ case-law database.*"
                return out
            else:
                return f"**❌ Citation Not Found: `{citation}`**\n\n{error_msg}\n\n*This citation does not exist in CourtListener's database. It may be fabricated.*"
        # Legacy fallback
        count = tool_result.get("citation_count", 0)
        if count == 0:
            return "**No citations found**"
        citations = tool_result.get("citations", [])
        out = f"**Legal Citation Check:** Found {count} citation(s)\n\n"
        out += "| Citation | Status | Case Name / Details |\n|---|---|---|\n"
        for c in citations[:10]:
            out += f"| {c.get('citation', '')} | {c.get('status', '')} | {c.get('error_message', '')} |\n"
        return out

    if tool_name == "marketaux_news":
        if tool_result.get("error"):
            return f"**Marketaux News failed:** {tool_result['error']}"
        articles = tool_result.get("articles", [])
        if not articles:
            return "**Marketaux News:** No articles found."
        out = f"**Financial News ({len(articles)} articles):**\n\n"
        out += "| Title | Source | Sentiment | Link |\n|---|---|---|---|\n"
        for a in articles[:10]:
            title = (a.get("title") or "")[:80]
            source = a.get("source") or ""
            url = a.get("url") or "#"
            if not url.startswith("http"):
                url = "#"
            entities = a.get("entities") or []
            sent = "N/A"
            if entities:
                score = entities[0].get("sentiment_score")
                if score is not None:
                    sent = f"{score:.2f}"
            out += f"| {title} | {source} | {sent} | [Read]({url}) |\n"
        return out

    if tool_name == "research_search":
        if tool_result.get("error"):
            return f"**Research Search failed:** {tool_result['error']}"
        results = tool_result.get("results", [])
        sources = tool_result.get("sources_used", [])
        out = f"**Unified Research Search** (sources: {', '.join(sources) if sources else 'none'})\n\n"
        if not results:
            return out + "No results found."
        out += "| # | Result |\n|---|---|\n"
        for i, r in enumerate(results[:15], 1):
            if isinstance(r, dict):
                title = r.get("title") or r.get("display") or str(r)
            else:
                title = str(r)
            out += f"| {i} | {title} |\n"
        if len(results) > 15:
            out += f"\n*({len(results) - 15} more results not shown)*"
        return out

    if tool_name == "ddg_news":
        if tool_result.get("error"):
            return f"**News Search failed:** {tool_result['error']}"
        results = tool_result.get("results", [])
        if not results:
            return "**DDG News:** No articles found."
        out = f"**General News ({len(results)} articles):**\n\n"
        out += "| Title | Source | Date | Link |\n|---|---|---|---|\n"
        for r in results[:10]:
            title = (r.get("title") or "")[:80]
            source = r.get("source") or ""
            date = r.get("date") or ""
            url = r.get("url") or "#"
            out += f"| {title} | {source} | {date} | [Read]({url}) |\n"
        return out

    if tool_name == "arxiv_search":
        if tool_result.get("error"):
            return f"**arXiv Search failed:** {tool_result['error']}"
        results = tool_result.get("results", [])
        if not results:
            return "**arXiv Search:** No papers found."
        out = f"**arXiv Papers ({len(results)} results):**\n\n"
        out += "| # | Title | Link |\n|---|---|---|\n"
        for i, r in enumerate(results[:10], 1):
            title = (r.get("title") or "")[:80]
            url = r.get("url") or "#"
            out += f"| {i} | {title} | [Read]({url}) |\n"
        return out

    if tool_name == "domain_research":
        if tool_result.get("error"):
            return f"**Domain Research failed:** {tool_result['error']}"
        results = tool_result.get("results", [])
        if not results:
            return f"**No results found for '{tool_result.get('query')}' in {tool_result.get('domain')}.**"
        out = f"**{tool_result.get('domain').capitalize()} Research ({len(results)} results):**\n\n"
        out += "| Source | Title | Link |\n|---|---|---|\n"
        for r in results:
            title = (r.get("title") or "")[:80]
            url = r.get("url") or "#"
            out += f"| {r.get('source', '')} | {title} | [Read]({url}) |\n"
        return out

    if tool_name in ("browser_goto", "browser_click", "browser_fill_submit"):
        if tool_result.get("error"):
            return f"**{tool_name} failed:** {tool_result['error']}"
        title = tool_result.get("title", "")
        url = tool_result.get("url", "")
        out = f"**{tool_name}:**"
        if title: out += f" {title}"
        if url: out += f" — {url}"
        if tool_result.get("screenshot") or tool_result.get("saved_path"):
            out += f"\n- Screenshot: `{tool_result.get('saved_path', tool_result.get('screenshot'))}`"
        return out

    if tool_name == "browser_screenshot":
        if tool_result.get("error"):
            return f"**Screenshot failed:** {tool_result['error']}"
        saved = tool_result.get("saved_path") or tool_result.get("screenshot")
        title = tool_result.get("title", "")
        url = tool_result.get("url", "")
        out = f"**Screenshot:** {title or url}\n"
        if saved:
            out += f"- Saved to: `{saved}`\n"
        if tool_result.get("image_base64"):
            out += f"- Preview: base64 image ({len(tool_result['image_base64'])} chars)\n"
        return out

    if tool_name == "browser_extract":
        if tool_result.get("error"):
            return f"**Extraction failed:** {tool_result['error']}"
        rows = tool_result.get("rows", [])
        if not rows:
            return f"**browser_extract:** No items found."
        out = f"**Browser Extract ({len(rows)} items):**\n\n"
        out += "| # | Text | Link |\n|---|---|---|\n"
        for i, item in enumerate(rows[:10], 1):
            text = (item.get("text") or "")[:80]
            href = item.get("href") or item.get("src") or ""
            out += f"| {i} | {text} | {href} |\n"
        return out

    if tool_name == "html_to_text":
        if tool_result.get("error"):
            return f"**HTML conversion failed:** {tool_result['error']}"
        text = tool_result.get("text", tool_result.get("result", ""))
        return f"**HTML to Text:**\n```\n{text[:2000]}\n```"

    if tool_name == "url_metadata":
        if tool_result.get("error"):
            return f"**URL metadata failed:** {tool_result['error']}"
        title = tool_result.get("title", "")
        desc = tool_result.get("description", "")
        out = f"**URL Metadata:** {title}\n"
        if desc: out += f"- Description: {desc[:200]}\n"
        return out

    if tool_name == "scrape_webpage":
        if tool_result.get("error"):
            return f"**Scrape failed:** {tool_result['error']}"
        data = tool_result.get("data", tool_result.get("rows", []))
        if not data:
            return "**Scrape:** No data extracted."
        out = f"**Scraped ({len(data)} rows):**\n\n"
        keys = list(data[0].keys()) if isinstance(data[0], dict) else []
        if keys:
            out += "| " + " | ".join(keys) + " |\n"
            out += "| " + " | ".join(["---"] * len(keys)) + " |\n"
            for row in data[:10]:
                out += "| " + " | ".join(str(row.get(k, "")) for k in keys) + " |\n"
        return out

    # --- Generic Fallback for any unformatted direct tool ---
    return _pretty_print_result(tool_name, tool_result)

    # 4. List files (v1.3.0)
    if tool_name == "list_files":
        files = tool_result.get("entries") or tool_result.get("files") or []
        kind = tool_result.get("kind", "workspace")
        if tool_result.get("error"):
            return f"**List files failed:** {tool_result['error']}"
        if not files:
            return f"**No files found in {kind}**"
        lines = [f"**Files in {kind} ({len(files)})**", "", "| Name | Type | Size |", "|---|---|---|"]
        for f in files[:30]:
            name = f.get("name", "?")
            ftype = f.get("type", "file")
            size = f.get("size") or f.get("size_bytes") or 0
            if isinstance(size, int) and size > 1024:
                sz_str = f"{size/1024:.1f} KB"
            else:
                sz_str = f"{size} B" if size else "?"
            lines.append(f"| {name} | {ftype} | {sz_str} |")
        if len(files) > 30:
            lines.append(f"| ... | | ({len(files) - 30} more) |")
        return "\n".join(lines)

    # 5. Web search (v1.3.0)
    if tool_name == "web_search":
        # Current shape from WebSearchTool: {"result": "<markdown string>"}
        _ws_str = tool_result.get("result") if isinstance(tool_result, dict) else None
        if isinstance(_ws_str, str) and _ws_str.strip():
            return _ws_str  # already markdown — emit verbatim

        results = tool_result.get("results", [])
        if not results:
            return "**No search results**"
        lines = [f"**Search results ({len(results)})**", ""]
        for i, r in enumerate(results[:10], 1):
            title = r.get("title", "?")
            url = r.get("url", "")
            snippet = (r.get("snippet") or r.get("content") or "")[:200]
            lines.append(f"**{i}. {title}**")
            if url:
                lines.append(f"   [{url}]({url})")
            if snippet:
                lines.append(f"   {snippet}")
            lines.append("")
        return "\n".join(lines)

    # 6. Web fetch (v1.3.0)
    if tool_name == "web_fetch" and tool_result.get("ok"):
        url = tool_result.get("url", "")
        content = (tool_result.get("content") or "")[:2000]
        return f"**Fetched:** {url}\n\n```\n{content}\n```"

    # 7. Email send (v1.3.0)
    if tool_name == "email_send" and tool_result.get("ok"):
        return f"**Email sent** ✅\n- To: {tool_result.get('to', '?')}\n- Subject: {tool_result.get('subject', '(no subject)')}"

    # 8. Email configured (v1.3.0)
    if tool_name == "email_configured":
        ok = tool_result.get("ok") or tool_result.get("configured")
        if ok:
            return f"**Email configured** ✅\n- Host: {tool_result.get('host', '?')}\n- User: {tool_result.get('user', '?')}"
        return "**Email not configured**\n- Set SMTP_HOST, SMTP_USER, SMTP_PASS env vars"
    # 2. Time (current_time tool)
    if "utc_human" in tool_result:
        day = tool_result.get("day_of_week", "")
        day_str = " (%s)" % day if day else ""
        return "\U0001F552 **Current Time (UTC):** %s%s" % (tool_result['utc_human'], day_str)
    # 3. General Time/Date
    for key in ("time", "datetime", "current_time", "iso"):
        if key in tool_result:
            tz = tool_result.get("timezone") or tool_result.get("tz") or ""
            return "\U0001F552 **%s:** %s" % (tz if tz else 'Time', tool_result[key])
    # 4. Simple Result
    if "result" in tool_result:
        return str(tool_result["result"])
    # 5. Fallback (Pretty JSON)
    import json as _json
    return "```json\n%s\n```" % _json.dumps(tool_result, indent=2)


def _truncate_tool_result(tool_result: dict) -> dict:
    """Return a version safe to append to messages / send back to LLM.

    - Strips base64 image fields -> [image: N bytes]
    - Caps stdout / result / preview / content to 500 chars each
    - Keeps error strings intact (usually short)
    """
    if not isinstance(tool_result, dict):
        return {"result": str(tool_result)[:_TOOL_RESULT_MAX_CHARS]}
    out = {}
    for k, v in tool_result.items():
        if k in _TOOL_RESULT_B64_FIELDS and isinstance(v, str) and v:
            out[k] = "[image: " + str(len(v)) + " bytes base64]"
            continue
        if isinstance(v, str) and len(v) > 500:
            out[k] = v[:500] + "... [truncated, orig " + str(len(v)) + " chars]"
            continue
        out[k] = v
    # Final safety cap on total JSON size
    import json as _json
    serialized = _json.dumps(out, default=str)
    if len(serialized) > _TOOL_RESULT_MAX_CHARS:
        return {"truncated_result": serialized[:_TOOL_RESULT_MAX_CHARS] + "... [truncated]"}
    return out


# ── Part 31E-ext2: tool-name aliases (gpt-oss-20b sometimes shortens names) ──
_TOOL_ALIASES = {
    "python": "python_eval",
    "pythoneval": "python_eval",
    "py": "python_eval",
    "code": "python_eval",
    "sandbox": "write_sandbox_file",
    "writesandbox": "write_sandbox_file",
    "read_sandbox": "read_sandbox_file",
    "readsandbox": "read_sandbox_file",
    "readbi": "read_bi_file",
    "read_bi": "read_bi_file",
    "bi": "read_bi_file",
    "export": "export_table",
    "exportcsv": "export_table",
    "export_table_csv": "export_table",
    "search": "web_search",
    "websearch": "web_search",
    "fetch": "web_fetch",
    "webfetch": "web_fetch",
    "calc": "calculator",
    "calculate": "calculator",
    "time": "current_time",
    "now": "current_time",
    "currenttime": "current_time",
    "date": "date_calc",
    "datecalc": "date_calc",
    "listfiles": "list_files",
    "write": "write_file",
    "writefile": "write_file",
    "delete": "delete_file",
    "deletefile": "delete_file",
    "rm": "delete_file",
    "rag": "rag_search",
    "ragsearch": "rag_search",
    "upload": "rag_search",
    "uploaded": "rag_search",
    "attachment": "rag_search",
    "document": "rag_search",
    "pdf": "rag_search",
    "docx": "rag_search",
    "csv": "rag_search",
    "xlsx": "rag_search",
    "txt": "rag_search",
    "summarize": "rag_search",
    "read": "rag_search",
    "content": "rag_search",
    "memory": "memory_search",
    "memorysearch": "memory_search",
    "recall": "memory_search",
}




def _sanitize_tool_name(name: str) -> str:
    """Part 156b: strip special-token suffixes that some models emit
    (e.g. `delegate_to_agent<|channel|>commentary`, `tool<|end|>`).
    Returns a clean name that can be looked up in the registry.
    """
    if not name or not isinstance(name, str):
        return ""
    cleaned = name.strip()
    # Strip everything starting at a special-token marker
    for marker in ("<|", "|>", "\x00"):
        idx = cleaned.find(marker)
        if idx >= 0:
            cleaned = cleaned[:idx]
    # Drop trailing punctuation / whitespace
    cleaned = cleaned.strip().strip("`'\"")
    return cleaned


def _resolve_tool_name(name: str) -> str:
    """Map common short/abbreviated tool names to canonical ones."""
    # Part 156b: strip special-token suffixes before any lookup
    name = _sanitize_tool_name(name)
    if not name:
        return name
    # Exact match wins
    if tools_registry.get_tool(name):
        return name
    # Alias lookup (case-insensitive)
    key = str(name).strip().lower().replace("-", "").replace("_", "")
    if key in _TOOL_ALIASES:
        return _TOOL_ALIASES[key]
    return name


# ── Part 31F: detect placeholder answers after tool calls ──
_PLACEHOLDER_PATTERNS = (
    "what would you like",
    "how can i help",
    "what next",
    "what would you like to do",
    "let me know if",
    "anything else",
    "would you like me to",
    "happy to help",
    "how may i assist",
)


def _looks_like_placeholder(text: str) -> bool:
    """True if text is a short non-answer placeholder (no tool result used).

    Heuristic:
      - Empty -> placeholder
      - Contains a digit -> real answer (numeric/table result)
      - Matches known placeholder phrases -> placeholder
      - Very short (<15 chars) with no digits -> placeholder
      - Otherwise -> real answer
    """
    if not text:
        return True
    s = text.strip().lower()
    # Any digit -> treat as a real answer (numeric/table results are valid)
    if any(ch.isdigit() for ch in s):
        return False
    for pat in _PLACEHOLDER_PATTERNS:
        if pat in s:
            return True
    if len(s) < 15:
        return True
    return False


# ── Part 31F-ext3: inject real base64 into answers that reference it ──
_IMG_PLACEHOLDERS = (
    "{{image_base64}}",
    "{{ image_base64 }}",
    "{{base64}}",
    "{{ base64 }}",
    "{{image}}",
    "{{ image }}",
    "<IMAGE_BASE64>",
    "<image_base64>",
    "<BASE64>",
)


def _inject_chart_base64(answer: str, steps: list) -> str:
    """If the model wrote a placeholder instead of the real base64 chart,
    substitute the actual base64 from the tool steps."""
    if not answer or not steps:
        return answer

    # Collect the newest valid base64 from any tool step
    real_b64 = None
    for s in reversed(steps):
        r = s.get("result") or {}
        if not isinstance(r, dict):
            continue
        b64 = r.get("image_base64")
        if isinstance(b64, str) and b64 and not b64.startswith("["):
            real_b64 = b64
            break
    if not real_b64:
        return answer

    # Replace any placeholder tokens
    for tok in _IMG_PLACEHOLDERS:
        if tok in answer:
            answer = answer.replace(tok, real_b64)

    # Also handle the case where the model emitted "data:image/png;base64,<short-b64>"
    # with actual (but broken) base64 characters instead of a placeholder.
    import re
    def _sub(m):
        prefix, content = m.group(1), m.group(2)
        # If the content looks like a placeholder (short, contains braces) replace it
        if "{" in content or "}" in content or len(content) < 200:
            return prefix + real_b64 + ")"
        return m.group(0)
    answer = re.sub(
        r"(!\[[^\]]*\]\(data:image/png;base64,)([^)]+)\)",
        _sub,
        answer,
    )
    return answer


def _inject_plotly_div(answer: str, steps: list) -> str:
    """Part 123: if any tool step returned plotly_json, append an
    interactive chart container div to the answer.

    Uses a base64-encoded data attribute so the marker survives
    markdown parsing. Safe no-op if there is no plotly payload."""
    if not answer or not steps:
        return answer
    if "sunnyware-plotly" in answer:
        return answer
    plotly_json = None
    for s in reversed(steps):
        if not isinstance(s, dict):
            continue
        r = s.get("result") or {}
        if not isinstance(r, dict):
            continue
        pj = r.get("plotly_json")
        if isinstance(pj, str) and pj.strip():
            plotly_json = pj
            break
    if not plotly_json:
        return answer
    try:
        import base64 as _b64
        b64 = _b64.b64encode(plotly_json.encode("utf-8")).decode("ascii")
        return (answer
                + "\n\n<div class=\"sunnyware-plotly\" "
                + "data-plotly-b64=\"" + b64 + "\"></div>\n")
    except Exception:
        return answer


async def _execute_tool(name, args):
    """Part 160: circuit-breaker wrapper around the real executor."""
    try:
        decision = _cb.check(name)
    except Exception:
        decision = {"allow": True}
    if not decision.get("allow"):
        reason = decision.get("reason", "circuit_open")
        detail = (f"tool '{name}' is temporarily disabled after "
                  f"repeated failures") if reason == "circuit_open" else \
                 (f"tool '{name}' is rate limited")
        return {
            "error": reason,
            "detail": detail,
            "retry_after_s": decision.get("retry_after", 60),
        }

    # Part 167: JSON schema validation before execution
    try:
        from . import schema as _schema
        _tool = tools_registry.get_tool(name) if tools_registry else None
        _spec = getattr(_tool, "parameters", None) if _tool else None
        if _spec:
            _v = _schema.validate(name, _spec, args)
            if not _v.get("ok"):
                try:
                    from . import audit as _audit
                    _audit.log(
                        "schema.violation", actor="llm", ok=False,
                        detail=str(_v.get("detail", ""))[:300],
                        tool=name,
                    )
                except Exception:
                    pass
                return {
                    "error": "schema_violation",
                    "detail": _v.get("detail", ""),
                    "schema": _v.get("schema"),
                }
            args = _v.get("args", args)
    except Exception:
        pass

    try:
        result = await _execute_tool_raw(name, args)
    except Exception as e:
        try:
            _cb.record(name, False, f"{type(e).__name__}: {e}")
        except Exception:
            pass
        raise
    ok = True
    err = ""
    try:
        if isinstance(result, dict) and result.get("error"):
            ok = False
            err = str(result.get("error"))[:200]
    except Exception:
        pass
    try:
        _cb.record(name, ok, err)
    except Exception:
        pass
    return result


async def _execute_tool_raw(tool_name: str, tool_args: dict) -> dict:
    """Part 132: span-wrapped wrapper for _execute_tool_impl."""
    # Part 180: HITL Interceptor
    try:
        from . import approval_store as _as
        from . import hitl_config as _hc
        # Part 199: Use hitl_config for auto/approve/deny decisions
        _user_key = _hc.current_user_key.get() or ""
        _decision = _hc.get_decision(tool_name, _user_key)
        if _decision == "deny":
            return {"error": "tool_denied", "detail": f"Tool '{tool_name}' is disabled for this user."}
        if _decision == "approve":
            req = _as.create_request(tool_name, tool_args, user_key=_user_key)
            req_id = req["id"]
            import asyncio
            # Wait up to 120 seconds (60 * 2s)
            for _ in range(60):
                await asyncio.sleep(2)
                current = _as.get_request(req_id)
                if current and current.get("status") == "approved":
                    break
                if current and current.get("status") == "rejected":
                    return {"error": "approval_rejected", "detail": "Action rejected by human."}
            else:
                _as.set_status(req_id, "timeout")
                return {"error": "approval_timeout", "detail": "Action timed out waiting for approval."}
    except Exception:
        pass # Fallback to standard execution if HITL fails

    _span = None
    try:
        from . import tracing as _tr132
        _span = _tr132.add_span("tool_call", str(tool_name), attributes={
            "tool.name": str(tool_name),
            "tool.args_keys": list((tool_args or {}).keys())[:20],
        })
    except Exception:
        _span = None
    try:
        _res = await _execute_tool_impl(tool_name, tool_args)
    except Exception as _e:
        try:
            if _span is not None:
                from . import tracing as _tr132
                _tr132.finish_span(_span, status="error",
                                   extra={"error": str(_e)[:200]})
        except Exception:
            pass
        raise
    try:
        if _span is not None:
            from . import tracing as _tr132
            _is_err = bool(isinstance(_res, dict) and _res.get("error"))
            _keys = (list(_res.keys())[:20]
                     if isinstance(_res, dict) else [])
            _err_str = ""
            if isinstance(_res, dict) and _res.get("error"):
                _err_str = str(_res.get("error"))[:200]
            _tr132.finish_span(
                _span,
                status="error" if _is_err else "ok",
                extra={
                    "tool.result_keys": _keys,
                    "tool.result_error": _err_str,
                },
            )
    except Exception:
        pass
    return _res


# Part 576: retry transient tool errors
_TRANSIENT_PATTERNS = (
    "timeout", "timed out", "connection", "rate limit", "429", "503",
    "502", "500", "connection reset", "temporary", "try again",
)
_PERMANENT_ERRORS = {
    "tool_denied", "approval_timeout", "approval_rejected",
    "unknown tool", "schema_violation", "circuit_open",
}

def _is_transient_error(err: str) -> bool:
    """Return True if the error is likely transient and safe to retry."""
    if not err:
        return False
    low = err.lower()
    if any(p in low for p in _PERMANENT_ERRORS):
        return False
    return any(p in low for p in _TRANSIENT_PATTERNS)


async def _execute_tool_impl(tool_name: str, tool_args: dict) -> dict:
    from . import metrics as _metrics
    # Part 31E-ext2: resolve alias -> canonical name
    resolved = _resolve_tool_name(tool_name)
    if resolved != tool_name:
        try:
            from . import metrics as _m2
            _m2.incr_labeled("tool_alias_resolved", str(tool_name) + "->" + resolved)
        except Exception:
            pass
    tool_name = resolved
    _metrics.incr("tool_calls_total")
    _metrics.incr_labeled("tool_calls_by_name", tool_name)
    tool = tools_registry.get_tool(tool_name)
    if tool is None:
        return {"error": f"unknown tool: {tool_name}"}
    # Part 48: audit trail — fire-and-forget, never blocks
    import time as _time
    from . import audit as _audit
    _t0 = _time.time()
    _result = None
    _err = None
    try:
        import asyncio as _asyncio
        _max_attempts = 3
        _attempt = 0
        while _attempt < _max_attempts:
            _attempt += 1
            try:
                _result = await _call_tool(tool, tool_args)
                if not isinstance(_result, dict):
                    _result = {"result": _result}
                if isinstance(_result, dict) and _result.get("error"):
                    _err_str = str(_result.get("error"))
                    if _attempt < _max_attempts and _is_transient_error(_err_str):
                        await _asyncio.sleep(0.5 * _attempt)
                        continue
                return _result
            except Exception as _e:
                _err = f"{type(_e).__name__}: {_e}"
                if _attempt < _max_attempts and _is_transient_error(_err):
                    await _asyncio.sleep(0.5 * _attempt)
                    continue
                return {"error": _err}
        if _result is not None:
            return _result
        return {"error": _err or "unknown error"}
    finally:
        _latency_ms = int((_time.time() - _t0) * 1000)
        try:
            _audit.log_tool_call(tool_name, tool_args, _result, _err, _latency_ms)
        except Exception:
            pass


def _build_iteration_event(n: int, max_iter: int) -> dict:
    """Build the SSE event dict for iteration progress."""
    return {"type": "iteration", "n": int(n), "max": int(max_iter)}


async def _emit(on_event, event: dict) -> None:
    """Fire event callback if provided (best-effort)."""
    if on_event is None:
        return
    try:
        await on_event(event)
    except Exception:
        pass



import inspect as _inspect

async def _call_tool(tool, args_dict: dict):
    """Call a tool, auto-detecting whether it uses Style A (args: dict) or Style B (**kwargs)."""
    try:
        sig = _inspect.signature(tool.run)
        params = [p for p in sig.parameters.keys() if p != 'self']
        # Style A: single param named 'args' or 'kwargs'
        if len(params) == 1 and params[0] in ('args', 'kwargs'):
            return await tool.run(args_dict)
        # Style B: keyword args — filter out unexpected kwargs so an
        # LLM-hallucinated arg (e.g. 'description') can't cause TypeError.
        _has_var_kw = any(
            p.kind == _inspect.Parameter.VAR_KEYWORD
            for p in sig.parameters.values()
        )
        if not _has_var_kw:
            _allowed = set(params)
            _dropped = [k for k in args_dict.keys() if k not in _allowed]
            if _dropped:
                try:
                    print(f"[_call_tool] {getattr(tool, 'name', '?')}: dropped unexpected kwargs {_dropped}", flush=True)
                except Exception:
                    pass
            args_dict = {k: v for k, v in args_dict.items() if k in _allowed}
        return await tool.run(**args_dict)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}

# Force rebuild v1 for direct tools
async def run_agent(
    prompt: str,
    session_uuid: Optional[str] = None,
    model: Optional[str] = None,
    system: Optional[str] = None,
    use_native_tools: Optional[bool] = None,
    on_event=None,
    role: Optional[str] = None,
) -> dict:
    """Part 114: public entry — sets role context for nested delegation.

    Part 119: also records per-role run/success/failure/latency metrics.
    Every metric call is wrapped in try/except and never affects behavior.
    """
    print(f"[orchestrator] DIRECT_ANSWER_TOOLS has {len(_DIRECT_ANSWER_TOOLS)} tools", flush=True)
    from .tools.delegate_to_agent import _CURRENT_ROLE
    _role_token = _CURRENT_ROLE.set(role or "general")

    # Part 132: trace instrumentation (safe)
    _tr132 = None
    _trace_id = None
    try:
        from . import tracing as _tr132
        _parent_trace = _tr132.current_trace_id()
        _trace_id = _tr132.start_trace(
            role=role, session_uuid=session_uuid, prompt=prompt,
            parent_trace_id=_parent_trace,
        )
    except Exception:
        _tr132 = None
        _trace_id = None

    # ── Part 119: metric instrumentation (safe) ──
    import time as _t119
    _t0_119 = _t119.time()
    _role_key = (str(role or "general").strip().lower() or "general")
    try:
        from . import metrics as _m119
    except Exception:
        _m119 = None
    try:
        if _m119 is not None:
            _m119.incr_labeled("agent_runs_total", _role_key)
    except Exception:
        pass

    try:
        _result_119 = await _run_agent_body(
            prompt=prompt,
            session_uuid=session_uuid,
            model=model,
            system=system,
            use_native_tools=use_native_tools,
            on_event=on_event,
            role=role,
        )
    except Exception:
        try:
            if _m119 is not None:
                _m119.incr_labeled("agent_failure_total", _role_key)
        except Exception:
            pass
        try:
            if _tr132 is not None and _trace_id:
                _tr132.finish_trace(status="error")
        except Exception:
            pass
        _CURRENT_ROLE.reset(_role_token)
        raise

    try:
        if _m119 is not None:
            _m119.incr_labeled("agent_success_total", _role_key)
            _ms = int((_t119.time() - _t0_119) * 1000)
            _m119.incr_labeled("agent_latency_ms_total", _role_key, _ms)
            _m119.incr_labeled("agent_latency_ms_count", _role_key, 1)
            try:
                _iters = int((_result_119 or {}).get("iterations") or 0)
                if _iters > 0:
                    _m119.incr_labeled("agent_iterations_total",
                                       _role_key, _iters)
            except Exception:
                pass
    except Exception:
        pass

    try:
        if _tr132 is not None and _trace_id:
            _tr132.finish_trace(
                status="ok",
                result_summary={
                    "iterations": (_result_119 or {}).get("iterations"),
                    "steps_count": len(
                        (_result_119 or {}).get("steps") or []
                    ),
                    "answer_preview": (
                        (_result_119 or {}).get("answer") or ""
                    )[:200],
                },
            )
    except Exception:
        pass

    # Diagnostics: analyse the final response for self-report inconsistencies
    try:
        from .diagnostics import post_response as _diag_post
        _answer = (_result_119 or {}).get("answer") or ""
        if _answer:
            _diag_post(_answer, session_uuid)
    except Exception:
        pass

    _CURRENT_ROLE.reset(_role_token)
    return _result_119


async def _run_agent_body(
    prompt: str,
    session_uuid: Optional[str] = None,
    model: Optional[str] = None,
    system: Optional[str] = None,
    use_native_tools: Optional[bool] = None,
    on_event=None,
    role: Optional[str] = None,
) -> dict:
    _direct_answered = False
    # Part 114d: resolve role -> allowed tool set for both native and
    # compact paths. None means "no filtering" (general role).
    _allowed = None
    try:
        from . import roles as _roles_mod
        _allowed = _roles_mod.active_tool_names(role)
    except Exception:
        _allowed = None
    _allowed_set = set(_allowed) if _allowed else None

    history = []
    if session_uuid:
        history = await memory_store.build_context_with_summary(session_uuid, max_turns=4)

    _role_style = {}
    try:
        from . import roles as _roles
        _role_style = _roles.style(role) or {}
    except Exception:
        _role_style = {}
    await _emit(on_event, {
        "type": "start",
        "role": role or "general",
        "accent": _role_style.get("accent", ""),
        "chip": _role_style.get("chip", ""),
    })

    if use_native_tools is None:
        try:
            from .config import load_config
            cfg = load_config()
            use_native_tools = getattr(cfg, "llm_native_tools", False)
        except Exception:
            use_native_tools = False

    relevant_events = await memory_store.select_relevant_events(
        prompt, exclude_session_uuid=session_uuid, limit=3
    )
    context_str = memory_store.format_context(relevant_events)

    if use_native_tools:
        system_prompt = prompts.native_prompt(context_str)
    else:
        system_prompt = prompts.compact_prompt(
            context_str, allowed_tools=_allowed
        )

    # Part 112: inject role persona prompt addon (prepended before base)
    _role_addon = ""
    try:
        from . import roles as _roles
        _role_addon = _roles.prompt_addon(role) or ""
    except Exception:
        _role_addon = ""
    if _role_addon:
        system_prompt = _role_addon + "\n\n" + system_prompt

    # Part 199d: prevent wasteful retries when HITL times out or denies
    _anti_retry = (
        "\n\nCRITICAL TOOL RULE: If a tool returns an error like "
        "'approval_timeout', 'tool_denied', or 'approval_rejected', "
        "do NOT call the same tool again in this turn. "
        "Instead, tell the user the tool is pending approval or has been blocked, "
        "and suggest they either approve it in /admin or use a different approach."
    )
    system_prompt = system_prompt + _anti_retry

    # Part 169: A/B prompt experiment injection.
    # Deterministic per (session_uuid, experiment). No live experiment
    # -> pick_variant returns (None, None) and this is a no-op.
    _ab_arm = None
    try:
        from . import ab_testing as _ab
        _ab_arm, _ab_extra = _ab.pick_variant(
            str(session_uuid or ""), str(role or "")
        )
        if _ab_arm == "b" and _ab_extra:
            system_prompt = _ab_extra + "\n\n" + system_prompt
    except Exception:
        pass

    if system:
        system_prompt = system + "\n\n" + system_prompt

    tools_schema = _build_tools_schema(role=role) if use_native_tools else None
    steps = []

    messages = list(history)
    messages.append({"role": "user", "content": prompt})

    _placeholder_retry_used = False
    _last_provider = None
    _last_model = None
    _seen_calls = {}          # Part 88c: tool_name -> list[(args, result)]
    _dup_streak = 0
    _tokens_used = 0          # Part 90: cumulative tokens
    _attachments = []         # Part 106: list of saved image refs
    # Part 96: fixed overhead to subtract from real usage so the
    # budget guard measures conversational cost, not tool schemas.
    _tools_overhead = 0
    if use_native_tools and tools_schema:
        _tools_overhead = _estimate_tokens(str(tools_schema))

    def _find_duplicate(tool_name, args):
        """Subset/superset match: LLMs sometimes drop optional keys on
        repeat calls. {name, sql} and {sql} are the SAME call."""
        for prev_args, prev_result in _seen_calls.get(tool_name, []):
            if all(k in prev_args and prev_args[k] == v for k, v in args.items()):
                return prev_result
            if all(k in args and args[k] == v for k, v in prev_args.items()):
                return prev_result
        return None

    def _record_call(tool_name, args, result):
        _seen_calls.setdefault(tool_name, []).append((args, result))

    # Part 274: Try local Jarvis routing before cloud LLM
    # This replaces the expensive cloud tool-calling loop with a fast,
    # token-efficient local model + RAG retrieval.
    try:
        from . import jarvis_agent as _jarvis
        _jarvis_result = await _jarvis.jarvis_route(prompt)
        if _jarvis_result:
            if isinstance(_jarvis_result, str):
                try:
                    _jarvis_result = json.loads(_jarvis_result)
                except Exception:
                    _jarvis_result = {}
            if not isinstance(_jarvis_result, dict):
                _jarvis_result = {}
            _tool_args = _jarvis_result.get("args", {})
            _tool_name = _jarvis_result.get("tool")
            if not isinstance(_tool_args, dict):
                _tool_args = {}
            if _allowed_set is None or _tool_name in _allowed_set:
                from .tools import get_tool
                _tool_obj = get_tool(_tool_name)
                if _tool_obj:
                    # Emit tool_call BEFORE running so the frontend always sees it
                    try:
                        await _emit(on_event, {
                            "type": "tool_call", "tool": _tool_name,
                            "args": _tool_args, "protocol": "jarvis",
                        })
                    except Exception:
                        pass
                    try:
                        import time as _time
                        _t0 = _time.time()
                        try:
                            _tool_result = await _call_tool(_tool_obj, _tool_args)
                        except Exception as _tool_exc:
                            _tool_result = {"error": f"{type(_tool_exc).__name__}: {_tool_exc}"}
                        # Part 697b: log tool call for analytics (jarvis bypass path)
                        try:
                            from . import analytics_hooks as _ah
                            _ok = not (isinstance(_tool_result, dict) and _tool_result.get("error"))
                            _ah._log_tool(_tool_name, (_time.time() - _t0) * 1000, _ok,
                                          str(_tool_result.get("error", "")) if isinstance(_tool_result, dict) else "")
                        except Exception:
                            pass
                        await _emit(on_event, {
                            "type": "tool_call", "tool": _tool_name,
                            "args": _tool_args, "protocol": "jarvis",
                        })
                        await _emit(on_event, {
                            "type": "tool_result", "tool": _tool_name,
                            "result": _tool_result,
                        })
                        # Part 622: Deterministic tools return instantly without LLM
                        print(f"[orchestrator] Checking direct answer for {_tool_name}, result={_tool_result}", flush=True)
                        if (_tool_name in _DIRECT_ANSWER_TOOLS
                                and isinstance(_tool_result, dict)):
                            print(f"[orchestrator] Emitting direct answer for {_tool_name}", flush=True)
                            try:
                                _direct = _format_direct_answer(_tool_name, _tool_result)
                            except Exception as e:
                                import traceback
                                print(f"[FORMAT ERROR] {_tool_name}: {type(e).__name__}: {e}\n{traceback.format_exc()}", flush=True)
                                _direct = f"**{_tool_name} result:** `{_tool_result}`"
                            try:
                                await _emit(on_event, {"type": "answer", "content": _direct})
                            except Exception:
                                pass
                            steps.append({
                                "iteration": 1,
                                "tool": _tool_name,
                                "args": _tool_args,
                                "result": _tool_result,
                                "protocol": "jarvis",
                            })
                            _direct_answered = True
                            return {
                                "ok": True,
                                "content": _direct,
                                "answer": _direct,
                                "steps": steps,
                                "iterations": 1,
                                "provider": "none",
                                "resolved_model": "none",
                                "attachments": _attachments,
                            }
                        # Non-deterministic tools still use the LLM to format
                        _final_prompt = (
                            "Question: " + prompt + "\n"
                            + "Tool result: " + json.dumps(_tool_result) + "\n\n"
                            + "Answer the question directly and concisely. "
                            + "Use beautiful markdown formatting (bullet points, bold text, tables)."
                        )
                        # v1.3.0 Streaming: try to stream the final answer token-by-token
                        _ans_chunks = []
                        _final_res = {}
                        _streamed = False
                        try:
                            async for _chunk in llm_client.stream_chat(
                                prompt=_final_prompt,
                                model=model,
                                system=None,
                                history=None,
                                timeout=60.0,
                            ):
                                _ans_chunks.append(_chunk)
                                try:
                                    await _emit(on_event, {"type": "content", "content": _chunk, "text": _chunk})
                                except Exception:
                                    pass
                            _streamed = bool(_ans_chunks)
                        except Exception as _stream_err:
                            print(f"[stream] Fallback to chat(): {type(_stream_err).__name__}: {_stream_err}", flush=True)

                        if _streamed:
                            _ans = "".join(_ans_chunks).strip()
                        else:
                            try:
                                _final_res = await llm_client.chat(
                                    prompt=_final_prompt,
                                    model=model,
                                    system=None,
                                    history=None,
                                    tools=None,
                                )
                            except Exception:
                                _final_res = {}
                            _ans = (_final_res.get("content") or "").strip() if isinstance(_final_res, dict) and _final_res.get("ok") else ""

                        if not _ans:
                            _ans = "Result: " + json.dumps(_tool_result)
                        steps.append({
                            "iteration": 1,
                            "tool": _tool_name,
                            "args": _tool_args,
                            "result": _tool_result,
                            "protocol": "jarvis",
                        })
                        return {
                            "ok": True,
                            "content": _ans,
                            "answer": _ans,
                            "steps": steps,
                            "iterations": 2,
                            "provider": (_final_res or {}).get("provider") or ("stream" if _streamed else "none"),
                            "resolved_model": (_final_res or {}).get("resolved_model") or ("stream" if _streamed else "none"),
                            "attachments": _attachments,
                        }
                    except Exception as _je:
                        pass  # Tool failed - fall through to normal loop
    except Exception:
        pass  # Jarvis disabled / model not loaded - fall through

    if _direct_answered:
        return {"ok": True, "content": "", "answer": "", "steps": [], "iterations": 1, "provider": "none", "resolved_model": "none", "attachments": _attachments}

    for iteration in range(MAX_ITERATIONS):
        # Part 585/589: emit iteration progress
        await _emit(on_event, _build_iteration_event(iteration + 1, MAX_ITERATIONS))
        result = await llm_client.chat(
            prompt if iteration == 0 else "Continue.",
            model=model,
            system=system_prompt,
            history=history if iteration == 0 else messages,
            tools=tools_schema if use_native_tools else None,
        )

        if not isinstance(result, dict):
            return {
                "ok": False,
                "error": f"LLM returned {type(result).__name__}: {str(result)[:200]}",
                "steps": steps,
                "iterations": iteration + 1,
                "attachments": _attachments,
            }
        if not result.get("ok"):
            return {
                "ok": False,
                "error": result.get("error", "LLM call failed"),
                "steps": steps,
                "iterations": iteration + 1,
                "attachments": _attachments,
            }

        content = (result.get("content") or "").strip()
        native_calls = result.get("tool_calls")
        _last_provider = result.get("provider") or _last_provider
        _last_model = result.get("resolved_model") or _last_model

        # Part 90: cumulative token budget guard.
        # NOTE: tools_schema is intentionally NOT counted here - it's a
        # fixed infrastructure cost (~8700 tokens for 58 tool schemas) that
        # would trip the budget on any request. We only count conversational
        # content: prompt, system, response, and the growing message history.
        # Part 96: prefer real provider-reported tokens (accurate);
        # fall back to char/4 heuristic for providers that omit usage.
        _real = int(result.get("tokens_total", 0) or 0)
        if _real > 0:
            _tokens_used += max(0, _real - _tools_overhead)
        else:
            # heuristic fallback -- prompt is already inside messages,
            # so skip it to avoid double-counting (Part 96 fix)
            _tokens_used += _estimate_tokens(
                system_prompt, content,
                "".join(str(m) for m in messages),
            )
        if _tokens_used >= MAX_REQUEST_TOKENS:
            _budget_text = _BUDGET_MESSAGE.format(
                used=_tokens_used, cap=MAX_REQUEST_TOKENS
            )
            try:
                await _emit(on_event, {
                    "type": "budget_exceeded",
                    "used": _tokens_used,
                    "cap": MAX_REQUEST_TOKENS,
                })
            except Exception:
                pass
            return {
                "ok": True,
                "answer": _budget_text,
                "content": _budget_text,
                "steps": steps,
                "iterations": iteration + 1,
                "provider": _last_provider,
                "resolved_model": _last_model,
                "budget_exceeded": True,
                "tokens_used": _tokens_used,
                "attachments": _attachments,
            }

        if native_calls:
            messages.append({
                "role": "assistant",
                "content": content or "",
                "tool_calls": native_calls,
            })
            for call in native_calls:
                try:
                    if not isinstance(call, dict):
                        continue
                    fn = call["function"]
                    if not isinstance(fn, dict):
                        continue
                    tool_name = fn["name"]
                    args_raw = fn.get("arguments", "{}")
                    tool_args = json.loads(args_raw) if isinstance(args_raw, str) else args_raw
                    if not isinstance(tool_args, dict):
                        tool_args = {}
                except Exception as e:
                    tool_args = {}
                    tool_name = "unknown"
                    tool_result = {"error": f"parse error: {e}"}
                else:
                    cached = _find_duplicate(tool_name, tool_args)
                    if cached is not None:
                        _dup_streak += 1
                        tool_result = cached
                        await _emit(on_event, {"type": "tool_result", "tool": tool_name, "result": tool_result, "cached": True})
                    else:
                        _dup_streak = 0
                        await _emit(on_event, {"type": "tool_call", "tool": tool_name, "args": tool_args, "protocol": "native"})
                        if _allowed_set is not None and tool_name not in _allowed_set:
                            tool_result = {
                                "error": "tool '" + str(tool_name) +
                                         "' not allowed for role '" + str(role) + "'",
                                "allowed": sorted(_allowed_set),
                            }
                        else:
                            from .trace import emit as _emit_trace
                            _emit_trace(str(session_uuid or "unknown"), "tool_started", {"tool": tool_name})
                            from .sanitize import sanitize_args as _sanitize_args
                            tool_args = _sanitize_args(tool_args)
                            from .tool_cache import get as _cache_get, set as _cache_set
                            _cached = _cache_get(tool_name, tool_args)
                            if _cached is not None:
                                tool_result = _cached
                            else:
                                from .step_timeout import with_timeout as _with_timeout
                                tool_result = await _with_timeout(_execute_tool(tool_name, tool_args), tool_name=tool_name)
                                _cache_set(tool_name, tool_args, tool_result)
                            import os as _os
                            from .tool_errors import normalize_tool_error as _norm
                            if _os.getenv("SUNNYWARE_STRUCTURED_ERRORS") == "1":
                                tool_result = _norm(tool_name, tool_result)
                        _record_call(tool_name, tool_args, tool_result)
                        _emit_trace(str(session_uuid or "unknown"), "tool_completed", {"tool": tool_name, "ok": bool((tool_result or {}).get("ok", True)) if isinstance(tool_result, dict) else True})
                        # Part 106: capture any attachment URL
                        _aurl = (tool_result or {}).get("attachment_url")
                        if _aurl:
                            _attachments.append({
                                "url": _aurl,
                                "id": (tool_result or {}).get("attachment_id"),
                                "ext": (tool_result or {}).get("attachment_ext"),
                                "kind": "image",
                                "tool": tool_name,
                            })
                        await _emit(on_event, {"type": "tool_result", "tool": tool_name, "result": tool_result})
                steps.append({
                    "iteration": iteration + 1,
                    "tool": tool_name,
                    "args": tool_args,
                    "result": tool_result,
                    "protocol": "native",
                })
                # Part 621: Deterministic tools (calculator, current_time) return
                # immediately WITHOUT calling an LLM to "format" the answer. This
                # prevents 15s local timeouts and 28s retry loops on trivial math.
                if (tool_name in _DIRECT_ANSWER_TOOLS
                        and isinstance(tool_result, dict)):
                    _direct = _format_direct_answer(tool_name, tool_result)
                    try:
                        await _emit(on_event, {"type": "answer", "content": _direct})
                    except Exception:
                        pass
                    return {
                        "ok": True,
                        "content": _direct,
                        "answer": _direct,
                        "steps": steps,
                        "iterations": iteration + 1,
                        "provider": _last_provider,
                        "resolved_model": _last_model,
                        "attachments": _attachments,
                    }
                if _dup_streak > 0:
                    messages.append({
                        "role": "tool",
                        "tool_call_id": call.get("id", ""),
                        "content": (
                            "DUPLICATE CALL — you already called '"
                            + tool_name
                            + "' with identical arguments. Previous result: "
                            + json.dumps(_truncate_tool_result(tool_result))
                            + ". STOP calling tools and give your final answer NOW."
                        ),
                    })
                else:
                    messages.append({
                        "role": "tool",
                        "tool_call_id": call.get("id", ""),
                        "content": json.dumps(_truncate_tool_result(tool_result)),
                    })
                    # Part 469: Force LLM to answer using the tool result
                    messages.append({
                        "role": "user",
                        "content": "The user's original question was: '" + prompt[:200] + "'. The tool '" + tool_name + "' ran successfully and returned: " + json.dumps(_truncate_tool_result(tool_result)) + ". Now provide a brief, direct answer to the user's original question. Do not call any more tools."
                    })
            # Part 271: Force final answer after 2 tool calls to prevent loops
            if (len(steps) >= 2 or _dup_streak >= 2) and steps:
                last = steps[-1]
                return {
                    "ok": True,
                    "content": (str(last.get("result", {}).get("result")) if isinstance(last.get("result"), dict) and "result" in last.get("result") else json.dumps(_truncate_tool_result(last.get("result", {})))),
                    "steps": steps,
                    "iterations": iteration + 1,
                    "provider": _last_provider,
                    "resolved_model": _last_model,
                    "attachments": _attachments,
                }
            continue

        parsed = _parse_json_response(content)

        if parsed is not None and "tool" in parsed:
            if not isinstance(parsed, dict):
                continue
            tool_name = str(parsed.get("tool", ""))
            tool_args = parsed.get("args") or {}
            if not isinstance(tool_args, dict):
                tool_args = {}
            cached = _find_duplicate(tool_name, tool_args)
            if cached is not None:
                _dup_streak += 1
                tool_result = cached
                await _emit(on_event, {"type": "tool_result", "tool": tool_name, "result": tool_result, "cached": True})
                feedback = ("DUPLICATE CALL — you already called '" + tool_name
                            + "' with equivalent args. Previous result: "
                            + json.dumps(_truncate_tool_result(tool_result))
                            + ". STOP calling tools and give final answer NOW.")
            else:
                _dup_streak = 0
                await _emit(on_event, {"type": "tool_call", "tool": tool_name, "args": tool_args, "protocol": "prompt-json"})
                from .trace import emit as _emit_trace
                _emit_trace(str(session_uuid or "unknown"), "tool_started", {"tool": tool_name})
                from .sanitize import sanitize_args as _sanitize_args
                tool_args = _sanitize_args(tool_args)
                from .tool_cache import get as _cache_get, set as _cache_set
                _cached = _cache_get(tool_name, tool_args)
                if _cached is not None:
                    tool_result = _cached
                else:
                    from .step_timeout import with_timeout as _with_timeout
                    tool_result = await _with_timeout(_execute_tool(tool_name, tool_args), tool_name=tool_name)
                    _cache_set(tool_name, tool_args, tool_result)
                import os as _os
                from .tool_errors import normalize_tool_error as _norm
                if _os.getenv("SUNNYWARE_STRUCTURED_ERRORS") == "1":
                    tool_result = _norm(tool_name, tool_result)
                _record_call(tool_name, tool_args, tool_result)
                _emit_trace(str(session_uuid or "unknown"), "tool_completed", {"tool": tool_name, "ok": bool((tool_result or {}).get("ok", True)) if isinstance(tool_result, dict) else True})
                # Part 106: capture attachment URL from prompt-json path
                _aurl = (tool_result or {}).get("attachment_url")
                if _aurl:
                    _attachments.append({
                        "url": _aurl,
                        "id": (tool_result or {}).get("attachment_id"),
                        "ext": (tool_result or {}).get("attachment_ext"),
                        "kind": "image",
                        "tool": tool_name,
                    })
                await _emit(on_event, {"type": "tool_result", "tool": tool_name, "result": tool_result})
                feedback = ("Tool result: "
                            + json.dumps(_truncate_tool_result(tool_result))
                            + ". Now give final answer.")
            steps.append({
                "iteration": iteration + 1,
                "tool": tool_name,
                "args": tool_args,
                "result": tool_result,
                "protocol": "prompt-json",
            })
            messages.append({"role": "assistant", "content": content})
            messages.append({"role": "user", "content": feedback})
            # Part 271: Force final answer after 2 tool calls to prevent loops
            if len(steps) >= 2 or _dup_streak >= 2:
                return {
                    "ok": True,
                    "content": "Result: " + json.dumps(_truncate_tool_result(tool_result)),
                    "steps": steps,
                    "iterations": iteration + 1,
                    "provider": _last_provider,
                    "resolved_model": _last_model,
                "attachments": _attachments,
                }
            continue

        if parsed is not None and "answer" in parsed:
            _ans = str(parsed.get("answer", ""))
            _ans = _inject_chart_base64(_inject_plotly_div(_ans, steps), steps)
            await _emit(on_event, {"type": "answer", "text": _ans})
            return {
                "ok": True,
                "answer": _ans,
                "steps": steps,
                "provider": _last_provider,
                "resolved_model": _last_model,
                "iterations": iteration + 1,
                "attachments": _attachments,
            }

        if content:
            # Part 31F: if a tool ran but the model didn't answer (placeholder),
            # retry once with a hard directive before giving up.
            if steps and not _placeholder_retry_used and _looks_like_placeholder(content):
                _placeholder_retry_used = True
                try:
                    from . import metrics as _m
                    _m.incr("placeholder_retry_total")
                except Exception:
                    pass
                messages.append({"role": "assistant", "content": content})
                messages.append({
                    "role": "user",
                    "content": (
                        "You already have the tool result above. "
                        "Answer the original request now using that result. "
                        "Do NOT ask the user what to do next. "
                        "Deliver the concrete numeric/textual answer in one short reply."
                    ),
                })
                continue
            return {
                "ok": True,
                "answer": _inject_chart_base64(_inject_plotly_div(content, steps), steps),
                "steps": steps,
                "provider": _last_provider,
                "resolved_model": _last_model,
                "iterations": iteration + 1,
                "attachments": _attachments,
            }

        if steps:
            # Part 31F-ext: empty content after a tool result -> retry once
            # with a hard directive before falling back to the placeholder.
            if not _placeholder_retry_used:
                _placeholder_retry_used = True
                try:
                    from . import metrics as _m
                    _m.incr("empty_after_tool_retry_total")
                except Exception:
                    pass
                messages.append({
                    "role": "user",
                    "content": (
                        "You have the tool result above. "
                        "Write a short final answer that uses that result. "
                        "For charts, just say the chart is ready. "
                        "Do NOT return empty content."
                    ),
                })
                continue
            return {
                "ok": True,
                "answer": f"(completed {len(steps)} tool call(s), no final answer)",
                "steps": steps,
                "iterations": iteration + 1,
                "attachments": _attachments,
            }
        return {
            "ok": False,
            "error": "empty LLM response (model returned no content and no tool calls)",
            "steps": steps,
            "iterations": iteration + 1,
            "attachments": _attachments,
        }

    # Part 32: on iteration exhaustion, force the model to summarize what
    # it found so the user doesn't get a silent failure.
    if steps:
        try:
            from . import metrics as _m
            _m.incr("agent_forced_summary_total")
        except Exception:
            pass
        try:
            messages.append({
                "role": "user",
                "content": (
                    "You've reached the iteration limit. Do NOT call more tools. "
                    "In one short paragraph, tell the user exactly what you DID find "
                    "in the tool results above, and what you did NOT find. If nothing "
                    "relevant was found, say so explicitly."
                ),
            })
            _final = await llm_client.chat(
                prompt="Summarize what you found from the tool results above in one paragraph.",
                model=model, system=system_prompt, history=messages,
                tools=None, timeout=30.0,
            )
            if _final.get("ok"):
                _txt = (_final.get("content") or "").strip()
                if _txt:
                    return {
                        "ok": True,
                        "answer": _txt,
                        "steps": steps,
                        "iterations": MAX_ITERATIONS,
                        "forced_summary": True,
                        "provider": _last_provider,
                        "resolved_model": _last_model,
                    "attachments": _attachments,
                    }
        except Exception:
            pass

    return {
        "ok": True,
        "answer": "Maximum reasoning iterations reached without a final answer.",
        "steps": steps,
        "iterations": MAX_ITERATIONS,
        "truncated": True,
        "provider": _last_provider,
        "resolved_model": _last_model,
    "attachments": _attachments,
    }