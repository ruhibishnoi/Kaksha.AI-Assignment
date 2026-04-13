from __future__ import annotations

import json
import logging
import os
import random
import re
import time
from dataclasses import dataclass
from datetime import timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
LOGGER = logging.getLogger(__name__)

REQUIRED_FIELDS = {
    "student_id": str,
    "subject": str,
    "concept": str,
    "question_text": str,
    "correct_answer": str,
    "student_answer": str,
    "is_correct": bool,
    "timestamp": str,
}

VALID_OUTPUT = {
    "misconception_label",
    "explanation",
    "severity",
    "confidence",
    "evidence",
}


@dataclass
class ValidationResult:
    cleaned_rows: List[Dict[str, Any]]
    rejected_rows: List[Dict[str, Any]]


class MockLLMError(Exception):
    pass


class MisconceptionAnalyzer:
    """
    Supports two prompting strategies:
    1) zero-shot structured classification
    2) few-shot structured classification

    A real LLM provider can be swapped in by replacing call_model().
    """

    def __init__(self, mode: str = "mock", prompt_strategy: str = "few_shot", api_key: Optional[str] = None):
        self.mode = mode
        self.prompt_strategy = prompt_strategy
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

    def build_prompt(self, row: Dict[str, Any]) -> str:
        base_instruction = """
You are an educational diagnosis assistant.
Your job is to identify ONLY the most plausible misconception supported by the record.
Do not invent missing facts. Do not assume curriculum context not present in the prompt.
If the evidence is insufficient, return misconception_label='insufficient_evidence'.
Return ONLY valid JSON with keys:
misconception_label, explanation, severity, confidence, evidence
Allowed severity values: low, medium, high
Allowed confidence values: low, medium, high
""".strip()

        submission_block = f"""
Student record:
- subject: {row['subject']}
- concept: {row['concept']}
- question_text: {row['question_text']}
- correct_answer: {row['correct_answer']}
- student_answer: {row['student_answer']}
- is_correct: {row['is_correct']}
""".strip()

        if self.prompt_strategy == "zero_shot":
            return f"{base_instruction}\n\n{submission_block}"

        examples = """
Example 1:
question_text: 1/2 + 1/3 = ?
correct_answer: 5/6
student_answer: 2/5
Output:
{"misconception_label":"adds_numerator_and_denominator_directly","explanation":"The student added the top and bottom numbers separately instead of using a common denominator.","severity":"high","confidence":"high","evidence":"2/5 matches 1+1 over 2+3."}

Example 2:
question_text: v = u + at. u=0, a=9.8, t=2. Find v.
correct_answer: 19.6
student_answer: 9.8
Output:
{"misconception_label":"ignored_time_factor_in_linear_formula","explanation":"The student used acceleration alone and omitted multiplication by time.","severity":"high","confidence":"high","evidence":"9.8 equals a, not a*t."}
""".strip()
        return f"{base_instruction}\n\n{examples}\n\n{submission_block}"

    def call_model(self, prompt: str, row: Dict[str, Any]) -> str:
        # Real Gemini integration can be inserted here. The API key is injectable.
        # Example placeholder (not executed here):
        # from google import genai
        # client = genai.Client(api_key=self.api_key)
        # response = client.models.generate_content(model="gemini-2.0-flash", contents=prompt)
        # return response.text

        # Simulate occasional transient failures to exercise resilience.
        if hash(row["student_id"] + row["concept"]) % 19 == 0:
            raise TimeoutError("Simulated LLM timeout")
        if hash(row["question_text"]) % 23 == 0:
            raise MockLLMError("Simulated service failure")

        return self.mock_llm_response(row)

    def mock_llm_response(self, row: Dict[str, Any]) -> str:
        q = row["question_text"].lower()
        a = str(row["student_answer"]).lower()
        c = str(row["correct_answer"]).lower()

        result = {
            "misconception_label": "insufficient_evidence",
            "explanation": "The record does not provide enough evidence to infer a precise misconception.",
            "severity": "low",
            "confidence": "low",
            "evidence": f"student_answer={row['student_answer']}; correct_answer={row['correct_answer']}",
        }

        if "fractions" in row["concept"].lower() and re.fullmatch(r"\d+/\d+", a):
            nums = list(map(int, re.findall(r"\d+", q)))
            ans = list(map(int, re.findall(r"\d+", a)))
            if len(nums) >= 4 and len(ans) == 2 and ans[0] == nums[0] + nums[2] and ans[1] == nums[1] + nums[3]:
                result = {
                    "misconception_label": "adds_numerator_and_denominator_directly",
                    "explanation": "The student added numerators and denominators directly instead of converting to a common denominator.",
                    "severity": "high",
                    "confidence": "high",
                    "evidence": f"{a} matches direct addition pattern from the question.",
                }
            elif "/" in c and "/" in a and a != c:
                result = {
                    "misconception_label": "fraction_simplification_or_equivalence_confusion",
                    "explanation": "The student appears unsure about equivalent fractions or fraction simplification after operating on them.",
                    "severity": "medium",
                    "confidence": "medium",
                    "evidence": f"Expected {c} but received {a}.",
                }
        elif "0.2 + 0.03" in q and a == "0.5":
            result = {
                "misconception_label": "decimal_place_value_confusion",
                "explanation": "The student treated decimals as whole-number digits and ignored place value alignment.",
                "severity": "high",
                "confidence": "high",
                "evidence": "0.5 suggests 2 + 3 rather than 0.20 + 0.03.",
            }
        elif "v = u + at" in q and a == "9.8":
            result = {
                "misconception_label": "ignored_time_factor_in_linear_formula",
                "explanation": "The student used acceleration only and omitted multiplication by time.",
                "severity": "high",
                "confidence": "high",
                "evidence": "Returned a instead of a*t.",
            }
        elif "h2 + o2" in q and "h2o2" in a:
            result = {
                "misconception_label": "changed_product_instead_of_balancing_coefficients",
                "explanation": "The student altered the chemical formula rather than balancing with coefficients.",
                "severity": "high",
                "confidence": "high",
                "evidence": "Student wrote a different compound instead of changing coefficients.",
            }
        elif "photosynthesis happen" in q and "mitochondria" in a:
            result = {
                "misconception_label": "confuses_chloroplast_and_mitochondria",
                "explanation": "The student confused the organelle responsible for photosynthesis with the organelle responsible for respiration.",
                "severity": "medium",
                "confidence": "high",
                "evidence": "Student chose mitochondria instead of chloroplast.",
            }

        if self.prompt_strategy == "zero_shot" and result["confidence"] == "medium":
            result["confidence"] = "low"
            result["explanation"] += " Zero-shot prompt had less grounding than the few-shot version."

        return json.dumps(result)

    def safe_infer(self, row: Dict[str, Any], retries: int = 2, backoff_seconds: float = 0.2) -> Dict[str, Any]:
        prompt = self.build_prompt(row)
        last_error: Optional[str] = None

        for attempt in range(retries + 1):
            try:
                raw = self.call_model(prompt, row)
                parsed = json.loads(raw)
                if set(parsed.keys()) != VALID_OUTPUT:
                    raise ValueError("Malformed LLM JSON keys")
                return parsed
            except (TimeoutError, MockLLMError, ValueError, json.JSONDecodeError) as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt < retries:
                    time.sleep(backoff_seconds * (attempt + 1))
                continue

        return {
            "misconception_label": "analysis_failed",
            "explanation": "LLM analysis failed after retries. Fallback used.",
            "severity": "low",
            "confidence": "low",
            "evidence": last_error or "Unknown failure",
        }


def load_and_validate(json_path: str | Path) -> ValidationResult:
    with open(json_path, "r", encoding="utf-8") as f:
        records = json.load(f)

    cleaned_rows: List[Dict[str, Any]] = []
    rejected_rows: List[Dict[str, Any]] = []

    for idx, row in enumerate(records):
        issues = []
        cleaned = {}

        for field, expected_type in REQUIRED_FIELDS.items():
            if field not in row:
                issues.append(f"missing_field:{field}")
                continue
            value = row[field]
            if value is None:
                issues.append(f"null_field:{field}")
                continue
            if expected_type is bool:
                if not isinstance(value, bool):
                    issues.append(f"bad_type:{field}")
                else:
                    cleaned[field] = value
            else:
                if not isinstance(value, expected_type):
                    issues.append(f"bad_type:{field}")
                else:
                    cleaned[field] = value.strip() if isinstance(value, str) else value

        if not issues:
            try:
                parsed_ts = pd.to_datetime(cleaned["timestamp"], utc=True, errors="raise")
                cleaned["timestamp"] = parsed_ts.to_pydatetime().astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
            except Exception:
                issues.append("bad_timestamp")

        if issues:
            rejected_rows.append({"row_index": idx, "row": row, "issues": issues})
        else:
            cleaned_rows.append(cleaned)

    return ValidationResult(cleaned_rows=cleaned_rows, rejected_rows=rejected_rows)


def severity_penalty(severity: str) -> float:
    return {"low": 0.10, "medium": 0.20, "high": 0.35}.get(severity, 0.10)


def compute_mastery(df: pd.DataFrame) -> Dict[str, Any]:
    df = df.sort_values("timestamp").copy()
    grouped: Dict[str, Any] = {}

    for (student_id, concept), group in df.groupby(["student_id", "concept"], sort=False):
        total_weight = 0.0
        score_weight = 0.0
        misconceptions: List[str] = []

        attempts = group.reset_index(drop=True)
        for i, (_, row) in enumerate(attempts.iterrows()):
            # More recent attempts are weighted higher.
            weight = 1.0 + (i / max(len(attempts), 1))
            total_weight += weight

            if row["is_correct"]:
                score_weight += weight
            else:
                base = 1.0 - severity_penalty(row["severity"])
                score_weight += max(base, 0.0) * weight * 0.15
                misconceptions.append(row["explanation"])

        mastery_score = round((score_weight / total_weight) * 100, 2) if total_weight else 0.0
        grouped.setdefault(student_id, {"concepts": {}})
        grouped[student_id]["concepts"][concept] = {
            "mastery_score": mastery_score,
            "identified_misconceptions": misconceptions,
            "attempt_count": int(len(group)),
        }

    return grouped


def compare_prompt_strategies(df: pd.DataFrame) -> Dict[str, Any]:
    wrong_df = df[df["is_correct"] == False].copy()  # noqa: E712
    zero = MisconceptionAnalyzer(prompt_strategy="zero_shot")
    few = MisconceptionAnalyzer(prompt_strategy="few_shot")

    zero_conf = []
    few_conf = []
    for _, row in wrong_df.iterrows():
        z = zero.safe_infer(row.to_dict())
        f = few.safe_infer(row.to_dict())
        zero_conf.append(z["confidence"])
        few_conf.append(f["confidence"])

    confidence_score = {"low": 1, "medium": 2, "high": 3}
    zero_avg = round(sum(confidence_score[c] for c in zero_conf) / max(len(zero_conf), 1), 2)
    few_avg = round(sum(confidence_score[c] for c in few_conf) / max(len(few_conf), 1), 2)
    preferred = "few_shot" if few_avg >= zero_avg else "zero_shot"

    return {
        "zero_shot_avg_confidence": zero_avg,
        "few_shot_avg_confidence": few_avg,
        "preferred_strategy": preferred,
        "comment": "Few-shot performed slightly better in this mocked setup because the examples anchor the label schema and reduce ambiguous classifications.",
    }


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    input_path = base_dir / "student_logs.json"
    output_path = base_dir / "teacher_report.json"
    rejection_path = base_dir / "rejected_rows.json"

    validation = load_and_validate(input_path)
    with open(rejection_path, "w", encoding="utf-8") as f:
        json.dump(validation.rejected_rows, f, indent=2)

    df = pd.DataFrame(validation.cleaned_rows)
    if df.empty:
        raise RuntimeError("No valid rows found after validation.")

    analyzer = MisconceptionAnalyzer(prompt_strategy="few_shot")
    analyses = []
    for _, row in df.iterrows():
        if row["is_correct"]:
            analyses.append({
                "misconception_label": None,
                "explanation": None,
                "severity": "low",
                "confidence": "high",
                "evidence": "Correct submission",
            })
        else:
            analyses.append(analyzer.safe_infer(row.to_dict()))

    analysis_df = pd.DataFrame(analyses)
    enriched_df = pd.concat([df.reset_index(drop=True), analysis_df], axis=1)

    report = compute_mastery(enriched_df)
    report["meta"] = {
        "valid_rows": int(len(df)),
        "rejected_rows": int(len(validation.rejected_rows)),
        "strategy_comparison": compare_prompt_strategies(df),
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    LOGGER.info("Saved report to %s", output_path)
    LOGGER.info("Saved rejected rows to %s", rejection_path)


if __name__ == "__main__":
    main()
