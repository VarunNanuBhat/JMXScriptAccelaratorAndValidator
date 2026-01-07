import xml.etree.ElementTree as ET
import re

THIS_VALIDATION_OPTION_NAME = "Request Method Hygiene"


def _get_element_name(element):
    """Retrieves the 'testname' attribute of a JMeter element, or returns 'Unnamed Element'."""
    return element.get('testname', 'Unnamed Element')


def analyze_jmeter_script(root_element, enabled_validations):
    """
    Analyzes a JMX script for common HTTP method hygiene violations:
    1. GET requests must not contain a payload.
    2. POST/PATCH requests must contain a payload (ERROR).
    3. DELETE requests should contain a payload (WARNING).
    4. Requests with a payload must have a matching Content-Type header.

    NOTE: Thread Group information is set to 'N/A' as full recursive scope analysis
    is not included in this function's scope.
    """
    module_issues = []

    if THIS_VALIDATION_OPTION_NAME not in enabled_validations:
        return module_issues, []

    # Iterate through all HTTP Samplers in the script
    for sampler in root_element.iter('HTTPSamplerProxy'):
        sampler_name = _get_element_name(sampler)

        # --- 1. Identify Method ---
        method_prop = sampler.find("./stringProp[@name='HTTPSampler.method']")
        method = method_prop.text.upper() if method_prop is not None and method_prop.text else 'GET'

        # --- 2. Check for Body Presence (Raw Body Data or URL Encoded Arguments) ---
        body_data_prop = sampler.find("./stringProp[@name='HTTPSampler.postBodyRaw']")
        arguments_collection = sampler.find(
            "./elementProp[@name='HTTPsampler.Arguments']/collectionProp[@name='Arguments.arguments']")

        # Check for raw body data
        has_body_data_raw = body_data_prop is not None and body_data_prop.text and body_data_prop.text.strip()

        # Check for arguments treated as body (used when 'Send Parameters With the Request' is checked)
        has_body_args = arguments_collection is not None and len(
            arguments_collection.findall("./elementProp/stringProp[@name='Argument.value']")) > 0

        has_payload = has_body_data_raw or has_body_args

        # --- 3. Get Content-Type Header (Check local HeaderManager children) ---
        content_type = None

        # Look for a HeaderManager defined as a direct child of the sampler
        header_manager = sampler.find("./HeaderManager")
        if header_manager is not None:
            headers_prop = header_manager.find("./collectionProp[@name='HeaderManager.headers']")
            if headers_prop is not None:
                for header_el in headers_prop.findall("./elementProp"):
                    name_prop = header_el.find("./stringProp[@name='Header.name']")
                    value_prop = header_el.find("./stringProp[@name='Header.value']")
                    if name_prop is not None and value_prop is not None:
                        header_name = name_prop.text.strip().lower()
                        if header_name == 'content-type':
                            content_type = value_prop.text.strip()
                            break

        # ==================================
        #   VALIDATION CHECKS
        # ==================================

        # --- Rule A: GET requests don't contain payloads ---
        if method == 'GET' and has_payload:
            module_issues.append({
                'severity': 'ERROR',
                'validation_option_name': THIS_VALIDATION_OPTION_NAME,
                'type': 'Method Violation: GET Payload',
                'location': sampler_name,
                'description': f"GET request '{sampler_name}' contains a payload. This violates HTTP standards and the payload will likely be ignored by the server or proxies.",
                'thread_group': 'N/A',
                'element_name': sampler_name
            })

        # --- Rule B: POST/PATCH/DELETE method must contain a body ---
        if method in ['POST', 'PATCH'] and not has_payload:
            module_issues.append({
                'severity': 'ERROR',
                'validation_option_name': THIS_VALIDATION_OPTION_NAME,
                'type': f"Method Violation: Missing {method} Body",
                'location': sampler_name,
                'description': f"{method} request '{sampler_name}' is missing a body/payload. POST/PATCH requires data for creation or modification.",
                'thread_group': 'N/A',
                'element_name': sampler_name
            })
        elif method == 'DELETE' and not has_payload:
            # DELETE body is a WARNING as it's often optional or discouraged by servers.
            module_issues.append({
                'severity': 'WARNING',
                'validation_option_name': THIS_VALIDATION_OPTION_NAME,
                'type': "Method Suggestion: Missing DELETE Body",
                'location': sampler_name,
                'description': f"DELETE request '{sampler_name}' is missing a body. While often optional, verify if your target server requires a payload for this operation.",
                'thread_group': 'N/A',
                'element_name': sampler_name
            })

        # --- Rule C: Validate content-type header must align (if body exists) ---
        if has_payload:
            if not content_type:
                module_issues.append({
                    'severity': 'ERROR',
                    'validation_option_name': THIS_VALIDATION_OPTION_NAME,
                    'type': "Header Violation: Missing Content-Type",
                    'location': sampler_name,
                    'description': f"Request '{sampler_name}' has a body but is missing a 'Content-Type' header. The server cannot reliably parse the payload without it (resulting in 400 or 415 errors).",
                    'thread_group': 'N/A',
                    'element_name': sampler_name
                })
            else:
                # Basic Content-Type alignment check: assumes raw body is JSON-like
                content_type_lower = content_type.lower()

                if has_body_data_raw and 'application/json' not in content_type_lower:
                    # Very simple check: if raw body is present, it's often JSON
                    is_json_body_like = '{' in body_data_prop.text.strip() or '[' in body_data_prop.text.strip()
                    if is_json_body_like:
                        module_issues.append({
                            'severity': 'WARNING',
                            'validation_option_name': THIS_VALIDATION_OPTION_NAME,
                            'type': "Header Violation: Content-Type Suggestion",
                            'location': sampler_name,
                            'description': f"Request '{sampler_name}' has a JSON-like body, but Content-Type is '{content_type}'. Consider setting it to 'application/json'.",
                            'thread_group': 'N/A',
                            'element_name': sampler_name
                        })
                # Check for form parameters without a form content type
                elif has_body_args and 'application/x-www-form-urlencoded' not in content_type_lower and 'multipart/form-data' not in content_type_lower:
                    module_issues.append({
                        'severity': 'WARNING',
                        'validation_option_name': THIS_VALIDATION_OPTION_NAME,
                        'type': "Header Violation: Content-Type Suggestion",
                        'location': sampler_name,
                        'description': f"Request '{sampler_name}' sends body parameters but Content-Type is '{content_type}'. If not sending JSON/XML, it should usually be 'application/x-www-form-urlencoded' or 'multipart/form-data'.",
                        'thread_group': 'N/A',
                        'element_name': sampler_name
                    })

    return module_issues, []
