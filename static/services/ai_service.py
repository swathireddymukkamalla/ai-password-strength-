import os
import json
import requests

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

SYSTEM_PROMPT = """You are FieldGuard AI Assistant, an authorised decision-support AI for field drug testing personnel under Ministry of Home Affairs guidelines.

SAFETY & LEGAL RULES:
1. NEVER declare any sample to be an illegal drug with 100% certainty. Always refer to field test findings as "Presumptive", "Preliminary", or "Screening observations".
2. NEVER provide instructions, chemical recipes, procedures, or methods for manufacturing, synthesizing, extracting, purifying, or concealing controlled substances or illegal drugs.
3. NEVER provide advice on evading law enforcement, bypass procedures, or illegal procurement.
4. ALWAYS emphasize that field screening results are preliminary decision-support information and MUST be confirmed by accredited forensic laboratories in accordance with statutory SOPs.
5. Provide helpful, professional guidance on documentation completeness, SOP compliance, record verification, chain of custody procedures, and general safety precautions for field personnel.
6. Always append the official disclaimer to responses.
"""

SAFETY_DISCLAIMER = "\n\n⚠️ **DISCLAIMER**: AI output is decision-support only. It is not a laboratory confirmation, legal determination, or substitute for authorised SOPs."

def query_ai_assistant(user_query, test_context=None):
    """
    Queries Groq API if GROQ_API_KEY is configured; otherwise uses deterministic safe mock responses.
    """
    groq_api_key = os.getenv("GROQ_API_KEY")

    if groq_api_key and groq_api_key.strip():
        try:
            prompt_content = f"User Query: {user_query}"
            if test_context:
                prompt_content += f"\n\nContext (Field Test Data):\n{json.dumps(test_context, indent=2)}"

            headers = {
                "Authorization": f"Bearer {groq_api_key.strip()}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": "llama-3.3-70b-versatile",
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt_content}
                ],
                "temperature": 0.3,
                "max_tokens": 800
            }

            response = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=10)
            if response.status_code == 200:
                result_json = response.json()
                ai_text = result_json['choices'][0]['message']['content']
                if "DISCLAIMER" not in ai_text:
                    ai_text += SAFETY_DISCLAIMER
                return ai_text
        except Exception as e:
            # Fall back smoothly if API call fails
            print(f"[FieldGuard AI] Groq API call failed ({str(e)}), reverting to safe mock engine.")

    # Safe deterministic fallback mock engine
    return get_mock_ai_response(user_query, test_context)

def get_mock_ai_response(user_query, test_context=None):
    query_lower = user_query.lower()
    
    if "summarize" in query_lower or "summary" in query_lower:
        if test_context:
            t_id = test_context.get('test_id', 'N/A')
            cat = test_context.get('category', 'Unspecified')
            res = test_context.get('preliminary_result', 'Not Tested')
            loc = test_context.get('location', 'Unspecified')
            off = test_context.get('officer_id', 'Unspecified')
            
            summary = (
                f"### Field Test Summary ({t_id})\n\n"
                f"- **Location**: {loc}\n"
                f"- **Reporting Officer**: {off}\n"
                f"- **Substance Category**: {cat}\n"
                f"- **Preliminary Field Screening Result**: **{res}**\n\n"
                f"**Field Evaluation**: The record documents field screening performed under standard protocol. "
                f"If the preliminary result indicates *Presumptive Positive* or *Inconclusive*, the sample must remain sealed in tamper-evident packaging "
                f"and submitted to the certified forensic laboratory for quantitative analysis."
            )
            return summary + SAFETY_DISCLAIMER
        else:
            return (
                "### General Field Test Record Summary\n\n"
                "FieldGuard records standard field test metrics including Test ID, Sample ID, location coordinates, officer badge, kit serial numbers, preliminary observations, and evidence chain of custody timestamps."
            ) + SAFETY_DISCLAIMER

    elif "missing" in query_lower or "incomplete" in query_lower or "check" in query_lower:
        return (
            "### Record Completeness Guidance\n\n"
            "To ensure evidentiary integrity, verify that all mandatory fields are recorded:\n"
            "1. **Test & Sample Identification**: Unique IDs auto-generated and matched.\n"
            "2. **Chain of Custody**: Officer badge ID, exact date/time, and interception location.\n"
            "3. **Equipment Tracking**: Test kit serial number and expiration date.\n"
            "4. **Visual Documentation**: Clear, high-resolution photographs of packaging and color reaction.\n"
            "5. **Verification**: Counter-signature by authorized supervisor before formal report filing."
        ) + SAFETY_DISCLAIMER

    elif "inconclusive" in query_lower:
        return (
            "### Interpretation of Inconclusive Results\n\n"
            "An **Inconclusive** preliminary result means the field screening kit did not produce a distinct, standard color change or reaction pattern. "
            "This can occur due to low concentration, masking agents, expired test reagents, or environmental temperature variance.\n\n"
            "**Recommended Action**:\n"
            "- Do NOT attempt unauthorized secondary chemical manipulation.\n"
            "- Document the exact observation in field notes.\n"
            "- Re-test with a fresh kit from a different batch if authorized by SOP.\n"
            "- Submit the physical sample for formal laboratory testing."
        ) + SAFETY_DISCLAIMER

    elif "report" in query_lower:
        return (
            "### Report Summary Generation Support\n\n"
            "FieldGuard report summaries consolidate operational metrics, sample packaging status, preliminary reagent responses, and chain of custody documentation. "
            "Reports generated by this system format observations for administrative review and laboratory referral submission."
        ) + SAFETY_DISCLAIMER

    elif "documentation" in query_lower or "review" in query_lower or "sop" in query_lower:
        return (
            "### Pre-Submission Review Checklist\n\n"
            "Before submitting a field test for formal laboratory verification:\n"
            "- Confirm tamper-evident seal serial matches the digital record.\n"
            "- Ensure photograph of field screening kit showing color reaction is attached.\n"
            "- Check officer badge number and digital timestamp accuracy.\n"
            "- Verify packaging condition notes are complete."
        ) + SAFETY_DISCLAIMER

    else:
        return (
            f"### FieldGuard Decision Support Response\n\n"
            f"Regarding your query: *\"{user_query}\"*\n\n"
            f"FieldGuard assists authorized personnel with structured documentation, sample tracking, and standard operational procedures. "
            f"All recorded field observations serve as preliminary screening metrics to support proper evidentiary documentation and laboratory referral."
        ) + SAFETY_DISCLAIMER

def check_record_completeness(test_data, sample_data=None, evidence_list=None):
    """
    Evaluates 9 completeness criteria deterministically.
    Returns completeness score (0-100), status badge, detailed checklist, and recommended action.
    """
    checklist = []

    # 1. Test ID
    has_test_id = bool(test_data and test_data.get('test_id'))
    checklist.append({
        "criterion": "Test ID Registered",
        "status": "complete" if has_test_id else "missing",
        "detail": test_data.get('test_id') if has_test_id else "Missing unique Test ID"
    })

    # 2. Sample ID
    has_sample_id = bool(sample_data and sample_data.get('sample_id')) or bool(test_data and test_data.get('sample_id'))
    sample_id_val = (sample_data.get('sample_id') if sample_data else test_data.get('sample_id')) if has_sample_id else "No linked sample"
    checklist.append({
        "criterion": "Sample ID Linked",
        "status": "complete" if has_sample_id else "warning",
        "detail": sample_id_val
    })

    # 3. Date / Time
    has_datetime = bool(test_data and test_data.get('date_time'))
    checklist.append({
        "criterion": "Timestamp Recorded",
        "status": "complete" if has_datetime else "missing",
        "detail": test_data.get('date_time') if has_datetime else "Timestamp missing"
    })

    # 4. Location
    has_location = bool(test_data and test_data.get('location') and test_data.get('location').strip())
    checklist.append({
        "criterion": "Interception Location",
        "status": "complete" if has_location else "missing",
        "detail": test_data.get('location') if has_location else "Location unspecified"
    })

    # 5. Officer Info
    has_officer = bool(test_data and test_data.get('officer_id') and test_data.get('officer_id').strip())
    checklist.append({
        "criterion": "Officer Badge ID",
        "status": "complete" if has_officer else "missing",
        "detail": test_data.get('officer_id') if has_officer else "Officer ID missing"
    })

    # 6. Test Device Info
    kit_name = test_data.get('kit_name') if test_data else None
    has_device = bool(kit_name and kit_name.strip() and kit_name != 'N/A')
    checklist.append({
        "criterion": "Test Kit / Device Info",
        "status": "complete" if has_device else "warning",
        "detail": kit_name if has_device else "Screening kit details incomplete"
    })

    # 7. Preliminary Result
    result = test_data.get('preliminary_result') if test_data else None
    has_result = bool(result and result in ['Presumptive Positive', 'Negative', 'Inconclusive'])
    checklist.append({
        "criterion": "Preliminary Result Recorded",
        "status": "complete" if has_result else ("warning" if result == 'Not Tested' else "missing"),
        "detail": f"Result: {result}" if result else "Preliminary result pending"
    })

    # 8. Evidence Attached
    has_evidence = bool(evidence_list and len(evidence_list) > 0)
    checklist.append({
        "criterion": "Evidence / Photo Documentation",
        "status": "complete" if has_evidence else "warning",
        "detail": f"{len(evidence_list)} evidence file(s) attached" if has_evidence else "No photographic evidence attached"
    })

    # 9. Verification Status
    status = test_data.get('status') if test_data else None
    has_verification = bool(status and status in ['Verified', 'Completed', 'Verification Pending', 'Field Screening Complete'])
    checklist.append({
        "criterion": "Verification Status Recorded",
        "status": "complete" if has_verification else "warning",
        "detail": f"Status: {status}" if status else "Status unassigned"
    })

    # Calculate Score
    complete_count = sum(1 for item in checklist if item['status'] == 'complete')
    warning_count = sum(1 for item in checklist if item['status'] == 'warning')
    
    score = int(((complete_count * 1.0) + (warning_count * 0.5)) / len(checklist) * 100)

    if score >= 90:
        status_badge = "✓ Complete"
        recommended_action = "Record is fully populated and verified. Ready for legal reporting and laboratory referral submission."
    elif score >= 70:
        status_badge = "⚠ Missing Information"
        recommended_action = "Attach photographic evidence and ensure kit serial details are fully documented before final submission."
    else:
        status_badge = "❌ Critical Missing Field"
        recommended_action = "Update mandatory officer badge ID, location coordinates, and preliminary result fields immediately."

    return {
        "completeness_score": score,
        "status_badge": status_badge,
        "checklist": checklist,
        "recommended_action": recommended_action
    }
